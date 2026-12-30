"""Optional matching vanilla locale pair supplied by the user."""
import hashlib
import json
import os
import re
from functools import lru_cache
from pathlib import Path

from mineai.text_processing import TERMINOLOGY_FIXES


@lru_cache(maxsize=2)
def _load(folder, stamps):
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
    # User terms precede vanilla hints and override the same source.
    user = {k.casefold(): v for k, v in TERMINOLOGY_FIXES.items()}
    terms = {**user, **{k: v for k, v in terms.items() if k not in user}}
    terms = {k: v for k, v in terms.items() if isinstance(v, str)
             and re.fullmatch(r"[a-z][a-z '-]{1,48}", k) and re.fullmatch(r"[А-Яа-яЁё -]{1,80}", v)}
    return terms, hashlib.sha256(json.dumps(terms).encode()).hexdigest()


def glossary():
    folder = os.getenv('MINEAI_MC_LANG_DIR', '')
    try:
        stamps = tuple((Path(folder) / name).stat().st_mtime_ns for name in ('en_us.json', 'ru_ru.json')) if folder else ()
    except OSError:
        folder, stamps = '', ()
    return _load(folder, stamps)


def hints(payload):
    words = set()
    for value in payload.values():
        tokens = re.findall(r"[a-z]+(?:['-][a-z]+)*", value.casefold())
        for i in range(len(tokens)):
            words.update(' '.join(tokens[i:i+n]) for n in range(1, min(5, len(tokens)-i)+1))
    selected = []
    for term, value in glossary()[0].items():
        if term in words:
            selected.append(f'{term} → {value}')
            if len(selected) == 12:
                break
    if not selected:
        return ''
    return ('Термины: склоняй по контексту (X Egg → Яйцо + родительный падеж). '
            + '; '.join(selected) + '\n')
