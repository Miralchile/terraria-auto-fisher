"""Interactive check on an isolated Windows build runner, targeting only this window."""

import time

import win32api
import win32gui
from PySide6.QtWidgets import QApplication, QWidget

from floatline.bindings import FISH_KEYS
from floatline.windows import key_event


class Receiver(QWidget):
    def __init__(self):
        super().__init__()
        self.events = []
        self.setWindowTitle("Floatline keyboard test")

    def keyPressEvent(self, event):
        self.events.append((event.key(), "down", event.nativeScanCode()))

    def keyReleaseEvent(self, event):
        self.events.append((event.key(), "up", event.nativeScanCode()))


def pump_until(predicate):
    end = time.monotonic() + 3
    while time.monotonic() < end:
        QApplication.processEvents()
        if predicate():
            return
        time.sleep(0.01)
    raise RuntimeError(f"Keyboard test timed out. Received {window.events}")


if __name__ == "__main__":
    app = QApplication([])
    window = Receiver()
    window.show()
    window.activateWindow()
    hwnd = int(window.winId())
    pump_until(lambda: win32gui.GetForegroundWindow() == hwnd)
    for key in FISH_KEYS:
        window.events.clear()
        if win32gui.GetForegroundWindow() != hwnd:
            raise RuntimeError("The receiver lost focus before the test.")
        key_event(key, True)
        try:
            pump_until(lambda: len(window.events) > 0)
            time.sleep(0.12)
            if not win32api.GetKeyState(ord(key)) & 0x8000:
                raise RuntimeError(f"Receiver did not observe {key} in the keyboard state")
            if not win32api.GetAsyncKeyState(ord(key)) & 0x8000:
                raise RuntimeError(f"{key} was not held")
        finally:
            key_event(key, False)
        pump_until(lambda: len(window.events) > 1)
        code = window.events[0][2]
        print(key, window.events)
        if window.events != [(ord(key), "down", code), (ord(key), "up", code)] or not code:
            raise RuntimeError("Unexpected scan code or event order.")
        if win32api.GetAsyncKeyState(ord(key)) & 0x8000:
            raise RuntimeError(f"{key} remained held")
    window.close()
