"""Linux offline benchmark. Set PYTHONPATH to the target checkout. One size per process."""
import json
import os
import resource
import sys
import tempfile
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from mineai import __version__
from mineai.cache import TranslationCache
from mineai.engines.base import EngineCallbacks
from mineai.engines.openrouter import OpenRouterEngine
from mineai.engines.service import TranslationService
from mineai.local_terms import local_terms


class Settings:
    def get(self, section, key, *args):
        return {'model': 'yandexgpt-5-lite-8b-instruct', 'api_key': 'offline',
                'api_url': 'http://127.0.0.1:1234/v1/chat/completions'}.get(key, '')

    def getboolean(self, *args):
        return False

    def getint(self, *args):
        return 1


def run(n):
    calls = 0

    def reply(self, prompt, *args, **kwargs):
        nonlocal calls
        calls += 1
        data = json.loads(prompt.split('\n\nDATA:\n')[1])
        return json.dumps({k: v.replace('House number', 'Дом номер').replace(' for ', ' для ')
                           for k, v in data.items()})

    os.environ['MINEAI_MC_LANG_DIR'] = os.getcwd()
    for lang, word in [('en_us', 'House'), ('ru_ru', 'Дом')]:
        Path(lang + '.json').write_text(json.dumps({'block.minecraft.house': word}))
    t = perf_counter()
    assert local_terms().loaded
    terms = perf_counter() - t
    source = {f'item.demo.{i}': f'House number {i} for %s' for i in range(n)}
    ru = {'api': 'ru', 'name': 'Russian', 'file': 'ru_ru', 'regex': '[А-Яа-яЁё]'}
    cb = EngineCallbacks(lambda: True, lambda: None, lambda *a: None, lambda *a: None)
    results = []
    for phase in ('cold', 'warm'):
        calls = 0
        t = perf_counter()
        cache = TranslationCache('test.json')
        load = perf_counter() - t
        service = TranslationService('ai', cache, Settings(), ai_provider='openrouter', ai_batch=10)
        t = perf_counter()
        with patch.object(OpenRouterEngine, '_request', reply):
            out = service.translate_dict(source, ru, cb)
        elapsed = perf_counter() - t
        assert len(out) == n and all(out[f'item.demo.{i}'] == f'Дом номер {i} для %s' for i in range(n))
        cache.save()
        results.append((phase, round(load, 4), round(elapsed, 4), calls, calls - (n // 10 if phase == 'cold' else 0)))
    print(__version__, n, round(terms * 1000, 3), results, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as folder:
        try:
            os.chdir(folder)
            run(int(sys.argv[1]))
        finally:
            os.chdir(cwd)
