import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from mineai.local_terms import local_terms, matches, selected_hints
from mineai.mod_labels import archive_labels, is_mod_label, tomllib
from mineai.text_processing import TERMINOLOGY_FIXES, mask_protected_fragments
from mineai.translation_quality import Consistency, structural_error, term_conflict, warnings


class LocalTermsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.dict(os.environ, MINEAI_MC_LANG_DIR=temp.name, MINEAI_MC_LANG_VERSION='test-version')
        env.start()
        self.addCleanup(env.stop)
        user = patch.dict(TERMINOLOGY_FIXES, {}, clear=True)
        user.start()
        self.addCleanup(user.stop)

    def write(self, name, data):
        (self.root / (name + '.json')).write_text(json.dumps(data), encoding='utf-8-sig')

    def test_missing_bad_or_ambiguous_pairs_are_not_guesses(self):
        self.assertIn('en_us.json', local_terms().status)
        self.write('en_us', {'item.minecraft.a': 'Husk', 'entity.minecraft.b': 'Husk', 'mod.test': 'Example'})
        self.write('ru_ru', [])
        self.assertIn('ru_ru.json', local_terms().status)
        self.write('ru_ru', {'item.minecraft.a': 'Первый', 'entity.minecraft.b': 'Второй', 'mod.test': 'Пример'})
        self.assertFalse(local_terms().loaded)
        self.assertEqual(local_terms().terms, {})
        with patch.dict(os.environ, MINEAI_MC_LANG_DIR=''):
            self.assertIn('не задан', local_terms().status)

    def test_user_term_wins_even_at_prompt_limit(self):
        TERMINOLOGY_FIXES['Chosen'] = 'Выбранный'
        terms = {'word' + letter: 'Слово' for letter in 'abcdefghijkl'}
        terms.update(local_terms().terms)
        hints = selected_hints(dict(enumerate(terms)), terms)
        self.assertTrue(hints.startswith('chosen → Выбранный'))
        self.assertEqual(hints.count('→'), 12)

    def test_priority_status_version_and_compounds(self):
        self.write('en_us', {'entity.minecraft.a': 'Glow Squid', 'item.minecraft.b': 'Glow Squid Egg'})
        self.write('ru_ru', {'entity.minecraft.a': 'Кальмар', 'item.minecraft.b': 'Яйцо кальмара'})
        first = local_terms()
        self.assertTrue(first.loaded)
        self.assertIn('test-version', first.status)
        self.assertIn(str(self.root), first.status)
        self.assertEqual(list(matches(first.terms, 'Glow Squid Egg Drop Chance')), [('glow squid egg', 'Яйцо кальмара')])
        TERMINOLOGY_FIXES.update({'Glow Squid': 'Спрут', 'Unsafe': 'Игрок\nСтрока'})
        self.assertEqual(local_terms().terms, {'glow squid': 'Спрут'})
        self.assertNotEqual(first.digest, local_terms().digest)
        with patch.dict(os.environ, MINEAI_MC_LANG_VERSION='other'):
            self.assertNotEqual(local_terms().digest, first.digest)


class ModLabelTests(unittest.TestCase):
    def test_context_and_dependency_cues_not_global_identity(self):
        for name in ('Curios', 'Trinkets', 'Accessories', 'Artifacts', 'Balm'):
            self.assertTrue(is_mod_label('name', name, name.lower()))
            self.assertFalse(is_mod_label('name', name, 'other'))
            self.assertFalse(is_mod_label('item.example.description', name, name))
            self.assertNotIn(name, mask_protected_fragments(f'Collect {name} today')[1].values())
            self.assertIn(name, mask_protected_fragments(f'Requires {name}')[1].values())
            self.assertNotIn(name.lower(), mask_protected_fragments(f'Requires {name.lower()}')[1].values())

        self.assertEqual(list(mask_protected_fragments('Requires Curios, Trinkets and Balm')[1].values()),
                         ['Curios', 'Trinkets', 'Balm'])
        self.assertFalse(is_mod_label('description', 'Artifacts', 'Artifacts'))

    def test_archive_metadata_is_scoped(self):
        with zipfile.ZipFile(io.BytesIO(), 'w') as archive:
            archive.writestr('fabric.mod.json', json.dumps({'name': 'My Display', 'depends': {'artifacts': '*'}}))
            archive.writestr('quilt.mod.json', 'not json')
            archive.writestr('META-INF/mods.toml', '[[dependencies.test]]\nmodId="trinkets"\n')
            with archive_labels(archive):
                self.assertTrue(is_mod_label('mod.example', 'My Display', 'unrelated'))
                self.assertTrue(is_mod_label('dependency.name', 'Artifacts', 'unrelated'))
                self.assertEqual(is_mod_label('dependency.name', 'Trinkets', 'unrelated'), tomllib is not None)
                self.assertFalse(is_mod_label('item.example.artifacts', 'Artifacts', 'unrelated'))
            self.assertFalse(is_mod_label('mod.example', 'My Display', 'unrelated'))


