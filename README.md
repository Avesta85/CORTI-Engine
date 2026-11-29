# CORTI-Engine

**Polyglot Semantic Memory, Hybrid Document Ingestion & Agentic Retrieval Engine**

[![Go](https://img.shields.io/badge/Go-1.25-00ADD8?logo=go&logoColor=white)](./go.mod)
[![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](./pkg/pyproject.toml)
[![gRPC](https://img.shields.io/badge/gRPC-Protobuf_v3-244c5a?logo=google&logoColor=white)](./proto)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-pgvector_(HNSW)-4169E1?logo=postgresql&logoColor=white)](./services/semantic_service/migrations)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)
[![Status](https://img.shields.io/badge/Status-Work_in_Progress-amber)](#project-status--roadmap)

> [!IMPORTANT]
> **Active Development (WIP):** CORTI-Engine is currently under active development. Core subsystems—including the Go REST-to-gRPC gateway, centralized Protobuf codegen, hybrid OCR/Markdown extraction (with Persian/RTL support), content-addressable MinIO storage, and the `pgvector` HNSW permission-aware storage layer—are implemented. End-to-end gRPC handler wiring and streaming HTTP responses are currently in progress (see [Project Status & Roadmap](#project-status--roadmap)).

---

## Overview

**CORTI-Engine** is a microservice-based backend designed for permission-aware document ingestion, semantic vector retrieval, and streaming LLM reasoning. Rather than relying on monolithic wrapper frameworks for storage and document parsing, CORTI-Engine separates concerns across specialized Go and Python services communicating over **gRPC**:

1. **API Gateway (`services/api_server` — Go):** Handles multipart HTTP uploads, request validation, task ID generation, graceful shutdown, and gRPC client communication.
2. **Semantic Service (`services/semantic_service` — Python):** Manages content-addressable raw storage (**MinIO**), multi-format Markdown extraction + hybrid OCR (**PyMuPDF4LLM**, **MarkItDown**, **RapidOCR-ONNX**), local vector embeddings (**Ollama**), and permission-filtered vector search (**PostgreSQL 16 + `pgvector`**).
3. **Agent Service (`services/agent_service` — Python):** Provides server-side gRPC token streaming over LLM providers (**Google Gemini / LangChain**).

---

## Architecture

```mermaid
flowchart LR
    Client["HTTP Client"] -->|"REST / Multipart"| Gateway["Go API Server (:8080)"]
    Gateway -->|"gRPC (semantic.v1)"| Semantic["Semantic Service (:50085)"]
    Semantic -->|"gRPC Stream (agent.v1)"| Agent["Agent Service (:50086)"]

    subgraph SemanticSubsystem["Semantic & Storage Layer"]
        Semantic --> Extractor["Hybrid Document Extractor + RTL OCR"]
        Semantic --> MinIO["MinIO Object Storage (SHA-256 CAS)"]
        Semantic --> Ollama["Ollama Embeddings (768-dim)"]
        Semantic --> PG["PostgreSQL 16 + pgvector (HNSW)"]
    end

    Agent -->|"Streaming API"| LLM["Google Gemini LLM"]
```

---

## Key Engineering Highlights

### 1. Permission-Aware Vector Schema & PL/pgSQL Programmability
Located in [`services/semantic_service/migrations/schema/`](./services/semantic_service/migrations/schema/):
- **Hierarchical Access Control:** Both `doc.documents` and `doc.chunks` enforce integer `permission_level` filtering (`GREATEST(document_permission_level, chunk_permission_level) <= user_permission_level`) directly inside candidate vector search queries, with automatic upward propagation on document re-upsert.
- **Indexing Strategy:** Combines **HNSW** cosine similarity indexing (`vector_cosine_ops` with `hnsw.ef_search = 128` oversampling) on 768-dimensional vectors with **GIN** indexes on `JSONB` document/chunk metadata.
- **Database-Side Operations:** Stored functions (`fn_upsert_document`, `fn_bulk_create_chunks`, `fn_search_similar_chunks`, `fn_get_prev_chunks`, `fn_get_next_chunks`) paired with a `psycopg3` connection pool ([`db_adapter.py`](./services/semantic_service/adapters/db_adapter.py)) and typed dataclasses.

### 2. Hybrid Document Extraction & Bilingual (Persian/English) OCR
Located in [`extractor.py`](./services/semantic_service/core/extractor.py) and [`ocr_adapter.py`](./services/semantic_service/adapters/ocr_adapter.py):
- **MIME + Magic-Byte Routing:** Inspects file headers (`libmagic`) alongside extensions to route PDF, DOCX/XLSX/PPTX/CSV, plain text (with `charset-normalizer` fallback), and images.
- **Scan-Aware PDF Pipeline:** Evaluates native text density vs. image bounding-box area ratio per page—using `pymupdf4llm` for born-digital pages, selectively running OCR on embedded figures/tables, and rasterizing full-page scans on demand.
- **RTL/Persian Normalization:** Custom `TextSanitizer` normalizes Arabic/Persian glyphs (`ي/ی`, `ك/ک`), strips PDF `(cid:...)` artifacts and redundant zero-width non-joiners (ZWNJ), while `RapidOCRAdapter` clusters bounding boxes by vertical line tolerance and dynamically sorts tokens RTL or LTR per line.

### 3. Content-Addressable Object Storage & Idempotent Ingestion
Located in [`minio_adapter.py`](./services/semantic_service/adapters/minio_adapter.py) and [`ingestion_service.py`](./services/semantic_service/core/ingestion_service.py):
- Computes `SHA-256` hashes over incoming binary payloads and shards object keys (`documents/<h0..1>/<h2..3>/<sha256>.<ext>`) in MinIO to prevent duplicate storage and re-indexing of identical files (`PENDING` / `PROCESSED` / `FAILED` state transitions).

### 4. Centralized Polyglot Protobuf Tooling
Located in [`proto/`](./proto/), [`Makefile`](./Makefile), and [`pkg/`](./pkg/):
- Single-command `make proto` builds Go (`semanticpb`) and Python (`semanticpb`, `agentpb` with `.pyi` type stubs) gRPC packages packaged as an installable local Python distribution (`corti-pkg`).

---

## Repository Structure

```text
CORT-Engine/
├── proto/                          # Protobuf v3 service contracts (SemanticService, AgentService)
├── pkg/                            # Generated Go & Python gRPC stubs (corti-pkg)
├── services/
│   ├── api_server/                 # Go HTTP REST gateway (cmd/api, internal/{app,clients,config,handlers,server,service})
│   ├── semantic_service/           # Python ingestion, extraction, OCR & pgvector service
│   │   ├── adapters/               # PostgreSQL (psycopg_pool + pgvector), MinIO, Ollama, RapidOCR, Agent gRPC client
│   │   ├── core/                   # Ingestion pipeline, hybrid extractor, text sanitizer, chunking protocols
│   │   ├── handlers/               # SemanticService gRPC servicer
│   │   ├── migrations/             # SQL DDL schema, HNSW/GIN indexes, and PL/pgSQL stored functions
│   │   └── docker-compose.yml      # Local PostgreSQL 16 (pgvector) & MinIO stack
│   └── agent_service/              # Python LLM gRPC streaming service (LangChain + Google GenAI)
├── Makefile                        # Protobuf code generation & cleanup targets
└── .env.example                    # Environment configuration template
```

---

## Project Status & Roadmap

| Component | Status | Notes |
| :--- | :---: | :--- |
| Protobuf v3 contracts & Go/Python codegen (`Makefile`) | ✅ Done | Unary & server-streaming RPC definitions |
| Go API Server (`POST /v1/corti/memory/ingest`, `/context`, `/agent/ask`) | ✅ Done | Multipart parsing, structured error handling, graceful shutdown |
| PostgreSQL + `pgvector` schema, HNSW index & PL/pgSQL functions | ✅ Done | Permission-filtered vector similarity + neighbor chunk lookup |
| Content-addressable MinIO adapter & `psycopg3` connection pool | ✅ Done | SHA-256 deduplicated storage & typed row factories |
| Multi-format extractor + hybrid PDF/image OCR + Persian text sanitizer | ✅ Done | `PyMuPDF4LLM`, `MarkItDown`, `RapidOCR-ONNX` RTL clustering |
| Core `IngestionService` pipeline (hash → MinIO → extract → embed → bulk insert) | ✅ Done | Status tracking (`PENDING` / `PROCESSED` / `FAILED`) |
| `AgentService` gRPC LLM token streaming | ✅ Done | `ChatGoogleGenerativeAI` streaming over gRPC |
| Wire `SemanticHandler` gRPC endpoints to `IngestionService` & vector search | 🚧 In Progress | Currently returning stub responses on `IngestFile` / `GetContext` |
| End-to-end SSE / chunked HTTP streaming on Go `/v1/corti/agent/ask` | 🚧 In Progress | Forward gRPC token stream to HTTP client |
| Hierarchical / semantic chunker & parent-child chunk linking | 📋 Planned | Schema & FK constraints (`parent_chunk_id`) already in place |
| Automated unit & integration test suite + root Docker Compose | 📋 Planned | Containerize all three microservices |

---

## Getting Started (Local Setup)

### Prerequisites
- **Go** `1.25+`
- **Python** `3.12+`
- **Docker & Docker Compose** (for PostgreSQL `pgvector` and MinIO)
- **Ollama** running locally with `nomic-embed-text` (`ollama pull nomic-embed-text`)
- `protoc` + Go/Python gRPC plugins (only needed if regenerating `.proto` files)

### 1. Configure Environment
```bash
cp .env.example .env
# Copy or symlink .env for individual Python services as needed:
cp .env services/semantic_service/.env
cp .env services/agent_service/.env
```

### 2. Start Storage Infrastructure (PostgreSQL `pgvector` + MinIO)
```bash
docker compose -f services/semantic_service/docker-compose.yml --env-file .env up -d
```
SQL schema and stored procedures in `services/semantic_service/migrations/schema/` are automatically initialized on first container startup.

### 3. Install Shared Python gRPC Package & Service Dependencies
```bash
# Inside each Python service virtual environment:
pip install -e ./pkg
pip install -r services/semantic_service/requirements.txt
pip install -r services/agent_service/requirements.txt
```

### 4. Run Services
```bash
# 1. Start Agent Service (:50086)
cd services/agent_service && python main.py

# 2. Start Semantic Service (:50085)
cd services/semantic_service && python main.py

# 3. Start Go API Gateway (:8080)
go run ./services/api_server/cmd/api
```

---

## License

Released under the [MIT License](./LICENSE). Copyright (c) 2026 Avesta Alamouti Fard.
