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
        self.service._local_model='unit-model'
        self.translate=lambda source: self.service.translate_dict(source,RU,self.callbacks,context='Artifacts')

    @patch.object(KoboldEngine,'translate_batch')
    def test_log_cache_and_fresh(self,mock):
        items={'a':'Husk Egg Drop Chance'}
        mock.return_value={'a':'Шанс яйца другого'}
        for _ in range(2):
            self.assertEqual(self.translate(items),mock.return_value)
        self.assertEqual(mock.call_count,1)
        self.assertEqual(sum('vTEST' in msg for msg in self.logs),1)
        self.assertEqual(sum('Проверьте термин' in msg for msg in self.logs),2)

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
            self.assertEqual(self.translate({'a':f"Whether the {name} change the player's hurt sounds"}),mock.return_value)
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
            self.assertEqual(result, batch.return_value)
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
