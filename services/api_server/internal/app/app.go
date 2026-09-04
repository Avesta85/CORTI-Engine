package app

import (
	"CortiEngine/services/api_server/internal/clients"
	"CortiEngine/services/api_server/internal/config"
	"CortiEngine/services/api_server/internal/handlers"
	"CortiEngine/services/api_server/internal/server"
	"CortiEngine/services/api_server/internal/service"
)

type App struct {
	Server  *server.Server
	cleanup func()
}

func New(cfg *config.Config) (*App, error) {
	sematic_client, err := clients.NewSemanticClient(cfg.SemanticServiceAddr)
	if err != nil {
		return nil, err
	}

	semantic_service := service.NewSemanticService(sematic_client)
	semantic_handler := handlers.NewSemanticHandler(semantic_service)

	mux := server.BuildMux(semantic_handler)

	srv := server.BuildServer(cfg.HTTPAddr, mux)

	return &App{
		Server: srv,
		cleanup: func() {
			sematic_client.Close()
		},
	}, nil
}

func (a *App) Close() {
	a.cleanup()
}
