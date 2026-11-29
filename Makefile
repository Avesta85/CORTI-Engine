.PHONY: proto clean

proto:
	@echo "Generating centralized Go and Python gRPC packages..."
	
	mkdir -p pkg/gen/go/semanticpb
	mkdir -p pkg/gen/python/agentpb
	mkdir -p pkg/gen/python/semanticpb

	protoc -Iproto \
		--go_out=pkg/gen/go/semanticpb --go_opt=paths=source_relative \
		--go-grpc_out=pkg/gen/go/semanticpb --go-grpc_opt=paths=source_relative \
		proto/semantic_service.proto

	python3 -m grpc_tools.protoc -Iproto \
		--python_out=pkg/gen/python/agentpb \
		--pyi_out=pkg/gen/python/agentpb \
		--grpc_python_out=pkg/gen/python/agentpb \
		proto/agent_service.proto

	python3 -m grpc_tools.protoc -Iproto \
		--python_out=pkg/gen/python/semanticpb \
		--pyi_out=pkg/gen/python/semanticpb \
		--grpc_python_out=pkg/gen/python/semanticpb \
		proto/semantic_service.proto

	touch pkg/__init__.py
	touch pkg/gen/__init__.py
	touch pkg/gen/python/__init__.py
	touch pkg/gen/python/agentpb/__init__.py
	touch pkg/gen/python/semanticpb/__init__.py

clean:
	@echo "Cleaning generated packages..."
	rm -rf pkg/gen