from enum import Enum


class MessageRole(str, Enum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"
    SYSTEM = "SYSTEM"


class ToolExecutionStatus(str, Enum):
    COMPLETED = "COMPLETED"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    CALL_DEFERRED = "CALL_DEFERRED"
    FAILED = "FAILED"


class HITLType(str, Enum):
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    CALL_DEFERRED = "CALL_DEFERRED"


class HITLStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    DENIED = "DENIED"
    COMPLETED = "COMPLETED"
