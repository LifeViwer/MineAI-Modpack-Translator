import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from mineai.local_terms import local_terms


class Resources(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.key = 'item.minecraft.test'
        self.version = self.root / 'versions/1.20.1/1.20.1'
        self.version.parent.mkdir(parents=True)
        Path(str(self.version) + '.json').write_text(json.dumps({'assetIndex': {'id': '5'}}))
        with zipfile.ZipFile(str(self.version) + '.jar', 'w') as archive:
            archive.writestr('assets/minecraft/lang/en_us.json', json.dumps({self.key: 'Stone'}))
        self.index = self.root / 'assets/indexes/5.json'
        self.index.parent.mkdir(parents=True)
        self.asset = self.root / 'assets/objects/ab' / ('ab' * 20)
        self.asset.parent.mkdir(parents=True)
        self.asset.write_text(json.dumps({self.key: 'Stein'}))
        self.index.write_text(json.dumps({'objects': {'minecraft/lang/de_de.json': {'hash': self.asset.name}}}))

    def load(self, locale='de_de'):
        return local_terms(self.root, '1.20.1', locale)

    def test_selected_asset_and_missing_locale(self):
        source = self.load()
        self.assertEqual(source.terms['stone'], 'Stein')
        for value in ('1.20.1', 'de_de', str(self.root), '5.json'):
            self.assertIn(value, source.status)
        self.assertFalse(self.load('ru_ru').loaded)
        self.asset.unlink()
        self.assertFalse(self.load().loaded)

    def test_bad_metadata_and_jar(self):
        self.index.write_text('[]')
        self.assertFalse(self.load().loaded)
        Path(str(self.version) + '.jar').write_bytes(b'bad')
        self.assertFalse(self.load().loaded)

    def test_env_installation(self):
        with patch.dict(os.environ, MINEAI_MC_LANG_DIR=str(self.root), MINEAI_MC_LANG_VERSION='1.20.1'):
            self.assertTrue(local_terms(locale='de_de').loaded)

    def test_auto_root_and_version(self):
        with patch.dict(os.environ, MINEAI_MC_LANG_DIR='', MINEAI_MC_LANG_VERSION=''), \
                patch('mineai.local_terms.default_root', return_value=self.root), \
                patch('mineai.local_terms.settings.get', return_value=''):
            self.assertEqual(local_terms(locale='de_de').count, 1)

    def test_qt_resource_controls_and_job_config(self):
        from copy import deepcopy
        try:
            from PyQt6.QtWidgets import QApplication, QFileDialog
        except ImportError:
            self.skipTest('PyQt6 not installed')
        from mineai.config import settings
        from mineai.gui_qt.main_window import TranslatorQtWindow

        app = QApplication.instance() or QApplication([])
        with patch.dict(os.environ, MINEAI_MC_LANG_DIR='', MINEAI_MC_LANG_VERSION=''), \
                patch.object(settings, '_config', deepcopy(settings._config)), \
                patch.object(settings, 'save'), \
                patch.object(QFileDialog, 'getExistingDirectory', return_value=str(self.root)):
            window = TranslatorQtWindow()
            try:
                window.version_combo.setCurrentText('1.20.1')
                window.language_combo.setCurrentText('Deutsch')
                window.resources_button.click()
                app.processEvents()
                self.assertIn('5.json', window.resources_status.text())
                self.assertNotIn('⚠', window.resources_status.text())
                window.language_combo.setCurrentText('Русский')
                self.assertIn('⚠', window.resources_status.text())
                for flag in (True, False):
                    window.bypass_cache.setChecked(flag)
                    window._translation_options()
                    self.assertIs(window._new_job().config.getboolean('GENERAL', 'bypass_cache'), flag)
                window.resources_auto.click()
                self.assertEqual(settings.get('GENERAL', 'mc_lang_dir'), '')
            finally:
                window.close()
