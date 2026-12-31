"""Opt-in source-only snapshots: python -m mineai.snapshots --help."""

import argparse
import io
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile
import zlib

from mineai_formatkit import TranslationEntry
from .formatkit_bridge import locale_adapter_for
from .io_utils import atomic_write_text


_FORMAT = 'mineai-source-v1'
_RESOURCE = re.compile(r'assets/([^/]+)/lang/en_us\.json\Z', re.I)
_HASH = re.compile('[0-9a-f]{64}')


def _stable_namespace(name):
    return name not in ('.', '..') and re.fullmatch(r'[a-z0-9_.-]+', name) is not None


def _scan(archive, resources, *, nested=False):
    for member in archive.infolist():
        path = member.filename.replace('\\', '/')
        if not nested and path.lower().endswith('.jar'):
            if member.file_size > 256 << 20:
                raise ValueError(f'Embedded JAR exceeds 256 MiB: {path}')
            with ZipFile(io.BytesIO(archive.read(member))) as jar:
                _scan(jar, resources, nested=True)
            continue
        match = _RESOURCE.fullmatch('/'.join(path.split('/')[-4:]))
        if not match:
            continue
        if member.file_size > 16 << 20:
            raise ValueError(f'Locale exceeds 16 MiB: {path}')
        resource = match.group().lower()
        keys = resources.setdefault(resource, {})
        adapter = locale_adapter_for(resource)
        plan = adapter.prepare(resource, archive.read(member).decode('utf-8-sig'))
        aliases = plan.metadata.get('duplicate_alias_spans', {})
        stable_namespace = _stable_namespace(match[1])
        for unit in plan.units:
            key = unit.context
            # Never match component positions or choose a winner across providers.
            stable = stable_namespace and key.strip() and unit.id == f'key:{key}'
            if not stable or key in keys or unit.id in aliases:
                keys[key] = None
            else:
                keys[key] = TranslationEntry.from_unit(
                    unit, source_locale='en_us', target_locale='ru_ru', format_name=adapter.name
                ).source_hash


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate snapshot field')
    return result


def load(path):
    data = json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_unique)
    if not isinstance(data, dict) or set(data) != {_FORMAT} or not isinstance(data[_FORMAT], dict):
        raise ValueError('Invalid or unsupported source snapshot')
    resources = data[_FORMAT]
    for resource, keys in resources.items():
        match = _RESOURCE.fullmatch(resource)
        if not match or resource != resource.lower() or not isinstance(keys, dict):
            raise ValueError('Invalid snapshot resource')
        stable_namespace = _stable_namespace(match[1])
        for key, digest in keys.items():
            if digest is not None and (
                not stable_namespace or not key.strip() or not isinstance(digest, str) or not _HASH.fullmatch(digest)
            ):
                raise ValueError('Invalid snapshot entry')
    return resources


def save(source, output):
    if output.is_symlink() or (output.exists() and output.samefile(source)):
        raise ValueError('Use a separate snapshot file')
    if output.exists():
        load(output)  # Do not overwrite unrelated files or damaged snapshots.
    resources = {}
    with ZipFile(source) as archive:
        _scan(archive, resources)
    payload = json.dumps({_FORMAT: resources}, sort_keys=True, indent=2)
    atomic_write_text(str(output), payload + '\n')
    return {'resources': len(resources), 'keys': sum(map(len, resources.values()))}


def compare(before, after):
    groups = {name: [] for name in ('new', 'modified', 'unchanged', 'removed', 'ambiguous')}
    for resource in sorted(before.keys() | after.keys()):
        old, new = before.get(resource, {}), after.get(resource, {})
        for key in sorted(old.keys() | new.keys()):
            if old.get(key, '') is None or new.get(key, '') is None:
                status = 'ambiguous'
            elif key not in old:
                status = 'new'
            elif key not in new:
                status = 'removed'
            else:
                status = 'unchanged' if old[key] == new[key] else 'modified'
            groups[status].append([resource, key])
    return {'summary': {k: len(v) for k, v in groups.items()}, 'entries': groups}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    save_cmd = commands.add_parser('save', help='Snapshot en_us assets in a ZIP/JAR')
    save_cmd.add_argument('archive', type=Path)
    save_cmd.add_argument('snapshot', type=Path)
    diff_cmd = commands.add_parser('compare', help='Print counts and keys as JSON')
    diff_cmd.add_argument('before', type=Path)
    diff_cmd.add_argument('after', type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'save':
            result = save(args.archive, args.snapshot)
        else:
            result = compare(load(args.before), load(args.after))
    except (OSError, ValueError, BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
