import json
import os
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path
from unittest.mock import Mock, patch

from mineai.cache import TranslationCache, load_both_caches
from mineai.engines.base import EngineCallbacks
from mineai.engines.kobold import KoboldEngine
from mineai.engines.service import TranslationService
from mineai.output.pack_writer import PackWriter
from mineai.runtime.state import JobState

RU = {'api': 'ru', 'name': 'Russian', 'regex': '[А-Яа-яЁё]'}


class LocalServiceTests(unittest.TestCase):
    def test_dictionary_preserves_technical_names_and_markers(self):
        from mineai.text_processing import TERMINOLOGY_FIXES, polish_translation
        text = 'Настроить AE2 и A.E.2 [#0#]'
        with patch.dict(TERMINOLOGY_FIXES, {'AE2': 'МЭ-сеть', 'A.E.2': 'Сеть'}, clear=True):
            self.assertEqual(polish_translation(text), text)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)
        self.counts = Counter()
        self.callbacks = EngineCallbacks(lambda: True, lambda: None, lambda *_: None,
                                         lambda *_: None, None, self.metric)
        self.config = Mock()
        self.config.getboolean.return_value = False
        self.config.getint.return_value = 1
        models = patch('mineai.engines.service.requests.get')
        self.models = models.start().return_value.json
        self.addCleanup(models.stop)
        self.models.return_value = {'data': [{'id': 'model-A'}]}

    def metric(self, key, count):
        self.counts[key] += count

    def translate(self, strings, context='mod'):
        cache = TranslationCache('ai_cache.json')
        service = TranslationService('ai', cache, self.config)
        result = service.translate_dict(strings, RU, self.callbacks, context=context)
        cache.save()
        return result

    @patch.object(KoboldEngine, 'translate_batch')
    def test_quantity_and_ctrl_only(self, engine):
        values = {'a': 'Ctrl', 'b': '> [#0#] x[#1#]', 'c': 'x[#0#] [#1#]', 'd': '[#0#] x[#1#]',
                  'e': 'Ctrl Modifier', 'f': 'Collect [#0#] x[#1#]'}
        engine.return_value = {'e': 'Модификатор Ctrl', 'f': 'Соберите [#0#] x[#1#]'}
        self.assertEqual(self.translate(values), dict(values, **engine.return_value))
        self.assertEqual(set(engine.call_args.args[0]), {'e', 'f'})
        self.assertEqual(self.counts, {'protected': 4, 'ok': 2})

    @patch.object(KoboldEngine, '_request')
    def test_createdeco_recheck(self, fake):
        for locale, wall in [('en_us', 'Brick Wall'), ('ru_ru', 'Кирпичная ограда')]:
            Path(locale + '.json').write_text(json.dumps({'block.minecraft.brick_wall': wall}), encoding='utf8')
        fake.side_effect = ['{"a":"Кирпичный кирпич","b":"Готово"}', '{"a":"Красная кирпичная ограда"}']
        with patch.dict(os.environ, {'MINEAI_MC_LANG_DIR': os.getcwd()}):
            rows = {'a': 'Red Brick Wall', 'b': 'Done'}
            expected = {'a': 'Красная кирпичная ограда', 'b': 'Готово'}
            self.assertEqual(self.translate(rows, 'createdeco'), expected)
            self.assertEqual(self.translate(rows, 'createdeco'), expected)
        self.assertEqual(fake.call_count, 2)
        prompt = fake.call_args.args[0]
        self.assertEqual(json.loads(prompt.split('DATA:\n')[-1]), {'a': rows['a']})
        self.assertIn('brick wall → Кирпичная ограда', prompt)
        self.assertIn('Исправь ошибки', prompt)
        self.assertNotIn('стена', prompt.casefold())

    @patch.object(KoboldEngine, 'translate_batch')
    def test_preserve_exact_values_not_prose(self, engine):
        values = ['QuarryPlus', 'FastTransferLib', 'RebornCore', 'BetterF3', 'FPS / TPS (Alt+F3)',
                  '[#0#] °C', '[#0#] °F', 'Alt + [#0#]', 'Ctrl + [#0#]']
        strings = {str(i): text for i, text in enumerate(values)}
        strings['sentence'] = 'Open the settings menu to continue.'
        engine.return_value = {'sentence': strings['sentence']}
        self.assertEqual(self.translate(strings), strings)
        self.assertEqual(list(engine.call_args.args[0]), ['sentence'])
        self.assertEqual(self.counts, {'protected': 9, 'failed': 1, 'rejected': 1, 'retry': 1})

    @patch.object(KoboldEngine, 'translate_batch')
    def test_cache_scopes_and_pack_roundtrip(self, engine):
        original = 'Open the menu'
        strings = {'one': original, 'two': original}
        legacy = {'ru_' + original: 'Старый перевод'}
        path = Path('ai_cache.json')
        path.write_text(json.dumps(legacy), encoding='utf8')
        engine.return_value = {'one': 'Открыть меню'}
        result = self.translate(strings)
        self.assertEqual(result, dict.fromkeys(strings, 'Открыть меню'))
        self.assertEqual(self.counts, {'ok': 2})
        self.counts.clear()
        self.assertEqual(self.translate(strings), result)
        self.assertEqual(engine.call_count, 1)
        self.assertEqual(self.counts, {'cached': 2})
        self.models.return_value = {'data': [{'id': 'model-B'}]}
        self.translate(strings)
        Path('prompts.json').write_text('{"mods":"New rules"}', encoding='utf8')
        self.translate(strings)
        self.translate(strings, 'different mod')
        self.assertEqual(engine.call_count, 4)
        self.assertTrue(legacy.items() <= json.loads(path.read_text(encoding='utf8')).items())
        body = json.dumps(result, ensure_ascii=False).encode()
        writer = PackWriter(os.getcwd(), 'offline', '1.21.1', 'Russian')
        paths = ('assets/example/lang/ru_ru.json', 'data/example/test.json')
        for name in paths:
            writer.write(name, body)
        for archive, name in zip(writer.close(), paths):
            with zipfile.ZipFile(archive) as z:
                self.assertIsNone(z.testzip())
                self.assertIn('pack.mcmeta', z.namelist())
                self.assertEqual(json.loads(z.read(name)), result)

    @patch.dict(os.environ, {'MINEAI_CLEAN_CACHE': '1'})
    def test_memory_only(self):
        path = Path('ai_cache.json')
        path.write_bytes(b'{"ru_test":"old"}')
        _, cache, _ = load_both_caches()
        self.assertIsNone(cache.get('ru', 'test')[0])
        cache.set('ru', 'test', 'new')
        cache.save_if_threshold(1)
        cache.save()
        self.assertEqual(path.read_bytes(), b'{"ru_test":"old"}')

    def test_cache_hits_do_not_accelerate_eta(self):
        state = JobState(total_strings=120, translated_strings=110, cached_strings=100, start_time=10)
        self.assertEqual(state._eta_text(state.snapshot(), now=20), '10 сек')

    @patch.object(KoboldEngine, '_request')
    def test_artifacts_isolated_recovery_and_cache(self, fake):
        strings = {'a': 'Whether Artifacts should add slots to the Accessories menu,',
                   'b': 'and allow artifacts to be equipped in them', 'c': 'Other settings'}
        good = {'a': 'Добавлять ли слоты в меню аксессуаров,',
                'b': 'и разрешать надевать в них артефакты', 'c': 'Прочие настройки'}
        fake.side_effect = [json.dumps({'a': 'Склеенный ответ', 'b': ' ', 'c': good['c']}),
                            json.dumps({'a': good['a']}), json.dumps({'b': good['b']})]
        self.assertEqual(self.translate(strings), good)
        self.assertEqual(self.counts, {'retry': 2, 'ok': 3})
        self.assertEqual(self.translate(strings), good)
        self.assertEqual(fake.call_count, 3)
        for call, key in zip(fake.call_args_list[1:], ['a', 'b']):
            self.assertEqual(json.loads(call.args[0].split('DATA:\n')[-1]), {key: strings[key]})

    @patch.object(KoboldEngine, '_request')
    def test_damaged_keys_and_exhaustion(self, fake):
        fake.side_effect = ['{"a":"Один","b":"Два","b":"Лишнее","oops":"Три"}',
                            '{"b":"Второй"}', '{"c":""}', '{"c":"Третий"}']
        strings = {'a': 'First', 'b': 'Second', 'c': 'Third'}
        self.assertEqual(self.translate(strings), {'a': 'Один', 'b': 'Второй', 'c': 'Third'})
        self.assertEqual(self.counts, {'ok': 2, 'retry': 2, 'failed': 1})
        self.assertEqual(self.translate(strings)['c'], 'Третий')
        self.assertEqual(fake.call_count, 4)

    @patch.object(KoboldEngine, '_request')
    def test_egg_terms_in_prompt_only(self, fake):
        from mineai.text_processing import TERMINOLOGY_FIXES
        en = dict(enumerate(['Cod', 'Pig', 'Silverfish', 'Blaze', 'Cow']))
        ru = dict(enumerate(['Треска', 'Свинья', 'Чешуйница', 'Ифрит', 'Корова']))
        for name, mapping in [('en_us', en), ('ru_ru', ru)]:
            Path(name + '.json').write_text(json.dumps({f'entity.minecraft.{i}': v for i, v in mapping.items()}), encoding='utf8')
        strings = {str(i): en[i] + ' Egg' for i in range(4)}
        expected = dict(zip(strings, ['Яйцо трески', 'Яйцо свиньи', 'Яйцо чешуйницы', 'Яйцо ифрита']))
        fake.return_value = json.dumps(expected)
        with patch.dict(os.environ, {'MINEAI_MC_LANG_DIR': os.getcwd()}), patch.dict(TERMINOLOGY_FIXES, {'Pig': 'Свинка'}):
            self.assertEqual(self.translate(strings), expected)
        prompt = fake.call_args.args[0]
        for term in ('Треска', 'Свинка', 'Чешуйница', 'Ифрит'):
            self.assertIn(term, prompt)
        self.assertNotIn('Корова', prompt)
        self.assertNotIn('Свинья', prompt)
        self.assertEqual(json.loads(prompt.split('DATA:\n')[-1]), strings)

    @patch.object(KoboldEngine, '_request')
    def test_missing_or_damaged_continuation_rechecks_pair_before_cache(self, fake):
        strings = {'a': 'Whether Artifacts should add slots to the Accessories menu,',
                   'b': 'and allow artifacts to be equipped in them', 'c': 'Other settings'}
        good = {'a': 'Добавлять ли слоты в меню аксессуаров,',
                'b': 'и разрешать надевать в них артефакты', 'c': 'Прочие настройки'}
        for damage in ({}, {'b': None}, {'b': ['broken']}):
            with self.subTest(damage=damage):
                fake.reset_mock()
                first = {'a': 'Добавлять слоты и разрешать надевать артефакты', 'c': good['c'], **damage}
                fake.side_effect = [json.dumps(first), json.dumps({'a': good['a']}), json.dumps({'b': good['b']})]
                self.assertEqual(self.translate(strings, str(damage)), good)
                self.assertEqual(self.translate(strings, str(damage)), good)
                self.assertEqual([list(json.loads(c.args[0].split('DATA:\n')[-1])) for c in fake.call_args_list],
                                 [['a', 'b', 'c'], ['a'], ['b']])

    @patch.object(KoboldEngine, 'translate_batch')
    def test_technical_forms_and_mod_context(self, engine):
        values = {'s': 'Shift + [#0#]', 'r': '[#0#] / [#1#] RF', 'x': '[#0#]x [#1#]', 'm': 'Balm'}
        self.assertEqual(self.translate(values, 'balm'), values)
        engine.assert_not_called()
        self.assertEqual(self.counts, {'protected': 4})
        prose = {'m': 'Balm', 'p': 'Press Shift + [#0#] to open the menu'}
        engine.return_value = prose
        self.translate(prose, 'another_mod')
        self.assertEqual(set(engine.call_args.args[0]), set(prose))
        self.assertEqual(self.counts['failed'], 2)

    @patch.object(KoboldEngine, '_request')
    def test_russian_egg_hints_and_pipeline(self, fake):
        labels = ['Cod Egg', 'Pig Egg', 'Horse Egg', 'Silverfish Egg', 'Cave Spider Egg']
        strings = {str(k): v for k, v in enumerate(labels)}
        expected = dict(zip(strings, ['Яйцо трески', 'Яйцо свиньи', 'Яйцо лошади',
                                      'Яйцо чешуйницы', 'Яйцо пещерного паука']))
        fake.return_value = json.dumps(expected)
        self.callbacks.on_log = Mock()
        with patch.dict(os.environ, {'MINEAI_MC_LANG_DIR': ''}):
            self.assertEqual(self.translate(strings), expected)
        prompt = fake.call_args.args[0]
        for key, label in strings.items():
            self.assertIn(f'{label.lower()} → {expected[key]}', prompt)
        self.assertNotIn('Проверьте термин', str(self.callbacks.on_log.call_args_list))

    @patch.object(KoboldEngine, '_request')
    def test_term_conflicts_are_rejected_including_repeat(self, fake):
        strings = {'a': 'Diamond', 'b': 'DIAMOND', 'c': 'Iron Ingot', 'd': 'Pig Egg',
                   'e': 'Place a diamond here', 'f': 'Cave Spider', 'g': 'PIG EGG'}
        expected = {'a': 'Алмазом', 'b': 'Бриллиант', 'c': 'Железными слитками',
                    'd': 'Яйцо коровы', 'e': 'Положите сюда камень', 'f': 'Пещерного паука', 'g': 'Яйцо свинья'}
        fake.return_value = json.dumps(expected)
        for _ in range(2):
            self.callbacks.on_log = Mock()
            safe = dict(expected, b=strings['b'], d=strings['d'])
            self.assertEqual(self.translate(strings), safe)
            logs = str(self.callbacks.on_log.call_args_list)
            self.assertIn('Бриллиант', logs)
            self.assertIn('Яйцо коровы', logs)
            self.assertIn('Яйцо свинья', logs)
        self.assertGreater(fake.call_count, 1)

    @patch.object(KoboldEngine, '_request')
    def test_scoped_terms_user_priority_and_no_rewriting(self, fake):
        from mineai.text_processing import TERMINOLOGY_FIXES
        strings = {'a': 'Shaft', 'b': 'Pig Egg', 'c': 'Open Pig [#0#]'}
        expected = {'a': 'Шахта', 'b': 'Яйцо свинки', 'c': 'Открыть Pig [#0#]'}
        fake.return_value = json.dumps(expected)
        with patch.dict(TERMINOLOGY_FIXES, {'Pig': 'Свинка'}):
            for context in ('Create', 'Other'):
                self.callbacks.on_log = Mock()
                start = fake.call_count
                safe = dict(expected, a='Shaft') if context == 'Create' else expected
                self.assertEqual(self.translate(strings, context), safe)
                prompt = fake.call_args_list[start].args[0]
                self.assertEqual('shaft → Вал' in prompt, context == 'Create')
                self.assertEqual('Отклонён' in str(self.callbacks.on_log.call_args_list), context == 'Create')
                self.assertIn('pig → Свинка', prompt)
                self.assertNotIn('Яйцо свиньи', prompt)
            with patch.dict(TERMINOLOGY_FIXES, {'Shaft': 'Шахта'}):
                self.translate(strings, 'Create')
                self.assertIn('shaft → Шахта', fake.call_args.args[0])
                self.assertNotIn('shaft → Вал', fake.call_args.args[0])

    @patch.object(KoboldEngine, 'translate_batch')
    def test_confirmed_mod_labels_only(self, engine):
        for name in ('Balm', 'Curios', 'Trinkets'):
            strings = {'name': name, 'line': f'Configure {name} now'}
            engine.return_value = {'line': 'Настроить сейчас'}
            self.assertEqual(self.translate(strings, name.lower())['name'], name)
            self.assertEqual(set(engine.call_args.args[0]), {'line'})
