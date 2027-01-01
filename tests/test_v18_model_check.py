import os
import unittest
from unittest.mock import Mock, patch

import requests

from mineai.engines.model_check import check_model


def response(data, status=200):
    result = Mock(status_code=status)
    result.json.return_value = {'data': data}
    return result


@patch('mineai.engines.model_check.requests.get')
class ModelCheckTests(unittest.TestCase):
    def test_key_and_exact_model_both_required(self, get):
        get.side_effect = [response({'label': 'test'}), response([{'id': 'vendor/model'}])]
        self.assertEqual(check_model('', 'fake', 'vendor/model'), 'connected')
        self.assertEqual([call.args[0] for call in get.call_args_list], [
            'https://openrouter.ai/api/v1/key', 'https://openrouter.ai/api/v1/models/user'])
        for call in get.call_args_list:
            self.assertFalse(call.kwargs['allow_redirects'])
            self.assertEqual(call.kwargs['headers']['Authorization'], 'Bearer fake')
            self.assertIn('timeout', call.kwargs)

    def test_rejected_key_never_reaches_catalogue(self, get):
        get.return_value = response({}, 401)
        self.assertEqual(check_model('', 'fake', 'vendor/model'), 'denied')
        get.assert_called_once()

    def test_compatible_provider_and_failures(self, get):
        url = 'http://localhost:9000/v1/chat/completions'
        get.side_effect = [response([{'id': 'other'}]), response([{'id': 'my-model'}]),
                           response(None), response([], 302), requests.Timeout('sensitive')]
        for expected in ('missing', 'connected', 'failed', 'failed', 'failed'):
            self.assertEqual(check_model(url, 'fake', 'my-model'), expected)
            self.assertEqual(get.call_args.args[0], 'http://localhost:9000/v1/models')
        get.reset_mock()
        self.assertEqual(check_model('https://example.com/unknown', 'fake', 'x'), 'unsupported')
        get.assert_not_called()


class ModelCheckUiTests(unittest.TestCase):
    def test_manual_check_and_settings_invalidation(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            self.skipTest('PyQt6 unavailable')
        from mineai.gui_qt import main_window as ui
        app = QApplication.instance() or QApplication([])
        original = ui.settings.get

        def setting(section, key):
            if section == 'OPENROUTER' and key in ('api_key', 'model'):
                return 'fake'
            return original(section, key)

        with patch.object(ui.settings, 'get', setting), patch.object(ui, 'check_model', return_value='connected') as check:
            window = ui.TranslatorQtWindow()
            self.addCleanup(window.close)
            window.engine_combo.setCurrentText('OpenRouter')
            self.assertIn(ui.t('probe.configured'), window.engine_ready_label.fullText())
            check.assert_not_called()
            with patch.object(ui.threading, 'Thread', side_effect=lambda target, daemon: Mock(start=target)):
                window.check_button.click()
            app.processEvents()
            check.assert_called_once()
            self.assertIn(ui.t('probe.connected'), window.engine_ready_label.fullText())
            old = window._probe_id
            window._after_settings_saved()
            window._model_checked(old, 'connected')
            self.assertIn(ui.t('probe.configured'), window.engine_ready_label.fullText())
