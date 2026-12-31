"""Local Minecraft language pairs. No launcher lookup or downloads."""
import hashlib
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from mineai.text_processing import TERMINOLOGY_FIXES


@dataclass(frozen=True, eq=False)
class TermSource:
    terms: dict[str, str]
    status: str
    digest: str
    loaded: bool
    overrides: frozenset[str]


def _valid(source, target):
    return (isinstance(source, str) and isinstance(target, str)
            and re.fullmatch(r"[a-z][a-z '-]{1,48}", source.casefold())
            and re.fullmatch(r"[А-Яа-яЁё -]{1,80}", target) and target.strip())


def local_terms():
    folder = os.getenv('MINEAI_MC_LANG_DIR', '').strip()
    version = os.getenv('MINEAI_MC_LANG_VERSION', '').strip()
    if not re.fullmatch(r'[0-9A-Za-z._+-]{1,40}', version):
        version = 'не указана'
    stamps = []
    if folder:
        for name in ('en_us.json', 'ru_ru.json'):
            try:
                stat = (Path(folder) / name).stat()
                stamps.append((stat.st_mtime_ns, stat.st_size))
            except OSError:
                stamps.append(None)
    user = tuple((k.casefold(), v) for k, v in TERMINOLOGY_FIXES.items() if _valid(k, v))
    return _load(folder, version, tuple(stamps), user)


@lru_cache(maxsize=2)
def _load(folder, version, stamps, user):
    terms = {}
    reason = 'MINEAI_MC_LANG_DIR не задан'
    if folder:
        try:
            files = []
            for name in ('en_us.json', 'ru_ru.json'):
                path = Path(folder) / name
                if not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
                    raise ValueError
                data = json.loads(path.read_text(encoding='utf-8-sig'))
                if not isinstance(data, dict):
                    raise ValueError
                files.append(data)
            en, ru = files
            for key, word in en.items():
                if (key.startswith(('entity.minecraft.', 'item.minecraft.', 'block.minecraft.'))
                        and _valid(word, ru.get(key))):
                    label = word.casefold()
                    if terms.setdefault(label, ru[key]) != ru[key]:
                        terms[label] = None  # Ambiguous English labels are not evidence.
            terms = {k: v for k, v in terms.items() if v}
            reason = f'{len(terms)} пар' if terms else 'нет подходящих пар'
        except (OSError, ValueError, RecursionError):
            reason = f'{name}: файл недоступен или некорректен'
    status = (f'Minecraft en_us/ru_ru: {folder if folder.isprintable() else repr(folder)}, версия (заявлена): {version}; '
              f'{reason}; словарь пользователя: {len(user)}; без загрузки из сети')
    loaded = bool(terms)
    # A user noun also supersedes compounds supplied by the game using that noun.
    if user:
        overrides = dict(user)
        terms = {k: v for k, v in terms.items() if not any(matches(overrides, k))}
    terms.update(user)
    digest = hashlib.sha256(json.dumps((version, terms, sorted(user)), sort_keys=True).encode()).hexdigest()
    return TermSource(terms, status, digest, loaded, frozenset(k for k, _ in user))


def matches(terms, source):
    """Longest non-overlapping labels, also inside compounds and sentences."""
    words = re.findall(r"[a-z]+(?:['-][a-z]+)*", source.casefold())
    i = 0
    while i < len(words):
        for end in range(min(i + 8, len(words)), i, -1):
            label = ' '.join(words[i:end])
            if label.endswith(' dyes') and label not in terms and label[:-1] in terms:
                label = label[:-1]
            if label in terms:
                yield label, terms[label]
                i = end
                break
        else:
            i += 1


def selected_hints(payload, terms):
    user = local_terms().overrides
    selected = {}
    for value in payload.values():
        for term, expected in matches(terms, value):
            selected[term] = expected
            if term.endswith(' egg') and term[:-4] in terms:
                selected[term[:-4]] = terms[term[:-4]]
    ordered = sorted(selected, key=lambda term: term not in user)
    return '; '.join(f'{term} → {selected[term]}' for term in ordered[:12])
