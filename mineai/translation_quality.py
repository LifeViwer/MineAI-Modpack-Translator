"""Deterministic checks. Only structural differences can invalidate a result."""
from collections import Counter
import re

from mineai.local_terms import matches
from mineai.text_processing import FORMAT_PATTERN, PLACEHOLDER_PATTERN

_NUMBER = re.compile(r'(?<!\w)[+-]?\d+(?:[.,]\d+)?%?')
_TECH = re.compile(r'(?<!\w)(?:[a-z0-9_.-]+:[a-z0-9_./-]+|[A-Z]{2,6}(?:/t)?|mB|kW|MHz)(?!\w)')
_NAME = re.compile(r'\b(?:the|a|an) ((?:[A-Z][a-z]+ ){1,4}[A-Z][a-z]+)\b')


def structural_error(source, translated):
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
    return re.findall('[а-яa-z]+', text.casefold().replace('ё', 'е'))


def _present(expected, actual):
    # shortcut: conservative stems allow inflections, not irregular forms or synonyms.
    for word in _words(expected):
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
