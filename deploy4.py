# -*- coding: utf-8 -*-
"""部署新构建到 硬件温度监控 目录"""
import os
import shutil

APP = "\u786c\u4ef6\u6e29\u5ea6\u76d1\u63a7"
NEW = os.path.join("dist", "HWTempMonitor")
TMP = "_old3"

if os.path.isdir(APP):
    try:
        shutil.rmtree(APP)
    except Exception:
        if os.path.isdir(TMP):
            shutil.rmtree(TMP, ignore_errors=True)
        os.rename(APP, TMP)

os.rename(NEW, APP)

src = os.path.join(APP, "HWTempMonitor.exe")
if os.path.exists(src):
    os.replace(src, os.path.join(APP, APP + ".exe"))

readme = """硬件温度  使用说明
=====================================
双击 “%s.exe” 启动，会自动申请管理员权限（读 CPU / 主板 / 硬盘温度必须）。
· 五行实时数据：CPU 温度、主板温度、硬盘温度、内存使用、CPU 使用
· 鼠标拖动窗口可移动位置，关闭后下次打开回到原位
· 底部“置顶”切换窗口是否总在最前，“退出”关闭程序
· 右键窗口也有置顶/退出菜单
· 主板温度取自主板 Super I/O 芯片（Nuvoton NCT6798D）的 Temperature #1
""" % APP
with open(os.path.join(APP, "\u4f7f\u7528\u8bf4\u660e.txt"), "w", encoding="utf-8") as f:
    f.write(readme)

print("deployed:", sorted(os.listdir(APP)))
