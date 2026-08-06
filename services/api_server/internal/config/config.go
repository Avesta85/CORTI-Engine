package config

import (
	"os"
	"time"
)

type Config struct {
	HTTPAddr            string
	SemanticServiceAddr string
	ReadTimeout         time.Duration
	ShutdownTimeout     time.Duration
}

func Load() *Config {
	return &Config{
		HTTPAddr:            getEnv("HTTP_ADDR", ":8080"),
		SemanticServiceAddr: getEnv("SEMANTIC_SERVICE_ADDR", "localhost:50085"),
		ReadTimeout:         10 * time.Second,
		ShutdownTimeout:     10 * time.Second,
	}
}

func getEnv(key, fallback string) string {
	if v := os.Getenv(key); v != "" {
		return v
	}
	return fallback
}
