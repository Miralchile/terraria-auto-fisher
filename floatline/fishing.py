"""Fishing decisions. Use the visible float and line to confirm changes of state."""

from dataclasses import dataclass
from enum import Enum, auto

import cv2
import numpy as np

from .catalog import Catch

Point = tuple[int, int]
SONAR_RADIUS = 176
SONAR_MAX_AGE = 0.65


@dataclass(frozen=True)
class Window:
    handle: int
    left: int
    top: int
    right: int
    bottom: int

    def contains(self, point: Point) -> bool:
        x, y = point
        return self.left <= x < self.right and self.top <= y < self.bottom

    def region(self, point: Point, *, sonar: bool = False) -> tuple[int, int, int, int]:
        x, y = point
        if not (self.left + 18 <= x <= self.right - 18 and self.top + 18 <= y <= self.bottom - 18):
            raise ValueError("浮漂离窗口边缘太近，请换个落点重新标记。")
        # Leave room for both horizontal drift and the full length of a popup.
        half_width, above = (500, 200) if sonar else (240, 146)
        return (
            max(self.left, x - half_width),
            max(self.top, y - above),
            min(self.right, x + half_width),
            min(self.bottom, y + 50),
        )


class Action(Enum):
    REEL = auto()
    CAST = auto()


def patch(frame: np.ndarray, point: Point) -> np.ndarray:
    x, y = point
    return frame[y - 13 : y + 13, x - 16 : x + 16]


def edges(image: np.ndarray) -> np.ndarray:
    # Horizontal changes emphasize the float and line over a flat waterline.
    return cv2.Sobel(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), cv2.CV_32F, 1, 0)


def motion(current: np.ndarray, prior: np.ndarray) -> np.ndarray:
    # At night both the splash and the background get darker.
    threshold = np.clip(prior.max() * 0.14, 14, 32)
    return cv2.absdiff(current, prior).max(axis=2) > threshold


def dip(current: np.ndarray, prior: np.ndarray) -> bool:
    # Ripples can change many pixels along a narrow horizontal band, especially
    # when zoomed in. A dip or splash crosses several rows of the 32 x 26 patch.
    changed = motion(current, prior)
    return changed.mean() >= 0.08 and np.count_nonzero(changed.sum(axis=1) >= 3) >= 9


def line_visible(
    frame: np.ndarray, water: np.ndarray, point: Point, old_cursor: Point | None = None
) -> bool:
    # A fish pulls the float under the water while the line remains above it.
    # Look for a connected stroke above the surface, relative to the uncast scene.
    x, y = point
    left, top = max(0, x - 136), max(0, y - 64)
    area = np.s_[top : y - 7, left : x + 136]
    current, empty = frame[area], water[area]
    diff = cv2.absdiff(current, empty).max(axis=2)
    if old_cursor is not None:
        # The software cursor was at the aiming point in the first reference.
        cx, cy = old_cursor[0] - left, old_cursor[1] - top
        cv2.rectangle(diff, (cx - 8, cy - 8), (cx + 36, cy + 36), 0, -1)
    threshold = max(14, (float(current.max()) + float(empty.max())) * 0.10)
    stats = cv2.connectedComponentsWithStats((diff > threshold).astype(np.uint8))[2][1:]
    return any(
        max(w, h) >= 18 and h >= 4 and top + h >= len(current) - 10 for _, top, w, h, _ in stats
    )


