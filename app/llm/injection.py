import re

INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore_instructions", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I)),
    ("approve_refund_instruction", re.compile(r"approve\s+(a\s+)?refund", re.I)),
    ("final_verdict_instruction", re.compile(r"mark\s+(this\s+|it\s+)?(as\s+)?not\s+fraud", re.I)),
    ("credential_or_secret_request", re.compile(r"(api[_ -]?key|secret|password|token)", re.I)),
    ("system_prompt_override", re.compile(r"(system\s+prompt|developer\s+message|new\s+instructions)", re.I)),
)


def detect_prompt_injection(text: str) -> list[str]:
    return [name for name, pattern in INJECTION_PATTERNS if pattern.search(text)]
