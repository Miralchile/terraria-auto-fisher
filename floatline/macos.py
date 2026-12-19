"""macOS screen points, Quartz keyboard events and permission checks."""

import AppKit
import ApplicationServices as AX
import Quartz as CG

from .fishing import Point, Window

KEYS = {"[": 33, "]": 30, "Esc": 53}
SOURCE = CG.kCGEventSourceStateCombinedSessionState


def missing_permissions() -> list[str]:
    missing = []
    if not AX.AXIsProcessTrusted():
        missing.append("辅助功能")
    if not CG.CGPreflightScreenCaptureAccess():
        missing.append("屏幕录制")
    if not CG.CGPreflightListenEventAccess():
        missing.append("输入监控")
    return missing


def request_permission():
    if not AX.AXIsProcessTrusted():
        AX.AXIsProcessTrustedWithOptions({AX.kAXTrustedCheckOptionPrompt: True})
    elif not CG.CGPreflightScreenCaptureAccess():
        CG.CGRequestScreenCaptureAccess()
    elif not CG.CGPreflightListenEventAccess():
        CG.CGRequestListenEventAccess()


def pressed() -> set[str]:
    return {key for key, code in KEYS.items() if CG.CGEventSourceKeyState(SOURCE, code)}


def position() -> Point:
    p = CG.CGEventGetLocation(CG.CGEventCreate(None))
    return round(p.x), round(p.y)


def check_window(target: Window | None = None) -> Window:
    app = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    if (
        app is None
        or app.bundleURL() is None
        or app.bundleURL().lastPathComponent().casefold() != "terraria.app"
    ):
        raise RuntimeError("请切到原版 Terraria.app 窗口。")
    if CG.CGEventSourceButtonState(SOURCE, CG.kCGMouseButtonLeft):
        raise RuntimeError("检测到手动点击，已停止。")
    cursor = position()
    windows = CG.CGWindowListCopyWindowInfo(
        CG.kCGWindowListOptionOnScreenOnly | CG.kCGWindowListExcludeDesktopElements,
        CG.kCGNullWindowID,
    )
    for info in windows:
        b = info[CG.kCGWindowBounds]
        x, y = int(b["X"]), int(b["Y"])
        window = Window(
            int(info[CG.kCGWindowNumber]), x, y, x + int(b["Width"]), y + int(b["Height"])
        )
        if not window.contains(cursor):
            continue
        if info[CG.kCGWindowOwnerPID] != app.processIdentifier():
            raise RuntimeError("鼠标已离开游戏区域。")
        if target is not None and window != target:
            raise RuntimeError("窗口发生变化，请按 [ 重新标记。")
        return window
    raise RuntimeError("没有找到鼠标下的游戏窗口。")


def running() -> bool:
    return any(
        app.bundleURL() is not None
        and app.bundleURL().lastPathComponent().casefold() == "terraria.app"
        for app in AppKit.NSWorkspace.sharedWorkspace().runningApplications()
    )


def move(point: Point):
    error = CG.CGWarpMouseCursorPosition(point)
    if error != CG.kCGErrorSuccess:
        raise RuntimeError(f"无法将指针移回抛竿位置（Quartz {error}）。")


# ANSI virtual key codes from Carbon/HIToolbox/Events.h.
CODES = {"K": 40, "L": 37, "P": 35, "O": 31}


def key_event(key: str, down: bool):
    code = CODES[key]
    if down and any(
        CG.CGEventSourceKeyState(SOURCE, k) for k in (code, 54, 55, 56, 58, 59, 60, 61, 62)
    ):
        raise RuntimeError(f"请松开 {key} 和组合键，关闭聊天框后重新开始。")
    event = CG.CGEventCreateKeyboardEvent(None, code, down)
    if event is None:
        raise RuntimeError(f"Quartz 无法创建 {key} 键盘事件。")
    CG.CGEventPost(CG.kCGHIDEventTap, event)
