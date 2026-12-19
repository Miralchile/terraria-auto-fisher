import unittest
from collections import Counter
from unittest.mock import Mock, call, patch

import cv2
import numpy as np

from floatline.catalog import CATCHES, identify
from floatline.fishing import Action, Fishing, Window
from floatline.session import Session
from floatline.sonar import Sonar


def lake(x=145, y=90):
    image = np.full((136, 320, 3), (70, 90, 70), dtype=np.uint8)
    image[90:] = (145, 80, 36)
    if x is not None:
        cv2.line(image, (x - 65, y - 30), (x, y), (240, 250, 250), 2)
        cv2.circle(image, (x, y), 6, (50, 70, 220), -1)
    return image


def settled(allowed=None):
    fishing = Fishing((145, 90), allowed, 0, lake(None))
    for t in (0, 0.05, 0.25, 0.5):
        fishing.observe(lake(), t)
    assert fishing.ready
    return fishing


class CatalogTest(unittest.TestCase):
    def test_groups_and_ids(self):
        self.assertEqual(
            Counter(c.group for c in CATCHES),
            {"宝匣": 26, "任务鱼": 41, "普通鱼": 13, "药水鱼": 15, "其他渔获": 33},
        )
        self.assertEqual(len({c.id for c in CATCHES}), len(CATCHES))
        self.assertEqual(
            {c.id for c in CATCHES if c.group == "任务鱼"}, set(range(2450, 2489)) | {4393, 4394}
        )
        self.assertEqual(
            {c.id for c in CATCHES if c.group == "宝匣"},
            set(range(2334, 2337))
            | set(range(3203, 3209))
            | set(range(3979, 3988))
            | {4405, 4406, 4407, 4408, 4877, 4878, 5002, 5003},
        )

    def test_match_full_chinese_or_english_names(self):
        for item in CATCHES:
            self.assertEqual(identify(item.zh), item)
            self.assertEqual(identify(item.en.upper()), item)
        self.assertEqual(identify("  Golden  Crate （2） ").zh, "金匣")
        self.assertEqual(identify("Cap’n Tunabeard").id, 2480)
        for text in ("Crate", "鲈", "Bass boost", "木匣子", "金匣 木匣", "未知鱼"):
            self.assertIsNone(identify(text))


