"""Write the Windows version resource consumed by PyInstaller."""
from datetime import datetime, timezone
import os
import subprocess
from pathlib import Path

from mineai import VERSION, __version__

def git(*args):
    try:
        return subprocess.check_output(['git', *args], stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return 'unknown'


sha = os.getenv('GITHUB_SHA') or git('rev-parse', 'HEAD')
number = os.getenv('GITHUB_RUN_NUMBER') or git('rev-list', '--count', 'HEAD')
date = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
stamp = f'#{number} · {date} · {sha}'
Path('build').mkdir(exist_ok=True)
Path('build/build-stamp.txt').write_text(stamp, encoding='utf-8')
Path('build/version.txt').write_text(f'''VSVersionInfo(
    ffi=FixedFileInfo(filevers={VERSION}, prodvers={VERSION}, mask=0x3f, flags=2, OS=0x40004, fileType=1),
    kids=[StringFileInfo([StringTable('040904B0', [
        StringStruct('Comments', {stamp!r}),
        StringStruct('ProductName', 'MineAI Modpack Translator'),
        StringStruct('FileDescription', 'MineAI Modpack Translator'),
        StringStruct('FileVersion', {__version__!r}),
        StringStruct('ProductVersion', {__version__!r}),
        StringStruct('OriginalFilename', 'MineAI_Translator.exe')
    ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)''', encoding='utf-8')
