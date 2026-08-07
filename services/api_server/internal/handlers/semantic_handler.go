package handlers

import (
	"CortiEngine/services/api_server/internal/server"
	"CortiEngine/services/api_server/internal/service"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
)

type SemanticHandler struct {
	semantic_service service.SemanticService
}

// constructor
func NewSemanticHandler(svc service.SemanticService) *SemanticHandler {
	return &SemanticHandler{semantic_service: svc}
}

// route
func (h *SemanticHandler) RegisterRoutes(mux *http.ServeMux) {
	mux.HandleFunc("POST /v1/corti/agent/ask", h.ProcessQueryHandler)
	mux.HandleFunc("POST /v1/corti/memory/ingest", h.IngestFileHandler)
	mux.HandleFunc("POST /v1/corti/memory/context", h.GetContextHandler)
}

// json template
type ProcessQueryRequestJSON struct {
	UserQuery string `json:"user_query"`
}

type IngestFileRequestJSON struct {
	Content string `json:"content"`
}
type IngestFileResponseJSON struct {
	TaskID          string `json:"task_id"`
	ProcessedChunks int32  `json:"processed_chunks"`
}

type GetContextRequestJSON struct {
	UserQuery string `json:"user_query"`
}

type GetContextResponseJSON struct {
	RawContext string `json:"raw_context"`
}

// handlers

func (h *SemanticHandler) IngestFileHandler(w http.ResponseWriter, r *http.Request) {
	defer r.Body.Close()

	// decode

	var req IngestFileRequestJSON

	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		server.RespondError(w, http.StatusBadRequest, "content is required")
		return
	}

	// service
	task_id, response, err := h.semantic_service.IngestFile(r.Context(), req.Content)

	//response_status_code:= response.StatusCode

	if err != nil {
		respondServiceError(w, err, "failed to ingest file")
		return
	}

	// encode
	server.RespondJSON(w, http.StatusCreated, IngestFileResponseJSON{
		TaskID:          task_id,
		ProcessedChunks: response.ProcessedChunks,
	})
}

func (h *SemanticHandler) GetContextHandler(w http.ResponseWriter, r *http.Request) {

	defer r.Body.Close()

	// decode

	var req GetContextRequestJSON

	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		server.RespondError(w, http.StatusBadRequest, "user query is required")
		return
	}

	_, response, err := h.semantic_service.GetContext(r.Context(), req.UserQuery)

	if err != nil {
		respondServiceError(w, err, "failed to get context")
		return
	}

	server.RespondJSON(w, http.StatusOK, GetContextResponseJSON{
		RawContext: response.RawContext,
	})
}

func (h *SemanticHandler) ProcessQueryHandler(w http.ResponseWriter, r *http.Request) {
	defer r.Body.Close()

	//decode

	var req ProcessQueryRequestJSON

	if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
		server.RespondError(w, http.StatusBadRequest, "user_query is required")
		return
	}

	w.Header().Set("Content-type", "text/plain; charset=utf-8")
	w.Header().Set("Cache-Control", "no-cache")
	w.Header().Set("Connection", "keep-alive")

	flusher, ok := w.(http.Flusher)

	if !ok {
		server.RespondError(w, http.StatusInternalServerError, "streaming not supported")
		return
	}

	_, stream, err := h.semantic_service.ProcessQuery(r.Context(), req.UserQuery)

	if err != nil {
		respondServiceError(w, err, "failed to Process query")
		return
	}

	for {
		resp, err := stream.Recv()
		if err == io.EOF {
			break
		}

		if err != nil {
			log.Printf("stream error: %v", err)
			fmt.Fprint(w, "\n[stream error]")
			flusher.Flush()
			break
		}

		fmt.Fprint(w, resp.GetToken())
		flusher.Flush()
	}
}