class Fishing:
    """Follow one cast at a time. None means catch-all, an empty list never does."""

    def __init__(
        self,
        point: Point,
        allowed: frozenset[int] | None,
        now: float,
        water: np.ndarray | None = None,
        old_cursor: Point | None = None,
    ):
        if allowed == frozenset():
            raise ValueError("请至少选择一种声呐渔获。")
        self.origin = self.point = point
        self.allowed = allowed
        self.template = None
        self.previous = None
        self.ready = False
        self.stable_since = None
        self.before_motion = None
        self.pending_point = None
        self.previous_label = None
        self.previous_label_at = now
        self.confirmed_label = None
        self.water = water
        self.old_cursor = old_cursor
        self.line_seen = False
        self.reeling_since = self.clear_since = None
        self.reels = 0
        self.observe_at = now

    def locate(self, frame: np.ndarray, *, follow: bool = False) -> Point | None:
        x = self.point[0] if follow else self.origin[0]
        y = self.origin[1]
        radius = SONAR_RADIUS if self.allowed is not None else 126
        left, top = max(0, x - radius), max(0, y - 21)
        area = frame[top : y + 21, left : x + radius]
        scores = cv2.matchTemplate(edges(area), self.template, cv2.TM_CCOEFF_NORMED)
        _, score, _, (dx, dy) = cv2.minMaxLoc(scores)
        if score < (0.62 if follow else 0.54):
            return None
        return (left + dx + 16, top + dy + 13)

    def follow_float(self, frame: np.ndarray):
        # A skipped bite can leave the line in the water at a different x.
        # Match a settled float, never the moving text or a single splash.
        candidate = self.locate(frame, follow=True)
        last = self.pending_point
        self.pending_point = candidate
        if candidate is None or last is None:
            return
        x, y = candidate
        if abs(x - last[0]) > 5 or abs(y - last[1]) > 4 or abs(x - self.point[0]) <= 3:
            return
        if (
            self.water is not None
            and motion(patch(frame, candidate), patch(self.water, candidate)).mean() < 0.025
        ):
            return
        self.point = candidate
        self.previous_label = self.confirmed_label = None

    def settle(self, frame: np.ndarray, now: float):
        if now - self.observe_at > 8:
            raise RuntimeError("没有确认浮漂入水。请检查钓鱼键、鱼饵与落点，重新开始。")
        point = self.origin if self.template is None else self.locate(frame)
        if point is None or self.previous is None:
            self.stable_since = None
            return

        sample = patch(frame, point)
        if (
            abs(self.point[0] - point[0]) > 5
            or abs(self.point[1] - point[1]) > 4
            or dip(sample, patch(self.previous, point))
        ):
            self.stable_since = None
        self.point = point
        if self.stable_since is None:
            self.stable_since = now
        elif now - self.stable_since >= 0.40:
            if self.template is None:
                self.template = edges(sample)
                if self.template.std() < 9:
                    raise RuntimeError("浮漂特征太弱。请在亮处抛竿，对准浮漂中心重新标记。")
            if self.water is not None:
                if motion(sample, patch(self.water, point)).mean() < 0.025:
                    return
                self.line_seen = line_visible(frame, self.water, point, self.old_cursor)
            self.ready = True

    def check_reel(self, frame: np.ndarray, now: float) -> Action | None:
        elapsed = now - self.reeling_since
        if elapsed > 3.5:
            raise RuntimeError("未确认收竿，已暂停重抛。请检查钓鱼键和画面遮挡。")
        # With no pre-cast view (manual takeover) we cannot check the line.
        # Allow the full dip and splash to pass before learning the empty water.
        if elapsed < (0.65 if self.line_seen else 1.75):
            return None
        x, y = self.point
        # Test both the quiet and submerged float. An ignored key can leave either one.
        # A missed reel can leave the float sideways after the bite, including
        # on a manual first cast where there is no reference for the line.
        radius = SONAR_RADIUS if self.allowed is not None else 24
        area = edges(frame[max(y - 23, 0) : y + 34, max(x - radius, 0) : x + radius])
        visible = any(
            cv2.matchTemplate(area, t, cv2.TM_CCOEFF_NORMED).max()
            >= (0.86 if self.line_seen else 0.72)
            for t in (self.template, self.bite)
            if t.std() > 0  # A constant template scores 1.0 against every image.
        )
        if visible or (
            self.line_seen and line_visible(frame, self.water, self.point, self.old_cursor)
        ):
            self.clear_since = None
        elif self.clear_since is None:
            self.clear_since = now
        elif now - self.clear_since >= 0.40:
            self.reeling_since = self.clear_since = None
            self.water = frame
            self.old_cursor = None
            self.reels += 1
            self.observe_at = now + 1.15
            return Action.CAST
        return None

    def observe(self, frame: np.ndarray, now: float) -> Action | None:
        if self.reeling_since is not None:
            return self.check_reel(frame, now)
        if now < self.observe_at:
            return None
        if not self.ready:
            self.settle(frame, now)
        elif self.previous is not None:
            if np.mean(cv2.absdiff(frame, self.previous).max(axis=2) > 30) > 0.40:
                raise RuntimeError("画面大幅变化，已停止。请重新标记浮漂。")
            if self.allowed is not None:
                self.follow_float(frame)
            else:
                current = patch(frame, self.point)
                prior = patch(self.previous, self.point)
                # Compare both frames to the same quiet patch: ignore a one-frame flash,
                # but detect a float that moves down and stays submerged.
                if self.before_motion is not None:
                    # The splash collapses quickly. A second frame still has to
                    # differ from the quiet water but need not span as many rows.
                    if motion(current, self.before_motion).mean() >= 0.08:
                        return self.reel(now, current)
                    self.before_motion = None
                elif dip(current, prior):
                    self.before_motion = prior
        self.previous = frame
        return None

    def label(self, item: Catch | None, now: float) -> Action | None:
        if not self.ready or self.allowed is None:
            return None
        confirmed = (
            item is not None
            and item == self.previous_label
            and now - self.previous_label_at < SONAR_MAX_AGE
        )
        self.previous_label = item
        self.previous_label_at = now
        self.confirmed_label = item if confirmed else None
        if confirmed and item.id in self.allowed:
            return self.reel(now, patch(self.previous, self.point))
        return None

    def reel(self, now: float, sample: np.ndarray) -> Action:
        self.reeling_since = now
        self.bite = edges(sample)
        self.ready = False
        self.pending_point = None
        self.previous = self.stable_since = self.previous_label = None
        self.before_motion = None
        return Action.REEL
