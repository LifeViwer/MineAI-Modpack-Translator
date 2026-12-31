"""Write the Windows version resource consumed by PyInstaller."""
from pathlib import Path

from mineai import VERSION, __version__

Path('build').mkdir(exist_ok=True)
Path('build/version.txt').write_text(f'''VSVersionInfo(
    ffi=FixedFileInfo(filevers={VERSION}, prodvers={VERSION}, mask=0x3f, flags=2, OS=0x40004, fileType=1),
    kids=[StringFileInfo([StringTable('040904B0', [
        StringStruct('ProductName', 'MineAI Modpack Translator'),
        StringStruct('FileDescription', 'MineAI Modpack Translator'),
        StringStruct('FileVersion', {__version__!r}),
        StringStruct('ProductVersion', {__version__!r}),
        StringStruct('OriginalFilename', 'MineAI_Translator.exe')
    ])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])]
)''', encoding='utf-8')
