package service

import (
	pb "CortiEngine/pkg/gen/go/semanticpb"
)

type FileInput struct {
	File_name string
	Mime_type string
	Content   []byte
}

func (f *FileInput) ToFileAttachment_pbType() *pb.FileAttachment {
	return &pb.FileAttachment{
		FileName: f.File_name,
		MimeType: f.Mime_type,
		Content:  f.Content,
	}
}

func Convert2FileAttachment_pbType_batch(f_list []FileInput) []*pb.FileAttachment {
	pb_file_list := make([]*pb.FileAttachment, 0, len(f_list))

	for _, v := range f_list {
		pb_file_list = append(pb_file_list, v.ToFileAttachment_pbType())
	}

	return pb_file_list
}
