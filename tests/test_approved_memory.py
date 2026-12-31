import contextlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

from mineai.approved_memory import configured_memory
from mineai.constants import LANGUAGES
from mineai.processors.formatkit_books_pilot_v341 import FormatKitBooksJarProcessor


RESOURCE = 'assets/demo/lang/en_us.json'
SOURCE = '{"a":"Hello %s"}'


class ApprovedMemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.mods = self.root / 'mods'
        self.mods.mkdir()
        self.db = self.root / 'approved.db'
        self.jar = self.mods / 'demo-1.jar'
        self.write(SOURCE)

    def write(self, text, resource=RESOURCE):
        with ZipFile(self.jar, 'w') as archive:
            archive.writestr(resource, text)

    def cli(self, *args):
        return subprocess.run([sys.executable, '-m', 'mineai.approved_memory', self.db,
                               self.root, self.jar.name, RESOURCE, 'ru_ru', 'a', *args],
                              capture_output=True, text=True)

    def approve(self, target='Привет [#0#]'):
        preview = self.cli()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        digest = preview.stdout.split()[0]
        result = self.cli('--approve', digest, target)
        self.assertEqual(result.returncode, 0, result.stderr)
        return digest

    def process(self, locale='ru_ru', enabled=True, service=None):
        service, writer, callbacks = service or Mock(), Mock(), Mock()
        if isinstance(service, Mock):
            service.translate_dict.return_value = {}
        processor = FormatKitBooksJarProcessor(service, Mock(), callbacks)
        with patch.dict(os.environ, MINEAI_APPROVED_TM=str(self.db) if enabled else ''):
            processor.memory = configured_memory(list(self.mods.glob('*.jar')), callbacks.on_log)
        processor.process(str(self.jar), target_lang=dict(LANGUAGES['Русский'], file=locale),
                          mode='force', output_mode='resourcepack', translate_mods=True,
                          translate_books=False, pack_writer=writer)
        self.calls = service.translate_dict
        self.callbacks = callbacks
        return json.loads(writer.write.call_args.args[1])

    def test_restart_update_correction_and_machine_partition(self):
        self.approve()
        self.jar = self.jar.rename(self.mods / 'demo-2.jar')
        self.assertEqual(self.process()['a'], 'Привет %s')
        self.calls.assert_not_called()
        self.callbacks.on_progress.assert_called_once_with(1)
        self.approve('Здравствуйте [#0#]')
        self.write('{"a":"Hello %s", "b":"Hello %s"}')
        for _ in range(2):
            self.assertEqual(self.process()['a'], 'Здравствуйте %s')
            self.assertEqual(set(self.calls.call_args.args[0]), {'key:b'})

    def test_changed_marker_text_locale_and_namespace(self):
        digest = self.approve()
        self.process('fr_fr')
        self.calls.assert_called_once()
        for text, path in [(SOURCE, RESOURCE.replace('demo', 'other')),
                           (SOURCE.replace('%s', '%d'), RESOURCE),
                           (SOURCE.replace('Hello', 'Welcome'), RESOURCE)]:
            self.write(text, path)
            self.process()
            self.calls.assert_called_once()
        self.assertNotEqual(self.cli('--approve', digest, 'Нет [#0#]').returncode, 0)

    def test_provider_and_duplicate_alias_ambiguity(self):
        self.approve()
        other = self.mods / 'later.jar'
        other.write_bytes(self.jar.read_bytes())
        self.process()
        self.calls.assert_called_once()
        self.assertNotEqual(self.cli().returncode, 0)
        other.unlink()
        self.write('{"a":"Hello %s","a":"Hello %s"}')
        self.process()
        self.calls.assert_called_once()

    def test_invalid_approval_and_corrupt_row(self):
        digest = self.approve()
        self.assertNotEqual(self.cli('--approve', digest, 'Нет').returncode, 0)
        self.assertEqual(self.process()['a'], 'Привет %s')
        with contextlib.closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE translations SET target='Missing placeholder'")
        self.process()
        self.calls.assert_called_once()
        self.assertIn('rejected=1', str(self.callbacks.on_log.call_args_list))

    def test_disabled_and_bad_database_fall_back(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(configured_memory([self.jar], Mock()))
        self.process(enabled=False)
        self.calls.assert_called_once()
        self.assertFalse(self.db.exists())
        self.db.write_bytes(b'old cache is not an approval database')
        self.process()
        self.calls.assert_called_once()
        self.assertEqual(self.db.read_bytes(), b'old cache is not an approval database')

    def test_real_service_old_cache_and_settings(self):
        from mineai.cache import TranslationCache
        from mineai.config import ConfigManager
        from mineai.engines.service import TranslationService

        settings = self.root / 'settings.ini'
        settings.write_text('[GENERAL]\ntheme=Light\n')
        with patch('mineai.config.SETTINGS_FILE', str(settings)):
            config = ConfigManager()
        self.assertEqual(config.get('GENERAL', 'theme'), 'Light')
        cache_path = str(self.root / 'cache.json')
        cache = TranslationCache(cache_path)
        cache.set('ru', 'Hello [#0#]', 'Старый [#0#]')
        cache.save()
        service = TranslationService('ai', TranslationCache(cache_path), config)
        engine = Mock()
        engine.translate_batch.return_value = {'key:b': 'Машинный перевод'}
        service._build_engine = Mock(return_value=engine)
        self.approve()
        self.assertEqual(self.process(enabled=False, service=service)['a'], 'Старый %s')
        self.write('{"a":"Hello %s","b":"Another sentence"}')
        self.assertEqual(self.process(service=service), {'a': 'Привет %s', 'b': 'Машинный перевод'})
        self.assertEqual(set(engine.translate_batch.call_args.args[0]), {'key:b'})
        self.assertEqual(service.cache.get('ru', 'Hello [#0#]')[0], 'Старый [#0#]')
        self.assertEqual(service.cache.get('ru', 'Another sentence')[0], 'Машинный перевод')
        with contextlib.closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM translations').fetchone()[0], 1)
