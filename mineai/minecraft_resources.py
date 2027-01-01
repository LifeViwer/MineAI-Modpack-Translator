"""Read Java Edition language files and explicitly acquire verified Mojang pairs."""
import hashlib
import http.client
import io
import shutil
import tempfile
import time
import uuid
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


_MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
_ASSETS = 'https://resources.download.minecraft.net'
_UNSPECIFIED = object()
_CLIENT_LIMIT = 128 * 1024 * 1024


def _fetch(url, stream, limit, sha1=None, size=_UNSPECIFIED):
    # Direct TLS: no redirects, ambient credentials, cookies or content decoding.
    match = re.fullmatch(r'https://(piston-meta\.mojang\.com|piston-data\.mojang\.com|'
                         r'resources\.download\.minecraft\.net)(/[a-zA-Z0-9._+/-]+)', url)
    if not match or any(p in ('', '.', '..') for p in match[2][1:].split('/')):
        raise ValueError('Invalid Mojang URL')
    if (url != _MANIFEST or sha1 is not None) and not re.fullmatch('[0-9a-f]{40}', sha1 or ''):
        raise ValueError('Invalid Mojang SHA-1')
    if size is not _UNSPECIFIED:
        if type(size) is not int or not 0 < size <= limit:
            raise ValueError('Invalid Mojang size')
        limit = size
    conn = http.client.HTTPSConnection(match[1], timeout=15)
    deadline = time.monotonic() + 120
    digest = hashlib.sha1()
    total = 0
    try:
        conn.request('GET', match[2])
        with conn.getresponse() as response:
            if response.status != 200:
                raise OSError(f'Mojang HTTP {response.status}')
            while True:
                chunk = response.read1(min(65536, limit + 1 - total))
                if time.monotonic() > deadline:
                    raise TimeoutError('Mojang download timed out')
                if not chunk:
                    break
                total += len(chunk)
                if total > limit:
                    raise ValueError('Mojang size limit exceeded')
                digest.update(chunk)
                stream.write(chunk)
            if response.length or (size is not _UNSPECIFIED and total != size):
                raise ValueError('Incomplete Mojang download')
    finally:
        conn.close()
    if sha1 and digest.hexdigest() != sha1:
        raise ValueError('Mojang SHA-1 mismatch')


def _bytes(url, *metadata):
    data = io.BytesIO()
    _fetch(url, data, LIMIT, *metadata)
    return data.getvalue()


def _asset(entry):
    digest = entry['hash']
    return _bytes(f'{_ASSETS}/{digest[:2]}/{digest}', digest, entry['size'])


def _english(client):
    member = 'assets/minecraft/lang/en_us.json'
    with tempfile.TemporaryFile() as tmp:
        _fetch(client['url'], tmp, _CLIENT_LIMIT, client['sha1'], client['size'])
        with zipfile.ZipFile(tmp) as jar:
            info = jar.getinfo(member)
            if (info.file_size > LIMIT or info.orig_filename != member or jar.namelist().count(member) != 1
                    or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError('Invalid en_us.json ZIP member')
            with jar.open(info) as stream:
                data = stream.read(LIMIT + 1)
            if len(data) != info.file_size:
                raise ValueError('Incomplete en_us.json')
            return data


def _languages(version, locale):
    versions = _mapping(_bytes(_MANIFEST))['versions']
    item = next((v for v in versions if v['id'] == version), None)
    if not item:
        raise ValueError(f'Unknown Minecraft version: {version}')
    meta = _mapping(_bytes(item['url'], item['sha1'], item.get('size', _UNSPECIFIED)))
    if meta['id'] != version:
        raise ValueError('Minecraft version mismatch')
    index = meta['assetIndex']
    objects = _mapping(_bytes(index['url'], index['sha1'], index['size']))['objects']
    files = {}
    if locale != 'en_us':
        files[locale] = _asset(objects[f'minecraft/lang/{locale}.json'])
    english = objects.get('minecraft/lang/en_us.json')
    files['en_us'] = _asset(english) if english else _english(meta['downloads']['client'])
    return files


def _root(version, locale):
    if (not re.fullmatch(r'[0-9A-Za-z_+-][0-9A-Za-z._+-]{0,79}', version)
            or '..' in version or version.endswith('.') or not re.fullmatch('[a-z]{2,3}_[a-z]{2,4}', locale)):
        raise ValueError('Invalid Minecraft version or locale')
    root = Path.home()
    for component in ('.mineai', 'minecraft', 'v-' + version, locale):
        root /= component
        if root.is_symlink():
            raise ValueError('Unexpected cache symlink')
    return root


def cached_terms(version, locale):
    """Offline lookup. Never follow a generation name supplied as a relative path."""
    try:
        root = _root(version, locale)
        pointer = root / 'current.json'
        if pointer.is_symlink() or not pointer.is_file():
            return None
        record = read_json(pointer)
        if record['version'] != version or not re.fullmatch('[0-9a-f]{32}', record['generation']):
            return None
        folder = root / record['generation']
        for lang in {'en_us', locale}:
            path = folder / f'{lang}.json'
            if folder.is_symlink() or path.is_symlink() or not path.is_file():
                return None
            with path.open('rb') as stream:
                data = stream.read(LIMIT + 1)
            if len(data) > LIMIT or hashlib.sha256(data).hexdigest() != record[lang]:
                return None
        return folder
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return None


def download_terms(version, locale, refresh=False):
    """Publish a complete immutable pair; existing readers keep their generation."""
    root = _root(version, locale)
    if not refresh:
        cached = cached_terms(version, locale)
        if cached:
            return cached
    try:
        files = _languages(version, locale)
        for lang, data in files.items():
            values = _mapping(data)
            if not values or not all(isinstance(v, str) for v in values.values()):
                raise ValueError(f'Invalid Minecraft language: {lang}')
    except (KeyError, TypeError, AttributeError, RecursionError, zipfile.BadZipFile, zlib.error) as exc:
        raise ValueError(f'Missing or invalid Mojang resource: {exc}') from exc
    generation = uuid.uuid4().hex
    folder = root / generation
    folder.mkdir(parents=True, mode=0o700)
    record = dict(version=version, generation=generation)
    try:
        for lang, data in files.items():
            (folder / f'{lang}.json').write_bytes(data)
            record[lang] = hashlib.sha256(data).hexdigest()
        pointer = folder / 'current.tmp'
        pointer.write_text(json.dumps(record), encoding='utf-8')
        pointer.replace(root / 'current.json')
    except OSError:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return folder
