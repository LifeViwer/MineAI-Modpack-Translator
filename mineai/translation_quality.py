"""Deterministic checks. Only structural differences can invalidate a result."""
from collections import Counter
import re

from mineai.local_terms import matches
from mineai.text_processing import FORMAT_PATTERN, PLACEHOLDER_PATTERN

_NUMBER = re.compile(r'(?<!\w)[+-]?\d+(?:[.,]\d+)?%?')
_TECH = re.compile(r'(?<!\w)(?:[a-z0-9_.-]+:[a-z0-9_./-]+|[A-Z]{2,6}(?:/t)?|mB|kW|MHz)(?!\w)')
_NAME = re.compile(r'\b(?:the|a|an) ((?:[A-Z][a-z]+ ){1,4}[A-Z][a-z]+)\b')


def structural_error(source, translated):
    if translated.count('→') > source.count('→'):
        return 'не копируйте словарную пару со стрелкой; верните только перевод'
    if Counter(PLACEHOLDER_PATTERN.findall(source)) != Counter(PLACEHOLDER_PATTERN.findall(translated)):
        return 'изменены маркеры [#N#]'
    before = FORMAT_PATTERN.findall(source)
    after = FORMAT_PATTERN.findall(translated)
    # Explicit indices travel with the argument; %% and %n consume none.
    def implicit(tokens):
        return [t for t in tokens if t.startswith('%') and '$' not in t and not t.endswith(('%', 'n'))]

    if Counter(before) != Counter(after) or implicit(before) != implicit(after):
        return 'изменены управляющие коды или форматирование'
    return None


def _words(text):
    text = text.casefold().replace('ё', 'е')
    if '\u0301' in text:
        text = re.sub('(?<=[аеёиоуыэюя])\u0301', '', text)
    return re.findall('[а-яa-z]+', text)


# Whole tokens for nouns whose short prefixes lose or conflate meanings.
# Only applied to supplied Russian terms; never infer a translation from English.
_NOUN_FORMS = {
    'осел': 'осел осла ослу ослом осле ослы ослов ослам ослами ослах',
    'котел': 'котел котла котлу котлом котле котлы котлов котлам котлами котлах',
    'зелье': 'зелье зелья зелью зельем зелий зельям зельями зельях',
    # Parallel singular/plural slots for compounds, including animate accusative.
    'лошадь': 'лошадь лошади лошади лошадь лошадью лошади лошади лошадей лошадям лошадей лошадьми лошадях',
    'скелет': 'скелет скелета скелету скелета скелетом скелете скелеты скелетов скелетам скелетов скелетами скелетах',
    'зомби': 'зомби',
    'визер': 'визер визера визеру визера визером визере визеры визеров визерам визеров визерами визерах',
}

# Parallel case slots (singular then plural); animate accusative = genitive.
_AGREEMENT = {
    'пиглин': 'пиглин пиглина пиглину пиглином пиглине пиглины пиглинов пиглинам пиглинами пиглинах',
    'страж': 'страж стража стражу стражем страже стражи стражей стражам стражами стражах',
    'ограда': 'ограда ограды ограде ограду оградой ограды оград оградам оградами оградах',
}
_ADJECTIVES = {
    'ый': 'ый ого ому ым ом ые ых ым ыми ых',
    'ий': 'ий его ему им ем ие их им ими их',
    'ая': 'ая ой ой ую ой ые ых ым ыми ых',
}


def _present(expected, actual):
    words = _words(expected)
    if words in (['лошадь', 'скелет'], ['визер', 'скелет']):
        first, second = (_NOUN_FORMS[word].split() for word in words)
        # Визер can remain invariant as a prefix; зомби is invariant throughout.
        if words[0] == 'визер' and 'визер' in actual:
            return any(form in actual for form in second)
        if words[0] == 'лошадь' and 'лошадями' in actual and 'скелетами' in actual:
            return True
        return any(a in actual and b in actual for a, b in zip(first, second))
    if len(words) == 2 and words[1] in _AGREEMENT:
        adj, noun = words
        endings = _ADJECTIVES.get(adj[-2:])
        if endings and (adj.endswith('ая') == noun.endswith('а')) and not adj.endswith(('кий', 'гий', 'хий')):
            # Long feminine instrumental endings are interchangeable only in this case.
            if (noun == 'ограда' and {adj[:-2] + 'ой', adj[:-2] + 'ою'}.intersection(actual)
                    and {'оградой', 'оградою'}.intersection(actual)):
                return True
            return any(adj[:-2] + ending in actual and form in actual
                       for ending, form in zip(endings.split(), _AGREEMENT[noun].split()))
    for word in words:
        forms = _NOUN_FORMS.get(word) or _AGREEMENT.get(word)
        if forms:
            if not any(form in actual for form in forms.split()):
                return False
            continue
        # Keep the existing heuristic for unknown vocabulary.
        stem = re.sub(r'(ый|ий|ой|ая|ое|[аьяо])$', '', word)[:4]
        if len(stem) >= 3 and not any(w.startswith(stem) for w in actual):
            return False
    return True


