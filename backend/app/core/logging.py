"""PII-safe structured logging utilities for VascuLens."""

import logging
import re
from typing import Any

SENSITIVE_KEY_PATTERNS = re.compile(
    r"(tabular_input|session_token|payload|blood_glucose|fasting_blood_glucose|"
    r"random_blood_glucose|hba1c|systolic_bp|diastolic_bp|cholesterol|ldl|hdl|"
    r"triglycerides|age|bmi|height_cm|weight_kg|symptoms|raw_bytes|password|secret)",
    re.IGNORECASE,
)


def sanitize_log_context(context: dict[str, Any]) -> dict[str, Any]:
    """Redact any sensitive medical/PII or credential fields before logging."""
    sanitized: dict[str, Any] = {}
    for key, value in context.items():
        if SENSITIVE_KEY_PATTERNS.search(key):
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_log_context(value)
        else:
            sanitized[key] = value
    return sanitized


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging with a clean structured-friendly format."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def get_logger(name: str) -> logging.Logger:
    """Return a module logger."""
    return logging.getLogger(name)
