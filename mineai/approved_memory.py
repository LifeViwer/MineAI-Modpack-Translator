"""Explicit human approvals for pending FormatKit JAR locale strings only."""

import argparse
from dataclasses import replace
import json
import os
import sqlite3
from zipfile import BadZipFile, ZipFile
import zlib

from mineai_formatkit import TranslationEntry
from mineai_formatkit.translation_memory import SqliteTranslationMemory
from .formatkit_bridge import plan_locale_work, validate_locale_candidate
from .processors.discovery import discover_jar_files
from .snapshots import _scan


class ApprovedMemory:
    def __init__(self, path, jars):
        self.path = path
        self.providers = {}
        for jar in jars:
            with ZipFile(jar) as archive:
                _scan(archive, self.providers, nested=True)

    def entry(self, resource, locale, work, uid):
        unit = work.units_by_id[uid]
        entry = TranslationEntry.from_unit(
            unit, source_locale='en_us', target_locale=locale, format_name=work.adapter_name
        )
        if self.providers.get(resource, {}).get(unit.context) != entry.source_hash:
            return None
        # SDK keys exclude entry.id; scope by logical resource, never the JAR filename.
        return replace(entry, context=json.dumps([resource, uid, unit.context]))

    def recall(self, resource, locale, work, log):
        hits = {}
        rejected = ambiguous = 0
        with SqliteTranslationMemory(self.path) as db:
            for uid in work.pending:
                entry = self.entry(resource, locale, work, uid)
                if entry is None:
                    ambiguous += 1
                    continue
                try:
                    row = db.recall(entry)
                except ValueError:
                    rejected += 1
                    continue
                if row is not None:
                    if row.target.strip() and validate_locale_candidate(work, uid, row.target)[0]:
                        hits[uid] = row.target
                    else:
                        rejected += 1
        misses = len(work.pending) - len(hits) - rejected - ambiguous
        log(f'TM {resource}: hits={len(hits)} misses={misses} ambiguous={ambiguous} rejected={rejected}', 'cyan')
        return hits


ERRORS = (OSError, ValueError, BadZipFile, sqlite3.Error, RuntimeError, zlib.error, EOFError)


def configured_memory(jars, log):
    path = os.getenv('MINEAI_APPROVED_TM')
    if path:
        try:
            return ApprovedMemory(path, jars)
        except ERRORS as exc:
            log(f'TM disabled: {exc}', 'yellow')
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('database', 'mc_dir', 'jar_name', 'resource', 'locale', 'key'):
        parser.add_argument(arg)
    parser.add_argument('--approve', nargs=2, metavar=('SOURCE_HASH', 'MASKED_TARGET'))
    args = parser.parse_args()
    jars = discover_jar_files(args.mc_dir)
    try:
        memory = ApprovedMemory(args.database, jars)
        jar = next(path for path in jars if os.path.basename(path) == args.jar_name)
        with ZipFile(jar) as archive:
            text = archive.read(args.resource).decode('utf-8-sig')
        work = plan_locale_work(args.resource, text, args.locale, None, 'force')
        uid = 'key:' + args.key
        if not work or uid not in work.pending:
            parser.error('Not a pending string')
        entry = memory.entry(args.resource, args.locale, work, uid)
        if not entry:
            parser.error('Ambiguous or unsupported identity')
        print(entry.source_hash, entry.source, entry.protected)
        if args.approve:
            digest, target = args.approve
            if digest != entry.source_hash or not target.strip():
                parser.error('Changed source or empty target')
            completed = entry.with_target(target)
            valid, reason = validate_locale_candidate(work, uid, target)
            if not valid:
                parser.error(reason)
            with SqliteTranslationMemory(args.database) as db:
                db.remember(completed)
    except StopIteration:
        parser.error('JAR not found under mods/')
    except ERRORS + (KeyError,) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
