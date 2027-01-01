"""Read the build stamp bundled by PyInstaller, never the user's working directory."""
from pathlib import Path


def build_stamp() -> str:
    try:
        return Path(__file__).with_name('build-stamp.txt').read_text(encoding='utf-8').strip()
    except OSError:
        return 'source'
