import json
import unittest

from mineai.engines.llm_common import parse_llm_json_response
from mineai.engines.llm_v2 import marker_validation_error
from mineai.formatkit_bridge import build_locale_output, plan_locale_work, validate_locale_candidate
from mineai.text_processing import mask_protected_fragments
from mineai.translation_quality import structural_error


class Backend183(unittest.TestCase):
    def test_punctuation_not_image(self):
        self.assertIsNone(structural_error('Build! [#1#][#0#]', 'Строй![#1#][#0#]'))
        for image in ('![icon](path)', '![#1#](path)', '![#1#][ref]', '![icon]'):
            self.assertTrue(structural_error(image, image[1:]), image)

    def test_command(self):
        work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': "Try '/omegamute listen all'"}),
                                'ru_ru', None, 'force')
        good = "Попробуйте '[#0#] listen all'"
        bad = good.replace('listen all', 'слушать всё')
        self.assertTrue(validate_locale_candidate(work, 'key:help', good)[0])
        self.assertFalse(validate_locale_candidate(work, 'key:help', bad)[0])
        self.assertNotIn('слушать', build_locale_output(work, {'key:help': bad}))
        self.assertIn('/omegamute listen all', build_locale_output(work, {'key:help': good}))

    def test_command_delimiters(self):
        for left, right in [('', ''), ('"', '"'), ('«', '»'), ('“', '”')]:
            with self.subTest(left=left):
                source = f'Try {left}/omegamute listen all{right}.'
                work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                                        'ru_ru', None, 'force')
                good = f'Введите {left}[#0#] listen all{right}.'
                self.assertTrue(validate_locale_candidate(work, 'key:help', good)[0])
                self.assertIn('/omegamute listen all', build_locale_output(work, {'key:help': good}))
                for bad in (good.replace('listen all', 'слушать всё'), good.replace('all', 'allies')):
                    self.assertFalse(validate_locale_candidate(work, 'key:help', bad)[0])
                    self.assertEqual(json.loads(build_locale_output(work, {'key:help': bad}))['help'], source)

    def test_quoted_command_extra_argument(self):
        for source in ("Try '/team join blue'", 'Try /team join blue.'):
            work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                                    'ru_ru', None, 'force')
            for good in ('Введите «[#0#] join blue»', 'Введите [#0#] join blue'):
                self.assertTrue(validate_locale_candidate(work, 'key:help', good)[0])
            bad = 'Введите «[#0#] join blue Steve»'
            self.assertFalse(validate_locale_candidate(work, 'key:help', bad)[0])
            self.assertEqual(json.loads(build_locale_output(work, {'key:help': bad}))['help'], source)

    def test_command_quote_padding(self):
        for source in ('Try /team join blue.', "Try '/team join blue'", "Try ' /team join blue\t '"):
            work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                                    'ru_ru', None, 'force')
            for good in ('Введите « [#0#] join blue »', 'Введите «\t[#0#] join blue»',
                         'Введите «[#0#] join blue\t»', 'Введите «\u00a0[#0#] join blue\u00a0»',
                         'Введите «\u202f[#0#] join blue\u202f»'):
                for extra in (' Steve', ''):
                    target = good.replace('blue', 'blue' + extra)
                    with self.subTest(source=source, target=target):
                        output = json.loads(build_locale_output(work, {'key:help': target}))['help']
                        expected = source if extra else target.replace('[#0#]', '/team')
                        self.assertEqual((validate_locale_candidate(work, 'key:help', target)[0], output),
                                         (not extra, expected))

    def test_other_command_arguments(self):
        for root, args, suffix in (('/other', 'listen all', ''), ('/omegamute', 'listen allies', ''),
                                   ('/team', 'join red-team', ' to play.'), ('/warp', 'home', '!'),
                                   ('/toggle', 'on', '')):
            with self.subTest(root=root):
                source = f'Try {root} {args}{suffix}'
                work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                                        'ru_ru', None, 'force')
                good = f'Введите [#0#] {args} для справки'
                self.assertTrue(validate_locale_candidate(work, 'key:help', good)[0])
                self.assertIn(f'{root} {args} для справки', build_locale_output(work, {'key:help': good}))
                for bad in ('Введите [#0#] для справки', good.replace(args, args + 'x')):
                    self.assertFalse(validate_locale_candidate(work, 'key:help', bad)[0])
                    self.assertEqual(json.loads(build_locale_output(work, {'key:help': bad}))['help'], source)

    def test_command_prose(self):
        for source in ('/omegamute shows help', 'Try /omegamute shows help', 'Use /other for details'):
            work = plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                                    'ru_ru', None, 'force')
            good = 'Введите [#0#] для справки'
            self.assertTrue(validate_locale_candidate(work, 'key:help', good)[0], source)
            self.assertIn('для справки', build_locale_output(work, {'key:help': good}))

    def test_compat(self):
        text = '(Trinkets only, currently not compatible with Curios or Accessories)'
        self.assertEqual(list(mask_protected_fragments(text)[1].values()), ['Trinkets', 'Curios', 'Accessories'])
        for ordinary in ('Trinkets only', 'Create new Trinkets', 'Equip Trinkets', 'Create a recipe'):
            self.assertFalse(mask_protected_fragments(ordinary)[1])

    def test_marker_json_mutations(self):
        original = '[#1#] [#0#]'
        for bad in ('[#1#]', '[#0#] [#1#]', '[#1#] #0#', original + ' #2#', original + '[#0#]', '[#1#][#2#]'):
            self.assertTrue(marker_validation_error(bad, original), bad)
        self.assertIsNone(marker_validation_error(original, original))
        self.assertEqual(parse_llm_json_response('{"k":"A","k":"B","z":"C"}'), {'k': None, 'z': 'C'})
        with self.assertRaises((ValueError, TypeError)):
            parse_llm_json_response('[1,2]')

    def test_metadata_not_action(self):
        import io
        import zipfile
        from mineai.mod_labels import archive_labels, is_mod_label
        with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
            archive.writestr('fabric.mod.json', json.dumps({'id': 'create', 'depends': {'trinkets': '*'}}))
            with archive_labels(archive):
                self.assertTrue(is_mod_label('key:dependency.name', 'Trinkets', 'Create'))
                self.assertTrue(is_mod_label('key:mod.create.name', 'Create', 'Create'))
                self.assertFalse(is_mod_label('key:button', 'Create', 'Create'))
                self.assertFalse(is_mod_label('key:item.example.trinkets', 'Trinkets', 'Create'))
        self.assertFalse(is_mod_label('key:dependency.name', 'Trinkets', 'Create'))

    def test_revalidate_unmasked_results(self):
        from mineai.engines.service import EngineItem, _validate_candidate
        source = 'Test [#1#] [#0#]'
        item = EngineItem('k', source, source, {})
        for bad in ('Тест [#0#] [#1#]', 'Тест [#1#] [#0#] #2#'):
            with self.subTest(bad=bad):
                self.assertFalse(_validate_candidate(item, bad, {'api': 'ru', 'regex': '[а-я]'})[0])
