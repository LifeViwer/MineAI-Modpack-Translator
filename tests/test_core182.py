import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import requests
from mineai.engines import llm_common as prompts
from mineai.engines.openrouter import OpenRouterEngine
from mineai.engines.base import EngineCallbacks
from mineai.engines.service import TranslationService
from mineai.runtime.state import JobState
from mineai.local_terms import local_terms, selected_hints
from mineai.mod_names import get_mod_name
from mineai.mod_labels import is_mod_label
from mineai.text_processing import TERMINOLOGY_FIXES, mask_protected_fragments, polish_translation
from mineai.translation_quality import semantic_review


class Core182(unittest.TestCase):
    def test_glossary_annotation_is_not_a_translation(self):
        from mineai.translation_quality import structural_error
        self.assertTrue(structural_error('Blaze Egg', 'Яйцо Blaze → Всполох'))
        self.assertTrue(structural_error('Horse Egg', 'Яйцо лошади → Horse Egg'))
        self.assertFalse(structural_error('A → B', 'А → Б'))
        self.assertFalse(structural_error('Blaze Egg', 'Яйцо всполоха'))

    def test_context(self):
        self.assertTrue(is_mod_label("key:config.jade.plugin_balm.jade", "Balm", "Balm-Neoforge"))
        for loader in ('NeoForge', 'Forge', 'Fabric', 'Quilt'):
            self.assertEqual(get_mod_name(f'balm-{loader}-1.21.1-21.0.jar'), 'Balm')
            self.assertEqual(get_mod_name(f'QuarryPlus_2.1-{loader}.jar'), 'QuarryPlus')
        self.assertTrue(is_mod_label('config.jade.plugin_balm.jade', 'Balm', 'Balm-Neoforge'))
        self.assertFalse(is_mod_label('item.balm.balm', 'Balm', 'Balm-Neoforge'))
        self.assertFalse(is_mod_label('config.jade.plugin_other.jade', 'Balm', 'Other'))

    def test_cues(self):
        for name in ('Curios', 'Trinkets', 'Accessories'):
            self.assertEqual(list(mask_protected_fragments(f'Enable {name} Compat')[1].values()), [name])
            self.assertFalse(mask_protected_fragments(f'Enable {name} slots')[1])
        self.assertFalse(mask_protected_fragments('Open accessories and apply balm')[1])

    def test_compounds(self):
        for source, target in [('Blaze', 'ифрита'), ('Bogged', 'болотника'), ('Husk', 'кадавра'),
                               ('Shulker', 'шалкера'), ('Skeleton Horse', 'лошади-скелета'),
                               ('Stray', 'зимогора'), ('Zombie Horse', 'лошади-зомби'),
                               ('Magma Cube', 'магмового куба')]:
            for suffix, prefix in [('', 'Яйцо'), (' Drop Chance', 'Шанс выпадения яйца')]:
                with self.subTest(source=source, suffix=suffix):
                    label = source + ' Egg' + suffix
                    self.assertFalse(semantic_review(label, prefix + ' ' + target))
                    self.assertTrue(semantic_review(label, prefix))
        for wrong in ('лошади', 'скелета', 'лошади-зомби', 'лошади-скелета и зомби'):
            self.assertTrue(semantic_review('Skeleton-Horse Egg', 'Яйцо ' + wrong))
        terms = {'horse': 'Лошадь', 'moon horse': 'Лунная лошадь'}
        self.assertTrue(semantic_review('Moon Horse Egg', 'Яйцо лошади', terms))
        self.assertFalse(semantic_review('Moon Horse Egg', 'Яйцо лунной лошади', terms))
        self.assertIn('moon horse → Лунная лошадь', selected_hints({'a': 'Moon-Horse Egg'}, terms, set()))

    def test_item_identity(self):
        for label, good in [('Bunny Hoppers', 'Кроличьи прыгуны'), ('Kitty Slippers', 'Кошачьи тапочки')]:
            self.assertTrue(semantic_review(label, 'Обувь'))
            self.assertFalse(semantic_review(label, good))
        self.assertFalse(semantic_review('Netherite Crossbow', 'Незеритовый арбалет'))
        self.assertTrue(semantic_review('Netherite Crossbow', 'Арбалет'))

    def test_dictionary(self):
        with patch.dict(TERMINOLOGY_FIXES, {'полуслой': 'плита', 'сыромятная медь': 'сырая медь'}, clear=True):
            source = local_terms(folder='')
            self.assertIn('EN→RU: 0', source.status)
            self.assertIn('RU→RU: 2', source.status)
            self.assertEqual(polish_translation('полуслой, сыромятная медь'), 'плита, сырая медь')

    def test_http(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(prompts, 'PROMPTS_FILE', str(Path(tmp) / 'p.json')), \
                patch('mineai.engines.openrouter.requests.post') as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {'choices': [{'message': {'content': '{}'}}]}
            defaults = prompts.get_default_prompts()
            self.assertEqual(prompts.load_prompts(), defaults)
            for category in defaults:
                prompt = prompts.build_translation_prompt({'1': 'Sample [#1#]'}, 'French', mode='safe',
                                                          context='Example', prompt_type=category)
                OpenRouterEngine('', 'offline', api_url='https://invalid.invalid')._request(prompt, 300)
                body = requests.Request('POST', 'https://invalid.invalid', json=post.call_args.kwargs['json']).prepare().body
                content = json.loads(body)['messages'][0]['content']
                for part in ('French', 'Example', 'independently', 'mod names', '[#1#]', 'raw valid JSON'):
                    self.assertIn(part, content)
            prompts.save_prompts(dict(prompts._STOCK_181, mods='custom', extra='unchanged'))
            self.assertEqual(prompts.load_prompts(), dict(defaults, mods='custom', extra='unchanged'))
            prompts.save_prompts(defaults)
            self.assertEqual(prompts.load_prompts(), defaults)

    def test_service_retry_cache_and_accounting(self):
        state = JobState()
        callbacks = EngineCallbacks(lambda: True, Mock(), Mock(), Mock(), state.increment_translated,
                                    lambda name, n: getattr(state, 'mark_' + name)(n))
        cache, config = Mock(), Mock()
        config.getboolean.return_value = False
        config.getint.return_value = 10
        stale = {'Balm': 'Бальзам', 'Enable Curios Compat': 'Включить совместимость с Любопытствами',
                 'Other': 'Прочее'}
        cache.get.side_effect = lambda scope, text: (stale.get(text), text != 'Other')
        service = TranslationService('ai', cache, config)
        engine = OpenRouterEngine('', 'offline', api_url='https://invalid.invalid', context='Balm-Neoforge', retries=1)
        target = dict(api='ru', name='Russian', regex='[А-Яа-яЁё]', file='ru_ru')
        key = 'key:config.jade.plugin_balm.jade'
        rows = {key: 'Balm', 'a': 'Skeleton Horse Egg', 'b': 'Skeleton Horse Egg',
                'c': 'Enable Curios Compat', 'd': 'Other', 'e': 'Zombie Horse Egg'}
        with tempfile.TemporaryDirectory() as tmp, patch.object(prompts, 'PROMPTS_FILE', str(Path(tmp) / 'p.json')), \
                patch.dict(TERMINOLOGY_FIXES, {'Skeleton Horse': 'Лошадь-скелет'}, clear=True), \
                patch.object(service, '_build_engine', return_value=engine), \
                patch('mineai.engines.openrouter.requests.post') as post:
            def answer(*args, **kwargs):
                prompt = kwargs['json']['messages'][0]['content']
                payload = json.loads(prompt.split('DATA:\n')[-1])
                reply = {k: ('Яйцо лошади-скелета' if k == 'a' and post.call_count > 1 else 'Яйцо лошади')
                         for k in payload}
                if 'c' in payload:
                    reply['c'] = payload['c'].replace('Enable', 'Включить').replace('Compat', 'совместимость')
                response = Mock(status_code=200)
                response.json.return_value = {'choices': [{'message': {'content': json.dumps(reply)}}]}
                return response
            post.side_effect = answer
            result = service.translate_dict(rows, target, callbacks, context=engine.context)
            self.assertEqual(post.call_count, 2)
            retry = post.call_args.kwargs['json']['messages'][0]['content']
            self.assertIn('проверьте существо: skeleton horse', retry)
            self.assertIn('skeleton horse → Лошадь-скелет', retry)
        self.assertEqual(result, {key: 'Balm', 'a': 'Яйцо лошади-скелета', 'b': 'Яйцо лошади-скелета',
                                  'c': 'Включить Curios совместимость', 'd': 'Прочее', 'e': 'Zombie Horse Egg'})
        snapshot = state.snapshot()
        self.assertEqual((snapshot.translated_strings, snapshot.ok_strings, snapshot.protected_strings,
                          snapshot.cached_strings, snapshot.failed_strings, snapshot.unclassified_strings),
                         (6, 3, 1, 1, 1, 0))
        self.assertEqual((snapshot.successful_strings, snapshot.error_strings, snapshot.rejected_strings), (4, 0, 1))

    def test_stale_translation_memory(self):
        import io
        import zipfile
        from mineai.constants import LANGUAGES
        from mineai.processors.formatkit_pilot import FormatKitJarProcessor

        service = Mock()
        processor = FormatKitJarProcessor(service, Mock(), Mock())
        processor.memory = Mock()
        path = 'assets/demo/lang/en_us.json'
        labels = {'config.jade.plugin_balm.jade': 'Balm', 'c': 'Enable Curios Compat'}
        processor.memory.recall.return_value = {'key:config.jade.plugin_balm.jade': 'Бальзам',
                                                'key:c': 'Включить совместимость с Любопытствами'}
        service.translate_dict.return_value = {'key:config.jade.plugin_balm.jade': 'Balm',
                                                'key:c': 'Включить совместимость с Curios'}
        with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
            archive.writestr(path, json.dumps(labels))
            item = archive.getinfo(path)
            processor._process_lang_entry(archive, None, item, {path: item}, 'ru_ru.json', LANGUAGES['Русский'],
                                          'append', 'resourcepack', Mock(), 'Balm-Neoforge', set())
        service.translate_dict.assert_called_once()
        self.assertEqual(service.translate_dict.call_args.args[0], {'key:' + k: v for k, v in labels.items()})
