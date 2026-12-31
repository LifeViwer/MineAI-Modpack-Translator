from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterable

from .core import ProtectedFragment, ValidationError


_PLACEHOLDER_RE = re.compile(r"\[#\d+#\]")


class ProtectedTokenEngine:
    """Central safety helper for opaque translator placeholders.

    Adapters remain responsible for deciding *what* is technical syntax. This
    engine owns the transport invariants once exact protected source spans are
    known: deterministic placeholder creation, strict placeholder validation,
    restoration, and a stable signature suitable for translation-memory keys.

    The reserved placeholder form is ``[#<number>#]``. Callers that receive
    literal text in that form should protect it before exposing the text as a
    translation payload, matching the existing adapter safety convention.
    """

    placeholder_re = _PLACEHOLDER_RE

    def protect_spans(
        self,
        text: str,
        spans: Iterable[tuple[int, int]],
    ) -> tuple[str, tuple[ProtectedFragment, ...]]:
        normalized = sorted(tuple(span) for span in spans)
        previous_end = 0
        for index, span in enumerate(normalized):
            if len(span) != 2 or not all(isinstance(value, int) for value in span):
                raise ValidationError("Protected token spans must be integer (start, end) pairs")
            start, end = span
            if start < 0 or end <= start or end > len(text):
                raise ValidationError(f"Invalid protected token span: {span!r}")
            if index and start < previous_end:
                raise ValidationError("Protected token spans overlap")
            previous_end = end

        if _PLACEHOLDER_RE.search(text):
            raise ValidationError(
                "Source contains reserved protected-placeholder syntax; protect the literal token first"
            )

        if not normalized:
            return text, ()

        out: list[str] = []
        protected: list[ProtectedFragment] = []
        cursor = 0
        for index, (start, end) in enumerate(normalized):
            out.append(text[cursor:start])
            placeholder = f"[#{index}#]"
            out.append(placeholder)
            protected.append(ProtectedFragment(placeholder, text[start:end]))
            cursor = end
        out.append(text[cursor:])
        return "".join(out), tuple(protected)

    def validate(
        self,
        text: str,
        protected: Iterable[ProtectedFragment],
        *,
        preserve_order: bool = True,
    ) -> None:
        fragments = tuple(protected)
        expected = [fragment.placeholder for fragment in fragments]
        if len(expected) != len(set(expected)):
            raise ValidationError("Protected placeholders must be unique")
        if any(_PLACEHOLDER_RE.fullmatch(value) is None for value in expected):
            raise ValidationError("Invalid protected placeholder syntax")

        actual = [match.group(0) for match in _PLACEHOLDER_RE.finditer(text)]
        if preserve_order:
            if actual != expected:
                raise ValidationError("Protected placeholder sequence changed")
        elif Counter(actual) != Counter(expected):
            raise ValidationError("Protected placeholder set changed")

    def restore(
        self,
        text: str,
        protected: Iterable[ProtectedFragment],
        *,
        preserve_order: bool = True,
    ) -> str:
        fragments = tuple(protected)
        self.validate(text, fragments, preserve_order=preserve_order)
        values = {fragment.placeholder: fragment.value for fragment in fragments}
        if not values:
            return text
        return _PLACEHOLDER_RE.sub(lambda match: values[match.group(0)], text)

    @staticmethod
    def signature(protected: Iterable[ProtectedFragment]) -> str:
        payload = [
            [fragment.placeholder, fragment.value]
            for fragment in protected
        ]
        encoded = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()
