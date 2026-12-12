# -*- mode: python ; coding: utf-8 -*-
# 单文件管理员版打包配置（当前 D 盘交付版用的就是这个）
# 所有依赖打包进 1 个 exe，运行时解压到临时目录；新版 PyInstaller 下 onefile+uac_admin 已验证正常
# 用法: python -m PyInstaller onefile_admin.spec --noconfirm --distpath dist_oneadmin --workpath build_oneadmin
# 产物: dist_oneadmin/HWTempMonitor.exe (~12MB)，替换到 D:\硬件温度显示\硬件温度监控.exe

excluded = [
    'ssl', '_ssl', 'hashlib', '_hashlib',
    'lzma', '_lzma', 'bz2', '_bz2', 'zstandard', '_zstd',
    'decimal', '_decimal',
    'multiprocessing', 'concurrent',
    'sqlite3', 'asyncio', 'email', 'http', 'urllib', 'ftplib', 'html',
    'pydoc', 'unittest', 'doctest', 'logging', 'csv',
    'xml', 'pyexpat', 'xmlrpc', 'webbrowser',
    # 注意: 不可排除 socket/select（psutil 依赖），否则报 No module named 'socket'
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
    a.binaries,
    a.datas,
    [],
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
