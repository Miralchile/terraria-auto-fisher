import json
import os
import tempfile
import unittest
from unittest.mock import Mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

from floatline.app import MainWindow
from floatline.catalog import GROUPS, identify


class InterfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.settings = QSettings(self.temp.name + "/test.ini", QSettings.IniFormat)
        self.desktop = Mock()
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

    def test_mode_persists_and_starts_only_after_marking(self):
        self.window.sonar.click()
        self.assertTrue(self.settings.value("sonar", type=bool))
        self.window.reader.result(timeout=45)
        self.assertIn("声呐药效", self.window.picker.foot.text())
        with self.assertRaisesRegex(ValueError, "浮漂"):
            self.window.start()
        self.desktop.button.assert_not_called()
        self.window.everything.click()
        self.assertFalse(self.settings.value("sonar", type=bool))
