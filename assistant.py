# """Voice and command handling for the JARVIS desktop assistant."""

# from datetime import datetime
# import ctypes
# import json
# import os
# import platform
# import queue
# import re
# import shutil
# import subprocess
# import threading
# import time
# import urllib.parse
# import urllib.request
# import webbrowser
# from pathlib import Path

# import pyttsx3
# import speech_recognition as sr
# import numpy as np
# import sounddevice as sd

# from system_info import snapshot

# try:
#     import wikipedia
# except ImportError:
#     wikipedia = None

# WEATHER_LOCATION = os.environ.get("JARVIS_WEATHER_CITY", "").strip()


# class JarvisAssistant:
#     """Keeps speech output on one worker and reports UI events via a callback."""

#     APP_ALIASES = (
#         ("visual studio code", "vscode"), ("vs code", "vscode"),
#         ("vc code", "vscode"), ("vscode", "vscode"),
#         ("visual studio", "visualstudio"), ("sql server", "sqlserver"), ("ssms", "sqlserver"),
#         ("whatsapp", "whatsapp"), ("whatsp", "whatsapp"), ("telegram", "telegram"),
#         ("naukri.com", "naukri"), ("naukri", "naukri"),
#         ("youtube", "youtube"), ("wikipedia", "wikipedia"), ("chatgpt", "chatgpt"),
#         ("chat gpt", "chatgpt"), ("notepad", "notepad"), ("notpade", "notepad"),
#         ("notpad", "notepad"), ("gmail", "gmail"), ("email", "gmail"),
#         ("google", "google"), ("chrome", "browser"), ("browser", "browser"),
#         ("task manager", "taskmanager"), ("taskmgr", "taskmanager"),
#         ("c drive", "cdrive"), ("drive c", "cdrive"), ("local disk c", "cdrive"),
#         ("settings", "settings"), ("setting", "settings"),
#         ("control panel", "controlpanel"), ("device manager", "devicemanager"),
#         ("this pc", "thispc"), ("file explorer", "thispc"),
#     )
#     WEB_URLS = {
#         "google": "https://www.google.com/", "youtube": "https://www.youtube.com/",
#         "naukri": "https://www.naukri.com/",
#         "gmail": "https://mail.google.com/", "wikipedia": "https://www.wikipedia.org/",
#         "chatgpt": "https://chatgpt.com/", "browser": "https://www.google.com/",
#     }

#     def __init__(self, emit):
#         self.emit = emit
#         self.commands = queue.Queue()
#         self.stop_event = threading.Event()
#         self.user_name = None
#         self.last_opened_app = None
#         self.pending_agent_call = None
#         self.active_agent_call_name = None
#         self.weather_location = WEATHER_LOCATION
#         self.awaiting_mood_response = False
#         self.awaiting_help_response = False
#         self.last_activity = time.monotonic()
#         self.ignore_speech_until = 0.0
#         self.is_speaking = False
#         self.worker = threading.Thread(target=self._command_worker, daemon=True)
#         self.worker.start()
#         self.listener = None

#     def _command_worker(self):
#         engine = None
#         try:
#             engine = pyttsx3.init("sapi5")
#             voices = engine.getProperty("voices")
#             if voices:
#                 engine.setProperty("voice", voices[0].id)
#             engine.setProperty("rate", 175)
#         except Exception as exc:
#             self.emit(("error", f"Text-to-speech could not start: {exc}"))

#         while not self.stop_event.is_set():
#             try:
#                 query, finished = self.commands.get(timeout=0.25)
#             except queue.Empty:
#                 continue
#             try:
#                 self._handle_query(query, engine)
#             except Exception as exc:
#                 self.emit(("error", f"I couldn't complete that request: {exc}"))
#             finally:
#                 if finished:
#                     finished.set()

#     def _speak(self, engine, text):
#         self.emit(("state", "speaking"))
#         text = self._address_sir(text)
#         self.is_speaking = True
#         if engine is not None:
#             try:
#                 engine.say(text)
#                 engine.runAndWait()
#             except Exception as exc:
#                 self.emit(("error", f"Speech output error: {exc}"))
#         # Ignore speech captured from the speakers while Jarvis was talking.
#         self.is_speaking = False
#         self.ignore_speech_until = time.monotonic() + 1.5

#     def _respond(self, text):
#         self.emit(("message", "jarvis", self._address_sir(text)))

#     @staticmethod
#     def _address_sir(text):
#         if re.search(r"\b(sir|boss)\b", text, flags=re.IGNORECASE):
#             return text
#         return text.rstrip(" .!?ә") + ", Sir."

#     def _handle_query(self, query, engine):
#         self.emit(("state", "thinking"))
#         normalized = query.lower().strip()
#         normalized = re.sub(
#             r"^(?:(?:hey|hi|ok|okay|hello)\s*)?(?:jarvis|jervis|jaris|jarves|jarvice)\b[\s,:-]*",
#             "", normalized)
#         # Speech recognition sometimes transposes the last letters in "camera".
#         normalized = normalized.replace("camrea", "camera").replace("camra", "camera")
#         normalized = normalized.replace("memeber", "member")
#         normalized = re.sub(r"\bonn\b", "on", normalized)
#         if normalized == "__startup_greeting__":
#             hour = datetime.now().hour
#             if 5 <= hour < 12:
#                 greeting = "Good morning, Boss"
#             elif 12 <= hour < 17:
#                 greeting = "Good afternoon, Boss"
#             else:
#                 greeting = "Good evening, Boss"
#             self._respond(greeting)
#             self._speak(engine, greeting)
#             today = datetime.now()
#             self._speak(engine, today.strftime("Boss, aaj %A, %d %B %Y hai."))
#             self._speak(engine, "How are you, Boss?")
#             self.awaiting_mood_response = True
#             self.emit(("state", "listening"))
#             return
#         if normalized == "__mood_reply__":
#             self._say_response("I'm glad to hear that, Boss. How can I help you?", engine)
#             return
#         if normalized == "__idle_prompt__":
#             self._say_response("Boss, how can I help you?", engine)
#             self.awaiting_help_response = True
#             return
#         if normalized == "__wake__":
#             hour = datetime.now().hour
#             if 5 <= hour < 12:
#                 greeting = "Good morning"
#             elif 12 <= hour < 17:
#                 greeting = "Good afternoon"
#             else:
#                 greeting = "Good evening"
#             response = f"{greeting}, Sir. I am Jarvis. How can I help you?"
#             self._respond(response)
#             self._speak(engine, response)
#             self.emit(("state", "idle"))
#             return
#         tracker_open = re.search(
#             r"\b(?:open|show|display|launch)\s+(?:the\s+)?(?:agent|agents|agent tracker|agent window)\b",
#             normalized)
#         tracker_close = re.search(
#             r"\b(?:close|hide|dismiss)\s+(?:the\s+)?(?:agent|agents|agent tracker|agent window)\b|"
#             r"\b(?:agent|agents)(?:\s+window)?\s+(?:close|hide)\b",
#             normalized)
#         if tracker_close:
#             self.emit(("ui", "close_agent_tracker"))
#             self._say_response("Agent window band kar di, Boss.", engine)
#             return
#         if tracker_open:
#             self.emit(("ui", "agent_tracker"))
#             self._say_response("Opening the agent and employee call dashboard, Boss.", engine)
#             return

#         command_text = re.sub(r"[.!?,;:]+", " ", normalized)
#         command_text = re.sub(r"\s+", " ", command_text).strip()
#         employee_name = None
#         if command_text in {"end all calls", "hang up all calls", "stop all calls"}:
#             employee_name = "all"
#         elif command_text in {"call end", "end call window", "close call", "close call window"}:
#             employee_name = "active"
#         else:
#             end_call = re.match(
#                 r"^(?:end|stop|hang up|disconnect)\s+(?:the\s+)?call"
#                 r"(?:\s+(?:(?:with|for)\s+)?(.+))?$",
#                 command_text)
#             if end_call:
#                 employee_name = (end_call.group(1) or "active").strip()
#         if employee_name:
#             self.emit(("ui", "end_agent_call", employee_name))
#             target = "all demo calls" if employee_name == "all" else f"the demo call with {employee_name}"
#             if employee_name == "active" and self.active_agent_call_name:
#                 target = f"the demo call with {self.active_agent_call_name}"
#             if employee_name in {"active", "all"} or employee_name.casefold() == (self.active_agent_call_name or "").casefold():
#                 self.active_agent_call_name = None
#             self._say_response(f"Ending {target}, Boss.", engine)
#             return

#         if self.active_agent_call_name and self._matches(normalized, (
#                 "turn camera on", "camera on", "video on", "turn on camera")):
#             self.emit(("ui", "set_agent_call_mode", "video"))
#             self._say_response("Call camera on kar diya, Boss.", engine)
#             return
#         if self.active_agent_call_name and self._matches(normalized, (
#                 "turn camera off", "camera off", "video off", "turn off camera")):
#             self.emit(("ui", "set_agent_call_mode", "audio"))
#             self._say_response("Camera off kar diya. Audio call jaari hai, Boss.", engine)
#             return

#         requested_mode = re.fullmatch(
#             r"(?:(?:start|make)\s+)?(?:call\s+)?(?:(?:with|on)\s+)?"
#             r"(audio|video)(?:\s+call)?",
#             command_text)
#         if requested_mode and self.pending_agent_call:
#             employee_name = self.pending_agent_call
#             mode = requested_mode.group(1)
#             self.pending_agent_call = None
#             self.emit(("ui", "start_agent_call", employee_name, mode))
#             self._say_response(f"Starting a demo {mode} call with {employee_name}, Boss.", engine)
#             return
#         if requested_mode:
#             mode = requested_mode.group(1)
#             self.emit(("ui", "set_agent_call_mode", mode))
#             self._say_response(f"Call mode {mode} par set kar diya, Boss.", engine)
#             return

#         call_command = re.match(
#             r"^(?:(?:start|make|place)\s+)?(?:(audio|video)\s+call\s+(?:to|with)\s+|"
#             r"(?:call|dial)\s+(?:me\s+)?)(.+?)(?:\s+(?:(?:with|on|using)\s+)?(audio|video)(?:\s+call)?)?$",
#             command_text)
#         if call_command:
#             mode = (call_command.group(1) or call_command.group(3) or "audio").lower()
#             employee_name = call_command.group(2).strip()
#             employee_name = re.sub(r"\s+(?:please|now)$", "", employee_name).strip()
#             if employee_name and employee_name not in {"the", "a", "someone"}:
#                 explicit_mode = call_command.group(1) or call_command.group(3)
#                 self.pending_agent_call = None
#                 if self.active_agent_call_name:
#                     active = self.active_agent_call_name
#                     if active.casefold() == employee_name.casefold():
#                         self.emit(("ui", "focus_agent_call", active))
#                         self._say_response(f"You are already in a call with {active}, Boss.", engine)
#                     else:
#                         self._say_response(
#                             f"The call with {active} is still active. End it before calling {employee_name}, Boss.",
#                             engine)
#                     return
#                 self.active_agent_call_name = employee_name
#                 self.emit(("ui", "start_agent_call", employee_name, mode))
#                 if explicit_mode:
#                     self._say_response(f"Starting a demo {mode} call with {employee_name}, Boss.", engine)
#                 else:
#                     self._say_response(
#                         f"Calling {employee_name} on audio. Say camera on for video, Boss.", engine)
#                 return
#         if self._matches(normalized, ("display new member", "display member",
#                                       "show member", "member list",
#                                       "members photo", "member photo",
#                                       "show new members", "show me new members",
#                                       "show me any new member", "show any new member",
#                                       "show me new member", "show new member photos",
#                                       "new member dikhao", "show recent camera photos")):
#             self.emit(("ui", "member_gallery"))
#             self._say_response("Opening the recent photos saved from Windows Camera, Boss.", engine)
#             return
#         if self._matches(normalized, ("close member photo", "close member photos",
#                                       "close members photo", "close members photos",
#                                       "close new member photo", "close new members photo",
#                                       "photo close", "close photo", "hide member photo",
#                                       "hide member photos")):
#             self.emit(("ui", "close_member_gallery"))
#             self._say_response("Member photo gallery band kar di, Boss.", engine)
#             return
#         if self._matches(normalized, ("restart jarvis", "restart jervis", "jarvis restart")):
#             self.emit(("ui", "restart_jarvis"))
#             self._say_response("Jarvis restart ho raha hai, Boss.", engine)
#             return
#         if self._matches(normalized, ("jarvis shutdown", "shutdown jarvis",
#                                       "close jarvis", "exit jarvis", "quit jarvis")):
#             self.emit(("ui", "exit_jarvis"))
#             self._say_response("Jarvis band ho raha hai, Boss. Dobara kholne ke liye app icon chalaayein.", engine)
#             return
#         if self._matches(normalized, ("jarvis camera on", "camera on", "open camera",
#                                       "start camera", "camera kholo", "open windows camera")):
#             self.emit(("ui", "start_camera"))
#             self._say_response("Jarvis camera is starting. It will save a photo after 30 seconds, Boss.", engine)
#             return
#         if self._matches(normalized, (
#                 "stop camera", "camera off", "off camera", "off the camera",
#                 "turn camera off", "turn off camera", "turn off the camera",
#                 "switch camera off", "switch off camera", "switch off the camera",
#                 "please off the camera", "please turn camera off", "please turn off camera",
#                 "please of the camera", "please of camera",
#                 "please turn off the camera", "please switch camera off",
#                 "please switch off camera", "please switch off the camera",
#                 "can you please off the camera", "can you please switch off the camera",
#                 "can you please of the camera", "can you please of camera",
#                 "can you please turn off camera", "can you please turn off the camera",
#                 "can you switch off camera", "can you switch off the camera",
#                 "please can you switch off the camera", "please can you turn off the camera",
#                 "jarvis camera off", "jarvis please off the camera",
#                 "jarvis please of the camera", "jarvis please of camera",
#                 "jarvis please off camera", "jarvis please turn off the camera",
#                 "jarvis please switch off the camera",
#                 "camera band karo", "camera band kro", "camera band kar do")):
#             self.emit(("ui", "stop_camera"))
#             self._say_response("Camera off kar raha hoon, Boss. Jarvis baaki kaam karta rahega.", engine)
#             return
#         if any(term in normalized for term in ("exit", "quit", "goodbye", "stop listening")):
#             response = "Main yahin hoon, Sir. Jab zaroorat ho, Hey Jarvis kahiye."
#             self._say_response(response, engine)
#             return

