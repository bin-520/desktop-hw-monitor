# -*- coding: utf-8 -*-
"""
硬件温度小挂件
浅色迷你悬浮窗: CPU / 显卡 / 硬盘 / 主板 温度, 风扇转速, 内存与 CPU 占用
依赖: LibreHardwareMonitorLib.dll + HidSharp.dll (libs 目录), psutil
"""
import os
import sys
import time
import json
import ctypes
import threading

try:
    import tkinter as tk
except Exception:
    tk = None

import psutil

# ----------------------------------------------------------------------------
# 路径 / 权限
# ----------------------------------------------------------------------------
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", app_dir())
    return app_dir()


LIB_DIR = os.path.join(resource_dir(), "libs")
CFG_PATH = os.path.join(app_dir(), "hwmon.cfg.json")


def load_cfg():
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cfg(d):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f:
            json.dump(d, f)
    except Exception:
        pass


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def relaunch_as_admin():
    if getattr(sys, "frozen", False):
        exe = sys.executable
        params = " ".join('"%s"' % a for a in sys.argv[1:])
    else:
        exe = sys.executable
        params = '"%s"' % os.path.abspath(__file__)
        if sys.argv[1:]:
            params += " " + " ".join('"%s"' % a for a in sys.argv[1:])
    try:
        return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, app_dir(), 1) > 32
    except Exception:
        return False


def msgbox(text, flags=0x40):
    try:
        ctypes.windll.user32.MessageBoxW(None, text, "硬件温度", flags)
    except Exception:
        pass


def trim_memory():
    """压缩各进程工作集, 尽量把物理内存还给系统"""
    try:
        psapi = ctypes.WinDLL("psapi.dll")
    except Exception:
        return 0
    k32 = ctypes.windll.kernel32
    done = 0
    for proc in psutil.process_iter(["pid"]):
        pid = proc.info["pid"]
        if pid in (0, 4):
            continue
        h = k32.OpenProcess(0x0400 | 0x0100, False, pid)  # QUERY_INFORMATION | SET_QUOTA
        if not h:
            continue
        try:
            if psapi.EmptyWorkingSet(h):
                done += 1
        except Exception:
            pass
        finally:
            k32.CloseHandle(h)
    return done


# ----------------------------------------------------------------------------
# 传感器
# ----------------------------------------------------------------------------
class Sensors:
    def __init__(self):
        self.ok = False
        self.err = ""
        self.computer = None
        try:
            if LIB_DIR not in sys.path:
                sys.path.append(LIB_DIR)
            import clr
            clr.AddReference(os.path.join(LIB_DIR, "HidSharp.dll"))
            clr.AddReference(os.path.join(LIB_DIR, "LibreHardwareMonitorLib.dll"))
            from LibreHardwareMonitor.Hardware import Computer
            c = Computer()
            c.IsCpuEnabled = True
            c.IsGpuEnabled = True
            c.IsStorageEnabled = True
            c.IsMotherboardEnabled = True
            c.Open()
            self.computer = c
            self.ok = True
        except Exception as e:
            self.err = "%s: %s" % (type(e).__name__, e)

    def read(self):
        """返回 dict: cpu / gpu / disk / board 温度, fan 转速"""
        out = {"cpu": None, "gpu": None, "disk": None, "board": None, "fan": None}
        if not self.ok:
            return out
        try:
            for hw in self.computer.Hardware:
                try:
                    hw.Update()
                except Exception:
                    continue
                htype = str(hw.HardwareType)
                if htype == "Cpu":
                    for s in hw.Sensors:
                        if str(s.SensorType) == "Temperature" and str(s.Name) == "CPU Package":
                            if s.Value is not None:
                                out["cpu"] = float(s.Value)
                elif htype in ("GpuNvidia", "GpuAmd", "GpuIntel"):
                    for s in hw.Sensors:
                        if str(s.SensorType) == "Temperature" and str(s.Name) == "GPU Core":
                            if s.Value is not None:
                                out["gpu"] = float(s.Value)
                elif htype == "Storage":
                    for s in hw.Sensors:
                        if str(s.SensorType) == "Temperature" and s.Value is not None:
                            v = float(s.Value)
                            if out["disk"] is None or v > out["disk"]:
                                out["disk"] = v
                elif htype == "Motherboard":
                    # 温度与风扇都在 SuperIO 子设备里 (类型是 SuperIO, 不是 Motherboard)
                    for sub in hw.SubHardware:
                        try:
                            sub.Update()
                        except Exception:
                            continue
                        self._read_superio(sub, out)
        except Exception as e:
            self.err = str(e)
        return out

    @staticmethod
    def _read_superio(sub, out):
        temps = []
        fans = []
        for s in sub.Sensors:
            stype = str(s.SensorType)
            if s.Value is None:
                continue
            v = float(s.Value)
            if stype == "Temperature":
                if 5.0 < v < 110.0:
                    temps.append((str(s.Name), v))
            elif stype == "Fan":
                if v > 0:
                    fans.append(v)
        if temps:
            pick = None
            for name, v in temps:
                if name.endswith("#1"):
                    pick = v
                    break
            if pick is None:
                pick = max(v for _, v in temps)
            out["board"] = pick
        if fans:
            out["fan"] = max(fans)


