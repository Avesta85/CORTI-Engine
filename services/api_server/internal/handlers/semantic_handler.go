package handlers

import (
	"CortiEngine/services/api_server/internal/server"
	"CortiEngine/services/api_server/internal/service"
	"net/http"
)

// Const
const MAX_UPLOAD_MEMORY = 10 << 20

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

	if err := r.ParseMultipartForm(MAX_UPLOAD_MEMORY); err != nil {
		server.RespondError(w, http.StatusBadRequest, "invalid multipart form")
	}

	file, err := readSingleFile(r, "file")
	if err != nil {
		server.RespondError(w, http.StatusBadRequest, "file is required")
		return
	}

	// service
	task_id, response, err := h.semantic_service.IngestFile(r.Context(), file)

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

	if err := r.ParseMultipartForm(MAX_UPLOAD_MEMORY); err != nil {
		server.RespondError(w, http.StatusBadRequest, "invalid multipart form")
		return
	}

	userQuery := r.FormValue("user_query")
	if userQuery == "" {
		server.RespondError(w, http.StatusBadRequest, "user_query is required")
		return
	}

	var attachments []service.FileInput
	if r.MultipartForm != nil {
		headers := r.MultipartForm.File["attachments"]
		files, err := readMultipleFiles(headers)
		if err != nil {
			server.RespondError(w, http.StatusBadRequest, "failed to read attachments")
			return
		}
		attachments = files
	}

	_, response, err := h.semantic_service.GetContext(r.Context(), userQuery, attachments)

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

	if err := r.ParseMultipartForm(MAX_UPLOAD_MEMORY); err != nil {
		server.RespondError(w, http.StatusBadRequest, "invalid multipart form")
		return
	}

	userQuery := r.FormValue("user_query")
	if userQuery == "" {
		server.RespondError(w, http.StatusBadRequest, "user_query is required")
		return
	}

	var attachments []service.FileInput
	if r.MultipartForm != nil {
		headers := r.MultipartForm.File["attachments"]
		files, err := readMultipleFiles(headers)
		if err != nil {
			server.RespondError(w, http.StatusBadRequest, "failed to read attachments")
			return
		}
		attachments = files
	}

	_, response, err := h.semantic_service.GetContext(r.Context(), userQuery, attachments)

	if err != nil {
		respondServiceError(w, err, "failed to get context")
		return
	}

	server.RespondJSON(w, http.StatusOK, GetContextResponseJSON{
		RawContext: response.RawContext,
	})
}
