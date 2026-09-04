from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class FileAttachment(_message.Message):
    __slots__ = ("file_name", "mime_type", "content")
    FILE_NAME_FIELD_NUMBER: _ClassVar[int]
    MIME_TYPE_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    file_name: str
    mime_type: str
    content: bytes
    def __init__(self, file_name: _Optional[str] = ..., mime_type: _Optional[str] = ..., content: _Optional[bytes] = ...) -> None: ...

class IngestFileRequest(_message.Message):
    __slots__ = ("task_id", "file", "permission_level")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    FILE_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    file: FileAttachment
    permission_level: int
    def __init__(self, task_id: _Optional[str] = ..., file: _Optional[_Union[FileAttachment, _Mapping]] = ..., permission_level: _Optional[int] = ...) -> None: ...

class IngestFileResponse(_message.Message):
    __slots__ = ("semantic_status_code", "processed_chunks")
    SEMANTIC_STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    PROCESSED_CHUNKS_FIELD_NUMBER: _ClassVar[int]
    semantic_status_code: int
    processed_chunks: int
    def __init__(self, semantic_status_code: _Optional[int] = ..., processed_chunks: _Optional[int] = ...) -> None: ...

class GetContextRequest(_message.Message):
    __slots__ = ("task_id", "query_content", "permission_level", "attachments")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    QUERY_CONTENT_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    ATTACHMENTS_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    query_content: str
    permission_level: int
    attachments: _containers.RepeatedCompositeFieldContainer[FileAttachment]
    def __init__(self, task_id: _Optional[str] = ..., query_content: _Optional[str] = ..., permission_level: _Optional[int] = ..., attachments: _Optional[_Iterable[_Union[FileAttachment, _Mapping]]] = ...) -> None: ...

class GetContextResponse(_message.Message):
    __slots__ = ("raw_context",)
    RAW_CONTEXT_FIELD_NUMBER: _ClassVar[int]
    raw_context: str
    def __init__(self, raw_context: _Optional[str] = ...) -> None: ...

class ProcessQueryRequest(_message.Message):
    __slots__ = ("task_id", "user_query", "permission_level", "attachments")
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    USER_QUERY_FIELD_NUMBER: _ClassVar[int]
    PERMISSION_LEVEL_FIELD_NUMBER: _ClassVar[int]
    ATTACHMENTS_FIELD_NUMBER: _ClassVar[int]
    task_id: str
    user_query: str
    permission_level: int
    attachments: _containers.RepeatedCompositeFieldContainer[FileAttachment]
    def __init__(self, task_id: _Optional[str] = ..., user_query: _Optional[str] = ..., permission_level: _Optional[int] = ..., attachments: _Optional[_Iterable[_Union[FileAttachment, _Mapping]]] = ...) -> None: ...

class ProcessQueryResponse(_message.Message):
    __slots__ = ("token", "is_finished")
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    IS_FINISHED_FIELD_NUMBER: _ClassVar[int]
    token: str
    is_finished: bool
    def __init__(self, token: _Optional[str] = ..., is_finished: _Optional[bool] = ...) -> None: ...