#         if self._matches(normalized, ("cancel shutdown", "shutdown cancel", "band karo shutdown")):
#             subprocess.run(["shutdown", "/a"], check=False, capture_output=True)
#             self._say_response("Shutdown cancel kar diya, Sir.", engine)
#             return
#         if self._matches(normalized, ("minimize jarvis", "jarvis minimize", "minimise jarvis", "jarvis minimise", "jarvis chhota karo")):
#             self.emit(("ui", "minimize"))
#             self._say_response("Jarvis mini mode mein hai, Sir. Hey Jarvis bolkar commands dete rahiye.", engine)
#             return
#         if self._matches(normalized, ("show jarvis", "open jarvis window", "restore jarvis", "jarvis wapas kholo")):
#             self.emit(("ui", "restore"))
#             self._say_response("Jarvis window khol raha hoon, Sir.", engine)
#             return
#         if self._matches(normalized, ("maximize jarvis", "maximise jarvis", "jarvis maximize", "jarvis maximise", "jarvis full screen", "jarvis bada karo")):
#             self.emit(("ui", "maximize"))
#             self._say_response("Jarvis dashboard maximize kar raha hoon, Sir.", engine)
#             return
#         if self._matches(normalized, ("confirm shutdown", "shutdown confirm", "haan shutdown")):
#             subprocess.Popen(["shutdown", "/s", "/t", "30"])
#             self._say_response("System 30 seconds mein shutdown hoga. Cancel karne ke liye Jarvis, cancel shutdown kahiye.", engine)
#             return

#         if self._matches(normalized, ("lock system", "lock my system", "system lock", "computer lock", "lock screen", "window lock", "system ko lock")):
#             self._say_response("System lock kar raha hoon, Sir.", engine)
#             if os.name == "nt":
#                 ctypes.windll.user32.LockWorkStation()
#             return
#         if self._matches(normalized, ("shutdown", "system off", "turn off my system", "computer off", "system band")):
#             self._say_response("Shutdown ke liye confirm shutdown kahiye. Cancel karne ke liye cancel shutdown kahiye.", engine)
#             return
#         if self._matches(normalized, ("volume up", "increase volume", "volume increase", "volume badhao", "awaz badhao", "sound up")):
#             self._change_volume(1)
#             self._say_response("Volume badha diya, Sir.", engine)
#             return
#         if self._matches(normalized, ("volume down", "decrease volume", "volume decrease", "volume kam", "awaz kam", "sound down")):
#             self._change_volume(-1)
#             self._say_response("Volume kam kar diya, Sir.", engine)
#             return

#         if self._matches(normalized, ("search documents", "search my documents", "search for documents", "find document", "document search", "mere documents mein search", "documents file search")):
#             term = re.sub(r"\b(search|find|my|documents?|files?|mere|mein|karo|please|in)\b", " ", normalized).strip()
#             self._search_documents(term, engine)
#             return

#         name_match = re.search(r"\bmy name is\s+([a-z][a-z'-]{0,29})", normalized)
#         if name_match:
#             self.user_name = name_match.group(1).strip().title()
#             response = f"Hello, {self.user_name}. Nice to meet you. I will remember your name during this session."
#             self._say_response(response, engine)
#             return

#         greeting_match = re.search(r"\b(good morning|good afternoon|good evening)\b", normalized)
#         if greeting_match:
#             greeting = greeting_match.group(1).title()
#             self._respond(f"{greeting}, Sir.")
#             self._speak(engine, f"{greeting}, Sir.")
#             time.sleep(1.2)
#             self._speak(engine, "How are you, Sir?")
#             self.emit(("state", "idle"))
#             return

#         if self._matches(normalized, ("i am fine", "i'm fine", "im fine", "i am good",
#                                       "i'm good", "im good", "i am great", "i'm great",
#                                       "i am doing well", "i'm doing well", "fine today",
#                                       "main theek hun", "mein theek hun")):
#             self._say_response("I am glad to hear that, Sir. How can I help you?", engine)
#             return

#         desktop_action = self._parse_desktop_action(normalized)
#         if desktop_action:
#             action, app = desktop_action
#             response = self._open_target(app) if action == "open" else self._close_target(app)
#             failed = response.lower().startswith(("i couldn't", "i don't know"))
#             status = "failed" if failed else ("open" if action == "open" else "closed")
#             display_name = {
#                 "taskmanager": "Task Manager", "cdrive": "C Drive", "thispc": "This PC",
#                 "controlpanel": "Control Panel", "devicemanager": "Device Manager",
#                 "vscode": "Visual Studio Code", "visualstudio": "Visual Studio",
#                 "sqlserver": "SQL Server Management Studio",
#             }.get(app, app.title())
#             self.emit(("command_status", display_name, status, response))
#             self._say_response(response, engine)
#             return

#         if "wikipedia" in normalized:
#             topic = normalized.replace("wikipedia", "", 1).strip()
#             if wikipedia is None:
#                 response = "Wikipedia support is not installed. Install the wikipedia package to use it."
#             elif not topic:
#                 response = "Please say the topic you want me to search on Wikipedia."
#             else:
#                 self.emit(("state", "thinking"))
#                 try:
#                     result = wikipedia.summary(topic, sentences=2, auto_suggest=True)
#                     response = f"According to Wikipedia: {result}"
#                 except Exception:
#                     response = "Sorry, I couldn't find a matching Wikipedia result."
#             self._say_response(response, engine)
#             return

#         if "weather" in normalized or "mausam" in normalized:
#             city_match = re.search(r"\b(?:in|for|at)\s+([a-z][a-z .'-]{1,50})\s*$", normalized)
#             if city_match:
#                 self.weather_location = city_match.group(1).strip().title()
#             elif not self.weather_location:
#                 self.weather_location = self._network_location()
#             if self.weather_location:
#                 response = self._weather_summary(self.weather_location)
#             else:
#                 response = "I couldn't determine your city from the network, Boss. Please say a city for the weather report."
#             self._say_response(response, engine)
#             return

#         date_terms = ("date", "today", "day is it", "tareekh", "tarikh",
#                       "kaunsi date", "aaj ka din", "aaj ki date")
#         wants_date = any(term in normalized for term in date_terms)
#         wants_time = "time" in normalized or "samay" in normalized
#         if wants_date and wants_time:
#             response = datetime.now().strftime(
#                 "Aaj %A, %d %B %Y hai aur abhi %I:%M %p hue hain.")
#         elif wants_time:
#             response = datetime.now().strftime("Abhi %I:%M %p hue hain.")
#         elif wants_date:
#             response = datetime.now().strftime("Aaj %A, %d %B %Y hai.")
#         elif self._matches(normalized, ("system status", "system information", "about my system",
#                                        "my system", "my computer", "system ke bare",
#                                        "system ke baare", "computer ke bare", "computer ke baare",
#                                        "mere system", "mera system", "system batao", "system btao")):
#             response = self._system_summary()
#         elif self._matches(normalized, ("wmi info", "wmi properties", "hardware details",
#                                         "computer details", "pc details", "show hardware")):
#             response = self._wmi_summary()
#         elif any(word in normalized for word in ("hello", "hi", "hey")):
#             greeting = f"Hello again, {self.user_name}." if self.user_name else "Hello."
#             response = f"{greeting} I am online and listening. You can ask me a question or tell me your name."
#         else:
#             response = ("I didn't recognize that command yet, Boss. Try asking for the time, "
#                         "system information, or say an app name with open or close.")
#         self._say_response(response, engine)

#     @staticmethod
#     def _extract_wake_command(query):
#         text = query.strip().lower()
#         text = re.sub(r"[.!?,;:]+", " ", text)
#         text = re.sub(r"\s+", " ", text).strip()
#         # Speech recognition can spell the name phonetically in Hindi-English.
#         wake_names = r"(?:jarvis|jervis|jaris|jarves|jarvice)"
#         match = re.match(
#             rf"^(?:(?:hey|hi|ok|okay|hello)\s*)?{wake_names}\b\s*(.*)$", text)
#         if match:
#             return match.group(1).strip()
#         if text in {"hello", "hey", "hi jarvis", "hello jarvis"}:
#             return ""
#         return None

#     @staticmethod
#     def _change_volume(direction):
#         if os.name != "nt":
#             return
#         user32 = ctypes.windll.user32
#         vk = 0xAF if direction > 0 else 0xAE
#         for _ in range(5):
#             user32.keybd_event(vk, 0, 0, 0)
#             user32.keybd_event(vk, 0, 2, 0)

#     def _search_documents(self, term, engine):
#         if not term:
#             self._say_response("Kis naam ki file dhoondhu? Jarvis ke baad file ka naam kahiye.", engine)
#             return
#         documents = Path.home() / "Documents"
#         matches = []
#         try:
#             for path in documents.rglob("*"):
#                 if path.is_file() and term.casefold() in path.name.casefold():
#                     matches.append(path)
#                     if len(matches) >= 20:
#                         break
#         except OSError:
#             pass
#         if not matches:
#             self._say_response(f"Documents folder mein {term} naam ki file nahi mili.", engine)
#             return
#         os.startfile(str(matches[0]))
#         suffix = f" Aur {len(matches)-1} matching files mili." if len(matches) > 1 else ""
#         self._say_response(f"File mil gayi aur khol di: {matches[0].name}.{suffix}", engine)

#     def _parse_desktop_action(self, text):
#         close_words = ("close", "quit", "band kar", "band karo", "band kr", "band kro",
#                        "band krdo", "band kr do", "band kardo", "band kar do",
#                        "bandh kar", "bandh karo", "close it", "close this")
#         open_words = ("open", "launch", "start", "kholo", "khol", "chalao")
#         is_close = any(word in text for word in close_words)
#         is_open = any(word in text for word in open_words)

#         app = None
#         for phrase, target in self.APP_ALIASES:
#             if phrase in text:
#                 app = target
#                 break
#         if app is None and is_close and any(word in text for word in (
#                 "it", "this", "isko", "ise", "ye", "app", "window")):
#             app = self.last_opened_app
#         if app is None:
#             return None

#         if is_close:
#             return "close", app
#         if is_open or text.strip() in {phrase for phrase, _target in self.APP_ALIASES}:
#             return "open", app
#         if app == "gmail" and any(word in text for word in ("check", "inbox", "email")):
#             return "open", app
#         return None

#     def _open_target(self, app):
#         try:
#             if app in self.WEB_URLS:
#                 webbrowser.open(self.WEB_URLS[app], new=2)
#                 name = {"gmail": "Gmail", "chatgpt": "ChatGPT", "youtube": "YouTube",
#                         "naukri": "Naukri.com", "browser": "Browser"}.get(app, app.title())
#                 response = f"Boss, {name} open."
#             elif app == "notepad":
#                 response = self._launch_notepad()
#             elif app == "vscode":
#                 response = self._launch_vscode()
#             elif app == "visualstudio":
#                 response = self._launch_visual_studio()
#             elif app == "sqlserver":
#                 response = self._launch_sql_server()
#             elif app == "telegram":
#                 response = self._open_app_link("tg://", "https://web.telegram.org/", "Telegram")
#             elif app == "whatsapp":
#                 response = self._open_app_link("whatsapp://", "https://web.whatsapp.com/", "WhatsApp")
#             elif app == "cdrive":
#                 os.startfile("C:\\")
#                 response = "Opening the C drive."
#             elif app == "thispc":
#                 subprocess.Popen(["explorer.exe", "shell:MyComputerFolder"], close_fds=True)
#                 response = "Opening This PC."
#             elif app == "settings":
#                 os.startfile("ms-settings:")
#                 response = "Opening Windows Settings."
#             elif app == "taskmanager":
#                 subprocess.Popen(["taskmgr.exe"], close_fds=True)
#                 response = "Opening Task Manager."
#             elif app == "controlpanel":
#                 subprocess.Popen(["control.exe"], close_fds=True)
#                 response = "Opening Control Panel."
#             elif app == "devicemanager":
#                 subprocess.Popen(["mmc.exe", "devmgmt.msc"], close_fds=True)
#                 response = "Opening Device Manager."
#             else:
#                 return "I don't have that app in my approved app list."
#             if not response.lower().startswith(("i couldn't", "i could not", "i found")):
#                 spoken_names = {
#                     "notepad": "Notepad", "vscode": "Visual Studio Code",
#                     "visualstudio": "Visual Studio", "sqlserver": "SQL Server Management Studio",
#                     "telegram": "Telegram", "whatsapp": "WhatsApp", "cdrive": "C drive",
#                     "thispc": "This PC", "settings": "Settings", "taskmanager": "Task Manager",
#                     "controlpanel": "Control Panel", "devicemanager": "Device Manager",
#                 }
#                 response = f"Boss, {spoken_names.get(app, app.title())} open."
#             if not response.lower().startswith("i couldn't"):
#                 self.last_opened_app = app
#             return response
#         except Exception as exc:
#             return f"I couldn't open {app}. {exc}"

#     @staticmethod
#     def _launch_visual_studio():
#         roots = [Path(os.environ.get("ProgramFiles", "")) / "Microsoft Visual Studio",
#                  Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio"]
#         executables = []
#         for root in roots:
#             if root.is_dir():
#                 executables.extend(root.glob("*/*/Common7/IDE/devenv.exe"))
#         if not executables:
#             return "I couldn't find Visual Studio on this computer."
#         try:
#             subprocess.Popen([str(sorted(executables)[-1])], close_fds=True)
#             return "Boss, Visual Studio open."
#         except (OSError, subprocess.SubprocessError):
#             return "I found Visual Studio but couldn't start it."

