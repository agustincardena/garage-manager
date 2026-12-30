# -*- mode: python ; coding: utf-8 -*-
import sys

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

sys.path.insert(0, SPECPATH)
from ui import __version__

version_numbers = (*map(int, __version__.split('.')), 0)
version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=version_numbers, prodvers=version_numbers),
    kids=[
        StringFileInfo([
            StringTable('040904B0', [
                StringStruct('FileDescription', 'Garage Manager'),
                StringStruct('FileVersion', __version__),
                StringStruct('InternalName', 'GarageManager'),
                StringStruct('OriginalFilename', 'GarageManager.exe'),
                StringStruct('ProductName', 'Garage Manager'),
                StringStruct('ProductVersion', __version__),
            ])
        ]),
        VarFileInfo([VarStruct('Translation', [0x0409, 1200])]),
    ],
)


a = Analysis(
    ['ui\\__main__.py'],
    pathex=[],
    binaries=[],
    datas=[('database/schema.sql', 'database'), ('locale', 'locale'), ('ui/theme/corporate_tokens.json', 'ui/theme'), ('ui/theme/style_config.json', 'ui/theme'), ('ui/theme/icons', 'ui/theme/icons')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GarageManager',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    icon='ui/theme/icons/app.ico',
    version=version_info,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='GarageManager',
)
