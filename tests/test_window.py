"""Exercise the native adapters without capturing a screen or posting input."""

import sys
import unittest
from unittest.mock import Mock, call, patch

from floatline.fishing import Window

GAME = Window(42, 20, 30, 820, 630)


@unittest.skipUnless(sys.platform == "win32", "Win32 adapter")
class WindowsTest(unittest.TestCase):
    def test_only_the_original_game_window_and_cursor_are_accepted(self):
        from floatline import windows as api

        with (
            patch.object(api.win32gui, "GetForegroundWindow", return_value=42) as active,
            patch.object(api.win32process, "GetWindowThreadProcessId", return_value=(7, 99)),
            patch.object(api.psutil, "Process") as process,
            patch.object(api.win32gui, "GetClientRect", return_value=(0, 0, 800, 600)),
            patch.object(api.win32gui, "ClientToScreen", return_value=(20, 30)),
            patch.object(api.win32api, "GetCursorPos", return_value=(200, 200)),
            patch.object(api.win32api, "GetAsyncKeyState", return_value=0),
            patch.object(api.win32gui, "WindowFromPoint", return_value=42) as under,
            patch.object(api.win32api, "mouse_event") as mouse,
        ):
            process.return_value.name.return_value = "Browser.exe"
            with self.assertRaises(RuntimeError):
                api.check_window()
            process.return_value.name.return_value = "Terraria.exe"
            self.assertEqual(api.check_window(), GAME)
            self.assertEqual(api.pressed(), set())
            under.return_value = 23
            with self.assertRaises(RuntimeError):
                api.check_window(GAME)
            active.return_value = 23
            with self.assertRaises(RuntimeError):
                api.check_window(GAME)
            mouse.assert_not_called()

    def test_scan_codes_and_system_error_are_visible(self):
        from floatline import windows as api

        self.assertEqual(api.ct.sizeof(api.Input), 40)
        with (
            patch.object(api.win32api, "GetAsyncKeyState", return_value=0) as getkey,
            patch.object(api, "send_input", return_value=1) as send,
        ):
            api.key_event("K", True)
            api.key_event("K", False)
            sent = [args[1]._obj.data.keyboard for args, _ in send.call_args_list]
            self.assertEqual([(s.vk, s.scan, s.flags) for s in sent], [(0, 0x25, 8), (0, 0x25, 10)])
            send.return_value = 0
            with self.assertRaisesRegex(RuntimeError, "Windows"):
                api.key_event("K", True)
            getkey.return_value = 0x8000
            with self.assertRaisesRegex(RuntimeError, "松开"):
                api.key_event("K", True)
            self.assertEqual(send.call_count, 3)


@unittest.skipUnless(sys.platform == "darwin", "Quartz adapter")
class MacTest(unittest.TestCase):
    def test_only_the_original_game_window_and_cursor_are_accepted(self):
        from floatline import macos as api

        app = Mock()
        app.processIdentifier.return_value = 99
        surface = {
            api.CG.kCGWindowBounds: {"X": 20, "Y": 30, "Width": 800, "Height": 600},
            api.CG.kCGWindowNumber: 42,
            api.CG.kCGWindowOwnerPID: 99,
        }
        with (
            patch.object(api, "AppKit") as kit,
            patch.object(api, "position", return_value=(200, 200)),
            patch.object(api.CG, "CGEventSourceButtonState", return_value=False),
            patch.object(api.CG, "CGEventSourceKeyState", return_value=False),
            patch.object(api.CG, "CGWindowListCopyWindowInfo", return_value=[surface]),
            patch.object(api.CG, "CGEventPost") as post,
        ):
            kit.NSWorkspace.sharedWorkspace.return_value.frontmostApplication.return_value = app
            app.bundleURL.return_value.lastPathComponent.return_value = "Browser.app"
            with self.assertRaises(RuntimeError):
                api.check_window()
            app.bundleURL.return_value.lastPathComponent.return_value = "Terraria.app"
            self.assertEqual(api.check_window(), GAME)
            self.assertEqual(api.pressed(), set())
            surface[api.CG.kCGWindowNumber] = 23
            with self.assertRaises(RuntimeError):
                api.check_window(GAME)
            surface[api.CG.kCGWindowOwnerPID] = 100
            with self.assertRaises(RuntimeError):
                api.check_window()
            post.assert_not_called()

    def test_keyboard_event_codes_and_held_key(self):
        from floatline import macos as api

        with (
            patch.object(api.CG, "CGEventSourceKeyState", return_value=False) as getkey,
            patch.object(api.CG, "CGEventCreateKeyboardEvent", return_value="event") as create,
            patch.object(api.CG, "CGEventPost") as post,
        ):
            api.key_event("K", True)
            api.key_event("K", False)
            self.assertEqual(create.call_args_list, [call(None, 40, True), call(None, 40, False)])
            self.assertEqual(post.call_count, 2)
            getkey.return_value = True
            with self.assertRaisesRegex(RuntimeError, "松开"):
                api.key_event("K", True)
            self.assertEqual(post.call_count, 2)
