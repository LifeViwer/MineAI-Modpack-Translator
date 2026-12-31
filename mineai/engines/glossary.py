"""Russian prompt hints and advisory checks for standalone labels."""
import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

from mineai.text_processing import TERMINOLOGY_FIXES


@lru_cache(maxsize=2)
def _load(folder, stamps, is_create, overrides):
    terms = {}
    if folder:
        try:
            en, ru = (json.loads((Path(folder) / name).read_text(encoding='utf-8-sig'))
                      for name in ('en_us.json', 'ru_ru.json'))
            if isinstance(en, dict) and isinstance(ru, dict):
                for key, word in en.items():
                    if key.startswith(('entity.minecraft.', 'item.minecraft.', 'block.minecraft.')) and key in ru and isinstance(word, str):
                        terms[word.casefold()] = ru[key]
        except (OSError, ValueError):
            pass
    user = {k.casefold(): v for k, v in overrides}
    terms = {**user, **{k: v for k, v in terms.items() if k not in user}}
    terms = {k: v for k, v in terms.items() if isinstance(v, str)
             and re.fullmatch(r"[a-z][a-z '-]{1,48}", k) and re.fullmatch(r"[А-Яа-яЁё -]{1,80}", v)}
    if is_create:
        terms.setdefault('shaft', 'Вал')
        terms.setdefault('cogwheel', 'Шестерня')
    for mob, name, genitive in (
        ('cod', 'Треска', 'трески'), ('pig', 'Свинья', 'свиньи'),
        ('horse', 'Лошадь', 'лошади'), ('silverfish', 'Чешуйница', 'чешуйницы'),
        ('cave spider', 'Пещерный паук', 'пещерного паука'),
    ):
        if terms.setdefault(mob, name).casefold() == name.casefold():
            terms.setdefault(mob + ' egg', 'Яйцо ' + genitive)
    terms.setdefault('iron ingot', 'Железный слиток')
    terms.setdefault('diamond', 'Алмаз')
    return terms, hashlib.sha256(json.dumps(terms).encode()).hexdigest()


def glossary(context=''):
    folder = os.getenv('MINEAI_MC_LANG_DIR', '')
    try:
        stamps = tuple((Path(folder) / name).stat().st_mtime_ns for name in ('en_us.json', 'ru_ru.json')) if folder else ()
    except OSError:
        folder, stamps = '', ()
    overrides = tuple((k, v) for k, v in TERMINOLOGY_FIXES.items() if isinstance(v, str))
    return _load(folder, stamps, context.casefold() == 'create', overrides)


def hints(payload, context=''):
    words = set()
    for value in payload.values():
        tokens = re.findall(r"[a-z]+(?:['-][a-z]+)*", value.casefold())
        for i in range(len(tokens)):
            words.update(' '.join(tokens[i:i+n]) for n in range(1, min(5, len(tokens)-i)+1))
    selected = []
    for term, value in glossary(context)[0].items():
        if term in words:
            selected.append(f'{term} → {value}')
            if len(selected) == 12:
                break
    if not selected:
        return ''
    return ('Термины: склоняй по контексту (X Egg → Яйцо + родительный падеж). '
            + '; '.join(selected) + '\n')


def suspicious_term(terms, source, translation):
    label = source.strip().casefold()
    expected = terms.get(label)
    if not expected:
        return None
    if label.endswith(' egg') and label[:-4] in terms:
        literal = 'яйцо ' + terms[label[:-4]].casefold()
        if translation.strip().casefold() == literal and expected.casefold() != literal:
            return expected
    # shortcut: compare conservative stem prefixes, not full forms; skip prose.
    words = re.findall('[а-яё]+', translation.casefold().replace('ё', 'е'))
    for word in expected.casefold().replace('ё', 'е').split():
        stem = re.sub(r'(ый|ий|ой|ая|ое|[аьяо])$', '', word)[:4]
        if len(stem) >= 3 and not any(w.startswith(stem) for w in words):
            return expected
    return None
