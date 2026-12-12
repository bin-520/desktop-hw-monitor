# -*- mode: python ; coding: utf-8 -*-
# 精简版打包配置：排除程序未使用的模块（加密/压缩/多进程等），体积从 29MB 降到 ~24.8MB
# 用法: python -m PyInstaller slim.spec --noconfirm --distpath dist_slim --workpath build_slim
# 注意: 必须保留 json/tkinter/psutil/clr/socket/select（psutil 依赖 socket，排除会报
#        "No module named 'socket'" 崩溃）；已实测裁剪版 7 行数据显示正常。

excluded = [
    'ssl', '_ssl', 'hashlib', '_hashlib',
    'lzma', '_lzma', 'bz2', '_bz2', 'zstandard', '_zstd',
    'decimal', '_decimal',
    'multiprocessing', 'concurrent',
    'sqlite3', 'asyncio', 'email', 'http', 'urllib', 'ftplib', 'html',
    'pydoc', 'unittest', 'doctest', 'logging', 'csv',
    'xml', 'pyexpat', 'xmlrpc', 'webbrowser',
]

a = Analysis(
    ['mini.py'],
    pathex=[],
    binaries=[],
    datas=[('libs', 'libs'), ('icon.ico', '.')],
    hiddenimports=['clr', 'psutil'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excluded,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='HWTempMonitor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    uac_admin=True,
    icon=['icon.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='HWTempMonitor',
)
