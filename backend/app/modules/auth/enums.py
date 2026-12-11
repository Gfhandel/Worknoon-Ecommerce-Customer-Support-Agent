from enum import Enum


class UserRole(str, Enum):
    CUSTOMER = "CUSTOMER"
    MANAGER = "MANAGER"
    SUPPORT_AGENT = "SUPPORT_AGENT"
