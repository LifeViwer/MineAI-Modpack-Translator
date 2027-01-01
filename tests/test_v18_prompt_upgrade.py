import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from mineai import config
from mineai.engines import llm_common as prompts
from mineai.engines import llm_v2


class PromptUpgradeTests(unittest.TestCase):
    def test_both_stock_versions_upgrade_once_without_touching_custom_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompts.json'
            for technical in (prompts._LEGACY_PROMPTS['technical'], prompts._V2_TECHNICAL):
                saved = dict(prompts._LEGACY_PROMPTS, technical=technical, books=' custom {lang_name} ', extra='keep')
                del saved['quests']
                path.write_text(json.dumps(saved), encoding='utf-8')
                with patch.object(prompts, 'PROMPTS_FILE', str(path)):
                    upgraded = prompts.load_prompts()
                    self.assertEqual(upgraded, dict(llm_v2.get_default_prompts(), books=saved['books'], extra='keep'))
                    self.assertNotEqual(upgraded['mods'], saved['mods'])
                    self.assertNotEqual(upgraded['technical'], technical)
                    with patch.object(prompts, 'save_prompts') as write:
                        self.assertEqual(prompts.load_prompts(), upgraded)
                        write.assert_not_called()

    def test_custom_technical_and_invalid_file_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'prompts.json'
            with patch.object(prompts, 'PROMPTS_FILE', str(path)):
                custom = prompts._V2_TECHNICAL + ' custom'
                prompts.save_prompts({'technical': custom})
                self.assertEqual(prompts.load_prompts()['technical'], custom)
                path.write_text('{')
                self.assertEqual(prompts.load_prompts(), prompts.get_default_prompts())
                self.assertEqual(path.read_text(), '{')

    def test_old_settings_gain_defaults_without_losing_provider_or_extra_options(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'settings.ini'
            path.write_text('[OPENROUTER]\nmodel=mine\napi_key=fake\nextra=keep\n')
            with patch.object(config, 'SETTINGS_FILE', str(path)):
                config.ConfigManager()
                upgraded = config.ConfigManager()
                self.assertTrue(upgraded.get('OPENROUTER', 'api_url'))
                for key, value in [('model', 'mine'), ('api_key', 'fake'), ('extra', 'keep')]:
                    self.assertEqual(upgraded.get('OPENROUTER', key), value)
