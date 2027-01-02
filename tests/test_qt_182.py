import os
import threading
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QLabel
from mineai.gui_qt import main_window as ui
from mineai.text_processing import TERMINOLOGY_FIXES


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.addCleanup(ui.translator.set_language, ui.translator.language)
        for mock in (patch.object(ui.settings, '_config', deepcopy(ui.settings._config)),
                     patch.object(ui.settings, 'save')):
            mock.start()
            self.addCleanup(mock.stop)
        ui.settings.set_many('GENERAL', {'mc_lang_dir': '', 'ui_language': 'ru'})
        self.window = ui.TranslatorQtWindow()
        self.addCleanup(self.window.close)
        self.window.version_combo.setCurrentText('1.21.1')

    def test_dictionary_counts(self):
        with patch.dict(TERMINOLOGY_FIXES, {'полуслой': 'плита', 'сыромятная медь': 'сырая медь',
                                           'copper': 'медь'}, clear=True):
            self.window._refresh_resources()
            text = self.window.resources_status.text()
            self.assertIn('EN→RU: 1', text)
            self.assertIn('RU→RU: 2', text)

    def test_probe_languages_and_metadata(self):
        stamp = '#123 · date · ' + 'a' * 40
        for lang, button, missing in [('ru', 'Проверить', 'Не настроено'), ('en', 'Check', 'Not configured')]:
            ui.settings.set('GENERAL', 'ui_language', lang)
            ui.settings.set('OPENROUTER', 'api_key', '')
            with patch.object(ui, 'build_stamp', return_value=stamp):
                w = ui.TranslatorQtWindow()
            self.addCleanup(w.close)
            w.engine_combo.setCurrentText('OpenRouter')
            self.assertEqual(w.check_button.text(), button)
            self.assertIn(missing, w.engine_ready_label.fullText())
            version = w.findChild(QLabel, 'VersionLabel')
            self.assertIn(stamp, version.toolTip())
            self.assertIn('#123 · aaaaaaaa', version.text())
            ui.settings.set_many('OPENROUTER', {'api_key': 'fake', 'model': 'mock'})
            w._after_settings_saved()
            for key in ('model', 'api_url'):
                old = w._probe_id
                w._model_checked(old, 'connected')
                self.assertIn(ui.rt('probe.connected'), w.engine_ready_label.fullText())
                ui.settings.set('OPENROUTER', key, 'changed')
                w._after_settings_saved()
                w._model_checked(old, 'failed')
                self.assertIn(ui.rt('probe.configured'), w.engine_ready_label.fullText())
                self.assertNotIn('probe.', w.engine_ready_label.fullText())

    @patch('mineai.minecraft_resources.download_terms', create=True)
    def test_worker_stale_and_retry(self, download):
        w = self.window
        gate = threading.Event()
        self.addCleanup(gate.set)
        def slow(*args, **kwargs):
            gate.wait(2)
            return Path('old-cache')
        download.side_effect = slow
        def wait_finished():
            for _ in range(300):
                QTest.qWait(10)
                if w.download_button.isEnabled():
                    return
            self.fail("worker did not finish")

        w.download_button.click()
        self.assertFalse(w.refresh_button.isEnabled())
        with patch.object(ui.QMessageBox, 'warning') as warning, patch.object(w, '_start_worker') as start:
            for translation, button in ((True, w.start_button), (False, w.analyze_button)):
                with self.subTest(translation=translation):
                    self.assertFalse(button.isEnabled())
                    self.assertFalse(w._validate_preflight(translation=translation))
            w._start_translation()
            w._start_analysis()
            start.assert_not_called()
            warning.assert_not_called()
        w.version_combo.setCurrentText('1.20.1')
        w._set_resources('manual')
        gate.set()
        wait_finished()
        self.assertTrue(w.start_button.isEnabled() and w.analyze_button.isEnabled())
        download.assert_called_once_with('1.21.1', 'ru_ru', refresh=False)
        self.assertNotIn('old-cache', w.resources_status.text())
        download.side_effect = ValueError('checksum mismatch')
        w.refresh_button.click()
        wait_finished()
        download.assert_called_with('1.20.1', 'ru_ru', refresh=True)
        self.assertIn('checksum mismatch', w.resources_status.text())
        download.side_effect = None
        download.return_value = Path('new-cache')
        w.download_button.click()
        wait_finished()
        self.assertIn('new-cache', w.resources_status.text())
        self.assertEqual(ui.settings.get('GENERAL', 'mc_lang_dir'), 'manual')

    def test_active_model_and_long_cache_path_fit_sidebar(self):
        w = self.window
        model = 'vendor/' + 'model' * 18
        ui.settings.set_many('OPENROUTER', {'api_key': 'fake', 'model': model})
        ui.settings.set('GENERAL', 'mc_dir', '.')
        w.engine_combo.setCurrentText('OpenRouter')
        cache = Path('a' * 190)
        w._terms_result = (w._terms_selection(), cache, None)
        w._refresh_resources()
        w.resize(1240, 760)
        w.show()
        w._lock_ui(True)
        w._refresh_system_readiness()
        self.app.processEvents()
        self.assertIn(ui.t('task.running'), w.system_pill.label.text())
        self.assertIn(model, w.engine_ready_label.fullText())
        self.assertIn(str(cache), w.resources_status.toolTip())
        for label in (w.engine_ready_label, w.resources_status):
            self.assertLess(label.width(), w.width() // 2)
            self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
        for button in (w.check_button, w.configure_button):
            self.assertFalse(button.isEnabled())
            self.assertGreaterEqual(button.width(), button.sizeHint().width())
        w._lock_ui(False)
        self.assertIn(ui.rt('probe.configured'), w.system_pill.label.text())
        self.assertTrue(w.check_button.isEnabled())

    def test_sidebar_widths(self):
        w = self.window
        w.show()
        for width, height in ((1240, 760), (1520, 940)):
            w.resize(width, height)
            self.app.processEvents()
            for button in (w.download_button, w.refresh_button):
                self.assertGreaterEqual(button.width(), button.sizeHint().width())
                self.assertTrue(button.isVisible())

    @patch('mineai.minecraft_resources.download_terms', create=True, return_value=Path('late-cache'))
    def test_closed_window_ignores_completion(self, download):
        w = self.window
        with patch.object(ui.threading, 'Thread') as worker:
            w.download_button.click()
            run = worker.call_args.kwargs['target']
        w.close()
        run()
        self.app.processEvents()
        self.assertNotIn('late-cache', w.resources_status.text())
        download.assert_called_once()