class FishingTest(unittest.TestCase):
    def test_no_sonar_one_reel_and_one_recast(self):
        fishing = settled()
        self.assertIsNone(fishing.observe(lake(y=101), 1))
        self.assertIs(fishing.observe(lake(y=101), 1.05), Action.REEL)
        self.assertIsNone(fishing.observe(lake(), 1.9))
        self.assertEqual(fishing.reels, 0)
        self.assertIsNone(fishing.observe(lake(None), 2))
        self.assertIs(fishing.observe(lake(None), 2.45), Action.CAST)
        self.assertEqual(fishing.reels, 1)
        for t in (2.5, 2.75, 3.1):
            self.assertIsNone(fishing.observe(lake(y=106), t))
        for t in (3.63, 3.66, 4.09):
            self.assertIsNone(fishing.observe(lake(x=178), t))
        self.assertTrue(fishing.ready)
        self.assertEqual(fishing.point, (178, 90))
        fishing.observe(lake(178, 103), 4.3)
        self.assertIs(fishing.observe(lake(178, 102), 4.35), Action.REEL)

    def test_flash_and_distant_motion_do_not_reel(self):
        fishing = settled()
        for t, frame in enumerate([lake(y=105), lake(), lake(), lake()], 1):
            frame[:15, :70] = t * 50
            self.assertIsNone(fishing.observe(frame, t))

    def test_dim_splash_still_triggers(self):
        fishing = Fishing((145, 90), None, 0)
        water = lake() // 3
        for t in (0, 0.1, 0.6):
            fishing.observe(water, t)
        splash = water.copy()
        splash[78:94, 141:149] += 20
        self.assertIsNone(fishing.observe(splash, 1))
        self.assertIs(fishing.observe(splash, 1.05), Action.REEL)

    def test_bright_horizontal_ripples_do_not_reel(self):
        fishing = settled()
        for t in range(1, 6):
            frame = lake()
            frame[88:94, 130:160] = 230
            self.assertIsNone(fishing.observe(frame, t))

    def test_sonar_ignores_motion_off_list_low_confidence_and_suffixes(self):
        fishing = settled(frozenset({2300}))
        for tick in range(1, 10):
            self.assertIsNone(fishing.observe(lake(y=90 + tick * 4), tick))
        for name in ("大黄蜂金枪鱼", "Bumblebee Tuna", "Tuna", "", "Tuna", "鲈鱼", "Tuna"):
            self.assertIsNone(fishing.label(identify(name), 10))
        self.assertIs(fishing.label(identify("金枪鱼"), 10.2), Action.REEL)
        self.assertIsNone(fishing.label(identify("金枪鱼"), 10.4))

    def test_no_whitelist_rejected(self):
        with self.assertRaisesRegex(ValueError, "至少"):
            Fishing((145, 90), frozenset(), 0)

    def test_missing_float_stops_after_cast(self):
        fishing = settled()
        fishing.observe(lake(y=101), 1)
        fishing.observe(lake(y=101), 1.1)
        self.assertIsNone(fishing.observe(lake(None), 1.8))
        self.assertIs(fishing.observe(lake(None), 2.25), Action.CAST)
        self.assertIsNone(fishing.observe(lake(None), 6))
        with self.assertRaisesRegex(RuntimeError, "浮漂"):
            fishing.observe(lake(None), 12)

    def test_first_manual_reel_waits_out_the_dip_before_learning_open_water(self):
        fishing = Fishing((145, 90), None, 0)
        for t in (0, 0.1, 0.55):
            fishing.observe(lake(), t)
        fishing.observe(lake(y=102), 1.0)
        self.assertIs(fishing.observe(lake(y=102), 1.1), Action.REEL)
        for t in (1.9, 2.4, 2.6):
            moving_line = lake(None)
            cv2.line(moving_line, (80, 64), (145, 90), (240, 250, 250), 2)
            self.assertIsNone(fishing.observe(moving_line, t))
        self.assertIsNone(fishing.water)
        self.assertIsNone(fishing.observe(lake(None), 2.9))
        self.assertIs(fishing.observe(lake(None), 3.35), Action.CAST)
        np.testing.assert_array_equal(fishing.water, lake(None))

    def test_fully_submerged_float_can_leave_a_uniform_patch(self):
        fishing = settled()
        fishing.observe(lake(None), 1.0)
        self.assertIs(fishing.observe(lake(None), 1.1), Action.REEL)
        self.assertIsNone(fishing.observe(lake(None), 2.0))
        self.assertIs(fishing.observe(lake(None), 2.45), Action.CAST)

    def test_no_recast_if_reel_has_no_effect(self):
        for still in (lake(), lake(y=102)):
            fishing = settled()
            fishing.observe(lake(y=102), 1)
            self.assertIs(fishing.observe(lake(y=102), 1.05), Action.REEL)
            for i in range(1, 34):
                self.assertIsNone(fishing.observe(still, 1.05 + i / 10))
            with self.assertRaisesRegex(RuntimeError, "未确认收竿"):
                fishing.observe(still, 4.7)
            self.assertEqual(fishing.reels, 0)

    def test_submerged_float_with_line_does_not_confirm_reel(self):
        fishing = Fishing((145, 90), None, 0, lake(None))
        for t in (0, 0.1, 0.55):
            fishing.observe(lake(), t)
        self.assertTrue(fishing.line_seen)
        fishing.observe(lake(y=102), 1)
        self.assertIs(fishing.observe(lake(y=102), 1.05), Action.REEL)
        for t in (1.8, 2.3, 2.7):
            only_line = lake(None)
            cv2.line(only_line, (80, 64), (145, 90), (240, 250, 250), 2)
            self.assertIsNone(fishing.observe(only_line, t))
        self.assertEqual(fishing.reels, 0)
        self.assertIsNone(fishing.observe(lake(None), 3.1))
        self.assertIs(fishing.observe(lake(None), 3.6), Action.CAST)

    def test_moved_game_cursor_is_not_a_persistent_fishing_line(self):
        empty = lake(None)
        cv2.rectangle(empty, (145, 54), (159, 80), (70, 20, 225), -1)
        fishing = Fishing((145, 90), None, 0, empty, (145, 54))
        for t in (0, 0.1, 0.55):
            fishing.observe(lake(), t)
        self.assertTrue(fishing.line_seen)
        fishing.observe(lake(y=102), 1.0)
        self.assertIs(fishing.observe(lake(y=102), 1.05), Action.REEL)
        self.assertIsNone(fishing.observe(lake(None), 1.9))
        self.assertIs(fishing.observe(lake(None), 2.45), Action.CAST)
        self.assertIsNone(fishing.old_cursor)

    def test_matching_static_texture_is_not_a_new_cast(self):
        still = lake()
        fishing = Fishing((145, 90), None, 0, still)
        for t in (0, 0.1, 0.7, 4, 7):
            self.assertIsNone(fishing.observe(still, t))
        self.assertFalse(fishing.ready)
        with self.assertRaisesRegex(RuntimeError, "入水"):
            fishing.observe(still, 8.1)

    def test_screen_change_or_blank_calibration_stops(self):
        with self.assertRaisesRegex(RuntimeError, "变化"):
            settled().observe(np.full_like(lake(), 255), 1)
        fishing = Fishing((145, 90), None, 0)
        with self.assertRaisesRegex(RuntimeError, "特征"):
            for t in (0, 0.1, 0.6):
                fishing.observe(lake(None), t)

    def test_clip_to_window_and_reject_invalid_marker(self):
        w = Window(7, -800, 10, 0, 610)
        self.assertEqual(w.region((-50, 130)), (-290, 10, 0, 180))
        self.assertFalse(w.contains((1, 15)))
        with self.assertRaises(ValueError):
            w.region((-798, 22))


