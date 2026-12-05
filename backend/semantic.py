"""Conservative equivalence keys for the deterministic mock's arithmetic task."""
import re


_ARITHMETIC = re.compile(
    r"\s*(?:Calculate )?([0-9]{1,8})\s*([+*-])\s*([0-9]{1,8})\s*\??\s*"
)


def semantic_prompt(text: str) -> str | None:
    """Return a symbolic signature only for a complete supported expression."""
    match = _ARITHMETIC.fullmatch(text)
    if match is None:
        return None
    first, operator, second = match.groups()
    left, right = int(first), int(second)
    if operator in {"+", "*"} and left > right:
        left, right = right, left
    return f"mock-arithmetic-v1:{left}:{operator}:{right}"
