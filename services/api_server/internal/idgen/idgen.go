package idgen

import "github.com/google/uuid"

func NewTaskID() string {
	return uuid.NewString()
}
