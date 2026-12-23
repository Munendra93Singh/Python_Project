"""Deterministic, allowlisted parsing for Jarvis window-management commands."""

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class CommandIntent:
    action: str
    target: str = ""
    response: str = ""


class CommandRouter:
    """Resolve natural-language window requests without executing arbitrary text."""

    MODULES = (
        ("HD Camera", ("hd camera", "high definition camera", "camera capture")),
        ("Face Recognition", ("face recognition", "face recognition window", "face id")),
        ("Employee Management", (
            "employee management", "employee records", "employees", "employee section",
            "attendance history", "attendance", "employee")),
        ("Project Management", (
            "project management", "project tracking", "projects", "project")),
        ("Task Management", (
            "task management", "tasks", "task")),
        ("Meetings & Calendar", (
            "meetings and calendar", "meeting calendar", "calendar", "meetings", "meeting")),
        ("Reports", ("performance analytics", "analytics", "reports", "report")),
        ("Settings", ("settings", "setting", "preferences")),
        ("Conversation History", (
            "conversation history", "chat history", "conversation", "voice history")),
        ("Agents", ("agents", "team tracker", "employee tracker")),
        ("Dashboard", ("main dashboard", "command center", "dashboard", "home")),
        ("Voice Control", ("voice control", "voice commands", "voice window")),
    )

    def resolve(self, text):
        normalized = self._normalize(text)
        if not normalized:
            return None

        direct = {
            "stop listening": CommandIntent(
                "stop_listening", response="Voice commands paused. Say start listening to resume."),
            "pause listening": CommandIntent(
                "stop_listening", response="Voice commands paused. Say start listening to resume."),
            "start listening": CommandIntent(
                "start_listening", response="Voice commands are active again."),
            "resume listening": CommandIntent(
                "start_listening", response="Voice commands are active again."),
            "go to home": CommandIntent("dashboard", "Dashboard", "Returning to the dashboard."),
            "go home": CommandIntent("dashboard", "Dashboard", "Returning to the dashboard."),
            "return to main dashboard": CommandIntent(
                "dashboard", "Dashboard", "Returning to the dashboard."),
            "close all windows": CommandIntent(
                "close_all", response="Closing all open module windows."),
            "minimize all windows": CommandIntent(
                "minimize_all", response="Minimizing all module windows."),
            "restore all windows": CommandIntent(
                "restore_all", response="Restoring all module windows."),
            "show all open windows": CommandIntent(
                "show_all", response="Showing the open module windows."),
            "arrange all windows": CommandIntent(
                "cascade", response="Arranging the open windows in a cascade."),
            "cascade all windows": CommandIntent(
                "cascade", response="Arranging the open windows in a cascade."),
            "cascade windows": CommandIntent(
                "cascade", response="Arranging the open windows in a cascade."),
            "tile windows horizontally": CommandIntent(
                "tile_horizontal", response="Tiling windows horizontally."),
            "tile horizontally": CommandIntent(
                "tile_horizontal", response="Tiling windows horizontally."),
            "tile windows vertically": CommandIntent(
                "tile_vertical", response="Tiling windows vertically."),
            "tile vertically": CommandIntent(
                "tile_vertical", response="Tiling windows vertically."),
            "minimize this window": CommandIntent(
                "minimize_active", response="Minimizing the active window."),
            "minimise this window": CommandIntent(
                "minimize_active", response="Minimizing the active window."),
            "maximize this window": CommandIntent(
                "maximize_active", response="Maximizing the active window."),
            "maximise this window": CommandIntent(
                "maximize_active", response="Maximizing the active window."),
            "restore this window": CommandIntent(
                "restore_active", response="Restoring the active window."),
            "close this window": CommandIntent(
                "close_active", response="Closing the active window."),
            "switch to dashboard": CommandIntent(
                "dashboard", "Dashboard", "Switching to the dashboard."),
        }
        if normalized in direct:
            return direct[normalized]

        close_match = re.fullmatch(
            r"(?:please\s+)?(?:close|hide|dismiss)\s+(?:the\s+)?(.+?)\s*",
            normalized)
        if close_match:
            target = self._resolve_module(close_match.group(1))
            if target:
                return CommandIntent(
                    "close", target, f"Closing {target}.")

        bring_match = re.fullmatch(
            r"(?:please\s+)?(?:bring|switch|go)\s+(?:the\s+)?(.+?)"
            r"(?:\s+(?:to\s+)?(?:the\s+)?front)?",
            normalized)
        if bring_match:
            target = self._resolve_module(bring_match.group(1))
            if target:
                return CommandIntent(
                    "open", target, f"Bringing {target} to the front.")

        open_match = re.fullmatch(
            r"(?:please\s+)?(?:open|show|display|launch|view|see)\s+"
            r"(?:me\s+)?(?:the\s+)?(.+?)",
            normalized)
        want_match = re.fullmatch(
            r"(?:i\s+)?(?:want|would like)\s+to\s+(?:see|open)\s+"
            r"(?:the\s+)?(.+?)",
            normalized)
        match = open_match or want_match
        if match:
            target = self._resolve_module(match.group(1))
            if target:
                return CommandIntent("open", target, f"Opening {target}.")

        if normalized.startswith("switch to "):
            target = self._resolve_module(normalized.removeprefix("switch to "))
            if target:
                return CommandIntent("open", target, f"Switching to {target}.")
        return None

    @classmethod
    def _resolve_module(cls, phrase):
        phrase = cls._normalize(phrase)
        phrase = re.sub(r"\s+(?:here|window)$", "", phrase)
        for module, aliases in cls.MODULES:
            for alias in aliases:
                if re.search(rf"\b{re.escape(alias)}\b", phrase):
                    return module
        return None

    @staticmethod
    def _normalize(text):
        text = str(text or "").casefold().strip()
        text = re.sub(
            r"^(?:(?:hey|hi|ok|okay|hello)\s*)?"
            r"(?:jarvis|jervis|jaris|jarves|jarvice)\b[\s,:-]*",
            "", text)
        text = re.sub(r"[^\w\s'-]", " ", text)
        return " ".join(text.split())
