import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mineai.constants import LANGUAGES
from mineai.output.pack_writer import PackWriter
from mineai.runtime.job import JarProcessor, StringEstimator


SOURCE = 'assets/example/lang/en_us.lang'
TARGET = 'assets/example/lang/ru_ru.lang'
RU = LANGUAGES['Русский']
FLAG = 'MINEAI_FORMATKIT_LEGACY_LANG'


class FakeTranslator:
    def __init__(self):
        self.inputs = {}
        self.corrupt = False

    def translate_dict(self, values, lang, callbacks, *, context, candidate_validator, preserve_source_structure):
        if not preserve_source_structure:
            raise AssertionError("Legacy values require structure preservation")
        self.inputs.update(values)
        results = {}
        for key, text in values.items():
            value = 'Ошибка' if self.corrupt else text.replace('Hello', 'Привет')
            valid, reason = candidate_validator(key, value)
            if valid == self.corrupt:
                raise AssertionError((text, value, reason))
            results[key] = value  # Even a service ignoring rejection must not corrupt output.
        return results


class LegacyLangTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = temp.name
        self.jar = str(Path(self.root) / 'example.jar')
        self.service = FakeTranslator()
        self.logs = []
        callbacks = SimpleNamespace(on_log=lambda text, color: self.logs.append(text))
        state = SimpleNamespace(should_run=lambda: True, wait_if_paused=lambda: None)
        self.processor = JarProcessor(self.service, state, callbacks)
        self.estimator = StringEstimator(state)
        flag = patch.dict(os.environ, {FLAG: '1'})
        flag.start()
        self.addCleanup(flag.stop)

    def create(self, source, existing=None):
        with zipfile.ZipFile(self.jar, 'w') as archive:
            archive.writestr(SOURCE, source)
            if existing is not None:
                archive.writestr(TARGET, existing)

    def estimate(self):
        return self.estimator._estimate_jar(self.jar, 'ru_ru.json', RU, 'skip', True, False, False)

    def process(self, writer=None):
        self.processor.process(
            self.jar, target_lang=RU, mode='skip', translate_mods=True, translate_books=False,
            output_mode='resourcepack' if writer else 'inplace', pack_writer=writer,
        )

    def test_vanilla_opt_in_and_inplace_layout(self):
        source = '# Header\r\nlanguage.name=English\r\nitem.name=  "Hello §a%1$d"  \r\n'
        self.create(source)
        del os.environ[FLAG]
        self.assertEqual(self.estimate(), 0)
        self.process()
        self.assertFalse(self.service.inputs)
        os.environ[FLAG] = '1'
        self.assertEqual(self.estimate(), 1)
        self.process()
        with zipfile.ZipFile(self.jar) as archive:
            self.assertEqual(archive.read(SOURCE), source.encode())
            self.assertEqual(archive.read(TARGET), source.replace('Hello', 'Привет').encode())
        self.assertNotIn('%1$d', self.service.inputs['key:item.name'])
        self.assertNotIn('§a', self.service.inputs['key:item.name'])

    def test_forge_properties_resourcepack(self):
        source = '#PARSE_ESCAPES\n! note\nitem.name : Hello %s\\nWorld\nother=Unchanged\\u0021\n'
        self.create(source)
        writer = PackWriter(self.root, 'demo', '1.12.2', 'Русский')
        try:
            self.process(writer)
        finally:
            rp, _ = writer.close()
        self.assertEqual(self.service.inputs['key:other'], 'Unchanged!')
        with zipfile.ZipFile(rp) as archive:
            self.assertEqual(archive.read(TARGET), source.replace('Hello', 'Привет').encode())
        with zipfile.ZipFile(self.jar) as archive:
            self.assertNotIn(TARGET, archive.namelist())

    def test_only_asset_locales_are_counted_and_exported(self):
        self.create('item.name=Hello world')
        with zipfile.ZipFile(self.jar, 'a') as archive:
            for prefix in ('', 'overrides/'):
                for path in ('config/gendustry/bees.en_US.lang', 'resources/contenttweaker/lang/en_us.lang'):
                    archive.writestr(prefix + path, 'other=Hello world')
        self.assertEqual(self.estimate(), 1)
        writer = PackWriter(self.root, 'demo', '1.12.2', 'Русский')
        try:
            self.process(writer)
        finally:
            rp, _ = writer.close()
        with zipfile.ZipFile(rp) as archive:
            self.assertEqual([p for p in archive.namelist() if p.endswith('.lang')], [TARGET])

    def test_invalid_forge_source_never_falls_back(self):
        self.create('#PARSE_ESCAPES\nx=Hello\ny=bad\\uZZZZ\n')
        self.assertEqual(self.estimate(), 0)
        self.process()
        self.assertFalse(self.service.inputs)
        self.assertTrue(self.logs)
        with zipfile.ZipFile(self.jar) as archive:
            self.assertNotIn(TARGET, archive.namelist())

    def test_corrupt_candidate_rejected_before_write(self):
        self.create('x=Hello %s\n')
        self.service.corrupt = True
        self.process()
        self.assertTrue(self.service.inputs)
        self.assertTrue(self.logs)
        with zipfile.ZipFile(self.jar) as archive:
            self.assertNotIn(TARGET, archive.namelist())

    def test_existing_target_not_overwritten(self):
        self.create('x=Hello', b'x=Existing')
        self.assertEqual(self.estimate(), 0)
        self.process()
        self.assertFalse(self.service.inputs)
        with zipfile.ZipFile(self.jar) as archive:
            self.assertEqual(archive.read(TARGET), b'x=Existing')
