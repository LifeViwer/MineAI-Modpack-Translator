"""Forge legacy language file dialect detection."""
import re


def has_parse_escapes(source: str) -> bool:
    """Match Forge's physical-line scan and Java String.trim semantics."""
    for line in re.split(r"\r\n|\r|\n", source):
        if line.startswith("#") and line[1:].strip("".join(map(chr, range(33)))) == "PARSE_ESCAPES":
            return True
    return False