#     @staticmethod
#     def _window_title_tokens(app):
#         return {
#             "taskmanager": ("task manager",), "settings": ("settings",),
#             "controlpanel": ("control panel",), "devicemanager": ("device manager",),
#             "cdrive": ("c:\\", "local disk (c:)"), "thispc": ("this pc",),
#             "notepad": ("notepad",),
#             "vscode": ("visual studio code",),
#             "visualstudio": ("microsoft visual studio", "visual studio 2022", "visual studio 2019"),
#             "sqlserver": ("sql server management studio", "sql server configuration manager"),
#             "gmail": ("gmail",), "youtube": ("youtube",), "google": ("google",),
#             "wikipedia": ("wikipedia",), "chatgpt": ("chatgpt", "chatgpt.com"),
#             "telegram": ("telegram",), "whatsapp": ("whatsapp",),
#             "browser": ("google chrome", "microsoft edge", "mozilla firefox", "brave"),
#         }.get(app, ())

#     def _close_target(self, app):
#         tokens = self._window_title_tokens(app)
#         if not tokens:
#             return "I don't know how to close that app, Sir."
#         try:
#             user32 = ctypes.windll.user32
#             kernel32 = ctypes.windll.kernel32
#             enum_proc_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
#             closed_titles = []

#             def inspect_window(hwnd, _lparam):
#                 if not user32.IsWindowVisible(hwnd):
#                     return True
#                 length = user32.GetWindowTextLengthW(hwnd)
#                 if length <= 0:
#                     return True
#                 title_buffer = ctypes.create_unicode_buffer(length + 1)
#                 user32.GetWindowTextW(hwnd, title_buffer, length + 1)
#                 title = title_buffer.value
#                 lower_title = title.lower()
#                 if app == "visualstudio" and "visual studio code" in lower_title:
#                     return True
#                 matches_app = any(token in lower_title for token in tokens)
#                 if app == "taskmanager":
#                     process_id = ctypes.c_ulong()
#                     user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
#                     process = kernel32.OpenProcess(0x1000, False, process_id.value)
#                     if process:
#                         image_path = ctypes.create_unicode_buffer(1024)
#                         image_size = ctypes.c_ulong(len(image_path))
#                         try:
#                             if kernel32.QueryFullProcessImageNameW(
#                                     process, 0, image_path, ctypes.byref(image_size)):
#                                 matches_app = Path(image_path.value).name.casefold() == "taskmgr.exe"
#                         finally:
#                             kernel32.CloseHandle(process)
#                 if matches_app:
#                     # WM_CLOSE lets the app ask before discarding unsaved work.
#                     user32.PostMessageW(hwnd, 0x0010, 0, 0)
#                     closed_titles.append(title)
#                     return False
#                 return True

#             callback = enum_proc_type(inspect_window)
#             user32.EnumWindows(callback, 0)
#             if closed_titles:
#                 return f"I asked Windows to close {app}. If it has unsaved work, its save prompt will appear."
#             return f"I couldn't find an open {app} window, Sir."
#         except Exception as exc:
#             return f"I couldn't close {app}. {exc}"

#     @staticmethod
#     def _matches(text, phrases):
#         return any(phrase in text for phrase in phrases)

#     def _say_response(self, response, engine):
#         response = response.rstrip()
#         if ("if you need anything, let me know" not in response.lower()
#                 and not re.fullmatch(r"Boss, .+ open\.", response)):
#             response = f"{response} If you need anything, let me know."
#         self._respond(response)
#         self._speak(engine, response)
#         self.emit(("state", "idle"))

#     @staticmethod
#     def _launch_notepad():
#         try:
#             subprocess.Popen(["notepad.exe"], close_fds=True)
#             return "Boss, Notepad open."
#         except (OSError, subprocess.SubprocessError):
#             return "I couldn't find Notepad on this computer."

#     @staticmethod
#     def _launch_vscode():
#         candidates = [
#             Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe",
#             Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code/Code.exe",
#             Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft VS Code/Code.exe",
#         ]
#         executable = next((path for path in candidates if path.is_file()), None)
#         if executable is None:
#             executable = shutil.which("code.exe")
#         try:
#             if executable:
#                 subprocess.Popen([str(executable)], close_fds=True)
#                 return "Boss, Visual Studio Code open."
#             return "I couldn't find Visual Studio Code on this computer."
#         except (OSError, subprocess.SubprocessError):
#             return "I couldn't start Visual Studio Code."

#     @staticmethod
#     def _launch_sql_server():
#         roots = [Path(os.environ.get("ProgramFiles", "")),
#                  Path(os.environ.get("ProgramFiles(x86)", ""))]
#         ssms = []
#         for root in roots:
#             if root.is_dir():
#                 ssms.extend(root.glob("Microsoft SQL Server Management Studio */Common7/IDE/Ssms.exe"))
#                 plain = root / "Microsoft SQL Server Management Studio/Common7/IDE/Ssms.exe"
#                 if plain.is_file():
#                     ssms.append(plain)
#         path_ssms = shutil.which("Ssms.exe")
#         if path_ssms:
#             ssms.append(Path(path_ssms))
#         if ssms:
#             try:
#                 subprocess.Popen([str(ssms[-1])], close_fds=True)
#                 return "SQL Server Management Studio is opening."
#             except (OSError, subprocess.SubprocessError):
#                 return "I found SQL Server Management Studio but couldn't start it."

#         windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
#         config_managers = list((windows / "SysWOW64").glob("SQLServerManager*.msc"))
#         if config_managers:
#             try:
#                 os.startfile(str(sorted(config_managers)[-1]))
#                 return ("SQL Server Management Studio is not installed. "
#                         "I opened SQL Server Configuration Manager instead.")
#             except (AttributeError, OSError):
#                 pass
#         return ("I couldn't find SQL Server Management Studio or its configuration manager. "
#                 "Please install SQL Server Management Studio.")

#     @staticmethod
#     def _open_app_link(protocol, web_url, app_name):
#         try:
#             os.startfile(protocol)
#             return f"Opening {app_name}."
#         except (AttributeError, OSError):
#             try:
#                 webbrowser.open(web_url, new=2)
#                 return f"The {app_name} app was not found, so I opened its web version."
#             except Exception:
#                 return f"I couldn't open {app_name}. Please check its installation or your browser."

#     @staticmethod
#     def _system_summary():
#         data = snapshot()
#         return (f"Your {platform.system()} system is running. "
#                 f"CPU use is {data['cpu']}, memory use is {data['ram']}, "
#                 f"disk use is {data['disk']}, and battery is {data['battery']}.")

#     @staticmethod
#     def _weather_summary(city):
#         """Fetch current conditions for the configured city from Open-Meteo."""
#         try:
#             query = urllib.parse.urlencode({"name": city, "count": 1, "language": "en", "format": "json"})
#             with urllib.request.urlopen(
#                     f"https://geocoding-api.open-meteo.com/v1/search?{query}", timeout=8) as response:
#                 places = json.loads(response.read().decode("utf-8")).get("results", [])
#             if not places:
#                 return f"I couldn't find weather for {city}, Boss."
#             place = places[0]
#             params = urllib.parse.urlencode({
#                 "latitude": place["latitude"], "longitude": place["longitude"],
#                 "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
#                 "timezone": "auto",
#             })
#             with urllib.request.urlopen(
#                     f"https://api.open-meteo.com/v1/forecast?{params}", timeout=8) as response:
#                 current = json.loads(response.read().decode("utf-8"))["current"]
#             conditions = {
#                 0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy",
#                 45: "foggy", 48: "foggy", 51: "light drizzle", 53: "drizzle",
#                 55: "heavy drizzle", 61: "light rain", 63: "rainy", 65: "heavy rain",
#                 71: "light snow", 73: "snowy", 75: "heavy snow", 80: "rain showers",
#                 81: "rain showers", 82: "heavy rain showers", 95: "thunderstorms",
#                 96: "thunderstorms with hail", 99: "thunderstorms with hail",
#             }
#             description = conditions.get(current["weather_code"], "variable")
#             return (f"In {place['name']}, it is {description} and {current['temperature_2m']} degrees "
#                     f"Celsius, feels like {current['apparent_temperature']} degrees, Boss.")
#         except (OSError, TimeoutError, KeyError, ValueError, urllib.error.URLError):
#             return "I couldn't get the current weather right now, Boss."

#     @staticmethod
#     def _network_location():
#         """Estimate this network's city from its public IP address."""
#         try:
#             request = urllib.request.Request(
#                 "https://ipapi.co/json/", headers={"User-Agent": "JarvisAssistant/1.0"})
#             with urllib.request.urlopen(request, timeout=6) as response:
#                 location = json.loads(response.read().decode("utf-8"))
#             city = location.get("city")
#             if city:
#                 return city
#         except (OSError, TimeoutError, ValueError, urllib.error.URLError):
#             pass
#         return ""

#     @staticmethod
#     def _wmi_summary():
#         """Read a small set of WMI/CIM hardware properties through PowerShell."""
#         if os.name != "nt":
#             return "WMI properties are available only on Windows."
#         script = (
#             "$os=Get-CimInstance Win32_OperatingSystem; "
#             "$cs=Get-CimInstance Win32_ComputerSystem; "
#             "$cpu=Get-CimInstance Win32_Processor | Select-Object -First 1; "
#             "@{Computer=$env:COMPUTERNAME; Manufacturer=$cs.Manufacturer; Model=$cs.Model; "
#             "OS=$os.Caption; Version=$os.Version; Processor=$cpu.Name; "
#             "RAM_GB=[math]::Round($cs.TotalPhysicalMemory/1GB,1)} | ConvertTo-Json -Compress"
#         )
#         try:
#             result = subprocess.run(
#                 ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
#                 capture_output=True, text=True, timeout=12, check=True,
#             )
#             info = json.loads(result.stdout)
#             required = ("Computer", "Manufacturer", "Model", "OS", "Version", "Processor", "RAM_GB")
#             if any(info.get(key) in (None, "") for key in required):
#                 raise PermissionError("Windows did not return all requested WMI properties.")
#             return (f"Computer {info['Computer']}; {info['Manufacturer']} {info['Model']}; "
#                     f"{info['OS']} version {info['Version']}; processor {info['Processor']}; "
#                     f"{info['RAM_GB']} gigabytes of RAM.")
#         except (OSError, subprocess.SubprocessError, ValueError, KeyError, PermissionError):
#             return ("Windows denied access to some WMI properties, so I couldn't read the "
#                     "hardware details. Try running Jarvis with a Windows account that has "
#                     "permission to query WMI.")

#     def submit_text(self, query):
#         query = query.strip()
#         if query and not self.stop_event.is_set():
#             self.last_activity = time.monotonic()
#             self.commands.put((query, None))

#     def start_listening(self):
#         if self.listener and self.listener.is_alive():
#             return False
#         self.stop_event.clear()
#         self.listener = threading.Thread(target=self._listen_loop, daemon=True)
#         self.listener.start()
#         return True

#     def startup_greeting(self):
#         """Greet on launch and wait for the user's spoken reply."""
#         self.commands.put(("__startup_greeting__", None))

#     def stop_listening(self):
#         self.stop_event.set()

#     def _listen_loop(self):
#         recognizer = sr.Recognizer()
#         while not self.stop_event.is_set():
#             try:
#                 self._listen_with_sounddevice(recognizer)
#             except sr.RequestError as exc:
#                 self.emit(("error", f"Speech service unavailable; reconnecting. {exc}"))
#             except (OSError, AttributeError) as exc:
#                 self.emit(("error", f"Microphone unavailable; reconnecting. {exc}"))
#             except Exception as exc:
#                 self.emit(("error", f"Voice input error; reconnecting. {exc}"))
#             if not self.stop_event.is_set():
#                 time.sleep(1.5)
#                 self.emit(("state", "listening"))
#         self.emit(("voice_done",))

#     def _listen_with_sounddevice(self, recognizer):
#         """Capture speech without PyAudio, using the installed sounddevice backend."""
#         devices = sd.query_devices()
#         default_input = sd.default.device[0]
#         candidates = []
#         if isinstance(default_input, int) and default_input >= 0:
#             candidates.append(default_input)
#         candidates.extend(i for i, device in enumerate(devices)
#                           if device["max_input_channels"] > 0 and i not in candidates)
#         stream = None
#         sample_rate = 0
#         failures = []
#         for device_index in candidates:
#             device = devices[device_index]
#             sample_rate = int(device["default_samplerate"])
#             block_size = max(1024, sample_rate // 10)
#             try:
#                 stream = sd.InputStream(device=device_index, samplerate=sample_rate,
#                                         channels=1, dtype="int16", blocksize=block_size)
#                 stream.start()
#                 break
#             except Exception as exc:
#                 failures.append(f"{device['name']}: {exc}")
#                 if stream is not None:
#                     try:
#                         stream.close()
#                     except Exception:
#                         pass
#                     stream = None
#         if stream is None:
#             details = failures[-1] if failures else "No Windows input device is available"
#             raise RuntimeError(f"Could not open a microphone. {details}")
#         self.emit(("state", "listening"))
#         with stream:
#             wake_until = 0.0
#             # Calibrate the noise floor briefly, then use voice activity detection
#             # to finish each utterance after a short pause.
#             ambient = []
#             for _ in range(4):
#                 if self.stop_event.is_set():
#                     return
#                 data, _overflow = stream.read(block_size)
#                 ambient.append(float(np.sqrt(np.mean(np.square(data.astype(np.float32))))))
#             threshold = max(320.0, float(np.mean(ambient)) * 2.4)

#             while not self.stop_event.is_set():
#                 now = time.monotonic()
#                 if now - self.last_activity >= 30:
#                     self.last_activity = now
#                     self.commands.put(("__idle_prompt__", None))
#                 self.emit(("state", "listening"))
#                 chunks = []
#                 speaking = False
#                 quiet_blocks = 0
#                 silence_limit = 8
#                 max_blocks = int(sample_rate / block_size * 10)
#                 heard_jarvis = False
#                 for _ in range(max_blocks):
#                     if self.stop_event.is_set():
#                         return
#                     data, _overflow = stream.read(block_size)
#                     level = float(np.sqrt(np.mean(np.square(data.astype(np.float32)))))
#                     heard_jarvis = heard_jarvis or self.is_speaking
#                     if level >= threshold:
#                         speaking = True
#                         self.last_activity = time.monotonic()
#                         quiet_blocks = 0
#                         chunks.append(data.tobytes())
#                     elif speaking:
#                         chunks.append(data.tobytes())
#                         quiet_blocks += 1
#                         if quiet_blocks >= silence_limit:
#                             break
#                     if time.monotonic() - self.last_activity >= 30:
#                         self.last_activity = time.monotonic()
#                         self.commands.put(("__idle_prompt__", None))
#                 if not speaking or not chunks:
#                     continue

