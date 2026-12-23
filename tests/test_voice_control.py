import threading
import unittest
from unittest.mock import Mock

from assistant import JarvisAssistant
from features.voice_control.command_router import CommandRouter
from features.voice_control.voice_command_service import VoiceCommandService


class CommandRouterTests(unittest.TestCase):
    def setUp(self):
        self.router = CommandRouter()

    def test_natural_language_variations_open_the_same_allowlisted_module(self):
        phrases = (
            "Jarvis, open Employee Management",
            "Show me employees",
            "Show all employees currently working",
            "I want to see employee records",
            "Bring employee management here",
        )
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                intent = self.router.resolve(phrase)
                self.assertEqual((intent.action, intent.target), ("open", "Employee Management"))

    def test_routes_window_management_commands(self):
        commands = {
            "close all windows": "close_all",
            "minimize this window": "minimize_active",
            "maximize this window": "maximize_active",
            "restore this window": "restore_active",
            "switch to Dashboard": "dashboard",
            "bring Face Recognition to front": "open",
            "cascade all windows": "cascade",
            "tile windows vertically": "tile_vertical",
            "minimize all windows": "minimize_all",
            "restore all windows": "restore_all",
        }
        for phrase, action in commands.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(self.router.resolve(phrase).action, action)

    def test_unknown_text_is_not_interpreted_as_an_action(self):
        self.assertIsNone(self.router.resolve("delete every file on my computer"))

    def test_hd_camera_is_an_allowlisted_module(self):
        for phrase in ("Jarvis, open HD Camera", "Show high definition camera"):
            with self.subTest(phrase=phrase):
                intent = self.router.resolve(phrase)
                self.assertEqual((intent.action, intent.target), ("open", "HD Camera"))

    def test_voice_lifecycle_reuses_the_existing_assistant(self):
        assistant = Mock()
        assistant.stop_event = threading.Event()
        assistant.microphone_muted = False
        service = VoiceCommandService(assistant, router=self.router)

        service.stop_listening()
        assistant.set_microphone_muted.assert_called_once_with(True)
        assistant.emit.assert_any_call(("ui", "voice_control_state", "paused"))

        assistant.set_microphone_muted.reset_mock()
        service.start_listening()
        assistant.set_microphone_muted.assert_called_once_with(False)
        assistant.start_listening.assert_called_once_with()
        assistant.emit.assert_any_call(("ui", "voice_control_state", "listening"))

    def test_assistant_dispatches_window_intents_to_the_ui_queue(self):
        assistant = JarvisAssistant.__new__(JarvisAssistant)
        assistant.emit = Mock()
        assistant.command_router = self.router
        assistant.voice_command_service = Mock()
        assistant._say_response = Mock()

        assistant._handle_query("open reports", None)

        assistant.emit.assert_any_call(
            ("ui", "window_action", "open", "Reports"))
        assistant._say_response.assert_called_once()

    def test_stop_listening_voice_intent_uses_the_existing_service(self):
        assistant = JarvisAssistant.__new__(JarvisAssistant)
        assistant.emit = Mock()
        assistant.command_router = self.router
        assistant.voice_command_service = Mock()
        assistant._say_response = Mock()

        assistant._handle_query("stop listening", None)

        assistant.voice_command_service.stop_listening.assert_called_once_with()
        assistant.emit.assert_any_call(("state", "thinking"))


if __name__ == "__main__":
    unittest.main()
