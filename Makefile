.PHONY: proto clean

proto:
	@echo "Generating Go and Python gRPC code..."

	mkdir -p services/semantic_service/gen
	touch services/semantic_service/gen/__init__.py

	mkdir -p services/agent_service/gen
	touch services/agent_service/gen/__init__.py

	protoc -Iproto \
		--go_out=. \
		--go-grpc_out=. \
		proto/*.proto

	python3 -m grpc_tools.protoc -Iproto \
			--python_out=services/semantic_service/gen \
			--pyi_out=services/semantic_service/gen \
			--grpc_python_out=services/semantic_service/gen \
			proto/semantic_service.proto

	python3 -m grpc_tools.protoc -Iproto \
			--python_out=services/agent_service/gen \
			--pyi_out=services/agent_service/gen \
			--grpc_python_out=services/agent_service/gen \
			proto/agent_service.proto

clean:
	@echo "Cleaning generated files..."
	rm -rf services/api_server/gen
	find services/semantic_service/gen/ -type f ! -name 'setup.py' -delete
	find services/agent_service/gen/ -type f ! -name 'setup.py' -delete