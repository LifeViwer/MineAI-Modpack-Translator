from contextlib import ExitStack
import json
import os
import tempfile
import unittest
import zipfile
from collections import Counter
from unittest.mock import Mock, patch

import requests

from mineai.cache import TranslationCache
from mineai.engines.base import EngineCallbacks
from mineai.engines.llm_common import save_prompts
from mineai.engines.openrouter import endpoint_label
from mineai.engines.service import TranslationService
from mineai.gui_qt.view_model import engine_readiness
from mineai.processors.jar import JarProcessor
from mineai.runtime.state import JobState

RU = {'api': 'ru', 'name': 'Russian', 'file': 'ru_ru', 'regex': '[А-Яа-яЁё]'}
MODEL = 'yandexgpt-5-lite-8b-instruct'
URL = 'http://127.0.0.1:1234/v1/chat/completions'


def response(content=None, status=200):
    result = requests.Response()
    result.status_code = status
    result._content = json.dumps({'choices': [{'message': {'content': content}}]}).encode()
    return result


class LocalHttpTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.state = JobState()
        self.state.start()
        self.log = Mock()
        self.metrics = Counter()
        self.cb = EngineCallbacks(self.state.should_run, self.state.wait_if_paused,
                                  self.log, Mock(), self.state.increment_translated,
                                  lambda name, n: self.metrics.update({name: n}))
        self.config = Mock()
        self.config.getboolean.return_value = False
        self.config.getint.return_value = 1
        self.config.get.side_effect = lambda section, key: {
            'api_url': URL, 'model': MODEL, 'api_key': 'synthetic-only',
        }.get(key, '')
        self.service = TranslationService('ai', TranslationCache(None), self.config,
                                          ai_provider='openrouter', ai_batch=10)
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.send = stack.enter_context(patch('requests.adapters.HTTPAdapter.send'))
        self.sleep = stack.enter_context(patch('mineai.engines.http_retry._interruptible_sleep'))
        self.google = stack.enter_context(patch('mineai.engines.service.GoogleEngine'))
        self.addCleanup(self.google.assert_not_called)

    def prompt(self, index=0):
        call = self.send.call_args_list[index]
        req = call.args[0]
        self.assertEqual((req.method, req.url), ('POST', URL))
        self.assertEqual(call.kwargs['timeout'], (10, 300))
        body = json.loads(req.body)
        self.assertEqual(body['model'], MODEL)
        message, = body['messages']
        self.assertEqual(message['role'], 'user')
        self.assertNotIn('synthetic-only', message['content'])
        return message['content']

    def translate(self, strings, **options):
        return self.service.translate_dict(strings, RU, self.cb, **options)

    def test_user_templates_rules_glossary_and_marker_payload_on_retry(self):
        kinds = ('mods', 'books', 'quests')
        save_prompts({**{k: k + ' CUSTOM {lang_name} {context}' for k in kinds},
                      'technical': 'TECH {lang_name} {context}\n{markers}'})
        for kind in kinds:
            with self.subTest(kind=kind):
                self.send.reset_mock()
                good = json.dumps({'item.demo.a': 'Алмаз [#0#]'})
                self.send.side_effect = [response('not JSON'), response(good)]
                result = self.translate({'item.demo.a': 'Diamond %s'}, context='TestPack', prompt_type=kind)
                self.assertEqual(result, {'item.demo.a': 'Алмаз %s'})
                self.assertEqual(self.send.call_count, 2)
                prompt = self.prompt()
                self.assertEqual(self.prompt(1), prompt)
                for token in (kind + ' CUSTOM Russian TestPack', 'TECH Russian TestPack',
                              'diamond → Алмаз', 'Copy JSON keys exactly', 'MARKER WHITELIST'):
                    self.assertIn(token, prompt)
                self.assertEqual(json.loads(prompt.split('\n\nDATA:\n')[1]), {'item.demo.a': 'Diamond [#0#]'})

    def test_markerless_custom_rules_preserved_and_missing_type_uses_own_default(self):
        save_prompts({'technical': 'USER RULE: preserve markers and item IDs. {markers}'})
        self.send.return_value = response('{"page":"Дом"}')
        self.translate({'page': 'House'}, prompt_type='books')
        prompt = self.prompt()
        self.assertIn('USER RULE: preserve markers and item IDs.', prompt)
        self.assertIn('книги/справочника', prompt)
        self.assertNotIn('{markers}', prompt)
        self.assertIn('Copy JSON keys exactly', prompt)

    def test_marker_repair_uses_masked_source_not_provider_credentials(self):
        self.send.side_effect = [response('{"k":"Дом"}'), response('Дом [#0#]')]
        self.assertEqual(self.translate({'k': 'House %s'}), {'k': 'Дом %s'})
        self.assertEqual(self.send.call_count, 2)
        self.assertIn('SOURCE:\nHouse [#0#]', self.prompt(1))
        self.assertIn('BROKEN TRANSLATION:\nДом', self.prompt(1))

    def test_append_queue_local_model_batch_limit_and_existing_translation(self):
        source = {f'item.demo.{i}': f'House number {i}' for i in range(12)}
        with zipfile.ZipFile('demo.jar', 'w') as archive:
            archive.writestr('assets/demo/lang/en_us.json', json.dumps(source))
            archive.writestr('assets/demo/lang/ru_ru.json', json.dumps({'item.demo.0': 'Сохранено'}))
        def reply(req, **kwargs):
            prompt = json.loads(req.body)['messages'][0]['content']
            payload = json.loads(prompt.split('\n\nDATA:\n')[1])
            return response(json.dumps({k: v.replace('House number', 'Дом номер') for k, v in payload.items()}))
        self.send.side_effect = reply
        writer = Mock()
        JarProcessor(self.service, self.state, self.cb).process(
            'demo.jar', target_lang=RU, mode='append', output_mode='resourcepack',
            translate_mods=True, translate_books=False, pack_writer=writer)
        self.assertEqual(self.send.call_count, 2, self.log.call_args_list)
        batches = [json.loads(self.prompt(i).split('\n\nDATA:\n')[1]) for i in range(2)]
        self.assertEqual(list(map(len, batches)), [10, 1])
        self.assertEqual(set().union(*batches), set(source) - {'item.demo.0'})
        self.assertEqual(self.metrics['ok'], 11)
        self.assertEqual(json.loads(writer.write.call_args.args[1])['item.demo.0'], 'Сохранено')

    def test_retry_transport_status_and_timeouts_without_leaking_details(self):
        for exc, delay in [(response(status=429), 15), (response(status=503), 4),
                           (requests.ConnectTimeout('synthetic-only'), 4),
                           (requests.ReadTimeout('synthetic-only'), 4)]:
            with self.subTest(exc=type(exc)):
                self.send.reset_mock()
                self.send.side_effect = [exc, response('{"k":"Дом"}')]
                self.assertEqual(self.translate({'k': 'House'}, context=str(id(exc))), {'k': 'Дом'})
                self.assertEqual(self.send.call_count, 2)
                self.assertEqual(self.prompt(), self.prompt(1))
                self.assertEqual(self.sleep.call_args.args[0], delay)
                self.assertNotIn('synthetic-only', str(self.log.call_args_list))

    def test_exhausted_transport_does_not_repeat_per_key(self):
        source = {str(i): f'House number {i}' for i in range(10)}
        for status, attempts in [(401, 1), (429, 4), (503, 4)]:
            with self.subTest(status=status):
                self.send.reset_mock()
                self.send.return_value = response(status=status)
                self.assertEqual(self.translate(source), source)
                self.assertEqual(self.send.call_count, attempts)
                self.assertEqual(self.metrics['retry'], 0)
                self.assertIn(f'HTTP {status}', str(self.log.call_args_list))

    def test_server_retry_after_overrides_default_delay(self):
        busy = response(status=429)
        busy.headers['Retry-After'] = '32'
        self.send.side_effect = [busy, response('{"k":"Дом"}')]
        self.assertEqual(self.translate({'k': 'House'}), {'k': 'Дом'})
        self.assertEqual(self.sleep.call_args.args[0], 32)

    def test_bad_envelope_wrong_content_type_and_missing_key_retry(self):
        malformed = response()
        malformed._content = b'bad'
        for i, bad in enumerate([malformed, response([]), response('{"other":"Дом"}')]):
            with self.subTest(i=i):
                self.send.reset_mock()
                self.send.side_effect = [bad, response('{"k":"Дом"}')]
                self.assertEqual(self.translate({'k': 'House'}, context=str(i)), {'k': 'Дом'})
                self.assertEqual(self.send.call_count, 2)

    def test_cancel_during_backoff_prevents_further_calls(self):
        self.send.return_value = response(status=429)
        self.sleep.side_effect = lambda *_: self.state.stop()
        source = {str(i): f'House number {i}' for i in range(11)}
        self.assertEqual(self.translate(source), source)
        self.assertEqual(self.send.call_count, 1)
        self.assertFalse(self.metrics)
        self.assertEqual(self.state.snapshot().translated_strings, 0)

    def test_cancel_during_pause_before_preservation(self):
        self.cb.wait_if_paused = self.state.stop
        self.translate({'k': 'BetterF3'})
        self.assertEqual(self.state.snapshot().translated_strings, 0)
        self.assertFalse(self.metrics)
        self.send.assert_not_called()

    def test_local_readiness_and_redacted_custom_endpoint(self):
        self.assertEqual(engine_readiness(self.config, 'OpenRouter'), (True, f'OpenAI-compatible (local) · {MODEL}'))
        self.assertEqual(endpoint_label('https://openrouter.ai/api/v1/chat/completions'), 'OpenRouter')
        self.assertEqual(endpoint_label('https://openrouter.ai@custom.invalid/?token=test'), 'OpenAI-compatible')
