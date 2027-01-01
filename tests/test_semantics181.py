import unittest

from mineai.mod_labels import is_mod_label
from mineai.text_processing import mask_protected_fragments
from mineai import translation_quality as quality


class Semantics(unittest.TestCase):
    def test_indexed_precision(self):
        masked, mapping = mask_protected_fragments('Price %1$.2f')
        self.assertNotIn('%', masked)
        self.assertIn('%1$.2f', mapping.values())

    def test_review(self):
        for source, output in [
            ('Blaze Egg', 'Яйцо'), ('Bogged Egg', 'Яйцо кадавра'),
            ('Husk Egg', 'Яйцо кадавра и ифрита'), ('Magma Cube Egg', 'Яйцо куба'),
            ('Netherite Crossbow', 'Кремовый арбалет'), ('Diamond Sword', 'Железный меч'),
            ('Husk Egg Drop Chance', 'Шанс выпадения яйца скелета'),
            ('Blaze Egg', 'Яйцо ифрита и скелета'), ('Iron Sword', 'Железный топор'),
        ]:
            with self.subTest(source=source, output=output):
                self.assertTrue(quality.semantic_review(source, output))

    def test_egg_drop_chance(self):
        source = 'Husk Egg Drop Chance'
        for text in ('Яйцо кадавра', 'Шанс яйца кадавра', 'Выпадение яйца кадавра'):
            with self.subTest(text=text):
                self.assertTrue(quality.semantic_review(source, text))
        for text in ('Шанс выпадения яйца кадавра', 'Вероятность дропа яиц кадавра',
                     'С какой вероятностью выпадет яйцо кадавра'):
            with self.subTest(text=text):
                self.assertFalse(quality.semantic_review(source, text))

    def test_variants(self):
        for source, output in [
            ('Blaze Egg', 'Яйцо призыва ифрита'), ('Bogged Egg', 'Яйцо болотника'),
            ('Husk Egg', 'Яйцо кадавра'), ('Magma Cube Egg', 'Яйцо лавового куба'),
            ('Netherite Crossbow', 'Незеритового арбалета'), ('Iron Sword', 'Меч из железа'),
            ('Iron your shirt', 'Погладьте рубашку'),
        ]:
            with self.subTest(source=source):
                self.assertIsNone(quality.semantic_review(source, output))

    def test_local_evidence(self):
        terms = {'moon bird': 'Лунная птица'}
        self.assertFalse(quality.semantic_review('Blaze Egg', 'Яйцо всполоха', {'blaze': 'Ифрит'}))
        self.assertFalse(quality.semantic_review('Blaze Egg', 'Яйцо огневика', {'blaze': 'Огневик'}))
        self.assertTrue(quality.semantic_review('Moon Bird Egg', 'Яйцо ифрита', terms))
        self.assertFalse(quality.semantic_review('Moon Bird Egg', 'Яйцо лунной птицы', terms))
        self.assertTrue(quality.semantic_review('Whether the Moon Bird sings', 'Будет ли петь', terms))
        self.assertTrue(quality.semantic_review('Husk Egg', 'Яйцо кадавра и зомби'))
        self.assertFalse(quality.semantic_review('Husk Egg', 'Яйцо пустынного зомби'))

    def test_description_identity(self):
        checks = quality.Consistency()
        for name, good in [('Bunny Hoppers', 'кроличьи прыгуны'), ('Kitty Slippers', 'кошачьи тапочки')]:
            source = f"Whether the {name} change the player's hurt sounds"
            generic = 'Определяет, будут ли изменены звуки при получении игроком урона'
            self.assertTrue(quality.semantic_review(source, generic))
            self.assertEqual(bool(checks.observe('job', source, generic)), name == 'Kitty Slippers')
            self.assertFalse(quality.semantic_review(source, f'Меняют ли {good} звуки урона игрока'))
            self.assertTrue(quality.semantic_review(source, 'Меняют ли кроличьи прыгуны и кошачьи тапочки звуки урона'))

    def test_labels(self):
        for name in ('Curios', 'Trinkets', 'Accessories', 'Artifacts', 'FastTransferLib', 'QuarryPlus', 'RebornCore', 'Balm'):
            with self.subTest(name=name):
                self.assertTrue(is_mod_label('mod.name', name, ''))
                self.assertTrue(is_mod_label('name', name, ''))
                self.assertFalse(is_mod_label('item.example.name', name, ''))
                self.assertEqual(list(mask_protected_fragments('Open ' + name)[1].values()), [name])
        for cue in ('Open', 'Requires'):
            text = cue + ' Curios, Trinkets, Accessories and Artifacts. Compatible with Curios. Integration with Accessories.'
            self.assertEqual(list(mask_protected_fragments(text)[1].values()),
                             ['Curios', 'Trinkets', 'Accessories', 'Artifacts', 'Curios', 'Accessories'])
        self.assertFalse(mask_protected_fragments('Collect Artifacts and apply Balm')[1])
