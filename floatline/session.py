"""Run one fishing spot. Key-down, key-up and image observations use separate ticks."""

import math
import time
from concurrent.futures import Future, ProcessPoolExecutor

import cv2
import mss
import numpy as np

from .fishing import SONAR_MAX_AGE, Action, Fishing, Point, Window
from .sonar import Reading, read


class Session:
    def __init__(
        self,
        desktop,
        window: Window,
        mark: Point | None,
        allowed: frozenset[int] | None,
        reader: Future[None] | None,
        executor: ProcessPoolExecutor,
        key: str,
    ):
        if allowed == frozenset():
            raise ValueError("请至少选择一种声呐渔获。")
        desktop.check_window(window)
        self.desktop = desktop
        self.window = window
        self.key = key
        self.aim = self.cursor = desktop.position()
        self.allowed = allowed
        self.reader = reader
        self.executor = executor
        self.pending = self.read_point = self.label_box = None
        self.read_at = self.grab_at = 0.0
        self.release_at = self.cast_at = self.park_at = None
        self.first_cast = self.before_cast = self.fishing = None
        self.status = "松开 ] 后抛出第一竿"
        self.sonar_note = ""
        if mark is not None:
            self.mark(mark)
        self.screen = mss.mss()

    @property
    def reels(self):
        return self.fishing.reels if self.fishing else 0

    def release(self):
        if self.release_at is not None:
            self.release_at = None
            self.desktop.key_event(self.key, False)

    def close(self):
        if self.pending is not None:
            self.pending.cancel()
        try:
            self.release()
        finally:
            self.screen.close()

    def check(self):
        self.desktop.check_window(self.window)
        # The first throw is followed by a deliberate move to mark the float.
        if self.first_cast is not None and self.fishing is None:
            return
        if math.dist(self.cursor, self.desktop.position()) > 6:
            raise RuntimeError("鼠标位置改变，已停止。")

    def press(self):
        self.check()
        if self.desktop.pressed():
            raise RuntimeError("检测到停止键。")
        self.desktop.key_event(self.key, True)
        self.release_at = time.monotonic() + 0.12

    def move(self, point: Point):
        if self.desktop.position() != point:
            self.desktop.move(point)
        self.cursor = point

    def mark(self, point: Point):
        self.desktop.check_window(self.window)
        self.rect = self.window.region(point, sonar=self.allowed is not None)
        left, top, right, bottom = self.rect
        x, y = point
        water = None
        if self.before_cast is not None:
            dx, dy = self.window.left, self.window.top
            water = self.before_cast[top - dy : bottom - dy, left - dx : right - dx].copy()
            self.before_cast = None
        self.park = self.aim
        # A game cursor over the bobber hides the very movement we need to see.
        # Keep the exact aim for the throw and park below the float while observing.
        ax, ay = self.aim
        if (abs(ax - x) < 36 and abs(ay - y) < 36) or (
            self.reader and left < ax < right and top < ay <= y
        ):
            self.park = (x, y + 58)
            if self.park[1] >= self.window.bottom:
                side = 1 if x < (self.window.left + self.window.right) / 2 else -1
                self.park = (x + side * min(245, (self.window.right - self.window.left) // 3), y)
        self.move(self.park)
        self.status = "正在确认浮漂入水"
        cursor = (ax - left, ay - top) if self.park != self.aim else None
        self.fishing = Fishing(
            (x - left, y - top), self.allowed, time.monotonic() + 0.2, water, cursor
        )

    def grab(self, rect):
        return cv2.cvtColor(np.asarray(self.screen.grab(rect)), cv2.COLOR_BGRA2BGR)

    def accept_readings(self, readings: tuple[Reading, ...], now: float):
        self.label_box = None
        # Don't confirm a name from an earlier bite or another location.
        expired = now - self.read_at >= SONAR_MAX_AGE
        if expired or abs(self.fishing.point[0] - self.read_point[0]) > 12:
            self.fishing.label(None, now)
            if expired:
                self.status = self.sonar_note = "声呐识别超时"
            else:
                self.status = "已跟随浮漂移动"
            return None
        matches = [entry for entry in readings if entry.item is not None]
        found = matches[0] if len(matches) == 1 else None
        previous = self.fishing.previous_label
        action = self.fishing.label(found.item if found else None, now)
        if found:
            self.label_box = found.box
            if action:
                self.sonar_note = f"最近识别 · {found.item.zh}　已命中白名单"
            elif self.fishing.confirmed_label:
                self.status = f"放过 · {found.item.zh}（未勾选）"
                self.sonar_note = f"最近识别 · {found.item.zh}　未勾选，已放过"
            else:
                self.status = f"读到 · {found.item.zh}，正在确认"
        elif len(matches) > 1:
            self.status = self.sonar_note = "同时出现多个名称，等待下一次"
        elif readings:
            text = max(readings, key=lambda entry: entry.score).text
            self.status = self.sonar_note = f"未可靠匹配 · {text[:18]}"
        else:
            if previous and not self.sonar_note:
                self.sonar_note = f"仅一次读到 {previous.zh}，未收竿"
            self.status = "等待声呐提示"
        return action

    def scan(self, frame, now):
        if not self.reader.done():
            self.status = "正在加载本地声呐识别模型"
            return None
        self.reader.result()  # Re-raise a worker startup failure.
        if self.pending is not None:
            if not self.pending.done():
                return None
            action = self.accept_readings(self.pending.result(), now)
            self.pending = None
            if action:
                return action
        if now - self.read_at >= 0.075:
            self.read_at = now
            self.read_point = self.fishing.point
            x, y = self.read_point
            self.pending = self.executor.submit(read, frame[: y - 6], x)
        return None

    def tick(self):
        now = time.monotonic()
        if self.release_at is not None and now >= self.release_at:
            self.release()
        self.check()
        if self.fishing is None:
            if self.first_cast is None:
                if not self.desktop.pressed():
                    w = self.window
                    self.before_cast = self.grab((w.left, w.top, w.right, w.bottom))
                    self.press()
                    self.first_cast = time.monotonic()
                    self.status = f"已发出 {self.key}。浮漂落稳后，指向它按 [。"
            elif now - self.first_cast > 30:
                raise RuntimeError(f"尚未标记浮漂。未抛出时，请在游戏里手按 {self.key} 测试。")
            return None

        if self.cast_at is not None and now >= self.cast_at:
            self.press()
            self.cast_at = None
            self.park_at = now + 0.35
            self.status = "已发出抛竿键，正在确认浮漂入水"
        if self.park_at is not None and now >= self.park_at:
            self.move(self.park)
            self.park_at = None
        if now < self.grab_at:
            return None
        self.grab_at = now + 0.048
        frame = self.grab(self.rect)
        was_ready = self.fishing.ready
        action = self.fishing.observe(frame, now)
        if self.fishing.ready:
            if not was_ready:
                self.status = "等待声呐提示" if self.reader else "等待咬钩"
            if self.reader:
                action = self.scan(frame, now)
        if action is Action.REEL:
            self.press()
            item = self.fishing.confirmed_label
            self.status = f"正在确认收竿 · {item.zh}" if item else "正在确认收竿"
        elif action is Action.CAST:
            self.label_box = None
            self.check()
            self.move(self.aim)
            self.cast_at = now + 0.10
            self.status = "浮漂已收回，准备重抛"
        return frame
