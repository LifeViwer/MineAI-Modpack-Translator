import json, tempfile, os, unittest
from pathlib import Path
from unittest.mock import Mock, patch
from mineai.cache import TranslationCache
from mineai.engines.base import EngineCallbacks
from mineai.engines.service import TranslationService
from mineai.engines.kobold import KoboldEngine
from mineai.text_processing import TERMINOLOGY_FIXES

RU={'api':'ru','name':'Russian','regex':'[А-Яа-яЁё]','file':'ru_ru'}

class Integration(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder=Path(tmp.name)
        for name,value in [('en_us','Husk'),('ru_ru','Пробный')]:
            (folder/(name+'.json')).write_text(json.dumps({'entity.minecraft.husk':value}))
        for m in (patch.dict(os.environ,MINEAI_MC_LANG_DIR=tmp.name,MINEAI_MC_LANG_VERSION='vTEST'),patch.dict(TERMINOLOGY_FIXES,{},clear=True)):
            m.start();self.addCleanup(m.stop)
        self.logs=[]
        self.callbacks=EngineCallbacks(lambda:True,lambda:None,lambda msg,color:self.logs.append(msg),lambda *_:None)
        config=Mock(); config.getboolean.return_value=False;config.getint.return_value=1
        self.service=TranslationService('ai',TranslationCache(None),config,ai_batch=1)
        discovery = patch('mineai.engines.service.requests.get')
        self.models = discovery.start().return_value.json
        self.addCleanup(discovery.stop)
        self.models.return_value = {'data': [{'id': 'A'}]}
        self.translate=lambda source: self.service.translate_dict(source,RU,self.callbacks,context='Artifacts')

    @patch.object(KoboldEngine, 'translate_batch')
    def test_model_switch_before_read(self, batch):
        batch.side_effect = [{'a': 'Привет'}, {'a': 'Здравствуйте'}]
        self.translate({'a': 'Hello'})
        self.models.return_value = {'data': [{'id': 'B'}]}
        self.assertEqual(self.translate({'a': 'Hello'}), {'a': 'Здравствуйте'})

    @patch.object(KoboldEngine, 'translate_batch')
    def test_model_switch_during_request(self, batch):
        def switch(*args):
            self.models.return_value = {'data': [{'id': 'B'}]}
            return {'a': 'Привет'}
        batch.side_effect = switch
        with patch.object(self.service.cache, 'set') as write:
            self.translate({'a': 'Hello'})
            write.assert_not_called()

    @patch.object(KoboldEngine, '_request')
    def test_complex_review_rejected(self, request):
        prompts = []
        def answer(prompt, *args, **kwargs):
            prompts.append(prompt)
            return prompt.split('TEXT TO TRANSLATE:')[-1].strip().replace('Pig Egg', 'Яйцо коровы')
        request.side_effect = answer
        with patch('mineai.engines.llm_common.load_prompts', return_value={
                'mods': 'CUSTOM {context}', 'technical': 'KEEP {markers}'}):
            result = self.translate({'a': 'Pig Egg ' + '%s ' * 21})
        self.assertEqual(result['a'], 'Pig Egg ' + '%s ' * 21)
        for required in ('существо: pig', 'pig → Свинья', 'CUSTOM Artifacts', 'KEEP'):
            self.assertIn(required, prompts[-1])

    @patch.object(KoboldEngine, '_request')
    def test_complex_cancel_before_retry(self, request):
        self.callbacks.should_run = lambda: not request.called
        request.return_value = 'bad markers'
        source = {'a': 'Pig Egg ' + '%s ' * 21}
        self.assertEqual(self.translate(source), source)
        self.assertEqual(request.call_count, 1)

    @patch.object(KoboldEngine,'translate_batch')
    def test_egg_drop_rechecks_cache_and_fresh(self, batch):
        source = {'a': 'Husk Egg Drop Chance'}
        good = {'a': 'Вероятность выпадения яйца пробного'}
        batch.side_effect = [{'a': 'Шанс яйца пробного'}, good]
        with patch.object(self.service.cache, 'get', return_value=('Выпадение яйца пробного', False)):
            self.assertEqual(self.translate(source), good)
        self.assertEqual(batch.call_count, 2)
        self.assertEqual(self.translate(source), good)
        self.assertEqual(batch.call_count, 2)

    @patch.object(KoboldEngine,'translate_batch')
    def test_log_cache_and_fresh(self,mock):
        items={'a':'Husk Egg Drop Chance'}
        mock.return_value={'a':'Шанс выпадения яйца пробного'}
        for _ in range(2):
            self.assertEqual(self.translate(items),mock.return_value)
        self.assertEqual(mock.call_count,1)
        self.assertEqual(sum('vTEST' in msg for msg in self.logs),1)
        self.assertEqual(sum('Из кэша' in msg for msg in self.logs), 1)

    @patch.object(KoboldEngine,'translate_batch')
    def test_name_and_ordinary(self,mock):
        mock.return_value={'item.x.artifacts':'Древности'}
        self.assertEqual(self.translate({'name':'Artifacts','item.x.artifacts':'Artifacts'}),{'name':'Artifacts','item.x.artifacts':'Древности'})
        self.assertEqual(set(mock.call_args.args[0]),{'item.x.artifacts'})

    @patch.object(KoboldEngine,'translate_batch')
    def test_extra_structural_marker_rejected(self,mock):
        mock.return_value={'a':'Урон %s'}
        self.assertNotEqual(self.translate({'a':'Damage'}),mock.return_value)
        self.assertTrue(any('форматирование' in msg for msg in self.logs))

    @patch.object(KoboldEngine,'translate_batch')
    def test_across_calls(self,mock):
        mock.return_value={'a':'Изменяют ли звуки урона у игрока'}
        for name in ('Bunny Hoppers','Kitty Slippers'):
            source = {'a': f"Whether the {name} change the player's hurt sounds"}
            self.assertEqual(self.translate(source), source)
        self.assertTrue(any('одинаковый перевод' in msg for msg in self.logs))

    @patch.object(KoboldEngine, 'translate_batch')
    def test_stop_before_preservation_and_separate_contexts(self, batch):
        def stop():
            self.callbacks.should_run = lambda: False

        self.callbacks.wait_if_paused = stop
        self.assertEqual(self.translate({'name': 'Artifacts'}), {})
        batch.assert_not_called()
        self.callbacks.should_run = lambda: True
        self.callbacks.wait_if_paused = lambda: None
        batch.return_value = {'a': 'Изменяют ли звуки урона у игрока'}
        for context, name in [('Artifacts', 'Bunny Hoppers'), ('Other', 'Kitty Slippers')]:
            source = {'a': f"Whether the {name} change the player's hurt sounds"}
            result = self.service.translate_dict(source, RU, self.callbacks, context=context)
            self.assertEqual(result, source)
        self.assertEqual(sum('vTEST' in msg for msg in self.logs), 1)
        self.assertFalse(any('одинаковый перевод' in msg for msg in self.logs))

    @patch.object(KoboldEngine, 'translate_batch')
    def test_format_order(self, batch):
        source = {'a': 'Player %s scored %d'}
        bad = 'Счёт %d у игрока %s'
        batch.return_value = {'a': bad}
        self.assertNotEqual(self.translate(source), batch.return_value)
        batch.return_value = {'a': 'Игрок %s набрал %d'}
        with patch.object(self.service.cache, 'get', return_value=(bad, False)):
            self.assertEqual(self.translate(source), batch.return_value)
        batch.return_value = {'a': 'Счёт %2$d у игрока %1$s'}
        self.assertEqual(self.translate({'a': 'Player %1$s scored %2$d'}), batch.return_value)

    @patch.object(KoboldEngine, 'translate_batch')
    def test_bad_material_retry_only_rejected(self, batch):
        self.service.ai_batch = 5
        source = {'a': 'Netherite Crossbow', 'b': 'Red Apple'}
        batch.side_effect = [{'a': 'Кремовый арбалет', 'b': 'Красное яблоко'},
                             {'a': 'Незеритовый арбалет'}]
        self.assertEqual(self.translate(source), {'a': 'Незеритовый арбалет', 'b': 'Красное яблоко'})
        self.assertEqual(list(batch.call_args.args[0]), ['a'])

    @patch.object(KoboldEngine, 'translate_batch')
    def test_cached_material_rejected(self, batch):
        batch.return_value = {'a': 'Незеритовый арбалет'}
        with patch.object(self.service.cache, 'get', return_value=('Кремовый арбалет', False)):
            self.assertEqual(self.translate({'a': 'Netherite Crossbow'}), batch.return_value)

    @patch.object(KoboldEngine, '_request')
    def test_corrective_prompt(self, request):
        request.side_effect = [json.dumps({'a': 'Яйцо коровы'}), json.dumps({'a': 'Яйцо свиньи'})]
        self.assertEqual(self.translate({'a': 'Pig Egg'}), {'a': 'Яйцо свиньи'})
        prompt = request.call_args.args[0]
        for required in ('существо: pig', 'pig → Свинья', 'Artifacts', 'STRUCTURAL SAFETY'):
            self.assertIn(required, prompt)
        self.assertEqual(request.call_count, 2)

    @patch.object(KoboldEngine, 'translate_batch')
    def test_bypass_including_same_job(self, batch):
        self.service.bypass_cache = True
        self.service.cache = Mock()
        batch.return_value = {'a': 'Яйцо свиньи'}
        for _ in range(2):
            self.assertEqual(self.translate({'a': 'Pig Egg'}), batch.return_value)
        self.assertEqual(batch.call_count, 2)
        self.assertEqual(self.service.cache.mock_calls, [])

    def test_corrupt_bytes_preserved_if_backup_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'cache.json'
            path.write_bytes(b'\xff')
            cache = TranslationCache(str(path))
            with patch('mineai.cache.shutil.copy2', side_effect=OSError):
                cache.load_and_polish()
            cache.set('ru', 'Pig', 'Свинья')
            cache.save()
            self.assertEqual(path.read_bytes(), b'\xff')
