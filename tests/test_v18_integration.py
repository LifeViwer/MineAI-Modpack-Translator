import io
import unittest
import zipfile
from unittest.mock import Mock, patch

from mineai.constants import LANGUAGES
from mineai.processors.formatkit_pilot import FormatKitJarProcessor
from mineai.runtime.job import TranslationJob, TranslationOptions


class IntegrationTests(unittest.TestCase):
    @patch('mineai.runtime.job.discover_jar_files', return_value=['demo.jar'])
    @patch('mineai.runtime.job.StringEstimator')
    def test_local_endpoint_startup(self, estimator, discover):
        config, log = Mock(), Mock()
        settings = {'api_key': 'dummy', 'model': 'demo', 'api_url': 'http://localhost:8000/v1'}
        config.get.side_effect = lambda section, key: settings[key]
        job = TranslationJob(config, Mock(), Mock(), Mock(), on_log=log, on_status=Mock(), on_row=Mock())
        options = TranslationOptions('.', 'Русский', '1.20', 'inplace', 'pack', 'ai', '', '',
                                     1, 'openrouter', 'append', False, True, False)
        def stop_at_startup(message, color):
            if message.startswith('🌐'):
                raise InterruptedError

        log.side_effect = stop_at_startup
        with self.assertRaises(InterruptedError):
            job.run_translation(options)
        log.assert_any_call('🌐 OpenAI-compatible (local): demo', 'cyan')

    def test_recalled_units_count_once_without_machine_translation(self):
        callbacks, service = Mock(), Mock()
        processor = FormatKitJarProcessor(service, Mock(), callbacks)
        processor.memory = Mock()
        processor.memory.recall.side_effect = lambda path, lang, work, log: dict.fromkeys(work.pending, 'Привет')
        with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
            path = 'assets/demo/lang/en_us.json'
            archive.writestr(path, '{"a":"Hello", "b":"Hi"}')
            item = archive.getinfo(path)
            self.assertTrue(processor._process_lang_entry(
                archive, None, item, {path: item}, 'ru_ru.json', LANGUAGES['Русский'],
                'append', 'resourcepack', Mock(), 'Demo', set()))
        service.translate_dict.assert_not_called()
        callbacks.on_progress.assert_called_once_with(2)
        callbacks.on_metric.assert_called_once_with('cached', 2)
