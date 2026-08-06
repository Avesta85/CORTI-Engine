package main

import (
	"CortiEngin/services/api_server/internal/clients"
	"CortiEngin/services/api_server/internal/handlers"
	"CortiEngin/services/api_server/internal/server"
	"context"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func main() {

	semantic_client, err := clients.NewSemanticClient()

	if err != nil {
		log.Fatalf("failed to connect to semantic service: %v", err)
	}
	defer semantic_client.Close()

	semantic_handler := handlers.NewSemanticHandler(semantic_client)
	mux := server.BuildMux(semantic_handler)

	srv := server.BuildServer(":8080", mux)

	go func() {
		log.Println("server starting on :8080")
		if err := srv.Run(); err != nil && err != http.ErrServerClosed {
			log.Fatalf("server error: %v", err)
		}
	}()

	quit := make(chan os.Signal, 1)

	signal.Notify(quit, os.Interrupt, syscall.SIGTERM)
	<-quit

	log.Println("shutting down server...")
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	if err := srv.Shutdown(ctx); err != nil {
		log.Printf("shutdown error: %v", err)
	}

	log.Println("server stopped")
}
