"""Recognize mod names only in the archive and usage that confirm them."""
import json
import re
import zipfile
import zlib

from mineai.mod_names import get_mod_name
from itertools import islice
from contextlib import contextmanager
from contextvars import ContextVar

try:
    import tomllib
except ImportError:  # Python 3.10: skip Forge metadata rather than guessing TOML.
    tomllib = None

_LABELS = ContextVar('mod_labels', default=frozenset())
_COMMON = {'curios', 'trinkets', 'accessories', 'artifacts', 'balm', 'fasttransferlib', 'quarryplus', 'reborncore'}
_REFERENCE = re.compile(r'\b(?:requires?|needs?|depends on|compatible with|integration with|install|open|mod)\s*:?\s*$', re.I)


def _names(archive):
    for path in ('fabric.mod.json', 'quilt.mod.json', 'META-INF/mods.toml', 'META-INF/neoforge.mods.toml'):
        try:
            info = archive.getinfo(path)
            if info.file_size > 256 * 1024:
                continue
            raw = archive.read(info).decode('utf-8-sig')
            if path.endswith('.toml'):
                if not tomllib:
                    continue
                data = tomllib.loads(raw)
                for mod in data.get('mods', []):
                    yield mod.get('displayName')
                    yield mod.get('modId')
                for deps in data.get('dependencies', {}).values():
                    for dep in deps:
                        yield dep.get('modId')
            else:
                data = json.loads(raw)
                if path == 'quilt.mod.json':
                    data = data['quilt_loader']
                    yield data.get('metadata', {}).get('name')
                yield data.get('name')
                yield data.get('id')
                for dep in data.get('depends', []):
                    yield dep.get('id') if isinstance(dep, dict) else dep
        except (KeyError, AttributeError, OSError, ValueError, TypeError, RecursionError,
                RuntimeError, zipfile.BadZipFile, zlib.error):
            continue


@contextmanager
def archive_labels(archive):
    names = frozenset(name.casefold() for name in islice(_names(archive), 256)
                      if isinstance(name, str) and re.fullmatch(r'[\w][\w .+&\'-]{1,63}', name)
                      and name.casefold() not in {'minecraft', 'java', 'forge', 'neoforge', 'fabricloader'})
    token = _LABELS.set(names)
    try:
        yield
    finally:
        _LABELS.reset(token)


def is_mod_label(key, text, context):
    key = key.removeprefix("key:")  # FormatKit locale unit ID
    value = text.strip()
    name = value.casefold()
    if not value or not value[0].isupper():
        return False
    if name in _COMMON:
        if re.fullmatch(r'mod(?:[._-]name)?|mod\.[^.]+\.name|.+\.modname', key, re.I):
            return True
        if not context and key.casefold() in {'', 'name', 'title', 'dependency.name'}:
            return True
    context = get_mod_name(context)
    if name not in _LABELS.get() and name != context.casefold():
        return False
    if re.fullmatch(r'config\.\w+\.plugin_\w+\.\w+', key, re.I):
        return True
    # Create is also a common UI action; require a label key below.
    if name != 'create' and name == context.casefold() and '.' not in key and key.casefold() not in {'description', 'tooltip', 'text'}:
        return True
    return bool(re.fullmatch(r'(?:name|modname|mod[._-]name|(?:mod|dependency|itemgroup|creativetab)\..+|.+\.modname)', key, re.I))


def protect_references(text, replace):
    # Dependency cues provide independent evidence even for loose language files.
    if not re.search(r'\b(?:requires?|needs?|depends|compat(?:ible|ibility)?|integration|install|open|mod)\b', text, re.I):
        return text
    names = _COMMON | _LABELS.get()
    pattern = r'(?<!\w)(?:' + '|'.join(map(re.escape, sorted(names, key=len, reverse=True))) + r')(?!\w)'
    last = None

    def protect(match):
        nonlocal last
        prefix = text[max(0, match.start() - 64):match.start()]
        following = last is not None and re.fullmatch(r'\s*(?:,(?:\s*(?:and|or))?|and|or|&)\s*', text[last:match.start()], re.I)
        setting = re.match(r'\s+(?:compat(?:ibility)?|integration)\b', text[match.end():], re.I)
        exclusive = re.match(r'\s+only,\s+(?:currently\s+)?not compatible with\s+', text[match.end():], re.I)
        if match[0][0].isupper() and (_REFERENCE.search(prefix) or following or setting or exclusive):
            last = match.end()
            return replace(match)
        return match[0]

    return re.sub(pattern, protect, text, flags=re.I)