#                 self.emit(("state", "thinking"))
#                 audio = sr.AudioData(b"".join(chunks), sample_rate, 2)
#                 try:
#                     query = recognizer.recognize_google(audio, language="en-in")
#                 except sr.UnknownValueError:
#                     continue
#                 except sr.RequestError as exc:
#                     self.emit(("error", f"Speech service temporarily unavailable; retrying. {exc}"))
#                     time.sleep(1)
#                     self.emit(("state", "listening"))
#                     continue

#                 if heard_jarvis or time.monotonic() < self.ignore_speech_until:
#                     continue
#                 self.last_activity = time.monotonic()

#                 # Always answer an explicit wake phrase, including when it has
#                 # an immediate command after it.
#                 heard_query = query
#                 wake_greeting = False
#                 wake_command = self._extract_wake_command(query)
#                 if wake_command is not None:
#                     self.awaiting_mood_response = False
#                     self.awaiting_help_response = False
#                     query = wake_command
#                     wake_greeting = bool(query)
#                     if not query:
#                         query = "__wake__"
#                     wake_until = time.monotonic() + 20
#                 elif re.match(
#                         r"^(?:(?:(?:audio|video)\s+call\s+(?:to|with)\s+)|"
#                         r"(?:call|dial)\s+(?:me\s+)?)[a-z][a-z .'-]{1,60}"
#                         r"(?:\s+(?:(?:with|on|using)\s+)?(?:audio|video)(?:\s+call)?)?$",
#                         query.strip().lower()):
#                     # Let explicit employee-call phrases work while the
#                     # startup greeting or wake-word window is active.
#                     self.awaiting_mood_response = False
#                     self.awaiting_help_response = False
#                     wake_greeting = False
#                     wake_until = time.monotonic() + 20
#                 elif self.awaiting_mood_response:
#                     self.awaiting_mood_response = False
#                     wake_until = time.monotonic() + 20
#                     if re.search(r"\b(fine|good|great|well|theek|thik)\b", query.lower()):
#                         query = "__mood_reply__"
#                 elif self.awaiting_help_response:
#                     self.awaiting_help_response = False
#                     wake_until = time.monotonic() + 20
#                 else:
#                     # Stay quiet unless the utterance starts with the wake word.
#                     if time.monotonic() <= wake_until:
#                         # Keep the conversational window alive for follow-up requests.
#                         wake_until = time.monotonic() + 20
#                     else:
#                         self.emit(("state", "listening"))
#                         continue

#                 self.emit(("message", "you", heard_query))
#                 finished = threading.Event()
#                 if wake_greeting:
#                     self.commands.put(("__wake__", None))
#                 self.commands.put((query, finished))
#                 while not finished.wait(0.1):
#                     if self.stop_event.is_set():
#                         return

#     def close(self):
#         self.stop_event.set()
#         self.commands.put(("", None))


# ===================1111===================

"""Voice and command handling for the JARVIS desktop assistant."""

from datetime import datetime
import ctypes
import json
import os
import platform
import queue
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
import html
from pathlib import Path

try:
    import pythoncom
except ImportError:
    pythoncom = None

import pyttsx3
import speech_recognition as sr
import numpy as np
import sounddevice as sd

from components.system.system_info import snapshot

try:
    import wikipedia
except ImportError:
    wikipedia = None

WEATHER_LOCATION = os.environ.get("JARVIS_WEATHER_CITY", "").strip()


