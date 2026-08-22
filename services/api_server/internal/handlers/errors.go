package handlers

import (
	"CortiEngine/services/api_server/internal/server"
	"CortiEngine/services/api_server/internal/service"
	"errors"
	"log"
	"net/http"
)

func mapServiceError(err error) int {

	switch {
	case errors.Is(err, service.ErrInvalidFile), errors.Is(err, service.ErrInvalidFile):
		return http.StatusBadRequest

	case errors.Is(err, service.ErrPermissionDenied):
		return http.StatusForbidden

	case errors.Is(err, service.ErrUpstreamFailure):
		return http.StatusInternalServerError

	default:
		return http.StatusInternalServerError
	}

}

func respondServiceError(w http.ResponseWriter, err error, internalMsg string) {
	status := mapServiceError(err)
	if status == http.StatusInternalServerError {
		log.Printf("%s: %v", internalMsg, err)
		server.RespondError(w, status, internalMsg)
	} else {
		server.RespondError(w, status, err.Error())
	}
}
