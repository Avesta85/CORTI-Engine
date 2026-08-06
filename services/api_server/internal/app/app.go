package app

import (
	"CortiEngin/services/api_server/internal/clients"
	"CortiEngin/services/api_server/internal/config"
	"CortiEngin/services/api_server/internal/handlers"
	"CortiEngin/services/api_server/internal/server"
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

	semantic_handler := handlers.NewSemanticHandler(sematic_client)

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
