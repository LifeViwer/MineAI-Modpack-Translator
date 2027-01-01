import hashlib
import io
import json
import os
import tempfile
import unittest
import zipfile
from copy import deepcopy
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from mineai import minecraft_resources as mc
from mineai.config import settings
from mineai.engines import llm_common as prompts
from mineai.engines.base import EngineCallbacks
from mineai.engines.openrouter import OpenRouterEngine
from mineai.engines.service import TranslationService
from mineai.local_terms import local_terms, _load
from mineai.minecraft_resources import download_terms
from mineai.text_processing import TERMINOLOGY_FIXES

PAIR = ('1.21.1', 'ru_ru')
KEY = 'item.minecraft.fixture'


def encoded(data):
    return json.dumps(data).encode()


class Resources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        for p in (patch.object(Path, 'home', return_value=self.home),
                  patch.dict(os.environ, MINEAI_MC_LANG_DIR='', MINEAI_MC_LANG_VERSION=''),
                  patch.dict(TERMINOLOGY_FIXES, {}, clear=True),
                  patch.object(settings, '_config', deepcopy(settings._config)), patch.object(settings, 'save'),
                  patch.object(prompts, 'PROMPTS_FILE', str(self.home / 'prompts.json'))):
            p.start()
            self.addCleanup(p.stop)
        settings.set_many('GENERAL', dict(mc_dir='', mc_lang_dir='', mc_lang_version=PAIR[0], ui_language='ru'))
        tls = patch('http.client.HTTPSConnection')
        self.tls = tls.start()
        self.addCleanup(tls.stop)
        self.fixture()

    def fixture(self, target='Лунолит', member='assets/minecraft/lang/en_us.json', version=PAIR[0]):
        self.web = {}

        def publish(name, data):
            url = 'https://piston-meta.mojang.com/' + name
            self.web[url] = data
            return dict(url=url, size=len(data), sha1=hashlib.sha1(data).hexdigest())

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as jar:
            jar.writestr(member, encoded({KEY: 'Moonstone'}))
            jar.writestr('../evil', b'no')
        client = publish('client.jar', archive.getvalue())
        data = encoded({KEY: target})
        digest = hashlib.sha1(data).hexdigest()
        self.asset = f'{mc._ASSETS}/{digest[:2]}/{digest}'
        self.web[self.asset] = data
        index = publish('index', encoded({'objects': {'minecraft/lang/ru_ru.json': dict(hash=digest, size=len(data))}}))
        meta = publish('version', encoded(dict(id=version, assetIndex=index, downloads=dict(client=client))))
        self.web[mc._MANIFEST] = encoded(dict(versions=[dict(id=version, **meta)]))
        self.status = 200

        def connect(host, timeout):
            conn = Mock()
            def request(method, path):
                stream = io.BytesIO(self.web['https://' + host + path])
                stream.status, stream.length = self.status, None
                conn.getresponse.return_value = stream
            conn.request.side_effect = request
            return conn
        self.tls.side_effect = connect

    def test_offline_refresh_and_repair(self):
        self.assertFalse(local_terms().loaded)
        old = download_terms(*PAIR)
        _load.cache_clear()
        self.tls.reset_mock()
        self.assertEqual(download_terms(*PAIR), old)
        first = local_terms()
        self.assertEqual(first.terms['moonstone'], 'Лунолит')
        self.assertFalse(local_terms(version='1.20.1').loaded)
        self.assertFalse(local_terms(locale='de_de').loaded)
        self.tls.assert_not_called()
        self.fixture('Лунник')
        new = download_terms(*PAIR, refresh=True)
        self.assertNotEqual(first.digest, local_terms().digest)
        self.assertEqual(local_terms().terms['moonstone'], 'Лунник')
        self.assertEqual(local_terms(folder=old).terms, first.terms)
        (new / 'en_us.json').write_bytes(encoded({KEY: 'Fake'}))
        self.assertFalse(local_terms().loaded)
        self.assertNotEqual(download_terms(*PAIR), new)
        self.fixture(version='1.20.1')
        download_terms('1.20.1', 'ru_ru')
        self.assertEqual(local_terms(version='1.20.1').terms, first.terms)
        self.assertEqual(local_terms().terms['moonstone'], 'Лунник')

    def test_failed_refresh_keeps_pair(self):
        old = download_terms(*PAIR)
        for key in ('version', 'index', 'client.jar', self.asset):
            self.fixture()
            url = key if key.startswith('https:') else 'https://piston-meta.mojang.com/' + key
            self.web[url] = b'x' + self.web[url][1:]
            with self.assertRaisesRegex(ValueError, 'SHA-1'):
                download_terms(*PAIR, refresh=True)
        self.fixture(member='../en_us.json')
        with self.assertRaisesRegex(ValueError, 'en_us'):
            download_terms(*PAIR, refresh=True)
        self.fixture()
        with patch.object(Path, 'replace', side_effect=OSError), self.assertRaises(OSError):
            download_terms(*PAIR, refresh=True)
        self.web[self.asset] = b'x'
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            download_terms(*PAIR, refresh=True)
        self.assertEqual(download_terms(*PAIR), old)

    def test_boundaries(self):
        for args in (('../v', 'ru_ru'), ('1.21', '../ru'), ('1.21.', 'ru_ru')):
            with self.assertRaises(ValueError):
                download_terms(*args)
        for url in ('https://piston-meta.mojang.com.evil/index', 'http://piston-meta.mojang.com/index',
                    'https://piston-meta.mojang.com/../index'):
            with self.assertRaisesRegex(ValueError, 'URL'):
                mc._bytes(url, '0' * 40)
        self.tls.assert_not_called()
        self.status = 302
        with self.assertRaisesRegex(OSError, '302'):
            download_terms(*PAIR)
        self.assertEqual(self.tls.call_count, 1)
        self.status = 200
        with patch.object(mc, 'LIMIT', 8), self.assertRaisesRegex(ValueError, 'limit'):
            download_terms(*PAIR)
        self.tls.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            download_terms(*PAIR)
        self.assertFalse(local_terms().loaded)

    def test_zip_bound_and_pointer_traversal(self):
        data = self.web['https://piston-meta.mojang.com/client.jar']
        client = dict(url='https://piston-meta.mojang.com/client.jar', size=len(data),
                      sha1=hashlib.sha1(data).hexdigest())
        with patch.object(mc, 'LIMIT', 8), self.assertRaisesRegex(ValueError, 'ZIP member'):
            mc._english(client)
        folder = download_terms(*PAIR)
        pointer = folder.parent / 'current.json'
        record = json.loads(pointer.read_bytes())
        record['generation'] = '../ru_ru/' + folder.name
        pointer.write_bytes(encoded(record))
        self.assertFalse(local_terms().loaded)
        self.assertNotEqual(download_terms(*PAIR), folder)

    def test_serialized_request(self):
        download_terms(*PAIR)
        cache, config = Mock(), Mock()
        config.getboolean.return_value = False
        config.getint.return_value = 10
        cache.get.return_value = (None, False)
        service = TranslationService('ai', cache, config)
        service.mc_version = PAIR[0]
        engine = OpenRouterEngine('', 'offline', api_url='https://invalid.invalid', context='fixture', retries=1)
        target = dict(api='ru', name='Russian', regex='[А-Яа-яЁё]', file='ru_ru')
        callbacks = EngineCallbacks(lambda: True, Mock(), Mock(), Mock(), Mock(), Mock())
        with patch.object(service, '_build_engine', return_value=engine), patch('requests.post') as post:
            response = post.return_value
            response.status_code = 200
            response.json.return_value = {'choices': [{'message': {'content': encoded({'a': 'Лунолит'}).decode()}}]}
            service.translate_dict({'a': 'Moonstone'}, target, callbacks, context='fixture')
            body = requests.Request('POST', post.call_args.args[0], json=post.call_args.kwargs['json']).prepare().body
            self.assertIn('moonstone → Лунолит', json.loads(body)['messages'][0]['content'])

    def test_gui_download(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtTest import QTest
        from mineai.gui_qt.main_window import TranslatorQtWindow
        app = QApplication.instance() or QApplication([])
        window = TranslatorQtWindow()
        try:
            window.version_combo.setCurrentText(PAIR[0])
            window.download_button.click()
            for _ in range(300):
                QTest.qWait(10)
                if window.download_button.isEnabled():
                    break
            self.assertTrue(window.download_button.isEnabled())
            self.assertIn(str(self.home), window.resources_status.text())
            self.assertEqual(local_terms().count, 1)
        finally:
            window.close()
            app.processEvents()
