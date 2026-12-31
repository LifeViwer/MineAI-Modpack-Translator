from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

from .core import ValidationError
from .protected_tokens import ProtectedTokenEngine
from .transport import TranslationEntry


_SCHEMA_VERSION = "1"
_META_TABLE = "translation_memory_meta"
_TRANSLATIONS_TABLE = "translations"
_EXPECTED_TRANSLATION_COLUMNS = (
    "source_hash",
    "source_locale",
    "target_locale",
    "format_name",
    "context",
    "source",
    "protected_signature",
    "target",
)


class SqliteTranslationMemory:
    """Conservative exact-match SQLite memory for ``TranslationEntry`` objects.

    The cache key deliberately excludes ``TranslationEntry.id`` so identical
    content can be reused across files, but it keeps source/target locale,
    format and context boundaries. ``source_hash`` already includes the ordered
    protected-token signature; the signature is also stored separately and
    rechecked on recall as a database-consistency guard.

    This class is a persistence helper only. It never performs fuzzy matching,
    semantic similarity, automatic translation or adapter reconstruction.
    """

    schema_version = _SCHEMA_VERSION

    def __init__(self, path: str | Path) -> None:
        self.path = str(path)
        self._tokens = ProtectedTokenEngine()
        self._closed = False
        self._connection = sqlite3.connect(self.path, timeout=5.0)
        self._connection.row_factory = sqlite3.Row
        try:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.execute("PRAGMA busy_timeout = 5000")
            self._initialize_schema()
        except Exception:
            self._connection.close()
            self._closed = True
            raise

    def __enter__(self) -> "SqliteTranslationMemory":
        self._ensure_open()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._connection.close()
        self._closed = True

    def remember(self, entry: TranslationEntry) -> None:
        """Insert or update one completed exact translation."""

        self.remember_many((entry,))

    def remember_many(self, entries: Iterable[TranslationEntry]) -> None:
        """Atomically insert/update a batch of completed translation entries."""

        self._ensure_open()
        items = tuple(entries)
        rows = tuple(self._row_values(entry) for entry in items)
        if not rows:
            return

        statement = f"""
            INSERT INTO {_TRANSLATIONS_TABLE}(
                source_hash,
                source_locale,
                target_locale,
                format_name,
                context,
                source,
                protected_signature,
                target
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(
                source_hash,
                source_locale,
                target_locale,
                format_name,
                context
            ) DO UPDATE SET
                source = excluded.source,
                protected_signature = excluded.protected_signature,
                target = excluded.target
        """
        with self._connection:
            self._connection.executemany(statement, rows)

    def recall(self, entry: TranslationEntry) -> TranslationEntry | None:
        """Return ``entry`` with an exact, validated cached target, or ``None``."""

        self._ensure_open()
        row = self._connection.execute(
            f"""
            SELECT source, protected_signature, target
            FROM {_TRANSLATIONS_TABLE}
            WHERE source_hash = ?
              AND source_locale = ?
              AND target_locale = ?
              AND format_name = ?
              AND context = ?
            """,
            (
                entry.source_hash,
                entry.source_locale,
                entry.target_locale,
                entry.format_name,
                entry.context,
            ),
        ).fetchone()
        if row is None:
            return None

        expected_signature = self._tokens.signature(entry.protected)
        if row["source"] != entry.source:
            raise ValidationError("Translation memory row source does not match current payload")
        if row["protected_signature"] != expected_signature:
            raise ValidationError(
                "Translation memory protected signature does not match current payload"
            )

        target = row["target"]
        if not isinstance(target, str):
            raise ValidationError("Translation memory target must be text")

        # TranslationEntry re-validates the target placeholder sequence here.
        return entry.with_target(target)

    def hydrate(self, entries: Iterable[TranslationEntry]) -> tuple[TranslationEntry, ...]:
        """Fill only pending entries from exact hits, preserving existing targets."""

        self._ensure_open()
        hydrated: list[TranslationEntry] = []
        for entry in entries:
            if entry.target is not None:
                hydrated.append(entry)
                continue
            recalled = self.recall(entry)
            hydrated.append(entry if recalled is None else recalled)
        return tuple(hydrated)

    def _row_values(self, entry: TranslationEntry) -> tuple[str, ...]:
        if entry.target is None:
            raise ValidationError("Translation memory can only remember completed entries")
        # TranslationEntry has already validated source and target placeholders,
        # but validating once more keeps this storage boundary self-contained.
        self._tokens.validate(entry.source, entry.protected)
        self._tokens.validate(entry.target, entry.protected)
        return (
            entry.source_hash,
            entry.source_locale,
            entry.target_locale,
            entry.format_name,
            entry.context,
            entry.source,
            self._tokens.signature(entry.protected),
            entry.target,
        )

    def _initialize_schema(self) -> None:
        existing_tables = {
            row[0]
            for row in self._connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            )
        }

        if _META_TABLE not in existing_tables:
            if existing_tables:
                raise ValidationError(
                    "SQLite file is not a recognized MineAI translation memory"
                )
            with self._connection:
                self._connection.execute(
                    f"CREATE TABLE {_META_TABLE} "
                    "(key TEXT PRIMARY KEY, value TEXT NOT NULL)"
                )
                self._connection.execute(
                    f"INSERT INTO {_META_TABLE}(key, value) "
                    "VALUES('schema_version', ?)",
                    (_SCHEMA_VERSION,),
                )
                self._create_translations_table()
            return

        version_row = self._connection.execute(
            f"SELECT value FROM {_META_TABLE} WHERE key = 'schema_version'"
        ).fetchone()
        if version_row is None:
            raise ValidationError("Translation memory schema version is missing")
        if version_row[0] != _SCHEMA_VERSION:
            raise ValidationError(
                f"Unsupported translation memory schema version: {version_row[0]!r}"
            )

        allowed_tables = {_META_TABLE, _TRANSLATIONS_TABLE}
        if not existing_tables.issubset(allowed_tables):
            raise ValidationError("Translation memory contains unexpected application tables")

        if _TRANSLATIONS_TABLE not in existing_tables:
            with self._connection:
                self._create_translations_table()
        else:
            self._validate_translations_schema()

    def _create_translations_table(self) -> None:
        self._connection.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {_TRANSLATIONS_TABLE} (
                source_hash TEXT NOT NULL,
                source_locale TEXT NOT NULL,
                target_locale TEXT NOT NULL,
                format_name TEXT NOT NULL,
                context TEXT NOT NULL,
                source TEXT NOT NULL,
                protected_signature TEXT NOT NULL,
                target TEXT NOT NULL,
                PRIMARY KEY (
                    source_hash,
                    source_locale,
                    target_locale,
                    format_name,
                    context
                )
            )
            """
        )

    def _validate_translations_schema(self) -> None:
        rows = self._connection.execute(
            f"PRAGMA table_info({_TRANSLATIONS_TABLE})"
        ).fetchall()
        names = tuple(row["name"] for row in rows)
        if names != _EXPECTED_TRANSLATION_COLUMNS:
            raise ValidationError("Translation memory translations table schema is incompatible")

        required_pk = {
            "source_hash": 1,
            "source_locale": 2,
            "target_locale": 3,
            "format_name": 4,
            "context": 5,
        }
        for row in rows:
            name = row["name"]
            if str(row["type"]).upper() != "TEXT" or row["notnull"] != 1:
                raise ValidationError(
                    "Translation memory translations table schema is incompatible"
                )
            if row["pk"] != required_pk.get(name, 0):
                raise ValidationError(
                    "Translation memory translations table schema is incompatible"
                )

    def _ensure_open(self) -> None:
        if self._closed:
            raise ValidationError("Translation memory is closed")
