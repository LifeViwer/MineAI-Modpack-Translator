"""Local Minecraft language pairs. Offline only."""
import hashlib
import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from mineai.config import settings
from mineai.minecraft_resources import cached_terms, default_root, installed_version, read_english, read_json, resolve, stamp
from mineai.text_processing import TERMINOLOGY_FIXES


@dataclass(frozen=True, eq=False)
class TermSource:
    terms: dict[str, str]
    status: str
    digest: str
    loaded: bool
    overrides: frozenset[str]
    count: int = 0
    source: str = ""
    version: str = ""


def _valid(source, target, locale='ru_ru'):
    return (isinstance(source, str) and isinstance(target, str)
            and re.fullmatch(r"[a-z][a-z '-]{1,48}", source.casefold())
            and target.strip() and len(target) <= 80
            and (re.fullmatch(r"[А-Яа-яЁё -]+", target) if locale == 'ru_ru'
                 else all(c.isalpha() or c in " '-’" for c in target)))


def local_terms(folder=None, version=None, locale='ru_ru'):
    if not re.fullmatch('[a-z]{2,3}_[a-z]{2,4}', locale):
        raise ValueError('Invalid Minecraft locale')
    version = (os.getenv('MINEAI_MC_LANG_VERSION', '').strip() or version
               or settings.get('GENERAL', 'mc_lang_version'))
    if folder is None:
        folder = os.getenv('MINEAI_MC_LANG_DIR', '').strip() or settings.get('GENERAL', 'mc_lang_dir')
        if not folder:
            cached = cached_terms(version, locale)
            if cached:
                folder = str(cached)
        if not folder:
            game = settings.get('GENERAL', 'mc_dir')
            if game and ((Path(game) / 'versions').is_dir() or (Path(game) / 'en_us.json').is_file()):
                folder = game
            elif (default_root() / 'versions').is_dir():
                folder = str(default_root())
    if folder and not version:
        version = installed_version(Path(folder))
    if not re.fullmatch(r'[0-9A-Za-z_+-][0-9A-Za-z._+-]{0,79}', version):
        version = 'не указана'
    en, target, detail = resolve(Path(folder), version, locale) if folder else (None, None, '')
    stamps = tuple(stamp(path) for path in (en, target) if path)
    user = tuple((k.casefold(), v) for k, v in TERMINOLOGY_FIXES.items()
                 if locale == 'ru_ru' and _valid(k, v))
    replacements = sum(bool(re.search('[А-Яа-яЁё]', k) and re.search('[А-Яа-яЁё]', v)
                            and not re.search('[A-Za-z]', k))
                       for k, v in TERMINOLOGY_FIXES.items() if isinstance(k, str) and isinstance(v, str))
    return _load(str(folder or ""), version, locale, en, target, detail, stamps, user, replacements)


@lru_cache(maxsize=4)
def _load(folder, version, locale, client, target, detail, stamps, user, replacements):
    terms = {}
    reason = 'MINEAI_MC_LANG_DIR не задан'
    if folder:
        try:
            name = client.name
            en = read_english(client)
            name = f'{locale}.json'
            if target is None:
                raise ValueError
            translations = read_json(target)
            for key, word in en.items():
                if (key.startswith(('entity.minecraft.', 'item.minecraft.', 'block.minecraft.'))
                        and _valid(word, translations.get(key), locale)):
                    label = word.casefold()
                    if terms.setdefault(label, translations[key]) != translations[key]:
                        terms[label] = None  # Ambiguous English labels are not evidence.
            terms = {k: v for k, v in terms.items() if v}
            reason = f'{len(terms)} пар' if terms else 'нет подходящих пар'
        except (OSError, ValueError, RecursionError):
            reason = f'{name}: файл недоступен или некорректен'
    source = f'{folder} {detail}'.strip()
    status = (f'Minecraft en_us/{locale}: {source if source.isprintable() else repr(source)}, версия: {version}; '
              f'{reason}; словарь пользователя EN→RU: {len(user)}; постобработка RU→RU: {replacements}; без загрузки из сети')
    count = len(terms)
    loaded = bool(terms)
    # A user noun also supersedes compounds supplied by the game using that noun.
    if user:
        overrides = dict(user)
        terms = {k: v for k, v in terms.items() if not any(matches(overrides, k))}
    terms.update(user)
    digest = hashlib.sha256(json.dumps((locale, version, terms, sorted(user)), sort_keys=True).encode()).hexdigest()
    return TermSource(terms, status, digest, loaded, frozenset(k for k, _ in user), count, source, version)


def matches(terms, source):
    """Longest non-overlapping labels, also inside compounds and sentences."""
    if '-' in source:
        source = re.sub(r"[a-z]+(?:-[a-z]+)+", lambda m: m[0] if m[0].casefold() in terms
                        else m[0].replace('-', ' '), source, flags=re.I)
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


def selected_hints(payload, terms, user=None):
    if user is None:
        user = local_terms().overrides
    selected = {}
    for value in payload.values():
        for term, expected in matches(terms, value):
            selected[term] = expected
            if term.endswith(' egg') and term[:-4] in terms:
                selected[term[:-4]] = terms[term[:-4]]
    ordered = sorted(selected, key=lambda term: term not in user)
    return '; '.join(f'{term} → {selected[term]}' for term in ordered[:12])
