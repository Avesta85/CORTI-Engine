package main

import (
	"CortiEngine/services/api_server/internal/app"
	"CortiEngine/services/api_server/internal/config"
	"context"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
)

func main() {

	cfg := config.Load()

	application, err := app.New(cfg)

	if err != nil {
		log.Fatalf("failed to initialize app: %v", err)
	}

	defer application.Close()

	go func() {
		log.Printf("server starting on %s", cfg.HTTPAddr)
		if err := application.Server.Run(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("server error: %v", err)
		}
	}()

	quit := make(chan os.Signal, 1)
	signal.Notify(quit, os.Interrupt, syscall.SIGTERM)
	<-quit

	log.Println("shutting down server...")

	ctx, cancel := context.WithTimeout(context.Background(), cfg.ShutdownTimeout)
	defer cancel()

	if err := application.Server.Shutdown(ctx); err != nil {
		log.Printf("shutdown error: %v", err)
	}
	log.Println("server stopped")
}
