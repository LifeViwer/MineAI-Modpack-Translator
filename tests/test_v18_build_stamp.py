import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from mineai import build_info


class BuildStampTests(unittest.TestCase):
    def test_ci_stamp_in_resource_and_runtime(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([sys.executable, str(root / 'build_version.py')], cwd=tmp, check=True,
                           env=dict(os.environ, GITHUB_SHA='a' * 40, GITHUB_RUN_NUMBER='123'))
            build = Path(tmp) / 'build'
            with patch.object(build_info, '__file__', str(build / 'build_info.py')):
                stamp = build_info.build_stamp()
            self.assertRegex(stamp, r'^#123 · \d{4}-\d\d-\d\d \d\d:\d\d UTC · a{40}$')
            self.assertIn(stamp, (build / 'version.txt').read_text(encoding='utf-8'))
            self.assertIn('build/build-stamp.txt;mineai', (root / 'build.bat').read_text())