def term_conflict(terms, source, translated):
    actual = _words(translated)
    label = source.strip().casefold()
    if re.search(r'\b[A-Z][a-z]+ Egg\b', source) and re.search(r'[a-zA-Z]{3,}', translated):
        return 'проверьте название существа'
    # Do not infer a canonical material name. Require agreement in two local labels.
    material, _, rest = label.partition(' ')
    if rest and label not in terms and material not in terms:
        ingot = terms.get(material + ' ingot')
        sword = terms.get(material + ' sword')
        if ingot and sword:
            evidence = set(_words(ingot)) & set(_words(sword))
            if any(len(word) >= 5 and not _present(word, actual) for word in evidence):
                return f'{material} ({ingot}; {sword})'
    is_label = (source.istitle() or source.isupper()) and not PLACEHOLDER_PATTERN.search(source)
    for term, expected in matches(terms, source):
        if not is_label and term != label and term + ' egg' not in label and ' ' not in term:
            continue
        if term.endswith(' egg') and term[:-4] in terms:
            literal = 'яйцо ' + terms[term[:-4]].casefold()
            if literal in translated.casefold() and expected.casefold() != literal:
                return expected
        if term != 'egg' and term + ' egg' in label:
            if re.search(r'\bяйц[аоуе] ' + re.escape(expected.casefold()) + r'\b', translated.casefold()):
                return expected
        if not _present(expected, actual):
            return expected
    return None


def warnings(source, translated):
    plain = [FORMAT_PATTERN.sub(' ', PLACEHOLDER_PATTERN.sub(' ', s)) for s in (source, translated)]
    numbers = [Counter(_NUMBER.findall(text.replace(',', '.'))) for text in plain]
    if numbers[0] != numbers[1]:
        yield 'изменены числа или проценты'
    if Counter(_TECH.findall(plain[0])) - Counter(_TECH.findall(plain[1])):
        yield 'возможно, утрачен технический идентификатор'
    name = _NAME.search(source)
    if name and len(_words(translated)) <= len(_words(source)) - len(_words(name[1])) - 2:
        yield f'возможно, пропущено название {name[1]}'



class Consistency:
    """One instance per job; observations never become prompt, cache or TM entries."""
    def __init__(self):
        self.labels = {}
        self.outputs = {}

    def observe(self, scope, source, translated):
        label = ' '.join(source.casefold().split())
        output = ' '.join(translated.casefold().split())
        if not label or not output or len(label) > 256 or len(output) > 256:
            return None
        previous = self.outputs.setdefault((scope, output), label)
        if previous != label:
            return f'одинаковый перевод для разных строк: {previous}'
        if len(label.split()) <= 6:
            first = self.labels.setdefault((scope, label), translated)
            if ' '.join(first.casefold().split()) != output:
                return f'другой вариант перевода: {first}'
        parts = label.split()
        for start in range(len(parts)):
            for end in range(start + 1, min(len(parts), start + 6) + 1):
                term = ' '.join(parts[start:end])
                if len(term) < 5:
                    continue
                previous = self.labels.get((scope, term))
                if previous and term != label and not _present(previous, _words(output)):
                    return f'ранее {term} → {previous}'
        return None


# Review evidence only, never injected into prompts or applied as corrections.
# Each concept can have alternative stems, including multiword forms.
_ENTITIES = {
    'blaze': ('ифрит', 'всполох', 'блейз'), 'bogged': ('болотник', 'заболочен', 'болотн скелет'),
    'husk': ('кадавр', 'пустынн зомби'), 'magma cube': ('лавов куб', 'магм куб', 'лавов слиз', 'магм слиз'),
    'skeleton': ('скелет',), 'zombie': ('зомби',), 'creeper': ('крипер',),
    'spider': ('паук',), 'warden': ('хранител', 'надзирател'), 'stray': ('зимогор',),
    'shulker': ('шалкер',), 'pig': ('свин',), 'cow': ('коров',), 'horse': ('лошад',),
}
_MATERIALS = {
    'iron': ('желез',), 'gold': ('золот',), 'diamond': ('алмаз',),
    'netherite': ('незерит',),
    'stone': ('камен',), 'wood': ('дерев',), 'copper': ('медн', 'медь'),
}
_ITEMS = {
    'crossbow': ('арбалет',), 'sword': ('меч',), 'axe': ('топор',), 'pickaxe': ('кирк',),
    'bow': ('лук',), 'helmet': ('шлем',), 'ingot': ('слит',), 'shovel': ('лопат',),
    'chestplate': ('нагрудник',), 'boots': ('ботин', 'сапог'), 'shield': ('щит',),
}
_NAME_PARTS = {
    'bunny': ('кролич', 'кролик', 'заяч', 'зайч'), 'kitty': ('кошач', 'кошк', 'котен', 'котят', 'котик'),
    'hoppers': ('прыгун', 'прыжк', 'прыгал', 'прыгающ'), 'slippers': ('тапоч', 'тапк', 'туфл'),
    'boots': _ITEMS['boots'], 'ring': ('кольц',), 'charm': ('амулет', 'талисман'),
}


