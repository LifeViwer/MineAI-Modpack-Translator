import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

from mineai.snapshots import compare, load, save


RESOURCE = 'assets/example/lang/en_us.json'
OTHER = 'assets/other/lang/en_us.json'


def archive(files):
    stream = io.BytesIO()
    with ZipFile(stream, 'w') as package:
        for path, data in files.items():
            package.writestr(path, json.dumps(data) if isinstance(data, dict) else data)
    return stream.getvalue()


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.source = Path(tmp.name) / 'pack.zip'
        self.output = Path(tmp.name) / 'snapshot.json'

    def snapshot(self, files):
        original = archive(files)
        self.source.write_bytes(original)
        save(self.source, self.output)
        self.assertEqual(self.source.read_bytes(), original)
        return load(self.output)

    def test_identical_and_versioned_jar(self):
        jar = archive({RESOURCE: {'same': 'Hello %s'}, OTHER: {'same': 'Other'}})
        old = self.snapshot({'mods/foo-1.jar': jar})
        data = self.output.read_bytes()
        for version in (1, 2):
            new = self.snapshot({f'mods/foo-{version}.jar': jar})
            self.assertEqual(self.output.read_bytes(), data)
            self.assertEqual(compare(old, new)['summary']['unchanged'], 2)
        self.assertNotIn(b'Hello', data)

    def test_text_markers_rename_and_namespace(self):
        old = self.snapshot({RESOURCE: {'a': 'Old', 'b': 'Hi %s', 'c': '§aGreen', 'old': 'X'},
                             OTHER: {'a': 'Old'}})
        new = self.snapshot({'overrides/' + RESOURCE: {'a': 'New', 'b': 'Hi %d', 'c': '§bGreen', 'new': 'X'},
                             OTHER: {'a': 'Old'}, 'assets/example/lang/ru_ru.json': {'a': 'Target'}})
        self.assertEqual(compare(old, new)['entries'], {
            'modified': [[RESOURCE, k] for k in 'abc'], 'unchanged': [[OTHER, 'a']],
            'new': [[RESOURCE, 'new']], 'removed': [[RESOURCE, 'old']], 'ambiguous': [],
        })

    def test_ambiguity_on_either_side(self):
        one = self.snapshot({RESOURCE: {'a': 'First'}})
        many = self.snapshot({RESOURCE: '{"a":"First","x":"Same","x":"Same"," ":"Blank"}',
                              'mods/b.jar': archive({RESOURCE: {'a': 'Second'}})})
        for before, after in ((one, many), (many, one), (many, many)):
            self.assertEqual(compare(before, after)['summary'], {
                'ambiguous': 3, 'new': 0, 'removed': 0, 'modified': 0, 'unchanged': 0})

    def test_unstable_namespace_cannot_claim_a_hash(self):
        self.snapshot({RESOURCE: {'a': 'First'}})
        for namespace in ('..', 'bad namespace'):
            resource = f'assets/{namespace}/lang/en_us.json'
            bad = json.dumps({'mineai-source-v1': {resource: {'a': '0' * 64}}})
            self.output.write_text(bad)
            with self.assertRaises(ValueError):
                save(self.source, self.output)
            self.assertEqual(self.output.read_text(), bad)

    def test_invalid_snapshots_are_not_replaced(self):
        self.snapshot({RESOURCE: {'a': 'First'}})
        for bad in ('{', '[]', '{}', '{"mineai-source-v1":{},"mineai-source-v1":{}}',
                    json.dumps({'mineai-source-v1': {RESOURCE: {'a': 'bad'}}})):
            self.output.write_text(bad)
            with self.assertRaises(ValueError):
                save(self.source, self.output)
            self.assertEqual(self.output.read_text(), bad)

    def test_original_and_last_good_snapshot_survive_failures(self):
        self.snapshot({RESOURCE: {'a': 'First'}})
        original, good = self.source.read_bytes(), self.output.read_bytes()
        with self.assertRaises(ValueError):
            save(self.source, self.source)
        self.assertEqual(self.source.read_bytes(), original)
        with patch('mineai.io_utils.os.replace', side_effect=OSError), self.assertRaises(OSError):
            save(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), good)
        for bad in (b'bad', archive({'bad.jar': b'bad'}), archive({RESOURCE: '{'})):
            self.source.write_bytes(bad)
            with self.assertRaises((BadZipFile, ValueError)):
                save(self.source, self.output)
            self.assertEqual(self.output.read_bytes(), good)
