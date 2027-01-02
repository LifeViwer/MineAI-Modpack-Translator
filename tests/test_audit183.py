import json
import unittest
from functools import partial
from unittest.mock import Mock, patch

from mineai.engines.base import EngineCallbacks
from mineai.engines.service import TranslationService
from mineai.formatkit_bridge import build_locale_output, plan_locale_work, validate_locale_candidate
from mineai.translation_quality import semantic_review


KEY = 'key:help'


def plan(source):
    return plan_locale_work('assets/test/lang/en_us.json', json.dumps({'help': source}),
                            'ru_ru', None, 'force')


class Audit183(unittest.TestCase):
    def test_transition_after_literal_argument(self):
        work = plan('Try /team join in to play.')
        for args in (' join in', ' join', ' join blue', ' join in Steve'):
            text = 'Введите [#0#]' + args + ' для игры.'
            good = args == ' join in'
            self.assertEqual(validate_locale_candidate(work, 'key:help', text)[0], good)
            self.assertEqual(json.loads(build_locale_output(work, {'key:help': text}))['help'],
                             'Введите /team join in для игры.' if good else 'Try /team join in to play.')

    def test_commands(self):
        quotes = [('', ''), ("'", "'"), ('"', '"'), ('«', '»')]
        for command in ('/team join blue', '/team join in', '/execute if entity Steve run say hello',
                        '/omegamute listen all'):
            root, args = command.split(' ', 1)
            for left, right in quotes:
                source = f'Try {left}{command}{right}.'
                work = plan(source)
                for opening, closing in quotes:
                    for value in (args, args + ' Steve', args + ' in', args.rsplit(' ', 1)[0],
                                  args.split(' ', 1)[1], 'x' + args, args + 'x', ''):
                        candidate = f'Введите {opening}[#0#] {value}{closing} для справки.'
                        with self.subTest(source=source, candidate=candidate):
                            valid = validate_locale_candidate(work, KEY, candidate)[0]
                            output = json.loads(build_locale_output(work, {KEY: candidate}))['help']
                            expected = candidate.replace('[#0#]', root) if args == value else source
                            self.assertEqual((valid, output), (args == value, expected))

    def test_execute_chain(self):
        source = 'Try /execute as Steve if entity Alex run say hello.'
        work = plan(source)
        for suffix in ('', ' if entity Alex run say hello'):
            text = 'Введите [#0#] as Steve' + suffix + '.'
            self.assertEqual(validate_locale_candidate(work, KEY, text)[0], bool(suffix))
            self.assertEqual(json.loads(build_locale_output(work, {KEY: text}))['help'],
                             text.replace('[#0#]', '/execute') if suffix else source)

    def test_prose(self):
        for source, candidate in (
                ('Try /team join blue to play.', 'Введите [#0#] join blue для игры.'),
                ('Try /team join blue if needed.', 'Введите [#0#] join blue if needed.'),
                ('Try /other for details.', 'Введите [#0#] для справки.'),
                ('/omegamute shows help.', '[#0#] показывает справку.')):
            work = plan(source)
            self.assertTrue(validate_locale_candidate(work, KEY, candidate)[0])
            self.assertNotEqual(json.loads(build_locale_output(work, {KEY: candidate}))['help'], source)

    def test_command_suffix(self):
        for source, text, valid in (
                ("Try '/team join blue'.", 'Введите [#0#] join blue in Steve.', False),
                ('Try /execute as Steve.', 'Введите [#0#] as Steve if entity Steve.', False),
                ('Try /execute if entity Steve run say hello to test.',
                 'Введите [#0#] if entity Steve run say hello для проверки.', True)):
            with self.subTest(source=source):
                work = plan(source)
                root = '/team' if '/team' in source else '/execute'
                output = json.loads(build_locale_output(work, {KEY: text}))['help']
                self.assertEqual((validate_locale_candidate(work, KEY, text)[0], output),
                                 (valid, text.replace('[#0#]', root) if valid else source))

    def test_invalid_cached_command(self):
        for extra in ('Steve', 'in Steve'):
            with self.subTest(extra=extra):
                self.check_cached_command(extra)

    def check_cached_command(self, extra):
        work = plan("Try '/team join blue'.")
        cache, config, engine = Mock(), Mock(), Mock()
        cache.get.return_value = (f'Введите [#0#] join blue {extra}.', False)
        config.getint.return_value = 10
        config.getboolean.return_value = False
        service = TranslationService('ai', cache, config)
        target = dict(api='ru', name='Russian', regex='[А-Яа-яЁё]', file='ru_ru')
        good = 'Введите [#0#] join blue.'
        engine.translate_batch.return_value = {KEY: good}
        with patch.object(service, '_build_engine', return_value=engine):
            result = service.translate_dict({KEY: work.units_by_id[KEY].text}, target,
                                            EngineCallbacks(lambda: True, Mock(), Mock(), Mock(), Mock()),
                                            candidate_validator=partial(validate_locale_candidate, work))
        cache.get.assert_called_once()
        engine.translate_batch.assert_called_once()
        self.assertEqual(json.loads(build_locale_output(work, result))['help'], 'Введите /team join blue.')

    def test_instrumental(self):
        for label, term, good, bad in (
                ('Brick Wall', 'Кирпичная ограда', 'кирпичною оградою', 'кирпичною ограду'),
                ('Skeleton Horse', 'Лошадь-скелет', 'лошадями-скелетами', 'лошадями-скелетом')):
            with self.subTest(label=label):
                self.assertFalse(semantic_review(label, good, {label.casefold(): term}))
                self.assertTrue(semantic_review(label, bad, {label.casefold(): term}))
