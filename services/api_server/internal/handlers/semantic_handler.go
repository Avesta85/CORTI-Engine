package handlers

import (
	"CortiEngin/services/api_server/internal/clients"
	"CortiEngin/services/api_server/internal/idgen"
	"CortiEngin/services/api_server/internal/server"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
)

type SemanticHandler struct {
	client *clients.SemanticClient
}

// constructor
func NewSemanticHandler(client *clients.SemanticClient) *SemanticHandler {
	return &SemanticHandler{client: client}
}

// route
func (h *SemanticHandler) RegisterRoutes(mux *http.ServeMux) {
	mux.HandleFunc("POST /v1/corti/agent/ask", h.ProcessQueryHandler)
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

	task_id := idgen.NewTaskID()
	permission_level := int32(0)
	response, err := h.client.IngestFile(r.Context(), task_id, req.Content, permission_level)

	if err != nil {
		log.Printf("Ingetsting file error: %v", err)
		server.RespondError(w, http.StatusInternalServerError, "failed to ingest file ")
		return
	}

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

	task_id := idgen.NewTaskID()
	permission_level := int32(0)
	response, err := h.client.GetContext(r.Context(), task_id, req.UserQuery, permission_level)

	if err != nil {
		log.Printf("Getting context error: %v", err)
		server.RespondError(w, http.StatusInternalServerError, "failed to fetching context file ")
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

	task_id := idgen.NewTaskID()
	permission_level := int32(0)
	stream, err := h.client.ProcessQuery(r.Context(), task_id, req.UserQuery, permission_level)

	if err != nil {
		log.Printf("ProcessQuery error: %v", err)
		server.RespondError(w, http.StatusInternalServerError, "failed to process query")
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
