from enum import Enum


class AllowedKBExtension(str, Enum):
    TXT = ".txt"
    MD = ".md"
    PDF = ".pdf"
