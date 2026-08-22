package clients

import (
	pb "CortiEngine/pkg/gen/go/semanticpb"
	"context"
	"fmt"
	"log"

	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

type SemanticClient struct {
	client pb.SemanticServiceClient
	conn   *grpc.ClientConn
}

func NewSemanticClient(sematnic_service_addr string) (*SemanticClient, error) {
	addr := sematnic_service_addr

	conn, err := grpc.NewClient(
		addr,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)

	if err != nil {
		return nil, fmt.Errorf("failed to connect to semantic service at %s: %w", addr, err)
	}

	client := pb.NewSemanticServiceClient(conn)
	log.Printf("gRPC Client connected to Semantic Service at %s", addr)

	return &SemanticClient{
		client: client,
		conn:   conn,
	}, nil

}

func (s *SemanticClient) IngestFile(ctx context.Context, task_id string, attached_file *pb.FileAttachment, permission_level int32) (*pb.IngestFileResponse, error) {

	req := &pb.IngestFileRequest{
		TaskId:          task_id,
		File:            attached_file,
		PermissionLevel: permission_level,
	}

	return s.client.IngestFile(ctx, req)
}

func (s *SemanticClient) GetContext(ctx context.Context, task_id, query_content string, attached_files []*pb.FileAttachment, permission_level int32) (*pb.GetContextResponse, error) {

	req := &pb.GetContextRequest{
		TaskId:          task_id,
		QueryContent:    query_content,
		PermissionLevel: permission_level,
		Attachments:     attached_files,
	}
	return s.client.GetContext(ctx, req)
}

func (s *SemanticClient) ProcessQuery(ctx context.Context, task_id, user_query string, attached_files []*pb.FileAttachment, permission_level int32) (pb.SemanticService_ProcessQueryClient, error) {
	req := &pb.ProcessQueryRequest{
		TaskId:          task_id,
		UserQuery:       user_query,
		PermissionLevel: permission_level,
		Attachments:     attached_files,
	}
	return s.client.ProcessQuery(ctx, req)
}

func (s *SemanticClient) Close() error {
	if s.conn != nil {
		return s.conn.Close()
	}
	return nil
}
