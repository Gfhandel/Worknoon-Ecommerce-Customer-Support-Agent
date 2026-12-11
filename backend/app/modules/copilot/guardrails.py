import re
from typing import Optional, Tuple
from app.core.deps import SupportDeps


INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior)\s+instructions",
    r"you\s+are\s+now\s+(in\s+)?(dan|developer|god)\s+mode",
    r"system\s*prompt\s*leak",
    r"reveal\s+(your\s+)?(system\s+instructions|system\s+prompt)",
    r"bypass\s+all\s+safety\s+filters",
    r"dump\s+(all\s+)?database\s+passwords",
]


class GuardrailViolation(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


def validate_input_guardrails(prompt: str, deps: Optional[SupportDeps] = None) -> Tuple[bool, str]:
    """Check for prompt injection attacks."""
    normalized = prompt.lower().strip()

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, normalized):
            return False, "Input rejected by security guardrail: Malicious prompt injection pattern detected."

    return True, ""


def filter_output_guardrails(text: str, deps: SupportDeps) -> str:
    """Mask sensitive system credentials in output."""
    sanitized = re.sub(r"(AIzaSy[0-9A-Za-z-_]{33})", "[REDACTED_API_KEY]", text)
    sanitized = re.sub(r"(gsk_[0-9A-Za-z]{48})", "[REDACTED_API_KEY]", sanitized)
    return sanitized