def _concepts(words, vocabulary):
    return {term for term, variants in vocabulary.items()
            if any(all(any(word.startswith(stem) for word in words) for stem in variant.split())
                   for variant in variants)}


def semantic_review(source, translated, terms=None):
    """Return a Russian review reason or None; call on unmasked EN→RU pairs only."""
    actual = _words(translated)
    label = ' '.join(_words(source))
    terms = terms or {}
    if re.search(r'\beggs? drop chances?\b', label):
        if not any(w.startswith(('выпад', 'выпас', 'выпал', 'дроп')) for w in actual):
            return 'возможно, пропущено выпадение яйца'
        if not any(w.startswith(('шанс', 'вероятност', 'процент')) for w in actual):
            return 'возможно, пропущена вероятность выпадения яйца'
    if label in terms and _words(terms[label]) == actual:
        return None
    names = [m[1] for m in _NAME.finditer(source)]
    if len(label.split()) > 1 and set(label.split()) <= _NAME_PARTS.keys():
        names.append(source)
    for name in names:
        parts = set(_words(name))
        expected = parts & _NAME_PARTS.keys()
        known = terms.get(name.casefold())
        if known and not _present(known, actual):
            return f'проверьте название {name}'
        if expected and not known:
            found = _concepts(actual, _NAME_PARTS) | (set(actual) & _NAME_PARTS.keys())
            # Conventional Russian localization of Bunny Hoppers as bunny boots.
            if expected == {'bunny', 'hoppers'} and found == {'bunny', 'boots'}:
                continue
            if found != expected:
                return f'проверьте состав названия {name}'
    egg = re.search(r'\b(?:spawn )?eggs?\b', label)
    if egg:
        prefix = label[:egg.start()].strip()
        if prefix:
            if not any(w.startswith(('яйц', 'яиц')) for w in actual):
                return 'возможно, пропущено яйцо'
            # Match the most specific known suffix before considering its head noun.
            parts = prefix.split()
            entity = next((term for i in range(max(0, len(parts) - 8), len(parts))
                           if (term := ' '.join(parts[i:])) in terms or term in _ENTITIES), None)
            if entity:
                if entity not in _ENTITIES:
                    if not _present(terms[entity], actual):
                        return f'проверьте существо: {entity} → {terms[entity]}'
                    expected = _concepts(_words(terms[entity]), _ENTITIES)
                else:
                    expected = {entity}
                    # Stacked mob names retain both concepts even without a game glossary.
                    modifier = prefix.removesuffix(entity).strip()
                    if modifier in _ENTITIES:
                        expected.add(modifier)
                        entity = prefix
                found = _concepts(actual, _ENTITIES)
                # Descriptive synonyms include a base mob (пустынный зомби).
                if entity == 'husk' and any(w.startswith('пустынн') for w in actual):
                    found.discard('zombie')
                if entity == 'bogged' and any(w.startswith('болотн') for w in actual):
                    found.discard('skeleton')
                if entity in _ENTITIES and entity in terms and _present(terms[entity], actual):
                    found.add(entity)
                if found != expected:
                    return f'проверьте существо: {entity}'
                return None
    words = label.split()
    if len(words) >= 2:
        material = {'golden': 'gold', 'wooden': 'wood'}.get(words[0], words[0])
        item = words[1].removesuffix('s') if words[1] not in _ITEMS else words[1]
        if material in _MATERIALS and item in _ITEMS:
            materials = _concepts(actual, _MATERIALS)
            if material in terms and _present(terms[material], actual):
                materials.add(material)
            if materials != {material}:
                return f'проверьте материал: {material}'
            if _concepts(actual, _ITEMS) != {item}:
                return f'проверьте предмет: {item}'
            return None
    return term_conflict(terms, source, translated) if terms else None
