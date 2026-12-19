import json
import os
import tempfile
import time
import unittest
from unittest.mock import Mock, call, patch

os.environ["QT_QPA_PLATFORM"] = "offscreen"

import numpy as np
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication
from test_bindings import create_profile

from floatline.app import MainWindow
from floatline.bindings import Bindings
from floatline.catalog import GROUPS, identify
from floatline.fishing import Window
from floatline.setup import KeyDialog


class InterfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.settings = QSettings(self.temp.name + "/test.ini", QSettings.IniFormat)
        self.path = create_profile(self.temp.name, ("Mouse1", "K"))
        self.settings.setValue("profile", str(self.path))
        self.desktop = Mock()
        self.desktop.check_window.return_value = Window(1, 0, 0, 900, 650)
        self.desktop.position.return_value = (420, 260)
        self.desktop.move.side_effect = lambda p: setattr(self.desktop.position, "return_value", p)
        self.desktop.running.return_value = False
        capture = patch("floatline.session.mss.mss")
        self.screen = capture.start().return_value
        self.addCleanup(capture.stop)
        self.screen.grab.side_effect = lambda rect: np.zeros(
            (rect[3] - rect[1], rect[2] - rect[0], 4), dtype=np.uint8
        )
        clock = patch("floatline.session.time")
        self.clock = clock.start().monotonic
        self.clock.return_value = 90
        self.addCleanup(clock.stop)
        self.desktop.missing_permissions.return_value = []
        self.desktop.pressed.return_value = set()
        self.window = MainWindow(self.desktop, self.settings)
        self.window.timer.stop()
        self.addCleanup(self.window.close)

    def test_search_does_not_change_other_selections(self):
        picker = self.window.picker
        self.assertEqual(len(picker.selected), 67)
        picker.buttons["普通鱼"].click()
        picker.select.click()
        picker.search.setText("Tuna")
        self.assertEqual(len(picker.visible), 3)
        picker.clear.click()
        self.assertNotIn(2300, picker.selected)
        self.assertNotIn(2451, picker.selected)
        self.assertIn(2334, picker.selected)
        picker.search.setText("金匣")
        self.assertEqual({c.id for c in picker.visible}, {2336, 3981})
        picker.buttons["药水鱼"].click()
        self.assertEqual(picker.visible, GROUPS["药水鱼"])
        picker.checks[identify("黑檀锦鲤")].click()
        self.assertIn(2318, json.loads(self.settings.value("selected")))
        self.assertEqual(set(json.loads(self.settings.value("selected"))), picker.selected)

    def test_mode_persists_and_rejects_unbound_key(self):
        self.window.sonar.click()
        self.assertTrue(self.settings.value("sonar", type=bool))
        self.window.reader.result(timeout=45)
        self.window.tick()
        self.assertIn("声呐已就绪", self.window.picker.foot.text())
        create_profile(self.temp.name)
        with self.assertRaisesRegex(ValueError, "钓鱼键"):
            self.window.start()
        self.desktop.key_event.assert_not_called()
        self.window.everything.click()
        self.assertFalse(self.settings.value("sonar", type=bool))

    def test_switch_remains_interactive_during_model_startup(self):
        self.window.show()
        self.app.processEvents()
        start = time.perf_counter()
        self.window.sonar.click()
        launched = time.perf_counter()
        worker = self.window.reader
        self.assertTrue(self.window.sonar.isChecked())
        self.assertIn("声呐", self.window.picker.foot.text())
        # Run real Qt events (including two mode changes) during cold startup.
        times = [start, launched]
        timer = QTimer()
        timer.setInterval(10)
        timer.timeout.connect(lambda: times.append(time.perf_counter()))
        timer.start()
        self.window.everything.click()
        self.assertTrue(self.window.everything.isChecked())
        self.window.sonar.click()
        self.assertIs(worker, self.window.reader)
        picker = self.window.picker
        picker.search.setText("鲈鱼")
        picker.checks[identify("鲈鱼")].click()
        self.assertIn(2290, picker.selected)
        while not worker.done() and time.perf_counter() - start < 55:
            self.app.processEvents()
            time.sleep(0.003)
        timer.stop()
        ready = time.perf_counter()
        self.assertTrue(worker.done())
        worker.result()
        self.window.tick()
        self.assertGreater(len(times), 2)
        self.assertIn("声呐已就绪", self.window.picker.foot.text())
        print(
            f"Sonar switch {(launched - start) * 1000:.1f} ms; warm-up {(ready - start) * 1000:.0f} ms; "
            f"{len(times) - 2} Qt ticks; max gap {max(np.diff([*times, ready])) * 1000:.1f} ms",
            flush=True,
        )

    def tick(self, *keys):
        self.clock.return_value += 0.05
        self.desktop.pressed.return_value = set(keys)
        self.window.tick()

    def test_manual_mark_and_start_at_same_pixel_and_inside_old_dead_zone(self):
        for distance in (0, 1, 31, 32):
            self.desktop.position.return_value = (420, 260)
            self.tick("[")
            self.tick()
            self.desktop.position.return_value = (420 + distance, 260)
            self.tick("]")
            self.tick()
            self.assertEqual(self.window.state.text(), "钓鱼中")
            self.assertEqual(self.window.session.aim, (420 + distance, 260))
            self.assertEqual(self.window.session.fishing.point, (240, 146))
            self.assertNotEqual(self.desktop.position(), (420, 260))
            self.tick("]")
            self.tick()
            self.assertIsNone(self.window.session)
        self.desktop.key_event.assert_not_called()

    def test_start_cast_once_on_release_then_mark_and_return_to_aim(self):
        self.tick("]")
        self.tick("]")
        self.assertEqual(self.window.state.text(), "准备抛竿")
        self.desktop.key_event.assert_not_called()
        self.tick()
        self.tick()
        self.assertEqual(self.window.state.text(), "等你标记")
        self.desktop.key_event.assert_called_once_with("K", True)
        self.tick()
        self.tick()
        self.assertEqual(self.desktop.key_event.call_args_list, [call("K", True), call("K", False)])
        self.desktop.position.return_value = (648, 343)
        self.tick("[")
        self.tick()
        self.desktop.move.assert_called_once_with((420, 260))
        self.assertEqual(self.window.state.text(), "钓鱼中")
        self.assertIsNone(self.window.session.before_cast)
        self.assertEqual(self.window.session.fishing.water.shape, (196, 480, 3))
        self.assertEqual(self.desktop.key_event.call_count, 2)
        self.tick("Esc")
        self.assertIsNone(self.window.session)
        self.screen.close.assert_called_once()

    def test_focus_loss_while_key_held_releases_it(self):
        self.tick("]")
        self.tick()
        self.desktop.check_window.side_effect = RuntimeError("focus lost")
        self.tick()
        self.assertIsNone(self.window.session)
        self.assertIn("focus lost", self.window.detail.text())
        self.assertEqual(self.desktop.key_event.call_args_list, [call("K", True), call("K", False)])

    def test_setup_refuses_running_game_and_preserves_mouse(self):
        create_profile(self.temp.name)
        dialog = KeyDialog(self.window)
        self.addCleanup(dialog.close)
        self.desktop.running.return_value = True
        dialog.submit.click()
        self.assertIn("仍在运行", dialog.hint.text())
        self.assertEqual(Bindings(self.path).use, ["Mouse1"])
        self.desktop.running.return_value = False
        dialog.combo.setCurrentText("L")
        self.assertFalse(dialog.submit.isEnabled())
        dialog.combo.setCurrentText("K")
        dialog.submit.click()
        self.assertEqual(Bindings(self.path).use, ["Mouse1", "K"])
        self.assertIn("撤销", dialog.submit.text())
        dialog.submit.click()
        self.assertEqual(Bindings(self.path).use, ["Mouse1"])
        self.desktop.key_event.assert_not_called()
