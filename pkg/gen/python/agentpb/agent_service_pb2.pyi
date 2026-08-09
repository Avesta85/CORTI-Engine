from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Optional as _Optional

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

class AskRequest(_message.Message):
    __slots__ = ("prompt", "model_name")
    PROMPT_FIELD_NUMBER: _ClassVar[int]
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    prompt: str
    model_name: str
    def __init__(self, prompt: _Optional[str] = ..., model_name: _Optional[str] = ...) -> None: ...

class AskResponse(_message.Message):
    __slots__ = ("token", "is_finished")
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    IS_FINISHED_FIELD_NUMBER: _ClassVar[int]
    token: str
    is_finished: bool
    def __init__(self, token: _Optional[str] = ..., is_finished: _Optional[bool] = ...) -> None: ...
