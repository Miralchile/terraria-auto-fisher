import json
import tempfile
import unittest
from pathlib import Path

from floatline.bindings import FILENAME, Bindings


def create_profile(folder, use=("Mouse1",)):
    path = Path(folder) / FILENAME
    path.write_text(
        json.dumps(
            {
                "Selected Profile": "Custom",
                "Custom": {
                    "Mouse And Keyboard": {"MouseLeft": list(use), "QuickHeal": ["L"]},
                    "Mouse And Keyboard UI": {"MouseLeft": ["Mouse1", "Space"]},
                    "Settings": {"Edittable": True},
                },
                "Other": {"Mouse And Keyboard": {"MouseLeft": ["Mouse1"]}},
            }
        ),
        encoding="utf-8-sig",
    )
    return path


class BindingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = create_profile(temp.name)
        self.config = Bindings(self.path)

    def test_gameplay_only_backup_and_selective_undo(self):
        old = self.path.read_bytes()
        backup = self.config.add("K")
        self.assertEqual(backup.read_bytes(), old)
        expected = json.loads(old)
        expected["Custom"]["Mouse And Keyboard"]["MouseLeft"].append("K")
        self.assertEqual(json.loads(self.path.read_bytes()), expected)
        self.assertEqual(Bindings(self.path).fishing_key(), "K")
        expected["Custom"]["Mouse And Keyboard"]["QuickHeal"] = ["H"]
        self.path.write_text(json.dumps(expected), encoding="utf-8")
        Bindings(self.path).undo("K", backup)
        expected["Custom"]["Mouse And Keyboard"]["MouseLeft"].remove("K")
        self.assertEqual(json.loads(self.path.read_bytes()), expected)

    def test_missing_conflicting_or_concurrently_changed(self):
        with self.assertRaisesRegex(ValueError, "没有"):
            self.config.fishing_key()
        with self.assertRaisesRegex(ValueError, "冲突"):
            self.config.add("L")
        self.path.write_bytes(b"{}")
        with self.assertRaisesRegex(RuntimeError, "其他程序"):
            self.config.add("K")
        self.assertEqual(self.path.read_bytes(), b"{}")
        with self.assertRaisesRegex(ValueError, "键位"):
            Bindings(self.path)

    def test_changed_user_binding_is_never_removed(self):
        backup = self.config.add("K")
        create_profile(self.path.parent, ("Mouse1", "K", "Mouse3"))
        with self.assertRaisesRegex(ValueError, "改变"):
            Bindings(self.path).undo("K", backup)
        self.assertEqual(Bindings(self.path).use, ["Mouse1", "K", "Mouse3"])

    def test_refuse_existing_binding_that_also_heals(self):
        create_profile(self.path.parent, ("Mouse1", "L"))
        with self.assertRaisesRegex(ValueError, "QuickHeal"):
            Bindings(self.path).fishing_key()