class InputTest(unittest.TestCase):
    def setUp(self):
        self.desktop = Mock()
        self.desktop.position.return_value = (340, 90)
        self.desktop.pressed.return_value = set()
        self.window = Window(7, 0, 0, 800, 600)
        with patch("floatline.session.mss.mss"):
            self.session = Session(self.desktop, self.window, (170, 145), None, None, None, "K")

    def test_focus_loss_or_escape_prevents_input(self):
        self.desktop.pressed.return_value = {"Esc"}
        with self.assertRaises(RuntimeError):
            self.session.press()
        self.desktop.pressed.return_value = set()
        self.desktop.check_window.side_effect = RuntimeError("inactive")
        with self.assertRaisesRegex(RuntimeError, "inactive"):
            self.session.press()
        self.desktop.key_event.assert_not_called()

    def test_cursor_move_prevents_input(self):
        self.desktop.position.return_value = (351, 90)
        with self.assertRaisesRegex(RuntimeError, "鼠标"):
            self.session.press()
        self.desktop.key_event.assert_not_called()

    def test_stop_releases_key_before_next_tick(self):
        self.session.press()
        self.session.close()
        self.assertEqual(self.desktop.key_event.call_args_list, [call("K", True), call("K", False)])

    def test_empty_sonar_selection_never_casts(self):
        with self.assertRaisesRegex(ValueError, "至少"):
            Session(self.desktop, self.window, None, frozenset(), None, None, "K")
        self.desktop.key_event.assert_not_called()


class SonarTest(unittest.TestCase):
    def test_ambiguity_and_low_confidence(self):
        ocr = Sonar.__new__(Sonar)
        ocr.engine = Mock()
        image = np.zeros((100, 240, 3), np.uint8)
        center = np.array([[200, 50], [280, 50], [280, 86], [200, 86]])
        for boxes, texts, scores in [
            ([center], ["Bass"], [0.62]),
            ([center + 140], ["Bass"], [0.99]),
            ([center, center + 5], ["Bass", "Trout"], [0.91, 0.95]),
            ([], [], []),
        ]:
            ocr.engine.return_value = Mock(boxes=boxes, txts=texts, scores=scores)
            self.assertIsNone(ocr.read(image, 120))

    def test_bundled_recognition(self):
        ocr = Sonar()
        image = np.full((120, 400, 3), 35, np.uint8)
        self.assertIsNone(ocr.read(image, 200))
        cv2.putText(image, "Golden Crate", (96, 78), cv2.FONT_HERSHEY_SIMPLEX, 1, (70, 217, 255), 2)
        self.assertEqual(ocr.read(image, 200), identify("金匣"))


class SessionTest(unittest.TestCase):
    def test_sonar_skip_reel_then_recast_with_real_ocr_and_mock_desktop(self):
        from concurrent.futures import ThreadPoolExecutor

        desktop = Mock()
        desktop.position.return_value = (30, 120)
        desktop.pressed.return_value = set()
        with (
            ThreadPoolExecutor(max_workers=1) as pool,
            patch("floatline.session.mss.mss") as capture,
            patch("floatline.session.time.monotonic") as clock,
        ):
            clock.return_value = 100
            reader = pool.submit(Sonar)
            reader.result(timeout=45)
            session = Session(
                desktop, Window(7, 0, 0, 320, 136), (145, 90), frozenset({2300}), reader, pool, "K"
            )

            def step(t, name):
                image = lake(None) if name is None else lake()
                name = name or ""
                font = cv2.FONT_HERSHEY_SIMPLEX
                width = cv2.getTextSize(name, font, 0.8, 2)[0][0]
                cv2.putText(image, name, (145 - width // 2, 52), font, 0.8, (235, 245, 250), 2)
                capture.return_value.grab.return_value = cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)
                clock.return_value = 100 + t
                session.tick()
                if session.pending:
                    session.pending.result(timeout=10)

            for i in range(8):
                step(i * 0.15, "")
            for i in range(4):
                step(1.2 + i * 0.15, "Bumblebee Tuna")
            self.assertIn("大黄蜂金枪鱼", session.status)
            step(1.8, "")
            step(1.95, "")
            self.assertEqual(session.status, "等待声呐提示")
            desktop.key_event.assert_not_called()
            for i in range(4):
                step(2.1 + i * 0.15, "Tuna")
            step(2.75, "")
            self.assertEqual(session.reels, 0)
            press = [call("K", True), call("K", False)]
            self.assertEqual(desktop.key_event.call_args_list, press)
            for t in (3.25, 3.7, 3.85, 4.1, 4.4, 4.85, 5.0, 5.25):
                step(t, None)
            self.assertEqual(session.reels, 1)
            self.assertEqual(desktop.key_event.call_args_list, press * 2)
            for i in range(8):
                step(6.1 + i * 0.15, "")
            self.assertTrue(session.fishing.ready)
            session.close()
            capture.return_value.close.assert_called_once()
