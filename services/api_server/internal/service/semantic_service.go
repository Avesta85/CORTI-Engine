package service

import (
	pb "CortiEngine/pkg/gen/go/semanticpb"
	"CortiEngine/services/api_server/internal/idgen"
	"context"
)

// interfaces
type SemanticService interface {
	ProcessQuery(ctx context.Context, user_query string) (string, pb.SemanticService_ProcessQueryClient, error)
	IngestFile(ctx context.Context, content string) (string, *pb.IngestFileResponse, error)
	GetContext(ctx context.Context, user_query string) (string, *pb.GetContextResponse, error)
}
type SemanticClient interface {
	ProcessQuery(ctx context.Context, taskID, userQuery string, permissionLevel int32) (pb.SemanticService_ProcessQueryClient, error)
	IngestFile(ctx context.Context, taskID, content string, permissionLevel int32) (*pb.IngestFileResponse, error)
	GetContext(ctx context.Context, taskID, userQuery string, permissionLevel int32) (*pb.GetContextResponse, error)
}

// types

type semanticService struct {
	semantic_client SemanticClient
}

func NewSemanticService(client SemanticClient) SemanticService {
	return &semanticService{semantic_client: client}
}

// semanticService methods
func (s *semanticService) ProcessQuery(ctx context.Context, user_query string) (string, pb.SemanticService_ProcessQueryClient, error) {

	// validation
	if len(user_query) == 0 {
		return "", nil, ErrInvalidQuery
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0) // todo

	stream_q, err := s.semantic_client.ProcessQuery(ctx, task_id, user_query, permission_level)
	return task_id, stream_q, err
}

func (s *semanticService) IngestFile(ctx context.Context, content string) (string, *pb.IngestFileResponse, error) {

	if len(content) == 0 {
		return "", nil, ErrInvalidFile
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0)

	response, err := s.semantic_client.IngestFile(ctx, task_id, content, permission_level)

	return task_id, response, err
}

func (s *semanticService) GetContext(ctx context.Context, user_query string) (string, *pb.GetContextResponse, error) {

	if len(user_query) == 0 {
		return "", nil, ErrInvalidQuery
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0) // todo

	response, err := s.semantic_client.GetContext(ctx, task_id, user_query, permission_level)
	return task_id, response, err
}
