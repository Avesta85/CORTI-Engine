from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class IngestFileRequest(_message.Message):
    __slots__ = ("task_id", "raw_content", "permission_level")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    RAW_CONTENT_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    raw_content: str
    permission_level: int
    def __init__(self, task_id: _Optional[str] = ..., raw_content: _Optional[str] = ..., permission_level: _Optional[int] = ...) -> None: ...

class IngestFileResponse(_message.Message):
    __slots__ = ("status_code", "processed_chunks")
    STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    PROCESSED_CHUNKS_FIELD_NUMBER: _ClassVar[int]
    status_code: int
    processed_chunks: int
    def __init__(self, status_code: _Optional[int] = ..., processed_chunks: _Optional[int] = ...) -> None: ...

class GetContextRequest(_message.Message):
    __slots__ = ("task_id", "query_content", "permission_level")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    QUERY_CONTENT_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    query_content: str
    permission_level: int
    def __init__(self, task_id: _Optional[str] = ..., query_content: _Optional[str] = ..., permission_level: _Optional[int] = ...) -> None: ...

class GetContextResponse(_message.Message):
    __slots__ = ("raw_context",)
    RAW_CONTEXT_FIELD_NUMBER: _ClassVar[int]
    raw_context: str
    def __init__(self, raw_context: _Optional[str] = ...) -> None: ...

class ProcessQueryRequest(_message.Message):
    __slots__ = ("task_id", "user_query", "permission_level")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    USER_QUERY_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    user_query: str
    permission_level: int
    def __init__(self, task_id: _Optional[str] = ..., user_query: _Optional[str] = ..., permission_level: _Optional[int] = ...) -> None: ...

class ProcessQueryResponse(_message.Message):
    __slots__ = ("token", "is_finished")
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    IS_FINISHED_FIELD_NUMBER: _ClassVar[int]
    token: str
    is_finished: bool
    def __init__(self, token: _Optional[str] = ..., is_finished: _Optional[bool] = ...) -> None: ...
