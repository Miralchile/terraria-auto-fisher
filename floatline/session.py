"""Capture only the fishing area. All button presses pass the same focus check."""

import math
import time
from concurrent.futures import Future, ThreadPoolExecutor

import cv2
import mss
import numpy as np

from .fishing import Action, Fishing, Point, Window
from .sonar import Sonar


class Session:
    def __init__(
        self,
        desktop,
        window: Window,
        mark: Point,
        allowed: frozenset[int] | None,
        reader: Future[Sonar] | None,
        executor: ThreadPoolExecutor,
    ):
        self.desktop = desktop
        self.window = window
        self.aim = desktop.position()
        if math.dist(mark, self.aim) < 32:
            raise ValueError("请将鼠标移回瞄准点，离浮漂至少 32 像素后再开始。")
        desktop.check_window(window)
        self.rect = window.region(mark)
        point = (mark[0] - self.rect[0], mark[1] - self.rect[1])
        self.fishing = Fishing(point, allowed, time.monotonic())
        self.reader = reader
        self.executor = executor
        self.pending = None
        self.read_at = 0.0
        self.status = "等待浮漂稳定"
        self.reels = 0
        self.screen = mss.mss()

    def close(self):
        if self.pending is not None:
            self.pending.cancel()
        self.screen.close()

    def check(self):
        self.desktop.check_window(self.window)
        if math.dist(self.aim, self.desktop.position()) > 6:
            raise RuntimeError("鼠标位置改变，已停止。")

    def click(self):
        self.check()
        if self.desktop.pressed() & {"Esc", "]", "["}:
            raise RuntimeError("已停止。")
        self.desktop.button(True)
        try:
            time.sleep(0.065)
        finally:
            self.desktop.button(False)

    def scan(self, frame, now):
        if not self.reader.done():
            self.status = "正在加载本地声呐识别模型"
            return None
        if self.pending is not None:
            if not self.pending.done():
                return None
            result = self.pending.result()
            self.pending = None
            # A delayed inference must not act on a later bite.
            action = self.fishing.label(result if now - self.read_at < 0.65 else None, now)
            if action:
                return action
            item = self.fishing.confirmed_label
            self.status = f"放过 · {item.zh}" if item else "等待声呐提示"
        if now - self.read_at >= 0.12:
            x, y = self.fishing.point
            left = max(x - 220, 0)
            # A bright bobber can itself be recognized as a single Chinese glyph.
            # Only the floating name above it belongs in the OCR input.
            area = frame[: y - 8, left : x + 220]
            self.read_at = now
            self.pending = self.executor.submit(self.reader.result().read, area, x - left)
        return None

    def tick(self):
        self.check()
        frame = cv2.cvtColor(np.asarray(self.screen.grab(self.rect)), cv2.COLOR_BGRA2BGR)
        now = time.monotonic()
        was_ready = self.fishing.ready
        action = self.fishing.observe(frame, now)
        if self.fishing.ready:
            if not was_ready:
                self.status = "等待声呐提示" if self.reader else "等待咬钩"
            if self.reader:
                action = self.scan(frame, now)
        if action:
            self.click()
            if action is Action.REEL:
                self.reels += 1
                item = self.fishing.confirmed_label
                self.status = f"收竿 · {item.zh}" if item else "已收竿"
            else:
                self.status = "已抛竿，正在定位浮漂"
        return frame
