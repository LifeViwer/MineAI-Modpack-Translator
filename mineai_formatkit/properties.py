"""Basic Java properties parsing helpers."""
import re
from collections.abc import Iterator

_ESCAPE = re.compile(r"\\(?:u[0-9a-fA-F]{4}|u|.)")


def unescape(value: str) -> str:
    def replace(match: re.Match) -> str:
        token = match.group()[1:]
        if token.startswith("u"):
            if len(token) != 5:
                raise ValueError("Invalid Unicode escape")
            return chr(int(token[1:], 16))
        return {"t": "\t", "n": "\n", "r": "\r", "f": "\f"}.get(token, token)

    decoded = _ESCAPE.sub(replace, value)
    # Java stores supplementary characters as UTF-16 surrogate pairs.
    return decoded.encode("utf-16-le", errors="surrogatepass").decode(
        "utf-16-le", errors="surrogatepass"
    )


def escape(value: str) -> str:
    result = value.replace("\\", "\\\\")
    for char, encoded in (("\n", r"\n"), ("\r", r"\r"), ("\t", r"\t"), ("\f", r"\f")):
        result = result.replace(char, encoded)
    return re.sub(r"^ +", lambda m: "\\ " * len(m[0]), result)


_SPACE = ' \t\f'


def _fields(line: str) -> tuple[str, str, int] | None:
    """Split before decoding: only unescaped Java separators count."""
    start = len(line) - len(line.lstrip(_SPACE))
    if start == len(line) or line[start] in '#!':
        return None
    end = start
    while end < len(line) and line[end] not in _SPACE + ':=':
        end += 2 if line[end] == '\\' else 1
    pos = end
    while pos < len(line) and line[pos] in _SPACE:
        pos += 1
    if pos < len(line) and line[pos] in ':=':
        pos += 1
        while pos < len(line) and line[pos] in _SPACE:
            pos += 1
    return unescape(line[start:end]), unescape(line[pos:]), pos


def split_property(line: str) -> tuple[str, str] | None:
    fields = _fields(line)
    return fields[:2] if fields else None


def _records(source: str) -> Iterator[tuple[int, int, str, list[int]]]:
    """Keep physical offsets for logical characters, including continued keys."""
    parts: list[str] = []
    offsets: list[int] = []
    start = 0
    for match in re.finditer(r'[^\r\n]*(?:\r\n|\r|\n|$)', source):
        if not match.group():
            break
        line = match.group().rstrip('\r\n')
        if not parts:
            start = match.start()
        if not offsets and line.lstrip(_SPACE).startswith(('#', '!')):
            yield start, match.end(), line, []
            parts.clear()
            continue
        left = match.start()
        if parts:
            left += len(line) - len(line.lstrip(_SPACE))
            line = line.lstrip(_SPACE)
        continuing = (len(line) - len(line.rstrip('\\'))) % 2 == 1
        if continuing:  # Properties drops an unmatched backslash even at EOF.
            line = line[:-1]
        offsets.extend(range(left, left + len(line)))
        parts.append(line)
        if not continuing:
            yield start, match.end(), ''.join(parts), offsets
            parts.clear()
            offsets = []
    if parts:
        yield start, len(source), ''.join(parts), offsets


def logical_lines(source: str) -> Iterator[tuple[int, int, str]]:
    """Yield source spans and logical Java Properties lines."""
    for start, end, line, _ in _records(source):
        yield start, end, line


def property_values(source: str) -> Iterator[tuple[str, str, int, int]]:
    """Yield decoded entries and raw value spans excluding final line endings."""
    for start, end, line, offsets in _records(source):
        fields = _fields(line)
        if fields:
            key, value, pos = fields
            stop = start + len(source[start:end].rstrip('\r\n'))
            yield key, value, offsets[pos] if pos < len(offsets) else stop, stop
