import unittest
import tempfile
from pathlib import Path
from unittest.mock import Mock, call

from assistant import JarvisAssistant
from features.face_recognition.face_auth_window import (
    FaceAuthenticationWindow,
    STARTUP_TUNE_DURATION_MS,
)


class FaceAuthenticationVoiceTests(unittest.TestCase):
    def test_center_window_uses_fullscreen_for_both_authentication_screens(self):
        window = FaceAuthenticationWindow.__new__(FaceAuthenticationWindow)
        window.closed = False
        window.window = Mock()
        window.window.winfo_exists.return_value = True
        window.window.winfo_screenwidth.return_value = 1600
        window.window.winfo_screenheight.return_value = 900
        window._begin_splash = Mock()

        window._center_window()

        window.window.geometry.assert_called_once_with("1600x900+0+0")
        window.window.attributes.assert_has_calls([
            call("-fullscreen", True),
            call("-topmost", True),
        ])
        window.window.deiconify.assert_called_once_with()
        window.window.after.assert_called_once_with(100, window._begin_splash)

    def test_splash_waits_for_twenty_second_tune_duration(self):
        window = FaceAuthenticationWindow.__new__(FaceAuthenticationWindow)
        window.closed = False
        window.window = Mock()
        window.window.winfo_exists.return_value = True
        window.window.after.return_value = "transition"
        window.splash_frame = Mock()
        window.splash_frame.winfo_ismapped.return_value = True
        window._animate_splash = Mock()
        window._start_startup_tune = Mock(
            return_value=STARTUP_TUNE_DURATION_MS)

        window._begin_splash()

        window._animate_splash.assert_called_once_with()
        window._start_startup_tune.assert_called_once_with()
        window.window.after.assert_called_once_with(
            20000, window._show_recognition_screen)

    def test_startup_tune_is_capped_at_twenty_seconds(self):
        window = FaceAuthenticationWindow.__new__(FaceAuthenticationWindow)
        window.startup_tune_alias = "jarvis_startup_test"
        window.startup_tune_open = False
        window._send_mci_command = Mock(
            side_effect=["", "", "33933", ""])
        with tempfile.TemporaryDirectory() as directory:
            window.project_root = Path(directory)
            tune_path = Path(directory) / "assets" / "tune" / "jarvis_startup.mp3"
            tune_path.parent.mkdir(parents=True)
            tune_path.write_bytes(b"test mp3")
            duration_ms = window._start_startup_tune()

        self.assertEqual(duration_ms, STARTUP_TUNE_DURATION_MS)
        self.assertEqual(window._send_mci_command.call_args_list, [
            call(f'open "{tune_path}" type mpegvideo alias jarvis_startup_test'),
            call("set jarvis_startup_test time format milliseconds"),
            call("status jarvis_startup_test length"),
            call("play jarvis_startup_test from 0 to 20000"),
        ])

    def test_splash_transitions_before_face_profile_initialization(self):
        window = FaceAuthenticationWindow.__new__(FaceAuthenticationWindow)
        window.closed = False
        window.splash_animation_id = None
        window.splash_frame = Mock()
        window.login_frame = Mock()
        window.window = Mock()
        window.cv2 = object()

        window._show_recognition_screen()

        window.splash_frame.pack_forget.assert_called_once_with()
        window.login_frame.pack.assert_called_once_with(fill="both", expand=True)
        window.window.after.assert_has_calls([
            call(80, window._animate_scan_progress),
            call(100, window._prepare_face_profile),
        ])

    def test_confirmed_face_dispatches_match_announcement(self):
        window = FaceAuthenticationWindow.__new__(FaceAuthenticationWindow)
        window.authenticating = False
        window.closed = False
        window.employee_details = {"name": "Boss", "employee_id": "EMP001"}
        window.camera_status_label = Mock()
        window._set_recognition_badge = Mock()
        window._set_camera_badge = Mock()
        window.scan_title_label = Mock()
        window.scan_message_label = Mock()
        window.scan_animation_id = None
        window.scan_progress = Mock()
        window.scan_progress.winfo_width.return_value = 180
        window.on_face_matched = Mock()
        window.on_face_frame_matched = Mock()
        window._stop_camera = Mock()
        window._render_authenticated_details = Mock()
        window.detail_seconds_remaining = 10
        window._update_detail_countdown = Mock()

        frame = Mock()
        frame.copy.return_value = "copied frame"
        window._confirm_match(frame)

        window.on_face_matched.assert_called_once_with()
        window.on_face_frame_matched.assert_called_once_with(
            "EMP001", "copied frame")
        window._update_detail_countdown.assert_called_once_with()

    def test_face_match_and_mismatch_use_requested_spoken_messages(self):
        assistant = JarvisAssistant.__new__(JarvisAssistant)
        assistant.emit = Mock()
        assistant._respond = Mock()
        assistant._speak = Mock()

        assistant._handle_query("__face_authenticated__", None)
        assistant._respond.assert_called_once_with(
            "Face identity successfully matched, Boss.")
        assistant._speak.assert_called_once_with(
            None, "Face identity successfully matched, Boss.")

        assistant._handle_query("__face_mismatch__", None)
        self.assertEqual(assistant._respond.call_count, 2)
        assistant._respond.assert_called_with(
            "Sorry, Boss. Face identity did not match. Please try again.")
        self.assertEqual(assistant._speak.call_count, 2)
        assistant._speak.assert_called_with(
            None, "Sorry, Boss. Face identity did not match. Please try again.")


if __name__ == "__main__":
    unittest.main()
