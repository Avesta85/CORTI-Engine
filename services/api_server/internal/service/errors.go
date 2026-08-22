package service

import (
	"errors"
)

var (
	ErrInvalidQuery     = errors.New("query is invalid")
	ErrInvalidFile      = errors.New("file content is invalid")
	ErrPermissionDenied = errors.New("permission denied")
	ErrUpstreamFailure  = errors.New("upstream service failed")
)
