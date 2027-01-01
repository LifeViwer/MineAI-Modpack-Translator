import unittest
from tools.control181 import cases, records
from mineai.text_processing import mask_protected_fragments, unmask_translation


class Control181(unittest.TestCase):
    def test_control_counts_and_marker_roundtrip(self):
        self.assertEqual(list(map(len, cases().values())), [40,25,25,30,25,20,15,20])
        self.assertEqual(len({s for _,s,_ in records()}), 200)
        self.assertEqual(len({k for k,_,_ in records()}), 200)
        for key, source, ref in records():
            with self.subTest(key=key):
                masked, tokens = mask_protected_fragments(source)
                self.assertEqual(unmask_translation(masked, tokens), source)
                if '.fmt.' in key:
                    self.assertTrue(tokens)
                    self.assertEqual(list(tokens.values()), list(mask_protected_fragments(ref)[1].values()))


from tests import test_v18_runtime_http as http
from mineai.processors.formatkit_pilot import FormatKitJarProcessor
import json
import zipfile


class ControlArchive(unittest.TestCase):
    setUp = http.LocalHttpTests.setUp

    def test_append_mocked_reference(self):
        source = {k:s for k,s,r in records()}
        refs = {k:r for k,s,r in records()}
        with zipfile.ZipFile('audit.jar', 'w') as archive:
            archive.writestr('assets/audit/lang/en_us.json', json.dumps(source))

        def reply(req, **kwargs):
            data = json.loads(json.loads(req.body)['messages'][0]['content'].split('\n\nDATA:\n')[1])
            results = {}
            for k, v in data.items():
                key = k.removeprefix("key:")
                result = refs[key]
                for marker, text in mask_protected_fragments(source[key])[1].items():
                    result = result.replace(text, marker, 1)
                results[k] = result
            return http.response(json.dumps(results))

        self.send.side_effect = reply
        FormatKitJarProcessor(self.service, self.state, self.cb).process(
            'audit.jar', target_lang=http.RU, mode='append', output_mode='inplace',
            translate_mods=True, translate_books=False, pack_writer=None)
        with zipfile.ZipFile('audit.jar') as archive:
            self.assertEqual(json.loads(archive.read('assets/audit/lang/en_us.json')), source)
            out = json.loads(archive.read('assets/audit/lang/ru_ru.json'))
        self.assertEqual([(k, out.get(k), r) for k,r in refs.items() if out.get(k) != r], [])
