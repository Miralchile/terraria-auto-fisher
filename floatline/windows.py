"""Win32 front-window, hotkey and mouse operations."""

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


def button(down: bool):
    event = win32con.MOUSEEVENTF_LEFTDOWN if down else win32con.MOUSEEVENTF_LEFTUP
    win32api.mouse_event(event, 0, 0, 0, 0)
