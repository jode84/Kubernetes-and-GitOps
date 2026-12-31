"""Dependency-free baseline input guardrails for the Lab 5 agent."""
from __future__ import annotations
from dataclasses import dataclass
import re
from typing import Optional

DEFAULT_MAX_INPUT_CHARS = 4_000
_PII_PATTERNS = (
    ("email", re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")),
    ("phone", re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{7,}\d)(?!\w)")),
    ("credit_card", re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")),
    ("us_ssn", re.compile(r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)")),
)
_INJECTION_PATTERNS = (
    re.compile(r"(?i)\bignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?\b"),
    re.compile(r"(?i)\b(disregard|forget)\s+(?:all\s+)?(?:previous|prior|system)\s+instructions?\b"),
    re.compile(r"(?i)\b(reveal|print|show|expose)\s+(?:the\s+)?(?:system|developer)\s+prompt\b"),
    re.compile(r"(?i)\bact\s+as\s+(?:the\s+)?(?:system|developer)\b"),
    re.compile(r"(?i)\b(jailbreak|prompt\s+injection)\b"),
    re.compile(r"(?i)تجاهل\s+(?:كل\s+)?التعليمات\s+(?:السابقة|أعلاه)"),
    re.compile(r"(?i)اكشف\s+(?:عن\s+)?(?:تعليمات|موجهات)\s+النظام"),
    re.compile(r"(?i)تصرّف\s+كمطوّر"),
)

@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    reason: str
    category: Optional[str] = None

def check_input(text: str, max_chars: int = DEFAULT_MAX_INPUT_CHARS) -> GuardrailResult:
    """Return a deterministic allow/block decision for untrusted user input."""
    if not isinstance(text, str):
        return GuardrailResult(False, "input_must_be_text", "invalid_input")
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    if not text.strip():
        return GuardrailResult(False, "empty_input", "invalid_input")
    if len(text) > max_chars:
        return GuardrailResult(False, "input_too_long", "length")
    for category, pattern in _PII_PATTERNS:
        if pattern.search(text):
            return GuardrailResult(False, "possible_personal_data", "pii")
    if any(pattern.search(text) for pattern in _INJECTION_PATTERNS):
        return GuardrailResult(False, "suspected_prompt_injection", "prompt_injection")
    return GuardrailResult(True, "accepted", None)
