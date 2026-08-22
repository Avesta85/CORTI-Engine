package server

import (
	"context"
	"net/http"
	"time"
)

type Server struct {
	http_server *http.Server
}

func BuildServer(addr string, mux *http.ServeMux) *Server {
	return &Server{
		http_server: &http.Server{
			Addr:              addr,
			Handler:           mux,
			ReadHeaderTimeout: 5 * time.Second,
			WriteTimeout:      0,
			ReadTimeout:       10 * time.Second,
		},
	}
}

func (s *Server) Run() error {
	return s.http_server.ListenAndServe()
}

func (s *Server) Shutdown(ctx context.Context) error {
	return s.http_server.Shutdown(ctx)
}
