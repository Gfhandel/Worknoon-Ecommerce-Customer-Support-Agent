from enum import Enum


class TicketUrgency(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class TicketStatus(str, Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    ESCALATED = "ESCALATED"
    RESOLVED = "RESOLVED"


class TicketCategory(str, Enum):
    GENERAL_SUPPORT = "GENERAL_SUPPORT"
    REFUNDS = "REFUNDS"
    HARDWARE = "HARDWARE"
    SHIPPING = "SHIPPING"
    ACCOUNT = "ACCOUNT"
    HUMAN_ESCALATION = "HUMAN_ESCALATION"
