"""Read local Java Edition language files without extracting or fetching assets."""
import json
import os
import re
import sys
import zipfile
import zlib
from functools import lru_cache
from pathlib import Path

LIMIT = 16 * 1024 * 1024


def default_root():
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support/minecraft'
    return Path(os.getenv('APPDATA') or Path.home()) / '.minecraft'


def installed_version(root):
    """Use the latest installed release only when no version was requested."""
    try:
        releases = [p.name for p in (root / 'versions').iterdir()
                    if re.fullmatch(r'[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}', p.name)
                    and (p / f'{p.name}.jar').is_file() and (p / f'{p.name}.json').is_file()]
    except OSError:
        return ''
    return max(releases, key=lambda v: tuple(map(int, v.split('.'))), default='')


def stamp(path):
    try:
        info = path.stat()
        return info.st_mtime_ns, info.st_size
    except (OSError, ValueError):
        return None


def _mapping(data):
    if len(data) > LIMIT:
        raise ValueError
    value = json.loads(data.decode('utf-8-sig'))
    if not isinstance(value, dict):
        raise ValueError
    return value


def read_json(path):
    if not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError
    with path.open('rb') as stream:
        return _mapping(stream.read(LIMIT + 1))


def read_english(path):
    if path.suffix != '.jar':
        return read_json(path)
    try:
        with zipfile.ZipFile(path) as jar, jar.open('assets/minecraft/lang/en_us.json') as stream:
            return _mapping(stream.read(LIMIT + 1))
    except (zipfile.BadZipFile, KeyError, EOFError, RuntimeError, zlib.error) as error:
        raise ValueError from error


@lru_cache(maxsize=8)
def _lookup(path, modified, keys):
    try:
        value = read_json(path)
        for key in keys:
            value = value[key]
        return value if isinstance(value, str) else ''
    except (OSError, ValueError, RecursionError, KeyError, TypeError):
        return ''


def resolve(root, version, locale):
    """Return English path, target path and a diagnostic for incomplete installs."""
    en = root / 'en_us.json'
    target = root / f'{locale}.json'
    versions = root / 'versions'
    if stamp(en) or stamp(target) or not versions.is_dir():
        return en, target, ''
    base = versions / version
    metadata = base / f'{version}.json'
    client = base / f'{version}.jar'
    index_id = _lookup(metadata, stamp(metadata), ('assetIndex', 'id'))
    if not index_id:
        index_id = _lookup(metadata, stamp(metadata), ('assets',))
    if not re.fullmatch(r'[A-Za-z0-9_+-][A-Za-z0-9._+-]{0,79}', index_id):
        return client, None, f'{metadata.name}: assetIndex.id?'
    assets = root / 'assets'
    index = assets / 'indexes' / f'{index_id}.json'
    digest = _lookup(index, stamp(index), ('objects', f'minecraft/lang/{locale}.json', 'hash'))
    if not re.fullmatch('[0-9a-f]{40}', digest):
        return client, None, f'{index.name}: {locale}.json?'
    return client, assets / 'objects' / digest[:2] / digest, index.name
