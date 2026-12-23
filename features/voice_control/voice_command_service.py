"""Lifecycle adapter that reuses JarvisAssistant's single speech pipeline."""

from .command_router import CommandRouter


class VoiceCommandService:
    """Expose voice controls without creating a second microphone or TTS worker."""

    def __init__(self, assistant, router=None):
        self.assistant = assistant
        self.router = router or CommandRouter()
        assistant.command_router = self.router
        assistant.voice_command_service = self

    @property
    def is_listening(self):
        listener = self.assistant.listener
        return (
            listener is not None
            and listener.is_alive()
            and not self.assistant.microphone_muted
            and not self.assistant.stop_event.is_set())

    def start_listening(self):
        if self.assistant.stop_event.is_set():
            return False
        self.assistant.set_microphone_muted(False)
        started = self.assistant.start_listening()
        self.assistant.emit(("ui", "voice_control_state", "listening"))
        return started

    def stop_listening(self):
        if self.assistant.stop_event.is_set():
            return False
        self.assistant.set_microphone_muted(True)
        self.assistant.emit(("ui", "set_voice_muted", True))
        self.assistant.emit(("ui", "voice_control_state", "paused"))
        return True

    def submit_text(self, text):
        text = str(text or "").strip()
        if not text:
            return
        self.assistant.emit(("message", "you", text))
        self.assistant.submit_text(text)
