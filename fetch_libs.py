# -*- coding: utf-8 -*-
"""
下载程序运行所需的两个第三方 .NET DLL 到 libs/ 目录。

    python fetch_libs.py

来源是 nuget.org 的官方包（nupkg 本质就是 zip）：
    LibreHardwareMonitorLib 0.9.4  -> libs/LibreHardwareMonitorLib.dll
    HidSharp 2.1.0                -> libs/HidSharp.dll

仓库不放二进制文件，所以首次运行前需要执行一次本脚本。
"""
import io
import os
import sys
import zipfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.join(HERE, "libs")

# (包名, 版本, [按优先级尝试的包内路径], 目标文件名)
PKGS = [
    ("LibreHardwareMonitorLib", "0.9.4",
     ["lib/net472/LibreHardwareMonitorLib.dll",
      "lib/netstandard2.0/LibreHardwareMonitorLib.dll",
      "lib/net45/LibreHardwareMonitorLib.dll"],
     "LibreHardwareMonitorLib.dll"),
    ("HidSharp", "2.1.0",
     ["lib/net45/HidSharp.dll",
      "lib/netstandard2.0/HidSharp.dll",
      "lib/netstandard1.0/HidSharp.dll"],
     "HidSharp.dll"),
]

URL = "https://www.nuget.org/api/v2/package/{name}/{ver}"


def fetch(name, ver, candidates, target):
    url = URL.format(name=name, ver=ver)
    print("下载 %s %s ..." % (name, ver))
    req = urllib.request.Request(url, headers={"User-Agent": "fetch-libs/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        blob = resp.read()
    print("  包大小 %.1f KB" % (len(blob) / 1024.0))

    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        names = set(zf.namelist())
        picked = None
        for path in candidates:
            if path in names:
                picked = path
                break
        if picked is None:
            print("  [失败] 包里没找到预期 DLL，包内文件示例：")
            for n in sorted(names)[:20]:
                print("    " + n)
            return False
        data = zf.read(picked)

    out = os.path.join(LIB_DIR, target)
    with open(out, "wb") as f:
        f.write(data)
    print("  -> %s  (%s, %.1f KB)" % (out, picked, len(data) / 1024.0))
    return True


def main():
    os.makedirs(LIB_DIR, exist_ok=True)
    ok = True
    for name, ver, candidates, target in PKGS:
        try:
            ok = fetch(name, ver, candidates, target) and ok
        except Exception as e:
            print("  [失败] %s: %s" % (type(e).__name__, e))
            ok = False

    if ok:
        print("\n完成，libs/ 已就绪，可以运行：python mini.py")
        return 0
    print("\n有文件下载失败。可手动到 nuget.org 下载 nupkg（zip）后解压对应 DLL 到 libs/。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
