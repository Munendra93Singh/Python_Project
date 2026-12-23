import unittest
from unittest.mock import Mock, call

from assistant import JarvisAssistant
from components.core.jarvis import JarvisWindow


class DashboardCameraVoiceTests(unittest.TestCase):
    def _assistant(self, active_call=None):
        assistant = JarvisAssistant.__new__(JarvisAssistant)
        assistant.emit = Mock()
        assistant._say_response = Mock()
        assistant.active_agent_call_name = active_call
        return assistant

    def test_dashboard_camera_defaults_off_after_face_authentication(self):
        window = JarvisWindow.__new__(JarvisWindow)
        window.auth_window = Mock()
        auth_window = window.auth_window
        window.closed = False
        window.root = Mock()
        window.assistant = Mock()
        window.voice_service = Mock()
        window._start_embedded_camera = Mock()

        window._on_face_authenticated()

        auth_window.close.assert_called_once_with()
        window.root.deiconify.assert_called_once_with()
        window.assistant.startup_greeting.assert_called_once_with()
        window.voice_service.start_listening.assert_called_once_with()
        window.root.after.assert_not_called()
        window._start_embedded_camera.assert_not_called()

    def test_hey_jarvis_camera_on_and_off_route_to_dashboard(self):
        for phrase, enabled in (
                ("Hey Jarvis, camera on", True),
                ("Hey Jarvis, camera off", False)):
            with self.subTest(phrase=phrase):
                assistant = self._assistant()

                assistant._handle_query(phrase, None)

                assistant.emit.assert_any_call(
                    ("ui", "dashboard_camera", enabled))
                self.assertNotIn(
                    call(("ui", "meeting_camera", enabled)),
                    assistant.emit.call_args_list)
                assistant._say_response.assert_called_once()

    def test_meeting_camera_command_does_not_change_dashboard_camera(self):
        assistant = self._assistant()

        assistant._handle_query("Hey Jarvis, meeting camera off", None)

        assistant.emit.assert_any_call(("ui", "meeting_camera", False))
        self.assertNotIn(
            call(("ui", "dashboard_camera", False)),
            assistant.emit.call_args_list)

    def test_active_call_camera_command_keeps_call_mode_behavior(self):
        assistant = self._assistant(active_call="Rahul")

        assistant._handle_query("Hey Jarvis, camera on", None)

        assistant.emit.assert_any_call(
            ("ui", "set_agent_call_mode", "video"))
        self.assertNotIn(
            call(("ui", "dashboard_camera", True)),
            assistant.emit.call_args_list)

    def test_dashboard_camera_voice_toggle_uses_preview_without_auto_capture(self):
        window = JarvisWindow.__new__(JarvisWindow)
        window._start_embedded_camera = Mock()
        window._stop_embedded_camera = Mock()

        window._set_dashboard_camera(True)
        window._set_dashboard_camera(False)

        window._start_embedded_camera.assert_called_once_with(
            auto_capture=False)
        window._stop_embedded_camera.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
