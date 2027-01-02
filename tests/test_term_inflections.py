import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mineai.engines.glossary import hints
from mineai.local_terms import local_terms, matches
from mineai.translation_quality import semantic_review, term_conflict


class TermInflections(unittest.TestCase):
    def test_compound_slots(self):
        terms = {'skeleton horse': 'Лошадь-скелет'}
        for form in ('лошади-скелета', 'лошадей-скелетов'):
            self.assertFalse(term_conflict(terms, 'Skeleton Horse Egg', 'Яйцо ' + form), form)
        for form in ('лошади-скелетов', 'лошадью-скелета', 'лошадей-скелетами'):
            self.assertTrue(term_conflict(terms, 'Skeleton Horse Egg', 'Яйцо ' + form), form)

    def test_inflected_components(self):
        for source, terms, good, bad in [
            ('Donkey Egg', {'donkey': 'Осёл'}, 'Яйцо осла', 'Яйцо ослабления'),
            ('Cauldron Heat', {'cauldron': 'Котёл'}, 'Тепло котла', 'Тепло котлеты'),
            ('Add Potion Cauldron', {'cauldron': 'Котёл', 'potion': 'Зелье'},
             'Добавить в котле для зелий', 'Добавить в котле для зелени'),
            ('Corner Red Brick Wall', {'brick wall': 'Кирпичная ограда'},
             'Угол красной кирпичной ограды', 'Красная кирпичная стена'),
        ]:
            with self.subTest(source=source):
                self.assertIsNone(term_conflict(terms, source, good))
                self.assertIsNotNone(term_conflict(terms, source, bad))

    def test_wall_compound_keeps_known_modifiers_and_material(self):
        terms = {'corner': 'Угловой', 'red': 'Красный', 'brick': 'Кирпич',
                 'wall': 'Стена', 'brick wall': 'Кирпичная ограда'}
        source = 'Corner Red Brick Wall'
        self.assertEqual(list(matches(terms, source)),
                         [('corner', 'Угловой'), ('red', 'Красный'), ('brick wall', 'Кирпичная ограда')])
        self.assertIsNone(term_conflict(terms, source, 'Угловая красная кирпичная ограда'))
        for answer in ('Красная кирпичная ограда', 'Угловая синяя кирпичная ограда',
                       'Угловая красная ограда', 'Угловая красная кирпичная стена',
                       'Угловая красная кирпичная ограды', 'Угловая красная плитка из кирпича'):
            self.assertIsNotNone(term_conflict(terms, source, answer), answer)

    def test_whole_words_and_agreement(self):
        for answer in ('кирпичной оградки', 'кирпичной ограждения', 'кирпичной стенки', 'ограды'):
            self.assertIsNotNone(term_conflict({'brick wall': 'Кирпичная ограда'}, 'Blue Brick Wall', answer))
        terms = {'piglin brute': 'Брутальный пиглин'}
        self.assertIsNone(term_conflict(terms, 'Piglin Brute Egg', 'Яйцо брутального пиглина'))
        self.assertIsNotNone(term_conflict(terms, 'Piglin Brute Egg', 'Яйцо брутального пиглинов'))
        self.assertIsNone(term_conflict({'cauldron': 'Котёл'}, 'Cauldron Heat', 'Тепло в котле'))
        self.assertIsNone(term_conflict({'skeleton horse': 'Лошадь-скелет'},
                                        'Skeleton Horse Egg', 'Яйцо лошади-скелета'))

    def test_egg_components_and_agreement(self):
        for entity, expected, good, bad in [
            ('Skeleton Horse', 'Лошадь-скелет', 'лошади-скелета', 'лошади-скелетона'),
            ('Zombie Horse', 'Лошадь-зомби', 'лошади-зомби', 'лошади'),
            ('Wither Skeleton', 'Визер-скелет', 'визер-скелета', 'скелета'),
            ('Piglin Brute', 'Брутальный пиглин', 'брутального пигли́на', 'брутального пиглинов'),
            ('Zombified Piglin', 'Зомбифицированный пиглин', 'зомбифицированного пиглина', 'пиглина'),
            ('Elder Guardian', 'Древний страж', 'древнего стража', 'древнего стражника'),
        ]:
            source = entity + ' Egg Drop Chance'
            terms = {word.lower(): 'Другой' for word in entity.split()}
            terms[entity.lower()] = expected
            with self.subTest(entity=entity):
                self.assertEqual(list(matches(terms, source)), [(entity.lower(), expected)])
                for ending, valid in [(good, True), (bad, False)]:
                    answer = 'Шанс выпадения яйца ' + ending
                    self.assertEqual(term_conflict(terms, source, answer) is None, valid)
                    self.assertEqual(semantic_review(source, answer, terms) is None, valid)

    @patch.dict('os.environ', {'MINEAI_MC_LANG_VERSION': ''})
    def test_prompt_uses_only_relevant_unambiguous_pairs_and_user_priority(self):
        with TemporaryDirectory() as folder:
            for locale, values in [('en_us', ['Donkey', 'Creaking', 'Creaking', 'Horse']),
                                   ('ru_ru', ['Осёл', 'Первый', 'Второй', 'Лошадь']),
                                   ('de_de', ['Esel', 'A', 'B', 'Pferd'])]:
                data = {'entity.minecraft.' + str(i): v for i, v in enumerate(values)}
                Path(folder, locale + '.json').write_text(json.dumps(data), encoding='utf8')
            with patch.dict('mineai.local_terms.TERMINOLOGY_FIXES', {'Donkey': 'Ишак'}, clear=True):
                source = local_terms(folder, '1.21.1')
                prompt = hints({'key': 'Donkey Egg', 'other': 'Creaking Egg'}, source=source)
                self.assertIn('donkey → Ишак', prompt)
                self.assertNotIn('Осёл', prompt)
                self.assertNotIn('horse', prompt)
                self.assertNotIn('creaking', prompt)
                self.assertIsNotNone(term_conflict(source.terms, 'Donkey Egg', 'Яйцо осла'))
                self.assertEqual(local_terms(folder, '1.21.1', 'de_de').terms['donkey'], 'Esel')
