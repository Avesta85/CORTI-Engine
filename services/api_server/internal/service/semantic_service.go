package service

import (
	pb "CortiEngine/pkg/gen/go/semanticpb"
	"CortiEngine/services/api_server/internal/idgen"
	"context"
)

// interfaces
type SemanticService interface {
	ProcessQuery(ctx context.Context, user_query string, attachments []FileInput) (string, pb.SemanticService_ProcessQueryClient, error)
	IngestFile(ctx context.Context, file FileInput) (string, *pb.IngestFileResponse, error)
	GetContext(ctx context.Context, user_query string, attachments []FileInput) (string, *pb.GetContextResponse, error)
}
type SemanticClient interface {
	ProcessQuery(ctx context.Context, taskID, userQuery string, attachedFiles []*pb.FileAttachment, permissionLevel int32) (pb.SemanticService_ProcessQueryClient, error)
	IngestFile(ctx context.Context, taskID string, attachedFile *pb.FileAttachment, permissionLevel int32) (*pb.IngestFileResponse, error)
	GetContext(ctx context.Context, taskID, queryContent string, attachedFiles []*pb.FileAttachment, permissionLevel int32) (*pb.GetContextResponse, error)
}

// types

type semanticService struct {
	semantic_client SemanticClient
}

func NewSemanticService(client SemanticClient) SemanticService {

	return &semanticService{semantic_client: client}
}

// semanticService methods

func (s *semanticService) ProcessQuery(ctx context.Context, user_query string, attachments []FileInput) (string, pb.SemanticService_ProcessQueryClient, error) {

	// validation
	if len(user_query) == 0 {
		return "", nil, ErrInvalidQuery
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0) // todo

	stream_q, err := s.semantic_client.ProcessQuery(ctx, task_id, user_query, Convert2FileAttachment_pbType_batch(attachments), permission_level)
	return task_id, stream_q, err
}

func (s *semanticService) IngestFile(ctx context.Context, file FileInput) (string, *pb.IngestFileResponse, error) {

	if len(file.Content) == 0 {
		return "", nil, ErrInvalidFile
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0)

	response, err := s.semantic_client.IngestFile(ctx, task_id, file.ToFileAttachment_pbType(), permission_level)

	return task_id, response, err
}

func (s *semanticService) GetContext(ctx context.Context, user_query string, attachments []FileInput) (string, *pb.GetContextResponse, error) {

	if len(user_query) == 0 {
		return "", nil, ErrInvalidQuery
	}

	task_id := idgen.NewTaskID()
	permission_level := int32(0) // todo

	response, err := s.semantic_client.GetContext(ctx, task_id, user_query, Convert2FileAttachment_pbType_batch(attachments), permission_level)
	return task_id, response, err
}