# ----------------------------------------------------------------------------
# 配色 (浅色)
# ----------------------------------------------------------------------------
BG = "#f9fafc"
EDGE = "#d3d9e2"
LINE = "#eaedf2"
LABEL = "#3c4450"
VALUE_OK = "#3aa757"
VALUE_WARN = "#e0972f"
VALUE_BAD = "#e5533d"
VALUE_NA = "#9aa3b0"
TRACK = "#e7eaef"
TRACK_EDGE = "#d8dde5"
FILL = "#4cc35f"
LINK = "#2f7cf6"


def rrect_pts(x1, y1, x2, y2, r):
    r = max(0.0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    return [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]


def level_color(v, warn, bad):
    if v is None:
        return VALUE_NA
    if bad and v >= bad:
        return VALUE_BAD
    if warn and v >= warn:
        return VALUE_WARN
    return VALUE_OK


# ----------------------------------------------------------------------------
# 界面
# ----------------------------------------------------------------------------
class Widget:
    W, H = 174, 190
    ROWS = (
        # key, 标签, 单位, 预警, 危险, 满量程
        ("cpu", "CPU温度", "°C", 60, 85, 100),
        ("gpu", "显卡温度", "°C", 65, 85, 100),
        ("disk", "硬盘温度", "°C", 50, 65, 100),
        ("board", "主板温度", "°C", 55, 70, 100),
        ("fan", "风扇转速", "", 0, 0, 3000),
        ("mem", "内存使用", "%", 85, 95, 100),
        ("cpu_load", "CPU使用", "%", 85, 95, 100),
    )

    def __init__(self, root, sensors):
        self.root = root
        self.sensors = sensors
        self.running = True
        self.data = {}
        self.lock = threading.Lock()
        self.fresh = False
        self.topmost = True
        self.cfg = load_cfg()
        self._trimming = False

        try:
            dpi = ctypes.windll.user32.GetDpiForSystem()
        except Exception:
            dpi = 96
        self.scale = max(1.0, dpi / 96.0)

        self._build()
        threading.Thread(target=self._sample, daemon=True).start()
        self.root.after(200, self._tick)

    # -- 尺寸 --------------------------------------------------------------
    def u(self, v):
        return int(round(v * self.scale))

    def font(self, pt, weight="normal"):
        return ("Microsoft YaHei UI",
                -max(6, int(round(pt * self.scale * 96.0 / 72.0))), weight)

    def rrect(self, x1, y1, x2, y2, r, fill, outline="", width=1):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.cv.create_polygon(pts, smooth=True, splinesteps=20, fill=fill,
                                      outline=outline, width=width)

    # -- 构建 --------------------------------------------------------------
    def _build(self):
        u = self.u
        r = self.root
        r.overrideredirect(True)
        r.configure(bg=BG)
        r.attributes("-topmost", self.topmost)
        r.bind("<Escape>", lambda e: self.quit())

        w, h = u(self.W), u(self.H)
        self.cv = tk.Canvas(r, width=w, height=h, bg=BG, highlightthickness=0, bd=0)
        self.cv.pack()

        x, y = self.cfg.get("x"), self.cfg.get("y")
        sw, sh = r.winfo_screenwidth(), r.winfo_screenheight()
        if not isinstance(x, int) or not isinstance(y, int):
            x, y = sw - w - u(60), u(120)
        x = max(0, min(x, sw - w))
        y = max(0, min(y, sh - h))
        r.geometry("%dx%d+%d+%d" % (w, h, x, y))

        c = self.cv
        self.rrect(u(1), u(1), w - u(1), h - u(1), u(10), BG, EDGE, 1)

        self.rows = []
        n = len(self.ROWS)
        for i, (_, name, _, _, _, _) in enumerate(self.ROWS):
            cy = u(16) + i * u(22)
            c.create_text(u(8), cy, text=name + ":", anchor="w", fill=LABEL,
                          font=self.font(9))
            val = c.create_text(u(62), cy, text="--", anchor="w", fill=VALUE_NA,
                                font=self.font(9, "bold"))
            ty = cy - u(4)
            self.rrect(u(102), ty, u(166), ty + u(9), u(4), TRACK, TRACK_EDGE, 1)
            fill = c.create_polygon(rrect_pts(u(103), ty + u(1), u(104), ty + u(8), u(3)),
                                    smooth=True, splinesteps=12, fill=FILL, outline="")
            if i < n - 1:
                ly = cy + u(11)
                c.create_line(u(8), ly, u(166), ly, fill=LINE, width=1)
            self.rows.append((val, fill, ty))

        c.create_line(u(8), u(164), u(166), u(164), fill=LINE, width=1)

        # 底部链接
        self.links = {}
        for key, text, cmd, x0 in (("trim", "优化内存", self.optimize_memory, u(8)),
                                   ("top", "置顶", self.toggle_top, u(60)),
                                   ("exit", "退出", self.quit, u(94))):
            t = c.create_text(x0, u(178), text=text, anchor="w", fill=LINK,
                              font=self.font(9))
            c.tag_bind(t, "<Button-1>", lambda e, f=cmd: f())
            c.tag_bind(t, "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind(t, "<Leave>", lambda e: c.configure(cursor=""))
            self.links[key] = t

        c.bind("<Button-1>", self._drag_start)
        c.bind("<B1-Motion>", self._drag_move)
        c.bind("<Button-3>", self._menu)

    # -- 交互 --------------------------------------------------------------
    def _drag_start(self, e):
        self._drag = (e.x_root - self.root.winfo_x(), e.y_root - self.root.winfo_y())

    def _drag_move(self, e):
        self.root.geometry("+%d+%d" % (e.x_root - self._drag[0], e.y_root - self._drag[1]))

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label="优化内存", command=self.optimize_memory)
        m.add_command(label="置顶开关", command=self.toggle_top)
        m.add_separator()
        m.add_command(label="退出", command=self.quit)
        try:
            m.tk_popup(e.x_root, e.y_root)
        finally:
            m.grab_release()

    def toggle_top(self):
        self.topmost = not self.topmost
        self.root.attributes("-topmost", self.topmost)
        self.cv.itemconfigure(self.links["top"], fill=LINK if self.topmost else VALUE_NA)

    def optimize_memory(self):
        if self._trimming:
            return
        self._trimming = True
        self.cv.itemconfigure(self.links["trim"], text="优化中…", fill=VALUE_WARN)
        threading.Thread(target=self._do_trim, daemon=True).start()

    def _do_trim(self):
        trim_memory()
        self.root.after(0, self._trim_done)

    def _trim_done(self):
        self.cv.itemconfigure(self.links["trim"], text="已优化", fill=VALUE_OK)
        self.root.after(2200, self._trim_reset)

    def _trim_reset(self):
        self._trimming = False
        if self.running:
            self.cv.itemconfigure(self.links["trim"], text="优化内存", fill=LINK)

    def quit(self):
        try:
            self.cfg = {"x": self.root.winfo_x(), "y": self.root.winfo_y()}
            save_cfg(self.cfg)
        except Exception:
            pass
        self.running = False
        try:
            self.root.destroy()
        except Exception:
            pass

    # -- 采样 --------------------------------------------------------------
    def _sample(self):
        psutil.cpu_percent(None)
        while self.running:
            t0 = time.time()
            d = self.sensors.read()
            d["mem"] = psutil.virtual_memory().percent
            d["cpu_load"] = psutil.cpu_percent(None)
            with self.lock:
                self.data = d
                self.fresh = True
            time.sleep(max(0.2, 1.0 - (time.time() - t0)))

    def _tick(self):
        if not self.running:
            return
        with self.lock:
            d = self.data if self.fresh else None
            self.fresh = False
        if d:
            self._render(d)
        self.root.after(400, self._tick)

    # -- 渲染 --------------------------------------------------------------
    def _render(self, d):
        c = self.cv
        for (key, _, unit, warn, bad, full), (val_id, fill_id, ty) in zip(self.ROWS, self.rows):
            v = d.get(key)
            text = ("%.0f %s" % (v, unit)).strip() if v is not None else "--"
            col = level_color(v, warn, bad)
            c.itemconfigure(val_id, text=text, fill=col)
            frac = 0.0 if v is None else max(0.0, min(1.0, v / float(full)))
            x0, x1 = self.u(103), self.u(166)
            end = max(x0 + (x1 - x0 - self.u(1)) * frac, x0 + self.u(1.2))
            c.coords(fill_id, *rrect_pts(x0, ty + self.u(1), end, ty + self.u(8), self.u(3.5)))
            c.itemconfigure(fill_id, fill=FILL if col == VALUE_OK else col)


def main():
    if tk is None:
        msgbox("当前 Python 缺少 tkinter, 无法显示界面。", 0x10)
        return
    if "--no-elevate" not in sys.argv and not is_admin():
        if relaunch_as_admin():
            return
    try:
        root = tk.Tk()
        sensors = Sensors()
        Widget(root, sensors)
        root.mainloop()
        try:
            if sensors.computer:
                sensors.computer.Close()
        except Exception:
            pass
        os._exit(0)
    except Exception:
        import traceback
        msgbox("程序遇到错误:\n\n" + traceback.format_exc()[-1000:], 0x10)


if __name__ == "__main__":
    main()
