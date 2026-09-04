package handlers

import (
	"CortiEngine/services/api_server/internal/service"
	"io"
	"mime/multipart"
	"net/http"
)

func readSingleFile(r *http.Request, field_name string) (service.FileInput, error) {
	file, header, err := r.FormFile(field_name)

	if err != nil {
		return service.FileInput{}, err
	}

	defer file.Close()

	content, err := io.ReadAll(file)

	if err != nil {
		return service.FileInput{}, err
	}

	return service.FileInput{
		File_name: header.Filename,
		Mime_type: header.Header.Get("Content-Type"),
		Content:   content,
	}, nil

}

func readMultipleFiles(headers []*multipart.FileHeader) ([]service.FileInput, error) {
	result := make([]service.FileInput, 0, len(headers))

	for _, fh := range headers {
		f, err := fh.Open()
		if err != nil {
			return nil, err
		}

		content, err := io.ReadAll(f)
		f.Close()

		if err != nil {
			return nil, err
		}

		result = append(result, service.FileInput{
			File_name: fh.Filename,
			Mime_type: fh.Header.Get("Content-Type"),
			Content:   content,
		})

	}

	return result, nil

}
