import json
import unittest
import zipfile
from pathlib import Path

from mineai.processors.formatkit_pilot import FormatKitJarProcessor
from tests import test_v18_runtime_http as http


SOURCE = 'assets/demo/lang/en_us.json'
TARGET = 'assets/demo/lang/ru_ru.json'


class FormatKitPipelineTests(unittest.TestCase):
    setUp = http.LocalHttpTests.setUp

    def make_archive(self):
        self.source = {f'item.demo.{i}': f'House number {i} for %s' for i in range(12)}
        self.saved = {'item.demo.0': 'Сохранённый дом для %s'}
        with zipfile.ZipFile('demo.jar', 'w') as archive:
            archive.writestr(SOURCE, json.dumps(self.source))
            archive.writestr(TARGET, json.dumps(self.saved))
            archive.writestr('demo.bin', b'\x00\xff')

    def append(self):
        service = http.TranslationService('ai', http.TranslationCache(None), self.config,
                                          ai_provider='openrouter', ai_batch=10)
        FormatKitJarProcessor(service, self.state, self.cb).process(
            'demo.jar', target_lang=http.RU, mode='append', output_mode='inplace',
            translate_mods=True, translate_books=False, pack_writer=None)

    def reply(self, req, **kwargs):
        prompt = json.loads(req.body)['messages'][0]['content']
        data = json.loads(prompt.split('\n\nDATA:\n')[1])
        return http.response(json.dumps({k: v.replace('House number', 'Дом номер').replace(' for ', ' для ')
                                         for k, v in data.items()}))

    def test_append_and_cold_restart(self):
        self.make_archive()
        self.send.side_effect = self.reply
        self.append()
        self.assertEqual(self.send.call_count, 2, self.log.call_args_list)
        batches = [json.loads(http.LocalHttpTests.prompt(self, i).split('\n\nDATA:\n')[1]) for i in range(2)]
        self.assertEqual(list(map(len, batches)), [10, 1])
        self.assertCountEqual([v for b in batches for v in b.values()],
                              [f'House number {i} for [#0#]' for i in range(1, 12)])
        expected = {f'item.demo.{i}': f'Дом номер {i} для %s' for i in range(1, 12)}
        for attempt in range(2):
            if attempt:
                self.send.reset_mock()
                self.append()
                self.send.assert_not_called()
            with zipfile.ZipFile('demo.jar') as archive:
                self.assertEqual(archive.namelist().count(TARGET), 1)
                self.assertEqual(archive.read('demo.bin'), b'\x00\xff')
                self.assertEqual(json.loads(archive.read(SOURCE)), self.source)
                self.assertEqual(json.loads(archive.read(TARGET)), {**expected, **self.saved})

    def test_cancel_during_request_leaves_original_jar(self):
        self.make_archive()
        before = Path('demo.jar').read_bytes()

        def cancel(req, **kwargs):
            self.state.stop()
            return self.reply(req, **kwargs)

        self.send.side_effect = cancel
        self.append()
        self.send.assert_called_once()
        self.assertFalse(self.state.should_run())
        self.assertEqual(Path('demo.jar').read_bytes(), before)
        self.assertFalse(Path('demo.jar.temp').exists())

    def test_damaged_marker_is_not_published_or_sent_to_fallback(self):
        self.make_archive()

        def damage(req, **kwargs):
            if b"DATA:" not in req.body:
                return http.response("Ошибка [#999#]")
            result = self.reply(req, **kwargs)
            result._content = result.content.replace(b'[#0#]', b'[#999#]')
            return result

        self.send.side_effect = damage
        self.append()
        self.assertTrue(self.send.called)
        with zipfile.ZipFile('demo.jar') as archive:
            output = json.loads(archive.read(TARGET))
            self.assertEqual(output['item.demo.0'], self.saved['item.demo.0'])
            for key, value in output.items():
                self.assertEqual(value, self.saved.get(key, self.source[key]))
