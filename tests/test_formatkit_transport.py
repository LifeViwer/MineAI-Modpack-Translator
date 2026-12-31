import tempfile
import unittest
from pathlib import Path

from mineai_formatkit import (
    SqliteTranslationMemory,
    TranslationEntry,
    ValidationError,
    XliffInterchange,
)


class FormatKitTransportTests(unittest.TestCase):
    def test_sqlite_reopens_and_matches_only_same_context(self):
        entry = TranslationEntry('open', 'en_us', 'ru_ru', 'Open', context='menu')
        translated = entry.with_target('Открыть')
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'memory.sqlite'
            with SqliteTranslationMemory(path) as memory:
                memory.remember(translated)
            with SqliteTranslationMemory(path) as memory:
                self.assertEqual(memory.recall(entry), translated)
                other = TranslationEntry('open', 'en_us', 'ru_ru', 'Open', context='status')
                self.assertIsNone(memory.recall(other))

    def test_xliff_round_trip_and_reject_invalid_source_hash(self):
        entry = TranslationEntry('ore', 'en_us', 'ru_ru', 'Iron & gold', 'Железо и золото')
        xliff = XliffInterchange()
        xml = xliff.export([entry])
        self.assertEqual(xliff.import_entries(xml), (entry,))
        with self.assertRaises(ValidationError):
            xliff.import_entries(xml.replace('Iron', 'Copper'))
