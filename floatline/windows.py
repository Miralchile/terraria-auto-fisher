"""Win32 front-window, hotkeys and keyboard scan codes."""

import ctypes as ct
from ctypes import wintypes as wt

import psutil
import win32api
import win32con
import win32gui
import win32process

from .fishing import Point, Window

KEYS = {"[": 0xDB, "]": 0xDD, "Esc": win32con.VK_ESCAPE}


def pressed() -> set[str]:
    return {key for key, code in KEYS.items() if win32api.GetAsyncKeyState(code) & 0x8000}


def position() -> Point:
    return win32api.GetCursorPos()


def check_window(target: Window | None = None) -> Window:
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd or (target is not None and target.handle != hwnd):
        raise RuntimeError("已离开泰拉瑞亚。")
    if target is None:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if psutil.Process(pid).name().casefold() != "terraria.exe":
            raise RuntimeError("请切到原版泰拉瑞亚窗口。")
    _, _, width, height = win32gui.GetClientRect(hwnd)
    x, y = win32gui.ClientToScreen(hwnd, (0, 0))
    window = Window(hwnd, x, y, x + width, y + height)
    if target is not None and window != target:
        raise RuntimeError("游戏窗口已移动或缩放，请按 [ 重新标记。")
    cursor = position()
    if not window.contains(cursor) or win32gui.WindowFromPoint(cursor) != hwnd:
        raise RuntimeError("鼠标已离开游戏区域。")
    if win32api.GetAsyncKeyState(win32con.VK_LBUTTON) & 0x8000:
        raise RuntimeError("检测到手动点击，已停止。")
    return window


def running() -> bool:
    return any(
        p.info["name"] and p.info["name"].casefold() == "terraria.exe"
        for p in psutil.process_iter(["name"])
    )


def move(point: Point):
    win32api.SetCursorPos(point)


class KeyboardInput(ct.Structure):
    _fields_ = [
        ("vk", wt.WORD),
        ("scan", wt.WORD),
        ("flags", wt.DWORD),
        ("time", wt.DWORD),
        ("extra", ct.c_size_t),
    ]


class InputData(ct.Union):
    # Win32 INPUT also reserves space for the larger MOUSEINPUT struct.
    _fields_ = [("keyboard", KeyboardInput), ("storage", ct.c_byte * 32)]


class Input(ct.Structure):
    _fields_ = [("kind", wt.DWORD), ("data", InputData)]


user32 = ct.WinDLL("user32", use_last_error=True)
send_input = user32.SendInput
send_input.argtypes = (wt.UINT, ct.POINTER(Input), ct.c_int)
send_input.restype = wt.UINT


def key_event(key: str, down: bool):
    if down and any(
        win32api.GetAsyncKeyState(k) & 0x8000
        for k in (
            ord(key),
            win32con.VK_CONTROL,
            win32con.VK_SHIFT,
            win32con.VK_MENU,
            win32con.VK_LWIN,
            win32con.VK_RWIN,
        )
    ):
        raise RuntimeError(f"请松开 {key} 和组合键，关闭聊天框后重新开始。")
    scan = user32.MapVirtualKeyW(ord(key), 0)
    if not scan:
        raise RuntimeError(f"键盘布局没有 {key} 对应的扫描码。")
    flags = 0x0008  # KEYEVENTF_SCANCODE
    if not down:
        flags |= win32con.KEYEVENTF_KEYUP
    event = Input(1, InputData(keyboard=KeyboardInput(0, scan, flags, 0, 0)))
    ct.set_last_error(0)
    if send_input(1, ct.byref(event), ct.sizeof(event)) != 1:
        error = ct.get_last_error()
        if error:
            raise ct.WinError(error)
        raise RuntimeError(f"Windows 未接收 {key}。请以普通权限运行游戏和浮标。")