class QualityTests(unittest.TestCase):
    def test_conflicts_depend_on_supplied_terms_not_guessed_values(self):
        # Synthetic glossary values exercise the matcher, not canonical game claims.
        for label, bad in [('Blaze Egg', 'Яйцо Blaze'), ('Husk Egg', 'Яйцо хуск'),
                           ('Shulker Egg', 'Яйцо шулера'), ('Stray Egg', 'Сиротинное яйцо'),
                           ('Warden Egg', 'Яйцо хранителя'), ('Netherite Crossbow', 'Кремовый арбалет'),
                           ('Husk Egg Drop Chance', 'Вероятность выпадения яйца скелета-иссушителя'),
                           ('Cyan Dyes', 'Красители'), ('Magenta Dyes', 'Красители'), ('Fish Mounts', 'Рыба')]:
            expected = {label.split()[0].lower(): 'Тестовый'}
            with self.subTest(label=label):
                self.assertIsNotNone(term_conflict(expected, label, bad))
                self.assertIsNone(structural_error(label, bad))
        self.assertIsNone(term_conflict({}, 'Warden Egg', 'Яйцо хранителя'))
        self.assertIsNone(term_conflict({'warden': 'Хранитель'}, 'Warden Egg', 'Яйцо хранителя'))
        self.assertIsNotNone(term_conflict({'husk': 'Хуск'}, 'Husk Egg', 'Яйцо хуск'))
        self.assertIsNone(term_conflict({'glow squid': 'Светящийся спрут'}, 'Glow Squid Egg', 'Яйцо светящегося спрута'))
        self.assertIsNotNone(term_conflict({'cyan dye': 'Бирюзовый краситель'}, 'Cyan Dyes', 'Красители'))

    def test_material_anchors_require_agreement(self):
        terms = {'netherite ingot': 'Тестовый слиток'}
        self.assertIsNone(term_conflict(terms, 'Netherite Crossbow', 'Кремовый арбалет'))
        terms['netherite sword'] = 'Тестовый меч'
        self.assertIn('netherite', term_conflict(terms, 'Netherite Crossbow', 'Кремовый арбалет'))
        self.assertIsNone(term_conflict(terms, 'Netherite Crossbow', 'Тестового арбалета'))
        terms['netherite'] = 'Кремовый'
        self.assertIsNone(term_conflict(terms, 'Netherite Crossbow', 'Кремовый арбалет'))

    def test_structure_is_distinct_from_advisory_loss(self):
        self.assertEqual(len(list(warnings('Damage 20% example:key', 'Урон'))), 2)
        self.assertFalse(list(warnings('Damage 2.5% RF/t', 'Урон 2,5% RF/t')))
        self.assertIsNone(structural_error('Damage 20% example:key', 'Урон'))
        for token in ('[#7#]', '%1$s', '§f', '{value}', '\\n'):
            self.assertTrue(structural_error('Damage', 'Урон ' + token))
            self.assertTrue(structural_error('Damage ' + token, 'Урон'))
        self.assertIsNone(structural_error('%s: {count}', '{count}: %s'))

    def test_name_loss_and_duplicate_meaning(self):
        checks = Consistency()
        for name in ('Bunny Hoppers', 'Kitty Slippers'):
            source = f"Whether the {name} change the player's hurt sounds"
            translated = 'Изменяют ли звуки урона у игрока'
            self.assertIn(name, str(list(warnings(source, translated))))
            self.assertEqual(bool(checks.observe('scope', source, translated)), name == 'Kitty Slippers')

    def test_consistency_is_advisory_and_isolated(self):
        scope = ('model', 'mod', 'ru', 'fresh')
        for label in ('Glow Squid', 'Sniffer', 'Armadillo', 'Piglin Brute', 'Charm of Sinking'):
            checks = Consistency()
            self.assertIsNone(checks.observe(scope, label, 'Пример'))
            self.assertTrue(checks.observe(scope, label, 'Синоним'))
            self.assertIsNone(Consistency().observe(scope, label, 'Синоним'))
            for i in range(len(scope)):
                other = (*scope[:i], 'other', *scope[i+1:])
                self.assertIsNone(checks.observe(other, label, 'Синоним'))
            self.assertTrue(checks.observe(scope, label + ' Chance', 'Шанс ошибки'))
