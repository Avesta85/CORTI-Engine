package server

import (
	"net/http"
)

type handler interface {
	RegisterRoutes(*http.ServeMux)
}

func BuildMux(h handler) *http.ServeMux {

	mux := http.NewServeMux()

	h.RegisterRoutes(mux)

	return mux
}
