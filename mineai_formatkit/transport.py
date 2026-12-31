from __future__ import annotations

import hashlib
from dataclasses import dataclass, replace

from .core import ProtectedFragment, TranslationUnit, ValidationError
from .protected_tokens import ProtectedTokenEngine


@dataclass(frozen=True)
class TranslationEntry:
    """Offset-free translation transport object.

    ``TranslationUnit`` remains the parser/reconstruction model because it owns
    exact source offsets. ``TranslationEntry`` is the stable payload for
    translators, XLIFF and future translation-memory layers; it deliberately
    carries semantic identity and protected-token metadata without file spans.
    """

    id: str
    source_locale: str
    target_locale: str
    source: str
    target: str | None = None
    context: str = ""
    format_name: str = ""
    protected: tuple[ProtectedFragment, ...] = ()
    source_hash: str = ""

    def __post_init__(self) -> None:
        if not self.id:
            raise ValidationError("Translation entry id must not be empty")
        if not self.source_locale:
            raise ValidationError("Translation entry source locale must not be empty")
        if not self.target_locale:
            raise ValidationError("Translation entry target locale must not be empty")

        engine = ProtectedTokenEngine()
        engine.validate(self.source, self.protected)
        if self.target is not None:
            engine.validate(self.target, self.protected)

        computed = self._compute_source_hash()
        if self.source_hash and self.source_hash != computed:
            raise ValidationError("Translation entry source hash does not match its payload")
        object.__setattr__(self, "source_hash", computed)

    @classmethod
    def from_unit(
        cls,
        unit: TranslationUnit,
        *,
        source_locale: str,
        target_locale: str,
        format_name: str = "",
    ) -> "TranslationEntry":
        return cls(
            id=unit.id,
            source_locale=source_locale,
            target_locale=target_locale,
            source=unit.text,
            context=unit.context,
            format_name=format_name,
            protected=unit.protected,
        )

    def with_target(self, target: str | None) -> "TranslationEntry":
        return replace(self, target=target)

    def _compute_source_hash(self) -> str:
        engine = ProtectedTokenEngine()
        digest = hashlib.sha256()
        digest.update(self.source.encode("utf-8"))
        digest.update(b"\0")
        digest.update(engine.signature(self.protected).encode("ascii"))
        return digest.hexdigest()