class JarvisAssistant:
    """Keeps speech output on one worker and reports UI events via a callback."""

    APP_ALIASES = (
        ("visual studio code", "vscode"), ("vs code", "vscode"),
        ("vc code", "vscode"), ("vscode", "vscode"),
        ("visual studio", "visualstudio"), ("sql server", "sqlserver"), ("ssms", "sqlserver"),
        ("whatsapp", "whatsapp"), ("whatsp", "whatsapp"), ("telegram", "telegram"),
        ("naukri.com", "naukri"), ("naukri", "naukri"),
        ("youtube", "youtube"), ("wikipedia", "wikipedia"), ("chatgpt", "chatgpt"),
        ("chat gpt", "chatgpt"), ("notepad", "notepad"), ("notpade", "notepad"),
        ("notpad", "notepad"), ("gmail", "gmail"), ("email", "gmail"),
        ("google", "google"), ("chrome", "browser"), ("browser", "browser"),
        ("task manager", "taskmanager"), ("taskmgr", "taskmanager"),
        ("c drive", "cdrive"), ("drive c", "cdrive"), ("local disk c", "cdrive"),
        ("settings", "settings"), ("setting", "settings"),
        ("control panel", "controlpanel"), ("device manager", "devicemanager"),
        ("this pc", "thispc"), ("file explorer", "thispc"),
    )
    WEB_URLS = {
        "google": "https://www.google.com/", "youtube": "https://www.youtube.com/",
        "naukri": "https://www.naukri.com/",
        "gmail": "https://mail.google.com/", "wikipedia": "https://www.wikipedia.org/",
        "chatgpt": "https://chatgpt.com/", "browser": "https://www.google.com/",
    }

    def __init__(self, emit):
        self.emit = emit
        self.commands = queue.Queue()
        self.stop_event = threading.Event()
        self.microphone_muted = False
        self.command_router = None
        self.voice_command_service = None
        self.user_name = None
        self.last_opened_app = None
        self.pending_agent_call = None
        self.active_agent_call_name = None
        self.weather_location = WEATHER_LOCATION
        self.awaiting_mood_response = False
        self.awaiting_help_response = False
        self.youtube_opened = False
        self.active_workspace_module = None
        self.awaiting_workspace_item = False
        self.workspace_voice_draft = ""
        self.last_activity = time.monotonic()
        self.ignore_speech_until = 0.0
        self.is_speaking = False
        self.worker = threading.Thread(target=self._command_worker, daemon=True)
        self.worker.start()
        self.listener = None

    def set_microphone_muted(self, muted):
        self.microphone_muted = bool(muted)

    def _command_worker(self):
        engine = None
        com_initialized = False
        try:
            if pythoncom is not None:
                pythoncom.CoInitialize()
                com_initialized = True
            engine = self._initialize_tts_engine()
        except Exception as exc:
            self.emit(("error", f"Text-to-speech could not start: {exc}"))
            self._log_tts_error("initialization", exc)

        while not self.stop_event.is_set():
            try:
                query, finished = self.commands.get(timeout=0.25)
            except queue.Empty:
                continue
            try:
                self._handle_query(query, engine)
            except Exception as exc:
                self.emit(("error", f"I couldn't complete that request: {exc}"))
            finally:
                if finished:
                    finished.set()
        if com_initialized:
            pythoncom.CoUninitialize()

    def _initialize_tts_engine(self):
        engine = pyttsx3.init("sapi5")
        voices = engine.getProperty("voices")
        if voices:
            preferred = next(
                (voice for voice in voices
                 if any(name in voice.name.lower() for name in ("zira", "david", "mark"))),
                voices[0])
            engine.setProperty("voice", preferred.id)
        engine.setProperty("rate", 175)
        engine.setProperty("volume", 1.0)
        return engine

    def _log_tts_error(self, stage, exc):
        try:
            log_path = Path(__file__).with_name("jarvis_tts.log")
            with log_path.open("a", encoding="utf-8") as log:
                log.write(f"{datetime.now().isoformat(timespec='seconds')} | {stage} | {exc}\n")
        except OSError:
            pass

    def _speak(self, engine, text):
        self.emit(("state", "speaking"))
        text = self._address_sir(text)
        self.is_speaking = True
        try:
            if engine is None:
                engine = self._initialize_tts_engine()
            try:
                engine.say(text)
                engine.runAndWait()
            except Exception as exc:
                self._log_tts_error("sapi playback", exc)
                engine = self._initialize_tts_engine()
                engine.say(text)
                engine.runAndWait()
        except Exception as exc:
            self._log_tts_error("fallback playback", exc)
            self.emit(("error", f"Speech output error: {exc}"))
        # Ignore speech captured from the speakers while Jarvis was talking.
        self.is_speaking = False
        self.ignore_speech_until = time.monotonic() + 1.5

    def _respond(self, text):
        self.emit(("message", "jarvis", self._address_sir(text)))

    @staticmethod
    def _address_sir(text):
        if re.search(r"\b(sir|boss)\b", text, flags=re.IGNORECASE):
            return text
        return text.rstrip(" .!?ә") + ", Sir."

    def _route_camera_toggle(self, normalized, enabled, engine):
        if re.search(r"\bmeeting\s+(?:camera|video)\b", normalized):
            self.emit(("ui", "meeting_camera", enabled))
            response = (
                "Meeting camera on kar diya, Boss." if enabled
                else "Meeting camera off kar diya, Boss.")
        elif getattr(self, "active_agent_call_name", None):
            self.emit((
                "ui", "set_agent_call_mode",
                "video" if enabled else "audio"))
            response = (
                "Call camera on kar diya, Boss." if enabled
                else "Call camera off kar diya, Boss.")
        else:
            self.emit(("ui", "dashboard_camera", enabled))
            response = (
                "Dashboard camera on kar diya, Boss." if enabled
                else "Dashboard camera off kar diya, Boss.")
        self._say_response(response, engine)

    def _handle_query(self, query, engine):
        self.emit(("state", "thinking"))
        normalized = query.lower().strip()
        normalized = re.sub(
            r"^(?:(?:hey|hi|ok|okay|hello)\s*)?(?:jarvis|jervis|jaris|jarves|jarvice)\b[\s,:-]*",
            "", normalized)
        # Speech recognition sometimes transposes the last letters in "camera".
        normalized = normalized.replace("camrea", "camera").replace("camra", "camera")
        normalized = normalized.replace("memeber", "member")
        normalized = re.sub(r"\bonn\b", "on", normalized)
        normalized = normalized.replace("camera of", "camera off")
        normalized = normalized.replace("camera offf", "camera off")
        normalized = normalized.replace("cammera", "camera")
        normalized = normalized.replace("kamera", "camera")
        if normalized in ("jago", "jarvis jago", "wake up", "jag jao"):
            self._say_response("Hey Boss, how can I help you?", engine)
            return
        if re.search(r"\b(?:camera|camera)\s+(?:zoom|bada|full|fullscreen|maximize)\b",
                     normalized) or normalized in ("camera zoom", "zoom camera"):
            self.emit(("ui", "camera_zoom"))
            self._say_response("Camera band karke Hologram area mein photo zoom kar raha hoon, Boss.", engine)
            return
        if re.search(r"\b(?:stop|pause|band)\s+(?:the\s+)?(?:song|music)\b",
                     normalized) or normalized in ("song stop", "music stop", "gaana stop"):
            ctypes.windll.user32.keybd_event(0xB3, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0xB3, 0, 2, 0)
            self._say_response("Song stop kar diya, Boss.", engine)
            return
        if re.search(r"\b(?:close|band)\s+(?:the\s+)?(?:song|music)|(?:song|music)\s+(?:close|band)\b",
                     normalized):
            ctypes.windll.user32.keybd_event(0xB2, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0xB2, 0, 2, 0)
            ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0x73, 0, 0, 0)
            ctypes.windll.user32.keybd_event(0x73, 0, 2, 0)
            ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
            self._say_response("Song band kar diya, Boss.", engine)
            return
        if re.search(
                r"\b(?:camera|video)\s+(?:on|off|band(?:\s+karo)?|"
                r"chalu(?:\s+karo)?)\b|"
                r"\b(?:turn|switch)\s+(?:(?:the\s+)?camera\s+(?:on|off)|"
                r"(?:on|off)\s+(?:the\s+)?camera)\b|"
                r"\b(?:open|close|start|stop)\s+(?:the\s+)?camera\b",
                normalized):
            camera_on = bool(re.search(
                r"\b(?:on|chalu|open|start)\b", normalized))
            self._route_camera_toggle(normalized, camera_on, engine)
            return
        if re.search(r"\b(?:mute|unmute)\b", normalized) and re.search(
                r"\b(?:mic|microphone)\b", normalized):
            muted = bool(re.search(r"\bmute\b", normalized))
            self.emit(("ui", "meeting_mute", muted))
            self._say_response(
                "Meeting microphone muted, Boss." if muted
                else "Meeting microphone unmuted, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:open|show|launch|display)\s+(?:the\s+)?"
                r"(?:calendar|calender|meeting calendar|meetings and calendar|"
                r"meeting|meetings)",
                normalized):
            self.active_workspace_module = "Meetings & Calendar"
            self.awaiting_workspace_item = False
            self.workspace_voice_draft = ""
            self.emit(("ui", "open_workspace", "Meetings & Calendar"))
            self._say_response("Opening Meetings and Calendar, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:close|hide|dismiss|exit)\s+(?:the\s+)?"
                r"(?:calendar|calender|meeting calendar|meetings and calendar|"
                r"meeting|meetings)",
                normalized):
            self.emit(("ui", "close_workspace", "Meetings & Calendar"))
            self._say_response("Closing Meetings and Calendar, Boss.", engine)
            return
        if normalized == "__unmute__":
            self.set_microphone_muted(False)
            self.emit(("ui", "set_voice_muted", False))
            self._say_response("Microphone unmuted. Main sun raha hoon.", engine)
            return
        if self._matches(normalized, (
                "mute", "mute microphone", "mute mic", "microphone mute",
                "mute voice", "turn off microphone", "turn off mic",
                "jarvis mute", "jarvis mute microphone",
                "jarvis mic band karo", "mic band karo", "microphone band karo")):
            self.set_microphone_muted(True)
            self.emit(("ui", "set_voice_muted", True))
            self._say_response("Microphone muted. Say Hey Jarvis unmute to turn it back on.", engine)
            return
        if self._matches(normalized, (
                "unmute", "unmute microphone", "unmute mic", "microphone unmute",
                "turn on microphone", "turn on mic", "mic on", "microphone on",
                "jarvis unmute", "jarvis unmute microphone",
                "mic chalu karo", "microphone chalu karo")):
            self.set_microphone_muted(False)
            self.emit(("ui", "set_voice_muted", False))
            self._say_response("Microphone unmuted. Main sun raha hoon.", engine)
            return
        if normalized == "__startup_greeting__":
            greeting = (
                "Welcome, Sir. I am Jarvis, your personal assistant. "
                "How can I help?")
            self._respond(greeting)
            self._speak(engine, greeting)
            self.awaiting_mood_response = False
            self.awaiting_help_response = True
            self.emit(("state", "listening"))
            return
        if normalized == "__face_authenticated__":
            response = "Face identity successfully matched, Boss."
            self._respond(response)
            self._speak(engine, response)
            self.emit(("state", "idle"))
            return
        if normalized == "__face_mismatch__":
            response = "Sorry, Boss. Face identity did not match. Please try again."
            self._respond(response)
            self._speak(engine, response)
            self.emit(("state", "idle"))
            return
        if normalized == "__mood_reply__":
            self._say_response("I'm glad to hear that, Boss. How can I help you?", engine)
            return
        if normalized == "__idle_prompt__":
            self._say_response("Boss, how can I help you?", engine)
            self.awaiting_help_response = True
            return
        if normalized == "__wake__":
            hour = datetime.now().hour
            if 5 <= hour < 12:
                greeting = "Good morning"
            elif 12 <= hour < 17:
                greeting = "Good afternoon"
            else:
                greeting = "Good evening"
            response = f"{greeting}, Sir. I am Jarvis. How can I help you?"
            self._respond(response)
            self._speak(engine, response)
            self.emit(("state", "idle"))
            return

        command_router = getattr(self, "command_router", None)
        if command_router:
            intent = command_router.resolve(normalized)
            if intent:
                service = getattr(self, "voice_command_service", None)
                if intent.action == "stop_listening" and service:
                    service.stop_listening()
                elif intent.action == "start_listening" and service:
                    service.start_listening()
                else:
                    self.emit(("ui", "window_action", intent.action, intent.target))
                self._say_response(intent.response or "Done.", engine)
                return

        # Voice navigation for each JARVIS workspace. "Task Manager" is
        # deliberately excluded here so it continues to open Windows Task Manager.
        workspace_commands = (
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:task|tasks|task management)", "Task Management"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:project|projects|project tracking)", "Project Tracking"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:performance|analytics|performance analytics)", "Performance Analytics"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:calendar|callender|meeting|meetings|meetings and calendar)", "Meetings & Calendar"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:notification|notifications|alert|alerts)", "Alerts & Notifications"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:tool|tools|skills|tools and skills)", "Tools & Skills"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?(?:timesheet|time sheet)", "Timesheet"),
            (r"(?:open|show|launch|display)\s+(?:the\s+)?profile", "Profile"),
        )
        for pattern, module in workspace_commands:
            if re.fullmatch(r"(?:please\s+)?" + pattern, normalized):
                self.active_workspace_module = module
                self.awaiting_workspace_item = False
                self.workspace_voice_draft = ""
                self.emit(("ui", "open_workspace", module))
                self._say_response(f"Opening {module}, Boss.", engine)
                return

        if re.fullmatch(
                r"(?:please\s+)?(?:view|show|open)\s+(?:the\s+)?"
                r"(?:meeting|meeting details|project review|team standup meeting)",
                normalized) or normalized in (
                    "view", "meeting details", "show meeting details",
                    "open meeting details", "view meeting"):
            meeting_title = "Team Standup Meeting"
            if "project review" in normalized:
                meeting_title = "Project Review"
            elif "client discussion" in normalized:
                meeting_title = "Client Discussion"
            elif "sprint planning" in normalized:
                meeting_title = "Sprint Planning"
            self.emit(("ui", "open_meeting_details", meeting_title))
            self._say_response(f"Opening {meeting_title} details, Boss.", engine)
            return

        if re.fullmatch(
                r"(?:please\s+)?(?:close|hide|exit)\s+(?:the\s+)?"
                r"(?:meeting details|meeting detail window|meeting window)",
                normalized):
            self.emit(("ui", "close_meeting_details"))
            self._say_response("Meeting details window band kar di, Boss.", engine)
            return

        if re.fullmatch(
                r"(?:please\s+)?(?:join|start|open)\s+(?:the\s+)?meeting",
                normalized):
            self.emit(("ui", "join_meeting"))
            self._say_response("Joining the meeting in Microsoft Teams, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:cancel|leave|end|close)\s+(?:the\s+)?meeting",
                normalized):
            self.emit(("ui", "cancel_meeting"))
            self._say_response("Meeting cancelled, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:mute|mic mute|microphone mute|mute microphone)",
                normalized):
            self.emit(("ui", "meeting_mute", True))
            self._say_response("Meeting microphone muted, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:unmute|mic unmute|microphone unmute|unmute microphone)",
                normalized):
            self.emit(("ui", "meeting_mute", False))
            self._say_response("Meeting microphone unmuted, Boss.", engine)
            return
        if re.fullmatch(
                r"(?:please\s+)?(?:turn\s+(?:on|off)\s+(?:the\s+)?camera|camera\s+(?:on|off)|"
                r"camera\s+(?:chalu|band)\s*(?:karo)?|open camera|close camera)",
                normalized):
            camera_on = not re.search(r"\b(off|band|close)\b", normalized)
            self.emit(("ui", "meeting_camera", camera_on))
            self._say_response(
                "Meeting camera on kar diya, Boss." if camera_on
                else "Meeting camera off kar diya, Boss.", engine)
            return

        if re.fullmatch(
                r"(?:please\s+)?(?:copy|copy the)\s+(?:meeting\s+)?(?:link|teams link)",
                normalized):
            self.emit(("ui", "copy_meeting_link"))
            self._say_response("Meeting link copied to clipboard, Boss.", engine)
            return

        if re.fullmatch(
                r"(?:please\s+)?(?:show|go to|open)\s+(?:the\s+)?"
                r"(?:next|previous|privious)\s+(?:month|calendar month)",
                normalized):
            offset = -1 if re.search(r"\b(?:previous|privious)\b", normalized) else 1
            self.emit(("ui", "move_meeting_calendar", offset))
            month_word = "previous" if offset < 0 else "next"
            self._say_response(f"Showing {month_word} month, Boss.", engine)
            return

        if self.awaiting_workspace_item and self.active_workspace_module:
            current = self.active_workspace_module
            module_nouns = {
                "Task Management": ("task", "tasks"),
                "Project Tracking": ("project", "projects"),
                "Performance Analytics": ("performance", "goal", "metric"),
                "Meetings & Calendar": ("meeting", "event", "appointment"),
                "Alerts & Notifications": ("notification", "alert", "reminder"),
                "Tools & Skills": ("tool", "skill"),
                "Timesheet": ("timesheet", "work entry", "time entry"),
                "Profile": ("profile", "profile detail"),
            }
            nouns = "|".join(re.escape(x) for x in module_nouns[current])
            save_match = re.fullmatch(
                rf"(?:please\s+)?save(?:\s+(?:my\s+)?(?:task|tasks|{nouns}))?", normalized)
            if save_match:
                if not self.workspace_voice_draft.strip():
                    self._say_response("Please fill the task. The input is empty.", engine)
                    return
                self.emit(("ui", "save_workspace_item", current, self.workspace_voice_draft.strip()))
                self.workspace_voice_draft = ""
                self.awaiting_workspace_item = False
                self._say_response(f"Saved successfully in {current}, Boss.", engine)
                return
            if normalized in {"cancel", "cancel entry", "discard", "discard entry"}:
                self.workspace_voice_draft = ""
                self.awaiting_workspace_item = False
                self._say_response("Entry cancelled, Boss.", engine)
                return
            if normalized in {"clear", "clear input", "clear form", "clear task", "clear entry"}:
                self.workspace_voice_draft = ""
                self.emit(("ui", "clear_workspace_form", current))
                self._say_response("Input cleared, Boss. You can dictate a new entry.", engine)
                return
            # The next spoken sentence is treated as the field value, not as a
            # general assistant command, until the user says Save.
            self.workspace_voice_draft = query.strip()
            self.emit(("ui", "workspace_draft", current, self.workspace_voice_draft))
            self._say_response("I have filled the input. Say Save Task to save it, Boss.", engine)
            return

        add_item = re.fullmatch(
            r"(?:please\s+)?add\s+(?:a\s+|new\s+|new\s+a\s+)?"
            r"(?:task|tasks|project|projects|meeting|event|notification|alert|tool|skill|timesheet|work entry|profile detail)",
            normalized)
        if add_item and self.active_workspace_module:
            self.awaiting_workspace_item = True
            self.workspace_voice_draft = ""
            self.emit(("ui", "open_workspace", self.active_workspace_module))
            self._say_response("Please tell me what you want to add. I will fill the input. Then say Save Task.", engine)
            return
        if self.active_workspace_module and normalized in {
                "mark done", "mark complete", "complete task", "complete project",
                "mark last item done", "mark last task done", "mark last project done"}:
            self.emit(("ui", "complete_workspace_item", self.active_workspace_module))
            self._say_response("I have marked the latest item as done, Boss.", engine)
            return
        if self.active_workspace_module and normalized in {
                "delete last item", "delete last task", "delete last project",
                "delete item", "delete task", "delete entry"}:
            self.emit(("ui", "delete_workspace_item", self.active_workspace_module))
            self._say_response("I have deleted the latest item, Boss.", engine)
            return
        workspace_close = re.fullmatch(
            r"(?:please\s+)?(?:close|hide|dismiss)\s+(?:the\s+)?"
            r"(?:task|tasks|task management|project|projects|project tracking|performance|analytics|performance analytics|calendar|callender|meetings & calendar|"
            r"meeting|meetings|notification|notifications|alert|alerts|tools|skills|"
            r"timesheet|time sheet|profile)", normalized)
        if workspace_close:
            close_nouns = {
                "task": "Task Management", "tasks": "Task Management",
                "task management": "Task Management",
                "project": "Project Tracking", "projects": "Project Tracking",
                "project tracking": "Project Tracking",
                "performance": "Performance Analytics",
                "analytics": "Performance Analytics",
                "performance analytics": "Performance Analytics",
                "calendar": "Meetings & Calendar",
                "callender": "Meetings & Calendar",
                "meeting": "Meetings & Calendar",
                "meetings": "Meetings & Calendar",
                "meetings and calendar": "Meetings & Calendar",
                "notification": "Alerts & Notifications",
                "notifications": "Alerts & Notifications",
                "alert": "Alerts & Notifications",
                "alerts": "Alerts & Notifications",
                "tool": "Tools & Skills", "tools": "Tools & Skills",
                "skills": "Tools & Skills", "tools and skills": "Tools & Skills",
                "timesheet": "Timesheet", "time sheet": "Timesheet",
                "profile": "Profile",
            }
            close_target = re.sub(
                r"^(?:please\s+)?(?:close|hide|dismiss)\s+(?:the\s+)?",
                "", normalized).strip()
            module = close_nouns.get(close_target)
            if not module:
                module = getattr(self, "active_workspace_module", None)
            if not module:
                return
            self.emit(("ui", "close_workspace", module))
            self._say_response(f"Closing {module}, Boss.", engine)
            return
        task_open = re.fullmatch(r"(?:please\s+)?(?:open|show|display|launch)\s+(?:the\s+)?tasks?", normalized)
        task_close = re.fullmatch(
            r"(?:please\s+)?(?:close|hide|dismiss)\s+(?:the\s+)?"
            r"(?:tasks?|task\s+management)", normalized)
        if task_close:
            self.emit(("ui", "close_task_window"))
            self._say_response("Task window band kar di, Boss.", engine)
            return
        if task_open:
            self.active_workspace_module = "Task Management"
            self.emit(("ui", "open_workspace", "Task Management"))
            self._say_response("Opening your JARVIS Task window, Boss.", engine)
            return

        tracker_open = re.search(
            r"\b(?:open|show|display|launch)\s+(?:the\s+)?(?:agent|agents|agent tracker|agent window)\b",
            normalized)
        tracker_close = re.search(
            r"\b(?:close|hide|dismiss)\s+(?:the\s+)?(?:agent|agents|agent tracker|agent window)\b|"
            r"\b(?:agent|agents)(?:\s+window)?\s+(?:close|hide)\b",
            normalized)
        if tracker_close:
            self.emit(("ui", "close_agent_tracker"))
            self._say_response("Agent window band kar di, Boss.", engine)
            return
        if tracker_open:
            self.emit(("ui", "agent_tracker"))
            self._say_response("Opening the agent and employee call dashboard, Boss.", engine)
            return

        command_text = re.sub(r"[.!?,;:]+", " ", normalized)
        command_text = re.sub(r"\s+", " ", command_text).strip()
        employee_name = None
        if command_text in {"end all calls", "hang up all calls", "stop all calls"}:
            employee_name = "all"
        elif command_text in {"call end", "end call window", "close call", "close call window"}:
            employee_name = "active"
        else:
            end_call = re.match(
                r"^(?:end|stop|hang up|disconnect)\s+(?:the\s+)?call"
                r"(?:\s+(?:(?:with|for)\s+)?(.+))?$",
                command_text)
            if end_call:
                employee_name = (end_call.group(1) or "active").strip()
        if employee_name:
            self.emit(("ui", "end_agent_call", employee_name))
            target = "all demo calls" if employee_name == "all" else f"the demo call with {employee_name}"
            if employee_name == "active" and self.active_agent_call_name:
                target = f"the demo call with {self.active_agent_call_name}"
            if employee_name in {"active", "all"} or employee_name.casefold() == (self.active_agent_call_name or "").casefold():
                self.active_agent_call_name = None
            self._say_response(f"Ending {target}, Boss.", engine)
            return

        if self.active_agent_call_name and self._matches(normalized, (
                "turn camera on", "camera on", "video on", "turn on camera")):
            self.emit(("ui", "set_agent_call_mode", "video"))
            self._say_response("Call camera on kar diya, Boss.", engine)
            return
        if self.active_agent_call_name and self._matches(normalized, (
                "turn camera off", "camera off", "video off", "turn off camera")):
            self.emit(("ui", "set_agent_call_mode", "audio"))
            self._say_response("Camera off kar diya. Audio call jaari hai, Boss.", engine)
            return

        requested_mode = re.fullmatch(
            r"(?:(?:start|make)\s+)?(?:call\s+)?(?:(?:with|on)\s+)?"
            r"(audio|video)(?:\s+call)?",
            command_text)
        if requested_mode and self.pending_agent_call:
            employee_name = self.pending_agent_call
            mode = requested_mode.group(1)
            self.pending_agent_call = None
            self.emit(("ui", "start_agent_call", employee_name, mode))
            self._say_response(f"Starting a demo {mode} call with {employee_name}, Boss.", engine)
            return
        if requested_mode:
            mode = requested_mode.group(1)
            self.emit(("ui", "set_agent_call_mode", mode))
            self._say_response(f"Call mode {mode} par set kar diya, Boss.", engine)
            return

        call_command = re.match(
            r"^(?:(?:start|make|place)\s+)?(?:(audio|video)\s+call\s+(?:to|with)\s+|"
            r"(?:call|dial)\s+(?:me\s+)?)(.+?)(?:\s+(?:(?:with|on|using)\s+)?(audio|video)(?:\s+call)?)?$",
            command_text)
        if call_command:
            mode = (call_command.group(1) or call_command.group(3) or "audio").lower()
            employee_name = call_command.group(2).strip()
            employee_name = re.sub(r"\s+(?:please|now)$", "", employee_name).strip()
            if employee_name and employee_name not in {"the", "a", "someone"}:
                explicit_mode = call_command.group(1) or call_command.group(3)
                self.pending_agent_call = employee_name
                self.emit(("ui", "prepare_agent_call", employee_name))
                if explicit_mode:
                    self._say_response(
                        f"{employee_name} selected. Agents window open hai. Say Call {mode.title()}.",
                        engine)
                else:
                    self._say_response(
                        f"{employee_name} selected. Agents window open hai. Say Call Audio or Call Video.",
                        engine)
                return
        if self._matches(normalized, ("display new member", "display member",
                                      "show member", "member list",
                                      "members photo", "member photo",
                                      "show new members", "show me new members",
                                      "show me any new member", "show any new member",
                                      "show me new member", "show new member photos",
                                      "new member dikhao", "show recent camera photos")):
            self.emit(("ui", "member_gallery"))
            self._say_response("Opening the recent photos saved from Windows Camera, Boss.", engine)
            return
        if self._matches(normalized, (
                "camera full", "camera full screen", "open camera full",
                "camera fullscreen", "camera ai core", "camera ai core cover",
                "camera jarvis core", "camera bada karo", "camera maximum",
                "camera hologram maximum", "camera hologram full",
                "camera screen", "camera screen hologram",
                "camera view screen", "camera view", "camera full scree",
                "camera full screen please", "camera maximum",
                "camera maimum", "camera maximam")):
            self.emit(("ui", "camera_fullscreen"))
            self._say_response("Camera Hologram area cover kar raha hoon, Boss.", engine)
            return
        if self._matches(normalized, (
                "camera minimize", "minimize camera", "camera chhota karo",
                "camera wapas", "close camera fullscreen",
                "close camera full", "camera hide", "hide camera",
                "camera minimum", "camera hologram minimum",
                "camera hologram minimize", "minimize fullscreen",
                "minimize camera", "minimize fullscreen camera",
                "minimize full screen", "camera minimim")):
            self.emit(("ui", "camera_minimize"))
            self._say_response("Camera Hologram se hide hokar sidebar mein wapas aa gayi, Boss.", engine)
            return
        if self._matches(normalized, ("close member photo", "close member photos",
                                      "close members photo", "close members photos",
                                      "close new member photo", "close new members photo",
                                      "photo close", "close photo", "hide member photo",
                                      "hide member photos")):
            self.emit(("ui", "close_member_gallery"))
            self._say_response("Member photo gallery band kar di, Boss.", engine)
            return
        if self._matches(normalized, ("restart jarvis", "restart jervis", "jarvis restart")):
            self.emit(("ui", "restart_jarvis"))
            self._say_response("Jarvis restart ho raha hai, Boss.", engine)
            return
        if self._matches(normalized, ("jarvis shutdown", "shutdown jarvis",
                                      "close jarvis", "exit jarvis", "quit jarvis")):
            self.emit(("ui", "exit_jarvis"))
            self._say_response("Jarvis band ho raha hai, Boss. Dobara kholne ke liye app icon chalaayein.", engine)
            return
        if self._matches(normalized, ("jarvis camera on", "camera on", "open camera",
                                      "start camera", "camera kholo", "open windows camera")):
            self._route_camera_toggle(normalized, True, engine)
            return
        if self._matches(normalized, (
                "stop camera", "camera off", "off camera", "off the camera",
                "turn camera off", "turn off camera", "turn off the camera",
                "switch camera off", "switch off camera", "switch off the camera",
                "please off the camera", "please turn camera off", "please turn off camera",
                "please of the camera", "please of camera",
                "please turn off the camera", "please switch camera off",
                "please switch off camera", "please switch off the camera",
                "can you please off the camera", "can you please switch off the camera",
                "can you please of the camera", "can you please of camera",
                "can you please turn off camera", "can you please turn off the camera",
                "can you switch off camera", "can you switch off the camera",
                "please can you switch off the camera", "please can you turn off the camera",
                "jarvis camera off", "jarvis please off the camera",
                "jarvis please of the camera", "jarvis please of camera",
                "jarvis please off camera", "jarvis please turn off the camera",
                "jarvis please switch off the camera",
                "camera band karo", "camera band kro", "camera band kar do")):
            self._route_camera_toggle(normalized, False, engine)
            return
        if any(term in normalized for term in ("exit", "quit", "goodbye", "stop listening")):
            response = "Main yahin hoon, Sir. Jab zaroorat ho, Hey Jarvis kahiye."
            self._say_response(response, engine)
            return

        if self._matches(normalized, ("cancel shutdown", "shutdown cancel", "band karo shutdown")):
            subprocess.run(["shutdown", "/a"], check=False, capture_output=True)
            self._say_response("Shutdown cancel kar diya, Sir.", engine)
            return
        if self._matches(normalized, ("minimize jarvis", "jarvis minimize", "minimise jarvis", "jarvis minimise", "jarvis chhota karo")):
            self.emit(("ui", "minimize"))
            self._say_response("Jarvis mini mode mein hai, Sir. Hey Jarvis bolkar commands dete rahiye.", engine)
            return
        if self._matches(normalized, ("show jarvis", "open jarvis window", "restore jarvis", "jarvis wapas kholo")):
            self.emit(("ui", "restore"))
            self._say_response("Jarvis window khol raha hoon, Sir.", engine)
            return
        if self._matches(normalized, ("maximize jarvis", "maximise jarvis", "jarvis maximize", "jarvis maximise", "jarvis full screen", "jarvis bada karo")):
            self.emit(("ui", "maximize"))
            self._say_response("Jarvis dashboard maximize kar raha hoon, Sir.", engine)
            return
        if self._matches(normalized, ("confirm shutdown", "shutdown confirm", "haan shutdown")):
            subprocess.Popen(["shutdown", "/s", "/t", "30"])
            self._say_response("System 30 seconds mein shutdown hoga. Cancel karne ke liye Jarvis, cancel shutdown kahiye.", engine)
            return

        if self._matches(normalized, ("lock system", "lock my system", "system lock", "computer lock", "lock screen", "window lock", "system ko lock")):
            self._say_response("System lock kar raha hoon, Sir.", engine)
            if os.name == "nt":
                ctypes.windll.user32.LockWorkStation()
            return
        if self._matches(normalized, ("shutdown", "system off", "turn off my system", "computer off", "system band")):
            self._say_response("Shutdown ke liye confirm shutdown kahiye. Cancel karne ke liye cancel shutdown kahiye.", engine)
            return
        exact_volume = re.search(
            r"\b(?:set\s+)?(?:volume|sound|awaz)\s*(?:to\s*)?"
            r"(?:at\s*)?(100|[1-9][0-9]?|0)\s*(?:percent|per cent|%)?",
            normalized)
        if exact_volume:
            percent = int(exact_volume.group(1))
            self._set_volume_percent(percent)
            self._say_response(f"Volume {percent} percent set kar diya, Boss.", engine)
            return
        if self._matches(normalized, ("volume up", "increase volume", "volume increase", "volume badhao", "awaz badhao", "sound up")):
            self._change_volume(1)
            self._say_response("Volume badha diya, Sir.", engine)
            return
        if self._matches(normalized, ("volume down", "decrease volume", "volume decrease", "volume kam", "awaz kam", "sound down")):
            self._change_volume(-1)
            self._say_response("Volume kam kar diya, Sir.", engine)
            return

        if self._matches(normalized, ("search documents", "search my documents", "search for documents", "find document", "document search", "mere documents mein search", "documents file search")):
            term = re.sub(r"\b(search|find|my|documents?|files?|mere|mein|karo|please|in)\b", " ", normalized).strip()
            self._search_documents(term, engine)
            return

        name_match = re.search(r"\bmy name is\s+([a-z][a-z'-]{0,29})", normalized)
        if name_match:
            self.user_name = name_match.group(1).strip().title()
            response = f"Hello, {self.user_name}. Nice to meet you. I will remember your name during this session."
            self._say_response(response, engine)
            return

        greeting_match = re.search(r"\b(good morning|good afternoon|good evening)\b", normalized)
        if greeting_match:
            greeting = greeting_match.group(1).title()
            self._respond(f"{greeting}, Sir.")
            self._speak(engine, f"{greeting}, Sir.")
            time.sleep(1.2)
            self._speak(engine, "How are you, Sir?")
            self.emit(("state", "idle"))
            return

        if self._matches(normalized, ("i am fine", "i'm fine", "im fine", "i am good",
                                      "i'm good", "im good", "i am great", "i'm great",
                                      "i am doing well", "i'm doing well", "fine today",
                                      "main theek hun", "mein theek hun")):
            self._say_response("I am glad to hear that, Sir. How can I help you?", engine)
            return

        if (re.search(r"\b(?:search|find)\b", normalized)
                and re.search(r"\b(?:song|music|gaana)\b", normalized)
                and re.search(r"\b(?:pc|computer|my)\b", normalized)):
            query = re.sub(
                r"^(?:please\s+)?(?:jarvis\s+)?(?:search|find)\s+(?:for\s+)?",
                "", normalized).strip()
            query = re.sub(
                r"\b(?:song|music|gaana)\b", "", query).strip()
            query = re.sub(
                r"\b(?:in|on|from)\s+(?:my\s+)?(?:pc|computer)\b",
                "", query).strip()
            query = re.sub(r"\b(?:my\s+)?(?:pc|computer)\b", "", query).strip()
            query = re.sub(r"\s+", " ", query).strip()
            response = self._search_local_song(query)
            self._say_response(response, engine)
            return

        if re.search(r"\b(?:play|paly|start)\s+(?:a\s+|the\s+|any\s+)?(?:new\s+)?(?:song|music)\b",
                     normalized) or re.fullmatch(
                     r"(?:please\s+)?(?:play|paly)\s+.+",
                     normalized):
            if not getattr(self, "youtube_opened", False):
                self._say_response(
                    "Please open YouTube first. Then say Play a song or Play Song Name.",
                    engine)
                return
            if re.search(r"\b(?:new\s+song|new\s+music|latest\s+song|trending\s+song)\b",
                         normalized):
                query = "latest trending new songs"
            else:
                query = re.sub(
                    r"^(?:please\s+)?(?:play|paly)\s+(?:a\s+|the\s+)?",
                    "", normalized).strip()
                if not query:
                    query = "latest trending new songs"
            response = self._play_youtube_query(query)
            self._say_response(response, engine)
            return

        desktop_action = self._parse_desktop_action(normalized)
        if desktop_action:
            action, app = desktop_action
            response = self._open_target(app) if action == "open" else self._close_target(app)
            failed = response.lower().startswith(("i couldn't", "i don't know"))
            status = "failed" if failed else ("open" if action == "open" else "closed")
            display_name = {
                "taskmanager": "Task Manager", "cdrive": "C Drive", "thispc": "This PC",
                "controlpanel": "Control Panel", "devicemanager": "Device Manager",
                "vscode": "Visual Studio Code", "visualstudio": "Visual Studio",
                "sqlserver": "SQL Server Management Studio",
            }.get(app, app.title())
            self.emit(("command_status", display_name, status, response))
            self._say_response(response, engine)
            return

        if "wikipedia" in normalized:
            topic = normalized.replace("wikipedia", "", 1).strip()
            if wikipedia is None:
                response = "Wikipedia support is not installed. Install the wikipedia package to use it."
            elif not topic:
                response = "Please say the topic you want me to search on Wikipedia."
            else:
                self.emit(("state", "thinking"))
                try:
                    result = wikipedia.summary(topic, sentences=2, auto_suggest=True)
                    response = f"According to Wikipedia: {result}"
                except Exception:
                    response = "Sorry, I couldn't find a matching Wikipedia result."
            self._say_response(response, engine)
            return

        if "weather" in normalized or "mausam" in normalized:
            city_match = re.search(r"\b(?:in|for|at)\s+([a-z][a-z .'-]{1,50})\s*$", normalized)
            if city_match:
                self.weather_location = city_match.group(1).strip().title()
            elif not self.weather_location:
                self.weather_location = self._network_location()
            if self.weather_location:
                response = self._weather_summary(self.weather_location)
            else:
                response = "I couldn't determine your city from the network, Boss. Please say a city for the weather report."
            self._say_response(response, engine)
            return

        date_terms = ("date", "today", "day is it", "tareekh", "tarikh",
                      "kaunsi date", "aaj ka din", "aaj ki date")
        wants_date = any(term in normalized for term in date_terms)
        wants_time = "time" in normalized or "samay" in normalized
        if wants_date and wants_time:
            response = datetime.now().strftime(
                "Aaj %A, %d %B %Y hai aur abhi %I:%M %p hue hain.")
        elif wants_time:
            response = datetime.now().strftime("Abhi %I:%M %p hue hain.")
        elif wants_date:
            response = datetime.now().strftime("Aaj %A, %d %B %Y hai.")
        elif self._matches(normalized, ("system status", "system information", "about my system",
                                       "my system", "my computer", "system ke bare",
                                       "system ke baare", "computer ke bare", "computer ke baare",
                                       "mere system", "mera system", "system batao", "system btao")):
            response = self._system_summary()
        elif self._matches(normalized, ("wmi info", "wmi properties", "hardware details",
                                        "computer details", "pc details", "show hardware")):
            response = self._wmi_summary()
        elif any(word in normalized for word in ("hello", "hi", "hey")):
            greeting = f"Hello again, {self.user_name}." if self.user_name else "Hello."
            response = f"{greeting} I am online and listening. You can ask me a question or tell me your name."
        else:
            response = ("I didn't recognize that command yet, Boss. Try asking for the time, "
                        "system information, or say an app name with open or close.")
        self._say_response(response, engine)

    @staticmethod
    def _extract_wake_command(query):
        text = query.strip().lower()
        text = re.sub(r"[.!?,;:]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        if text in ("jarvis jago", "jago jarvis", "jarvis jag jao"):
            return "jago"
        # Speech recognition can spell the name phonetically in Hindi-English.
        wake_names = r"(?:jarvis|jervis|jaris|jarves|jarvice)"
        match = re.match(
            rf"^(?:(?:hey|hi|ok|okay|hello)\s*)?{wake_names}\b\s*(.*)$", text)
        if match:
            return match.group(1).strip()
        if text in {"hello", "hey", "hi jarvis", "hello jarvis"}:
            return ""
        return None

    def _get_volume_controller(self):
        if os.name != "nt":
            return None
        try:
            from pycaw.pycaw import AudioUtilities
            devices = AudioUtilities.GetSpeakers()
            return devices.EndpointVolume
        except Exception as exc:
            self.emit(("error", f"Volume control unavailable: {exc}"))
            return None

    def _set_volume_percent(self, percent):
        percent = max(0, min(100, int(percent)))
        controller = self._get_volume_controller()
        if controller is not None:
            controller.SetMasterVolumeLevelScalar(percent / 100.0, None)
            controller.SetMute(0, None)
        self.emit(("ui", "volume_popup", percent))
        return percent

    def _change_volume(self, direction):
        if os.name != "nt":
            return
        controller = self._get_volume_controller()
        if controller is None:
            return
        current = int(round(controller.GetMasterVolumeLevelScalar() * 100))
        return self._set_volume_percent(current + (5 if direction > 0 else -5))

    def _search_local_song(self, query):
        audio_extensions = {".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg", ".wma"}
        home = Path.home()
        roots = [
            home / "Music",
            home / "Downloads",
            home / "Desktop",
            home / "Documents",
            Path(__file__).resolve().parent / "assets",
        ]
        for drive in ("C:\\", "D:\\", "E:\\"):
            drive_path = Path(drive)
            if drive_path.exists():
                for name in ("Music", "Songs", "Audio", "Downloads"):
                    candidate = drive_path / name
                    if candidate.exists():
                        roots.append(candidate)

        matches = []
        checked = 0
        normalized_query = " ".join(query.casefold().split())
        for root in dict.fromkeys(roots):
            if not root.exists():
                continue
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [
                    name for name in dirnames
                    if name.casefold() not in {
                        "node_modules", "__pycache__", "program files",
                        "program files (x86)", "windows", ".git", "cache",
                    }]
                for filename in filenames:
                    checked += 1
                    if checked > 20000:
                        break
                    suffix = Path(filename).suffix.casefold()
                    if suffix not in audio_extensions:
                        continue
                    full_path = Path(dirpath) / filename
                    stem = full_path.stem.casefold()
                    if not normalized_query or normalized_query in stem:
                        matches.append(full_path)
                if checked > 20000:
                    break

        if not matches:
            return "No audio song found on the PC."
        if normalized_query:
            matches.sort(key=lambda path: (
                0 if normalized_query in path.stem.casefold() else 1,
                -path.stat().st_mtime if path.exists() else 0,
            ))
        else:
            matches.sort(key=lambda path: path.stat().st_mtime if path.exists() else 0,
                         reverse=True)
        selected = matches[0]
        try:
            os.startfile(str(selected))
            return f"Playing local song: {selected.stem}."
        except (AttributeError, OSError):
            return f"I found {selected.stem}, but couldn't open it."

    def _search_documents(self, term, engine):
        if not term:
            self._say_response("Kis naam ki file dhoondhu? Jarvis ke baad file ka naam kahiye.", engine)
            return
        documents = Path.home() / "Documents"
        matches = []
        try:
            for path in documents.rglob("*"):
                if path.is_file() and term.casefold() in path.name.casefold():
                    matches.append(path)
                    if len(matches) >= 20:
                        break
        except OSError:
            pass
        if not matches:
            self._say_response(f"Documents folder mein {term} naam ki file nahi mili.", engine)
            return
        os.startfile(str(matches[0]))
        suffix = f" Aur {len(matches)-1} matching files mili." if len(matches) > 1 else ""
        self._say_response(f"File mil gayi aur khol di: {matches[0].name}.{suffix}", engine)

    def _find_youtube_video(self, query):
        search_url = (
            "https://www.youtube.com/results?"
            + urllib.parse.urlencode({"search_query": query}))
        request = urllib.request.Request(
            search_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"),
                "Accept-Language": "en-US,en;q=0.9",
            })
        with urllib.request.urlopen(request, timeout=10) as response:
            page = response.read().decode("utf-8", errors="replace")
        video_ids = re.findall(r'"?videoId"?\s*:\s*"([A-Za-z0-9_-]{11})"', page)
        if not video_ids:
            video_ids = re.findall(r"/watch\?v=([A-Za-z0-9_-]{11})", page)
        if not video_ids:
            return None
        return video_ids[0]

    def _play_youtube_query(self, query):
        try:
            video_id = self._find_youtube_video(query)
            if not video_id:
                return "I couldn't find a YouTube result for that song."
            webbrowser.open(
                f"https://www.youtube.com/watch?v={video_id}&autoplay=1",
                new=2)
            self.youtube_opened = True
            return f"Playing YouTube result for {query}."
        except (OSError, TimeoutError, urllib.error.URLError, UnicodeDecodeError):
            return "I couldn't search YouTube right now."

    def _parse_desktop_action(self, text):
        close_words = ("close", "quit", "band kar", "band karo", "band kr", "band kro",
                       "band krdo", "band kr do", "band kardo", "band kar do",
                       "bandh kar", "bandh karo", "close it", "close this")
        open_words = ("open", "launch", "start", "kholo", "khol", "chalao")
        is_close = any(word in text for word in close_words)
        is_open = any(word in text for word in open_words)

        app = None
        for phrase, target in self.APP_ALIASES:
            if phrase in text:
                app = target
                break
        if app is None and is_close and any(word in text for word in (
                "it", "this", "isko", "ise", "ye", "app", "window")):
            app = self.last_opened_app
        if app is None:
            return None

        if is_close:
            return "close", app
        if is_open or text.strip() in {phrase for phrase, _target in self.APP_ALIASES}:
            return "open", app
        if app == "gmail" and any(word in text for word in ("check", "inbox", "email")):
            return "open", app
        return None

    def _open_target(self, app):
        try:
            if app in self.WEB_URLS:
                webbrowser.open(self.WEB_URLS[app], new=2)
                if app == "youtube":
                    self.youtube_opened = True
                name = {"gmail": "Gmail", "chatgpt": "ChatGPT", "youtube": "YouTube",
                        "naukri": "Naukri.com", "browser": "Browser"}.get(app, app.title())
                response = f"Boss, {name} open."
            elif app == "notepad":
                response = self._launch_notepad()
            elif app == "vscode":
                response = self._launch_vscode()
            elif app == "visualstudio":
                response = self._launch_visual_studio()
            elif app == "sqlserver":
                response = self._launch_sql_server()
            elif app == "telegram":
                response = self._open_app_link("tg://", "https://web.telegram.org/", "Telegram")
            elif app == "whatsapp":
                response = self._open_app_link("whatsapp://", "https://web.whatsapp.com/", "WhatsApp")
            elif app == "cdrive":
                os.startfile("C:\\")
                response = "Opening the C drive."
            elif app == "thispc":
                subprocess.Popen(["explorer.exe", "shell:MyComputerFolder"], close_fds=True)
                response = "Opening This PC."
            elif app == "settings":
                os.startfile("ms-settings:")
                response = "Opening Windows Settings."
            elif app == "taskmanager":
                subprocess.Popen(["taskmgr.exe"], close_fds=True)
                response = "Opening Task Manager."
            elif app == "controlpanel":
                subprocess.Popen(["control.exe"], close_fds=True)
                response = "Opening Control Panel."
            elif app == "devicemanager":
                subprocess.Popen(["mmc.exe", "devmgmt.msc"], close_fds=True)
                response = "Opening Device Manager."
            else:
                return "I don't have that app in my approved app list."
            if not response.lower().startswith(("i couldn't", "i could not", "i found")):
                spoken_names = {
                    "notepad": "Notepad", "vscode": "Visual Studio Code",
                    "visualstudio": "Visual Studio", "sqlserver": "SQL Server Management Studio",
                    "telegram": "Telegram", "whatsapp": "WhatsApp", "cdrive": "C drive",
                    "thispc": "This PC", "settings": "Settings", "taskmanager": "Task Manager",
                    "controlpanel": "Control Panel", "devicemanager": "Device Manager",
                }
                response = f"Boss, {spoken_names.get(app, app.title())} open."
            if not response.lower().startswith("i couldn't"):
                self.last_opened_app = app
            return response
        except Exception as exc:
            return f"I couldn't open {app}. {exc}"

    @staticmethod
    def _launch_visual_studio():
        roots = [Path(os.environ.get("ProgramFiles", "")) / "Microsoft Visual Studio",
                 Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft Visual Studio"]
        executables = []
        for root in roots:
            if root.is_dir():
                executables.extend(root.glob("*/*/Common7/IDE/devenv.exe"))
        if not executables:
            return "I couldn't find Visual Studio on this computer."
        try:
            subprocess.Popen([str(sorted(executables)[-1])], close_fds=True)
            return "Boss, Visual Studio open."
        except (OSError, subprocess.SubprocessError):
            return "I found Visual Studio but couldn't start it."

    @staticmethod
    def _window_title_tokens(app):
        return {
            "taskmanager": ("task manager",), "settings": ("settings",),
            "controlpanel": ("control panel",), "devicemanager": ("device manager",),
            "cdrive": ("c:\\", "local disk (c:)"), "thispc": ("this pc",),
            "notepad": ("notepad",),
            "vscode": ("visual studio code",),
            "visualstudio": ("microsoft visual studio", "visual studio 2022", "visual studio 2019"),
            "sqlserver": ("sql server management studio", "sql server configuration manager"),
            "gmail": ("gmail",), "youtube": ("youtube",), "google": ("google",),
            "wikipedia": ("wikipedia",), "chatgpt": ("chatgpt", "chatgpt.com"),
            "telegram": ("telegram",), "whatsapp": ("whatsapp",),
            "browser": ("google chrome", "microsoft edge", "mozilla firefox", "brave"),
        }.get(app, ())

    def _close_target(self, app):
        tokens = self._window_title_tokens(app)
        if not tokens:
            return "I don't know how to close that app, Sir."
        try:
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            enum_proc_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            closed_titles = []

            def inspect_window(hwnd, _lparam):
                if not user32.IsWindowVisible(hwnd):
                    return True
                length = user32.GetWindowTextLengthW(hwnd)
                if length <= 0:
                    return True
                title_buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, title_buffer, length + 1)
                title = title_buffer.value
                lower_title = title.lower()
                if app == "visualstudio" and "visual studio code" in lower_title:
                    return True
                matches_app = any(token in lower_title for token in tokens)
                if app == "taskmanager":
                    process_id = ctypes.c_ulong()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
                    process = kernel32.OpenProcess(0x1000, False, process_id.value)
                    if process:
                        image_path = ctypes.create_unicode_buffer(1024)
                        image_size = ctypes.c_ulong(len(image_path))
                        try:
                            if kernel32.QueryFullProcessImageNameW(
                                    process, 0, image_path, ctypes.byref(image_size)):
                                matches_app = Path(image_path.value).name.casefold() == "taskmgr.exe"
                        finally:
                            kernel32.CloseHandle(process)
                if matches_app:
                    # WM_CLOSE lets the app ask before discarding unsaved work.
                    user32.PostMessageW(hwnd, 0x0010, 0, 0)
                    closed_titles.append(title)
                    return False
                return True

            callback = enum_proc_type(inspect_window)
            user32.EnumWindows(callback, 0)
            if closed_titles:
                return f"I asked Windows to close {app}. If it has unsaved work, its save prompt will appear."
            return f"I couldn't find an open {app} window, Sir."
        except Exception as exc:
            return f"I couldn't close {app}. {exc}"

    @staticmethod
    def _matches(text, phrases):
        return any(phrase in text for phrase in phrases)

    def _say_response(self, response, engine):
        response = response.rstrip()
        if ("if you need anything, let me know" not in response.lower()
                and not re.fullmatch(r"Boss, .+ open\.", response)):
            response = f"{response} If you need anything, let me know."
        self._respond(response)
        self._speak(engine, response)
        self.emit(("state", "idle"))

    @staticmethod
    def _launch_notepad():
        try:
            subprocess.Popen(["notepad.exe"], close_fds=True)
            return "Boss, Notepad open."
        except (OSError, subprocess.SubprocessError):
            return "I couldn't find Notepad on this computer."

    @staticmethod
    def _launch_vscode():
        candidates = [
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Microsoft VS Code/Code.exe",
            Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code/Code.exe",
            Path(os.environ.get("ProgramFiles(x86)", "")) / "Microsoft VS Code/Code.exe",
        ]
        executable = next((path for path in candidates if path.is_file()), None)
        if executable is None:
            executable = shutil.which("code.exe")
        try:
            if executable:
                subprocess.Popen([str(executable)], close_fds=True)
                return "Boss, Visual Studio Code open."
            return "I couldn't find Visual Studio Code on this computer."
        except (OSError, subprocess.SubprocessError):
            return "I couldn't start Visual Studio Code."

    @staticmethod
    def _launch_sql_server():
        roots = [Path(os.environ.get("ProgramFiles", "")),
                 Path(os.environ.get("ProgramFiles(x86)", ""))]
        ssms = []
        for root in roots:
            if root.is_dir():
                ssms.extend(root.glob("Microsoft SQL Server Management Studio */Common7/IDE/Ssms.exe"))
                plain = root / "Microsoft SQL Server Management Studio/Common7/IDE/Ssms.exe"
                if plain.is_file():
                    ssms.append(plain)
        path_ssms = shutil.which("Ssms.exe")
        if path_ssms:
            ssms.append(Path(path_ssms))
        if ssms:
            try:
                subprocess.Popen([str(ssms[-1])], close_fds=True)
                return "SQL Server Management Studio is opening."
            except (OSError, subprocess.SubprocessError):
                return "I found SQL Server Management Studio but couldn't start it."

        windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
        config_managers = list((windows / "SysWOW64").glob("SQLServerManager*.msc"))
        if config_managers:
            try:
                os.startfile(str(sorted(config_managers)[-1]))
                return ("SQL Server Management Studio is not installed. "
                        "I opened SQL Server Configuration Manager instead.")
            except (AttributeError, OSError):
                pass
        return ("I couldn't find SQL Server Management Studio or its configuration manager. "
                "Please install SQL Server Management Studio.")

    @staticmethod
    def _open_app_link(protocol, web_url, app_name):
        try:
            os.startfile(protocol)
            return f"Opening {app_name}."
        except (AttributeError, OSError):
            try:
                webbrowser.open(web_url, new=2)
                return f"The {app_name} app was not found, so I opened its web version."
            except Exception:
                return f"I couldn't open {app_name}. Please check its installation or your browser."

    @staticmethod
    def _system_summary():
        data = snapshot()
        return (f"Your {platform.system()} system is running. "
                f"CPU use is {data['cpu']}, memory use is {data['ram']}, "
                f"disk use is {data['disk']}, and battery is {data['battery']}.")

    @staticmethod
    def _weather_summary(city):
        """Fetch current conditions for the configured city from Open-Meteo."""
        try:
            query = urllib.parse.urlencode({"name": city, "count": 1, "language": "en", "format": "json"})
            with urllib.request.urlopen(
                    f"https://geocoding-api.open-meteo.com/v1/search?{query}", timeout=8) as response:
                places = json.loads(response.read().decode("utf-8")).get("results", [])
            if not places:
                return f"I couldn't find weather for {city}, Boss."
            place = places[0]
            params = urllib.parse.urlencode({
                "latitude": place["latitude"], "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
                "timezone": "auto",
            })
            with urllib.request.urlopen(
                    f"https://api.open-meteo.com/v1/forecast?{params}", timeout=8) as response:
                current = json.loads(response.read().decode("utf-8"))["current"]
            conditions = {
                0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy",
                45: "foggy", 48: "foggy", 51: "light drizzle", 53: "drizzle",
                55: "heavy drizzle", 61: "light rain", 63: "rainy", 65: "heavy rain",
                71: "light snow", 73: "snowy", 75: "heavy snow", 80: "rain showers",
                81: "rain showers", 82: "heavy rain showers", 95: "thunderstorms",
                96: "thunderstorms with hail", 99: "thunderstorms with hail",
            }
            description = conditions.get(current["weather_code"], "variable")
            return (f"In {place['name']}, it is {description} and {current['temperature_2m']} degrees "
                    f"Celsius, feels like {current['apparent_temperature']} degrees, Boss.")
        except (OSError, TimeoutError, KeyError, ValueError, urllib.error.URLError):
            return "I couldn't get the current weather right now, Boss."

    @staticmethod
    def _network_location():
        """Estimate this network's city from its public IP address."""
        try:
            request = urllib.request.Request(
                "https://ipapi.co/json/", headers={"User-Agent": "JarvisAssistant/1.0"})
            with urllib.request.urlopen(request, timeout=6) as response:
                location = json.loads(response.read().decode("utf-8"))
            city = location.get("city")
            if city:
                return city
        except (OSError, TimeoutError, ValueError, urllib.error.URLError):
            pass
        return ""

    @staticmethod
    def _wmi_summary():
        """Read a small set of WMI/CIM hardware properties through PowerShell."""
        if os.name != "nt":
            return "WMI properties are available only on Windows."
        script = (
            "$os=Get-CimInstance Win32_OperatingSystem; "
            "$cs=Get-CimInstance Win32_ComputerSystem; "
            "$cpu=Get-CimInstance Win32_Processor | Select-Object -First 1; "
            "@{Computer=$env:COMPUTERNAME; Manufacturer=$cs.Manufacturer; Model=$cs.Model; "
            "OS=$os.Caption; Version=$os.Version; Processor=$cpu.Name; "
            "RAM_GB=[math]::Round($cs.TotalPhysicalMemory/1GB,1)} | ConvertTo-Json -Compress"
        )
        try:
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True, timeout=12, check=True,
            )
            info = json.loads(result.stdout)
            required = ("Computer", "Manufacturer", "Model", "OS", "Version", "Processor", "RAM_GB")
            if any(info.get(key) in (None, "") for key in required):
                raise PermissionError("Windows did not return all requested WMI properties.")
            return (f"Computer {info['Computer']}; {info['Manufacturer']} {info['Model']}; "
                    f"{info['OS']} version {info['Version']}; processor {info['Processor']}; "
                    f"{info['RAM_GB']} gigabytes of RAM.")
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, PermissionError):
            return ("Windows denied access to some WMI properties, so I couldn't read the "
                    "hardware details. Try running Jarvis with a Windows account that has "
                    "permission to query WMI.")

    def submit_text(self, query):
        query = query.strip()
        if query and not self.stop_event.is_set():
            self.last_activity = time.monotonic()
            self.commands.put((query, None))

    def start_listening(self):
        if self.listener and self.listener.is_alive():
            return False
        self.stop_event.clear()
        self.listener = threading.Thread(target=self._listen_loop, daemon=True)
        self.listener.start()
        return True

    def startup_greeting(self):
        """Greet on launch and wait for the user's spoken reply."""
        self.commands.put(("__startup_greeting__", None))

    def announce_face_match(self):
        """Speak the successful face-match message and signal when it finishes."""
        finished = threading.Event()
        self.commands.put(("__face_authenticated__", finished))
        return finished

    def announce_face_mismatch(self):
        """Tell the user when the face profile does not match."""
        self.commands.put(("__face_mismatch__", None))

    def stop_listening(self):
        self.stop_event.set()

    def _listen_loop(self):
        recognizer = sr.Recognizer()
        while not self.stop_event.is_set():
            try:
                self._listen_with_sounddevice(recognizer)
            except sr.RequestError as exc:
                self.emit(("error", f"Speech service unavailable; reconnecting. {exc}"))
            except (OSError, AttributeError) as exc:
                self.emit(("error", f"Microphone unavailable; reconnecting. {exc}"))
            except Exception as exc:
                self.emit(("error", f"Voice input error; reconnecting. {exc}"))
            if not self.stop_event.is_set():
                time.sleep(1.5)
                self.emit(("state", "listening"))
        self.emit(("voice_done",))

    def _listen_with_sounddevice(self, recognizer):
        """Capture speech without PyAudio, using the installed sounddevice backend."""
        devices = sd.query_devices()
        default_input = sd.default.device[0]
        candidates = []
        if isinstance(default_input, int) and default_input >= 0:
            candidates.append(default_input)
        candidates.extend(i for i, device in enumerate(devices)
                          if device["max_input_channels"] > 0 and i not in candidates)
        stream = None
        sample_rate = 0
        failures = []
        for device_index in candidates:
            device = devices[device_index]
            sample_rate = int(device["default_samplerate"])
            block_size = max(1024, sample_rate // 10)
            try:
                stream = sd.InputStream(device=device_index, samplerate=sample_rate,
                                        channels=1, dtype="int16", blocksize=block_size)
                stream.start()
                break
            except Exception as exc:
                failures.append(f"{device['name']}: {exc}")
                if stream is not None:
                    try:
                        stream.close()
                    except Exception:
                        pass
                    stream = None
        if stream is None:
            details = failures[-1] if failures else "No Windows input device is available"
            raise RuntimeError(f"Could not open a microphone. {details}")
        self.emit(("state", "listening"))
        with stream:
            wake_until = 0.0
            # Calibrate the noise floor briefly, then use voice activity detection
            # to finish each utterance after a short pause.
            ambient = []
            for _ in range(4):
                if self.stop_event.is_set():
                    return
                data, _overflow = stream.read(block_size)
                ambient.append(float(np.sqrt(np.mean(np.square(data.astype(np.float32))))))
            threshold = max(320.0, float(np.mean(ambient)) * 2.4)

            while not self.stop_event.is_set():
                now = time.monotonic()
                if now - self.last_activity >= 30:
                    self.last_activity = now
                    self.commands.put(("__idle_prompt__", None))
                self.emit(("state", "listening"))
                chunks = []
                speaking = False
                quiet_blocks = 0
                silence_limit = 8
                max_blocks = int(sample_rate / block_size * 10)
                heard_jarvis = False
                for _ in range(max_blocks):
                    if self.stop_event.is_set():
                        return
                    data, _overflow = stream.read(block_size)
                    level = float(np.sqrt(np.mean(np.square(data.astype(np.float32)))))
                    heard_jarvis = heard_jarvis or self.is_speaking
                    if level >= threshold:
                        speaking = True
                        self.last_activity = time.monotonic()
                        quiet_blocks = 0
                        chunks.append(data.tobytes())
                    elif speaking:
                        chunks.append(data.tobytes())
                        quiet_blocks += 1
                        if quiet_blocks >= silence_limit:
                            break
                    if time.monotonic() - self.last_activity >= 30:
                        self.last_activity = time.monotonic()
                        self.commands.put(("__idle_prompt__", None))
                if not speaking or not chunks:
                    continue

                self.emit(("state", "thinking"))
                audio = sr.AudioData(b"".join(chunks), sample_rate, 2)
                try:
                    query = recognizer.recognize_google(audio, language="en-in")
                except sr.UnknownValueError:
                    continue
                except sr.RequestError as exc:
                    self.emit(("error", f"Speech service temporarily unavailable; retrying. {exc}"))
                    time.sleep(1)
                    self.emit(("state", "listening"))
                    continue

                if heard_jarvis or time.monotonic() < self.ignore_speech_until:
                    continue
                self.last_activity = time.monotonic()

                if self.microphone_muted:
                    muted_query = query.lower().strip()
                    if re.search(
                            r"\b(?:unmute|un mute|start listening|resume listening|"
                            r"microphone\s+on|mic\s+on|"
                            r"turn\s+on\s+(?:the\s+)?(?:microphone|mic)|"
                            r"(?:mic|microphone)\s+(?:chalu|chaloo|on))\b",
                            muted_query):
                        self.emit(("message", "you", query))
                        self.set_microphone_muted(False)
                        self.emit(("ui", "set_voice_muted", False))
                        finished = threading.Event()
                        self.commands.put(("__unmute__", finished))
                        while not finished.wait(0.1):
                            if self.stop_event.is_set():
                                return
                    continue

                # Always answer an explicit wake phrase, including when it has
                # an immediate command after it.
                heard_query = query
                wake_greeting = False
                wake_command = self._extract_wake_command(query)
                if wake_command is not None:
                    self.awaiting_mood_response = False
                    self.awaiting_help_response = False
                    query = wake_command
                    wake_greeting = bool(query)
                    if not query:
                        query = "__wake__"
                    wake_until = time.monotonic() + 20
                elif re.match(
                        r"^(?:(?:(?:audio|video)\s+call\s+(?:to|with)\s+)|"
                        r"(?:call|dial)\s+(?:me\s+)?)[a-z][a-z .'-]{1,60}"
                        r"(?:\s+(?:(?:with|on|using)\s+)?(?:audio|video)(?:\s+call)?)?$",
                        query.strip().lower()):
                    # Let explicit employee-call phrases work while the
                    # startup greeting or wake-word window is active.
                    self.awaiting_mood_response = False
                    self.awaiting_help_response = False
                    wake_greeting = False
                    wake_until = time.monotonic() + 20
                elif self.awaiting_mood_response:
                    self.awaiting_mood_response = False
                    wake_until = time.monotonic() + 20
                    if re.search(r"\b(fine|good|great|well|theek|thik)\b", query.lower()):
                        query = "__mood_reply__"
                elif self.awaiting_help_response:
                    self.awaiting_help_response = False
                    wake_until = time.monotonic() + 20
                else:
                    # Stay quiet unless the utterance starts with the wake word.
                    if time.monotonic() <= wake_until:
                        # Keep the conversational window alive for follow-up requests.
                        wake_until = time.monotonic() + 20
                    else:
                        self.emit(("state", "listening"))
                        continue

                self.emit(("message", "you", heard_query))
                finished = threading.Event()
                if wake_greeting:
                    self.commands.put(("__wake__", None))
                self.commands.put((query, finished))
                while not finished.wait(0.1):
                    if self.stop_event.is_set():
                        return

    def close(self):
        self.stop_event.set()
        self.commands.put(("", None))
