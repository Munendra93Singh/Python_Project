"""JARVIS command-center desktop interface. Run with: python jarvis.py"""

# from datetime import datetime
# import os
# from pathlib import Path
# import queue
# import re
# import subprocess
# import sys
# import tempfile
# import threading
# import time
# import tkinter as tk
# import urllib.request
# import zipfile
# from tkinter import ttk
# from PIL import Image, ImageOps, ImageTk

# # Python 3.14 Windows bundles Tcl/Tk scripts in zip files. Tcl itself cannot
# # read those archives as a script directory, so unpack them once into temp.
# _tcl_root = Path(sys.base_prefix) / "tcl"
# _tcl_runtime = Path(tempfile.gettempdir()) / f"jarvis-tcl-{sys.version_info.major}{sys.version_info.minor}"
# for _archive_name, _member, _env_name, _entry in (
#         ("libtcl*.zip", "tcl_library", "TCL_LIBRARY", "init.tcl"),
#         ("libtk*.zip", "tk_library", "TK_LIBRARY", "tk.tcl")):
#     _configured = Path(os.environ.get(_env_name, ""))
#     if _configured.joinpath(_entry).is_file():
#         continue
#     _resource_dir = next((_path for _path in _tcl_root.glob(_archive_name)), None)
#     if _resource_dir is None:
#         _resource_dir = next((_path for _path in _tcl_root.iterdir()
#                               if _path.is_dir() and (_path / _entry).is_file()), None)
#         if _resource_dir is not None:
#             os.environ[_env_name] = str(_resource_dir)
#         continue
#     _destination = _tcl_runtime / _member
#     if not (_destination / _entry).is_file():
#         _tcl_runtime.mkdir(parents=True, exist_ok=True)
#         with zipfile.ZipFile(_resource_dir) as _archive:
#             _archive.extractall(_tcl_runtime)
#     os.environ[_env_name] = str(_destination)

# from assistant import JarvisAssistant
# from avatar import HologramAvatar
# from system_info import snapshot


# BG = "#06101c"
# SIDEBAR = "#071624"
# PANEL = "#0a1a2b"
# PANEL2 = "#0d2234"
# EDGE = "#1a3b50"
# CYAN = "#25d8f2"
# TEXT = "#d8eaf3"
# MUTED = "#7894a8"
# GREEN = "#43dfb7"
# AMBER = "#f5c15a"
# RED = "#ff526b"


from features.windows.camera_windows import CameraWindowsMixin
from features.windows.conversation_windows import ConversationWindowsMixin
from features.windows.performance_windows import PerformanceWindowsMixin
from features.windows.calendar_windows import CalendarWindowsMixin
from features.windows.meeting_windows import MeetingWindowsMixin
from features.windows.project_windows import ProjectWindowsMixin
from features.windows.task_windows import TaskWindowsMixin
from features.windows.agents_windows import AgentsWindowsMixin
from features.windows.workspace_windows import WorkspaceWindowsMixin
from features.windows.mini_windows import MiniWindowsMixin
from features.employee_intelligence.employee_window import EmployeeIntelligenceMixin
from features.employee_intelligence.models import EmployeeIntelligenceError
from features.face_recognition.face_recognition_view import FaceRecognitionView
from features.hd_camera.hd_camera_view import HDCameraView
from features.voice_control import VoiceCommandService
from features.voice_control.voice_control_window import VoiceControlWindow
from features.window_manager import MDIWindowManager
from features.face_recognition.face_auth_window import FaceAuthenticationWindow

#     def __init__(self, root):
#         self.root = root
#         self.root.title("J.A.R.V.I.S. | Command Center")
#         self.root.geometry("1536x900")
#         self.root.minsize(1120, 720)
#         self.root.configure(bg=BG)
#         self.events = queue.Queue()
#         self.state = "listening"
#         self.voice_active = True
#         self.closed = False
#         self.metrics = {}
#         self.member_photo_dir = Path(__file__).parent / "assets" / "member_photos"
#         self.camera_preview_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.jpg"
#         self.camera_status_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.status"
#         self.camera_log_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.log"
#         self.camera_stop_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.stop"
#         self.camera_process = None
#         self.agent_tracker_window = None
#         self.agent_people = [
#             {"name": "Munendra", "department": "IT", "status": "Active"},
#             {"name": "Rahul Sharma", "department": "IT", "status": "Active"},
#             {"name": "Priya Nair", "department": "HR", "status": "Break"},
#             {"name": "Amit Sharma", "department": "Design", "status": "Active"},
#             {"name": "Neha Verma", "department": "IT", "status": "Active"},
#             {"name": "Sneha Reddy", "department": "Operations", "status": "Off"},
#         ]
#         self.active_agent_calls = {}
#         self.employee_filter = "All"
#         self.pending_call_employee = None
#         self.agent_call_windows = {}
#         self.camera_deadline = None
#         self.camera_capture_path = None
#         self.camera_auto_saved = False
#         self.camera_preview_mtime = 0
#         self.camera_preview_image = None
#         self.camera_poll_id = None
#         self.gallery_window = None
#         self.gallery_paths = []
#         self.gallery_index = 0
#         self.gallery_image = None
#         self.gallery_after_id = None
#         self.gallery_autoplay = False
#         self.mini_avatar = None
#         self.sidebar_hologram = None
#         self.mini_mode = False
#         self.main_window_state = "normal"
#         self._set_theme()
#         self._build_layout()
#         self.assistant = JarvisAssistant(self.events.put)
#         self.assistant.startup_greeting()
#         self.assistant.start_listening()
#         self.root.after(700, self._start_embedded_camera)
#         self._refresh_local_status()
#         self.root.protocol("WM_DELETE_WINDOW", self.close)
#         self.root.bind("<Unmap>", self._on_minimize)
#         self.root.bind("<Configure>", self._track_main_window_state)
#         self.mini_window = None
#         self.root.after(80, self._process_events)
#         self._refresh_clock_and_metrics()

#     def _set_theme(self):
#         style = ttk.Style()
#         style.theme_use("clam")
#         style.configure("Vertical.TScrollbar", background=PANEL2, troughcolor=BG,
#                         bordercolor=PANEL, arrowcolor=CYAN)

#     def _panel(self, parent, title, subtitle=None, **grid_options):
#         panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
#         if grid_options:
#             panel.grid(**grid_options)
#         titlebar = tk.Frame(panel, bg=PANEL)
#         titlebar.pack(fill="x", padx=11, pady=(9, 5))
#         tk.Label(titlebar, text=title.upper(), bg=PANEL, fg="#a8c9d8",
#                  font=("Segoe UI", 8, "bold")).pack(side="left")
#         if subtitle:
#             tk.Label(titlebar, text=subtitle.upper(), bg=PANEL, fg=CYAN,
#                      font=("Segoe UI", 7, "bold")).pack(side="right")
#         body = tk.Frame(panel, bg=PANEL)
#         body.pack(fill="both", expand=True, padx=4, pady=(0, 4))
#         panel.body = body
#         return panel

#     def _build_layout(self):
#         self.root.grid_rowconfigure(0, weight=1)
#         self.root.grid_columnconfigure(1, weight=1)

#         self.sidebar = tk.Frame(self.root, width=260, bg=SIDEBAR,
#                                 highlightbackground=EDGE, highlightthickness=1)
#         self.sidebar.grid(row=0, column=0, sticky="nsew")
#         self.sidebar.grid_propagate(False)
#         tk.Label(self.sidebar, text="O  J A R V I S", bg=SIDEBAR, fg=CYAN,
#                  font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=13, pady=(11, 1))
#         tk.Label(self.sidebar, text="C O M M A N D   C E N T E R", bg=SIDEBAR,
#                  fg=MUTED, font=("Segoe UI", 6, "bold")).pack(anchor="w", padx=14, pady=(0, 8))

#         self.sidebar_sections = tk.Frame(self.sidebar, bg=SIDEBAR,
#                                         highlightbackground=EDGE, highlightthickness=1)
#         self.sidebar_sections.pack(fill="x", expand=False, padx=7, pady=(0, 2))
#         self.sidebar_sections.grid_columnconfigure(0, weight=1, uniform="sidebar-halves")
#         self.sidebar_sections.grid_columnconfigure(1, weight=1, uniform="sidebar-halves")
#         self.sidebar_sections.grid_rowconfigure(0, weight=1)
#         menu_column = tk.Frame(self.sidebar_sections, bg=PANEL,
#                                highlightbackground=EDGE, highlightthickness=1)
#         menu_column.grid(row=0, column=0, sticky="nsew", padx=(5, 3), pady=5)
#         status_column = tk.Frame(self.sidebar_sections, bg=PANEL,
#                                  highlightbackground=EDGE, highlightthickness=1)
#         status_column.grid(row=0, column=1, sticky="nsew", padx=(3, 5), pady=5)

#         nav_icons = {
#             "Command Center": "\U0001F3E0", "AI Core": "\U0001F9E0",
#             "Agents": "\U0001F916", "Task Management": "\U0001F4CB",
#             "Project Tracking": "\U0001F4C5", "Performance Analytics": "\U0001F9E0",
#             "Meetings & Calendar": "\U0001F4AC", "Alerts & Notifications": "\U0001F4DA",
#             "Tools & Skills": "\U0001F6E0", "Timesheet": "\U0001F500","Meetings & Calendar": "\U0001F4C5",
#         }
#         self.nav_buttons = []
#         for index, item in enumerate(("Command Center", "AI Core", "Agents", "Task Management",
#                                       "Project Tracking", "Performance Analytics", "Meetings & Calendar",
#                                       "Alerts & Notifications", "Tools & Skills", "Timesheet", "Meetings & Calendar")):
#             label = f"{nav_icons[item]}  {item}"
#             button = tk.Button(menu_column, text=label, anchor="w",
#                                command=lambda text=item: self._nav(text),
#                                bg=PANEL2 if index == 0 else SIDEBAR,
#                                fg=CYAN if index == 0 else TEXT,
#                                activebackground=PANEL2, activeforeground=CYAN,
#                                relief="flat", bd=0, padx=7, pady=6,
#                                font=("Segoe UI Emoji", 8, "bold" if index == 0 else "normal"),
#                                cursor="hand2")
#             button.pack(fill="x", padx=1, pady=1)
#             self.nav_buttons.append((button, label, item))

#         self._build_camera_panel(status_column)
#         self._build_local_status(status_column)

#         self._build_sidebar_hologram()

#         self.content = tk.Frame(self.root, bg=BG)
#         self.content.grid(row=0, column=1, sticky="nsew")
#         self.content.grid_columnconfigure(0, weight=1)
#         self.content.grid_rowconfigure(1, weight=1)

#         self._build_header()
#         self._build_dashboard()
#         self._build_footer()

#     def _build_camera_panel(self, parent):
#         panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
#                          highlightthickness=1, height=230)
#         panel.pack(fill="x", padx=2, pady=(2, 6))
#         panel.pack_propagate(False)
#         titlebar = tk.Frame(panel, bg=PANEL)
#         titlebar.pack(fill="x", padx=7, pady=(6, 3))
#         tk.Label(titlebar, text="CAMERA", bg=PANEL, fg="#a8c9d8",
#                  font=("Segoe UI", 7, "bold")).pack(side="left")
#         self.camera_live_badge = tk.Label(titlebar, text="OFF", bg=PANEL, fg=MUTED,
#                                           font=("Segoe UI", 6, "bold"))
#         self.camera_live_badge.pack(side="right")
#         preview_frame = tk.Frame(panel, bg="#020912", height=112)
#         preview_frame.pack(fill="x", padx=6, pady=3)
#         preview_frame.pack_propagate(False)
#         self.camera_preview_label = tk.Label(preview_frame, text="CAMERA STARTING",
#                                              bg="#020912", fg=MUTED,
#                                              font=("Segoe UI", 6, "bold"))
#         self.camera_preview_label.pack(expand=True)
#         self.camera_timer_label = tk.Label(panel, text="CAMERA STARTING...",
#                                            bg=PANEL, fg=CYAN,
#                                            font=("Segoe UI", 6, "bold"))
#         self.camera_timer_label.pack(pady=(2, 3))
#         tk.Label(panel, text="VOICE: START / STOP CAMERA", bg=PANEL, fg=MUTED,
#                  font=("Segoe UI", 6, "bold")).pack(pady=(0, 5))
#         self.camera_settings_button = tk.Button(
#             panel, text="CAMERA SETTINGS", command=self._open_camera_settings,
#             bg=PANEL2, fg=TEXT, activebackground="#16374a", relief="flat",
#             font=("Segoe UI", 6, "bold"), padx=4, pady=3, cursor="hand2")
#         self.camera_settings_button.pack(fill="x", padx=6, pady=(0, 6))
#         self.camera_settings_button.pack_forget()

#     def _build_local_status(self, parent):
#         """Use one bordered panel and match the menu column's height."""
#         titlebar = tk.Frame(parent, bg=PANEL)
#         titlebar.pack(fill="x", padx=8, pady=(12, 8))
#         tk.Label(titlebar, text="LOCAL STATUS", bg=PANEL, fg="#a8c9d8",
#                  font=("Segoe UI", 8, "bold")).pack(side="left")
#         tk.Label(titlebar, text="LIVE", bg=PANEL, fg=CYAN,
#                  font=("Segoe UI", 7, "bold")).pack(side="right")
#         self.location_value = self._status_line(parent, "LOCATION", "Checking...", CYAN)
#         self.weather_value = self._status_line(parent, "WEATHER", "Checking...", TEXT)
#         self.internet_value = self._status_line(parent, "INTERNET", "Checking...", AMBER)

#     @staticmethod
#     def _status_line(parent, title, value, color):
#         row = tk.Frame(parent, bg=PANEL)
#         row.pack(fill="x", padx=4, pady=3)
#         icons = {"LOCATION": "\U0001F4CD", "WEATHER": "\U0001F324", "INTERNET": "\U0001F310"}
#         tk.Label(row, text=icons.get(title, ""), bg=PANEL, fg=CYAN,
#                  font=("Segoe UI Emoji", 8)).pack(side="left", padx=(0, 4))
#         tk.Label(row, text=title, bg=PANEL, fg=MUTED,
#                  font=("Segoe UI", 6, "bold")).pack(side="left", anchor="w")
#         value_label = tk.Label(row, text=value, bg=PANEL, fg=color,
#                                font=("Segoe UI", 7, "bold"), anchor="w",
#                                justify="left", wraplength=95)
#         value_label.pack(fill="x", anchor="w")
#         return value_label

#     def _build_sidebar_hologram(self):
#         panel = self._panel(self.sidebar, "JARVIS HOLOGRAM", "ACTIVE")
#         panel.pack(side="top", fill="x", padx=6, pady=(5, 4))
#         self.sidebar_hologram = HologramAvatar(panel.body, mode="human", height=185)
#         self.sidebar_hologram.pack(fill="both", expand=True, padx=2, pady=2)
#         self.hologram_status = tk.Label(panel.body, text="HEY JARVIS  /  LISTENING",
#                                         bg=PANEL, fg=GREEN,
#                                         font=("Segoe UI", 7, "bold"))
#         self.hologram_status.pack(pady=(0, 6))

#     def _refresh_local_status(self):
#         """Fetch IP-based city, current weather and internet status off the UI thread."""
#         if self.closed:
#             return

#         def fetch_status():
#             location = JarvisAssistant._network_location()
#             weather = "Unavailable"
#             if location:
#                 report = JarvisAssistant._weather_summary(location)
#                 prefix = f"In {location}, it is "
#                 if report.startswith(prefix):
#                     match = re.search(r"it is (.+?) and ([\d.]+) degrees Celsius", report)
#                     if match:
#                         weather = f"{match.group(2)} C {match.group(1).title()}"
#                 elif not report.startswith("I couldn't"):
#                     weather = report[:28]
#             try:
#                 request = urllib.request.Request(
#                     "https://connectivitycheck.gstatic.com/generate_204",
#                     headers={"User-Agent": "Jarvis/1.0"})
#                 with urllib.request.urlopen(request, timeout=5):
#                     online = True
#             except (OSError, TimeoutError):
#                 online = False
#             try:
#                 self.root.after(0, lambda: self._show_local_status(location, weather, online))
#             except tk.TclError:
#                 pass

#         threading.Thread(target=fetch_status, daemon=True, name="jarvis-local-status").start()
#         self.root.after(600000, self._refresh_local_status)

#     def _show_local_status(self, location, weather, online):
#         if self.closed:
#             return
#         self.location_value.config(text=location or "Unavailable", fg=CYAN if location else AMBER)
#         self.weather_value.config(text=weather, fg=TEXT if location else AMBER)
#         self.internet_value.config(text="Connected" if online else "Offline",
#                                    fg=GREEN if online else RED)

#     def _start_embedded_camera(self):
#         if self.closed or (self.camera_process and self.camera_process.poll() is None):
#             return
#         helper = Path(__file__).with_name("camera_capture.ps1")
#         if not helper.is_file():
#             self.camera_live_badge.config(text="UNAVAILABLE", fg=RED)
#             self.camera_timer_label.config(text="CAMERA HELPER NOT FOUND", fg=RED)
#             return
#         try:
#             self.member_photo_dir.mkdir(parents=True, exist_ok=True)
#             for old_file in (self.camera_status_path, self.camera_preview_path, self.camera_stop_path):
#                 try:
#                     old_file.unlink()
#                 except FileNotFoundError:
#                     pass
#             stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
#             self.camera_capture_path = self.member_photo_dir / f"Jarvis_{stamp}.jpg"
#             self.camera_auto_saved = False
#             self.camera_deadline = None
#             command = [
#                 "powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
#                 "-File", str(helper),
#                 "-PreviewPath", str(self.camera_preview_path),
#                 "-CapturePath", str(self.camera_capture_path),
#                 "-StatusPath", str(self.camera_status_path),
#                 "-StopPath", str(self.camera_stop_path),
#                 "-AutoCaptureSeconds", "30", "-IntervalMilliseconds", "900",
#             ]
#             self.camera_process = subprocess.Popen(
#                 command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
#                 stderr=subprocess.DEVNULL,
#                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
#             self.camera_live_badge.config(text="STARTING", fg=AMBER)
#             self.camera_preview_image = None
#             self.camera_preview_label.config(text="Starting camera...", image="")
#             self.camera_timer_label.config(text="CAMERA STARTING...", fg=CYAN)
#             self.camera_settings_button.pack_forget()
#             self.status_badge.config(text="CAMERA STARTING", fg=AMBER)
#             self._set_activity("Camera preview is active. Auto photo in 30 seconds; say Stop Camera to turn it off.")
#             if self.camera_poll_id:
#                 self.root.after_cancel(self.camera_poll_id)
#             self._refresh_camera_panel()
#         except (OSError, subprocess.SubprocessError) as exc:
#             self.camera_process = None
#             self.camera_deadline = None
#             self.camera_live_badge.config(text="CAMERA ERROR", fg=RED)
#             self.camera_timer_label.config(text=str(exc)[:30], fg=RED)
#             self.camera_preview_label.config(text="Camera could not start", image="")

#     def _stop_embedded_camera(self):
#         process = self.camera_process
#         self.camera_deadline = None
#         self.camera_process = None
#         if process and process.poll() is None:
#             try:
#                 self.camera_stop_path.write_text("stop", encoding="utf-8")
#                 process.wait(timeout=3)
#             except (OSError, subprocess.TimeoutExpired):
#                 try:
#                     process.kill()
#                 except OSError:
#                     pass
#         if self.camera_poll_id:
#             try:
#                 self.root.after_cancel(self.camera_poll_id)
#             except tk.TclError:
#                 pass
#             self.camera_poll_id = None
#         if hasattr(self, "camera_live_badge"):
#             self.camera_live_badge.config(text="CAMERA OFF", fg=MUTED)
#             self.camera_preview_image = None
#             self.camera_preview_label.config(text="EMPTY", image="", fg=MUTED)
#             self.camera_timer_label.config(text="CAMERA OFF", fg=AMBER)
#             self.status_badge.config(text="CAMERA OFF", fg=MUTED)

#     def _refresh_camera_panel(self):
#         if self.closed:
#             return
#         try:
#             metadata = self.camera_preview_path.stat()
#             if metadata.st_mtime_ns != self.camera_preview_mtime:
#                 with Image.open(self.camera_preview_path) as source:
#                     preview = ImageOps.fit(source.convert("RGB"), (112, 100))
#                 self.camera_preview_image = ImageTk.PhotoImage(preview)
#                 self.camera_preview_label.config(image=self.camera_preview_image, text="")
#                 self.camera_preview_mtime = metadata.st_mtime_ns
#         except (FileNotFoundError, OSError, tk.TclError):
#             pass

#         process = self.camera_process
#         if process is None:
#             self.camera_poll_id = None
#             return
#         try:
#             status = self.camera_status_path.read_text(encoding="utf-8", errors="replace")
#         except OSError:
#             status = ""
#         if status.startswith("saved|") and not self.camera_auto_saved:
#             self.camera_auto_saved = True
#             self.camera_deadline = None
#             self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
#             self.status_badge.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
#             self._set_activity(f"Photo saved in assets/member_photos: {self.camera_capture_path.name}")

#         return_code = process.poll()
#         if return_code is None:
#             if status == "running" and self.camera_deadline is None and not self.camera_auto_saved:
#                 self.camera_deadline = time.monotonic() + 30
#                 self.camera_live_badge.config(text="CAMERA ON", fg=GREEN)
#                 self.status_badge.config(text="CAMERA ON  /  AUTO PHOTO ARMED", fg=GREEN)
#             if self.camera_deadline is not None:
#                 remaining = max(0, int(self.camera_deadline - time.monotonic()))
#                 self.camera_timer_label.config(text=f"AUTO PHOTO IN 00:{remaining:02d}")
#             elif self.camera_auto_saved:
#                 self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
#             elif status != "running":
#                 self.camera_timer_label.config(text="WAITING FOR CAMERA...", fg=AMBER)
#             self.camera_poll_id = self.root.after(350, self._refresh_camera_panel)
#             return

#         self.camera_process = None
#         self.camera_deadline = None
#         self.camera_poll_id = None
#         try:
#             status = self.camera_status_path.read_text(encoding="utf-8", errors="replace")
#         except OSError:
#             status = "error|Camera helper exited without a status."
#         self.camera_live_badge.config(text="CAMERA OFF", fg=MUTED)
#         self.camera_preview_image = None
#         self.camera_preview_label.config(text="EMPTY", image="", fg=MUTED)
#         if status.startswith("saved|") and self.camera_capture_path and self.camera_capture_path.is_file():
#             self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA OFF", fg=GREEN)
#             self.status_badge.config(text="PHOTO SAVED  /  CAMERA OFF", fg=GREEN)
#             self._set_activity(f"Photo saved in assets/member_photos: {self.camera_capture_path.name}")
#         elif status.startswith("stopped"):
#             self.camera_timer_label.config(text="CAMERA STOPPED", fg=AMBER)
#         else:
#             message = status.partition("|")[2] or f"Camera helper exited ({return_code})."
#             self.camera_timer_label.config(text="CAMERA ERROR", fg=RED)
#             self.camera_preview_label.config(text="Camera unavailable", image="")
#             self.camera_settings_button.pack(fill="x", padx=6, pady=(0, 6))
#             self.status_badge.config(text="CAMERA ERROR", fg=RED)
#             self._set_activity(f"Camera failed to start: {message[:180]}")

#     def _open_camera_settings(self):
#         try:
#             os.startfile("ms-settings:privacy-webcam")
#             self._set_activity("Allow desktop apps to access the camera, then press Retry Camera.")
#         except OSError as exc:
#             self._set_activity(f"Could not open camera privacy settings: {exc}")

#     def _open_member_gallery(self, autoplay=True, selected_path=None):
#         self.member_photo_dir.mkdir(parents=True, exist_ok=True)
#         suffixes = {".jpg", ".jpeg", ".png", ".bmp"}
#         self.gallery_paths = sorted(
#             (path for path in self.member_photo_dir.iterdir()
#              if path.is_file() and path.suffix.lower() in suffixes),
#             key=lambda path: path.stat().st_mtime, reverse=True)
#         if not self.gallery_paths:
#             self._set_activity("No photos have been captured in the Jarvis camera panel yet.")
#             return

#         if not self.gallery_window or not self.gallery_window.winfo_exists():
#             self.core.grid_remove()
#             window = tk.Frame(self.core_panel.body, bg=PANEL)
#             window.grid(row=0, column=0, sticky="nsew")
#             self.gallery_window = window
#             titlebar = tk.Frame(window, bg=PANEL)
#             titlebar.pack(fill="x", padx=4, pady=(0, 4))
#             tk.Label(titlebar, text="MEMBER PHOTOS", bg=PANEL, fg=CYAN,
#                      font=("Segoe UI", 8, "bold")).pack(side="left")
#             tk.Button(titlebar, text="X", command=self._close_member_gallery,
#                       bg=PANEL2, fg=TEXT, relief="flat", padx=6, pady=1,
#                       font=("Segoe UI", 7, "bold")).pack(side="right")
#             gallery_body = tk.Frame(window, bg=PANEL)
#             gallery_body.pack(fill="both", expand=True)
#             list_panel = tk.Frame(gallery_body, bg=PANEL, width=125,
#                                   highlightbackground=EDGE, highlightthickness=1)
#             list_panel.pack(side="left", fill="y", padx=(0, 6))
#             list_panel.pack_propagate(False)
#             tk.Label(list_panel, text="SAVED PHOTOS", bg=PANEL, fg=MUTED,
#                      font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=6, pady=5)
#             list_frame = tk.Frame(list_panel, bg=PANEL)
#             list_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
#             list_scroll = tk.Scrollbar(list_frame)
#             list_scroll.pack(side="right", fill="y")
#             self.gallery_listbox = tk.Listbox(
#                 list_frame, bg=PANEL2, fg=TEXT, selectbackground="#0b5269",
#                 selectforeground="white", relief="flat", activestyle="none",
#                 font=("Segoe UI", 7), yscrollcommand=list_scroll.set,
#                 exportselection=False)
#             self.gallery_listbox.pack(side="left", fill="both", expand=True)
#             list_scroll.config(command=self.gallery_listbox.yview)
#             self.gallery_listbox.bind("<<ListboxSelect>>", self._gallery_select)

#             viewer = tk.Frame(gallery_body, bg=PANEL,
#                               highlightbackground=EDGE, highlightthickness=1)
#             viewer.pack(side="left", fill="both", expand=True)
#             self.gallery_image_label = tk.Label(viewer, bg="#020912")
#             self.gallery_image_label.pack(expand=True, padx=4, pady=(4, 1))
#             self.gallery_caption = tk.Label(viewer, text="", bg=PANEL, fg=CYAN,
#                                             font=("Segoe UI", 7, "bold"))
#             self.gallery_caption.pack(fill="x", padx=4, pady=(0, 4))
#             controls = tk.Frame(window, bg=PANEL)
#             controls.pack(fill="x", pady=(4, 0))
#             tk.Button(controls, text="PREVIOUS", command=lambda: self._gallery_step(-1),
#                       bg=PANEL2, fg=TEXT, relief="flat", padx=8, pady=3,
#                       font=("Segoe UI", 7)).pack(side="left")
#             self.gallery_play_button = tk.Button(
#                 controls, text="PAUSE", command=self._toggle_gallery_autoplay,
#                 bg="#0b3449", fg=CYAN, relief="flat", padx=8, pady=3,
#                 font=("Segoe UI", 7))
#             self.gallery_play_button.pack(side="left", padx=8)
#             tk.Button(controls, text="NEXT", command=lambda: self._gallery_step(1),
#                       bg=PANEL2, fg=TEXT, relief="flat", padx=8, pady=3,
#                       font=("Segoe UI", 7)).pack(side="left")
#         elif self.gallery_after_id:
#             self.root.after_cancel(self.gallery_after_id)
#             self.gallery_after_id = None

#         self.gallery_autoplay = autoplay
#         self.gallery_play_button.config(text="PAUSE" if autoplay else "PLAY")
#         self.gallery_listbox.delete(0, "end")
#         for photo_path in self.gallery_paths:
#             self.gallery_listbox.insert("end", photo_path.name)
#         if selected_path:
#             try:
#                 self.gallery_index = self.gallery_paths.index(Path(selected_path))
#             except ValueError:
#                 self.gallery_index = 0
#         else:
#             self.gallery_index = 0
#         self._show_gallery_image()

#     def _show_gallery_image(self):
#         if not self.gallery_window or not self.gallery_window.winfo_exists() or not self.gallery_paths:
#             return
#         path = self.gallery_paths[self.gallery_index]
#         try:
#             with Image.open(path) as source:
#                 preview = ImageOps.contain(source.convert("RGB"), (220, 160))
#             self.gallery_image = ImageTk.PhotoImage(preview)
#             self.gallery_image_label.config(image=self.gallery_image, text="")
#             self.gallery_caption.config(
#                 text=f"{self.gallery_index + 1} / {len(self.gallery_paths)}    {path.name}")
#             self.gallery_listbox.selection_clear(0, "end")
#             self.gallery_listbox.selection_set(self.gallery_index)
#             self.gallery_listbox.activate(self.gallery_index)
#             self.gallery_listbox.see(self.gallery_index)
#         except (OSError, tk.TclError) as exc:
#             self.gallery_image_label.config(image="", text=f"Could not display photo: {exc}", fg=RED)
#         if self.gallery_autoplay:
#             self.gallery_after_id = self.root.after(2800, lambda: self._gallery_step(1))

#     def _gallery_select(self, _event=None):
#         if not hasattr(self, "gallery_listbox"):
#             return
#         selection = self.gallery_listbox.curselection()
#         if selection and selection[0] != self.gallery_index:
#             if self.gallery_after_id:
#                 self.root.after_cancel(self.gallery_after_id)
#                 self.gallery_after_id = None
#             self.gallery_autoplay = False
#             self.gallery_play_button.config(text="PLAY")
#             self.gallery_index = selection[0]
#             self._show_gallery_image()

#     def _gallery_step(self, offset):
#         if not self.gallery_paths:
#             return
#         if self.gallery_after_id:
#             self.root.after_cancel(self.gallery_after_id)
#             self.gallery_after_id = None
#         self.gallery_index = (self.gallery_index + offset) % len(self.gallery_paths)
#         self._show_gallery_image()

#     def _toggle_gallery_autoplay(self):
#         self.gallery_autoplay = not self.gallery_autoplay
#         self.gallery_play_button.config(text="PAUSE" if self.gallery_autoplay else "PLAY")
#         if self.gallery_after_id:
#             self.root.after_cancel(self.gallery_after_id)
#             self.gallery_after_id = None
#         if self.gallery_autoplay:
#             self.gallery_after_id = self.root.after(2800, lambda: self._gallery_step(1))

#     def _close_member_gallery(self):
#         if self.gallery_after_id:
#             self.root.after_cancel(self.gallery_after_id)
#             self.gallery_after_id = None
#         if self.gallery_window and self.gallery_window.winfo_exists():
#             self.gallery_window.destroy()
#         self.gallery_window = None
#         self.gallery_image = None
#         if hasattr(self, "core") and self.core.winfo_exists():
#             self.core.grid()

#     def _display_captured_photo(self, path):
#         self._set_activity(f"Photo saved locally: {Path(path).name}")
#         self._open_member_gallery(autoplay=False, selected_path=path)

#     def _build_header(self):
#         header = tk.Frame(self.content, bg=BG, height=54)
#         header.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 4))
#         header.grid_columnconfigure(1, weight=1)
#         self.status_badge = tk.Label(header, text="SYSTEM STATUS  /  OPTIMAL", bg="#0b2c38",
#                                      fg=GREEN, font=("Segoe UI", 8, "bold"), padx=11, pady=7)
#         self.status_badge.grid(row=0, column=0, sticky="w")
#         self.clock = tk.Label(header, text="", bg=BG, fg=CYAN,
#                               font=("Segoe UI", 15, "bold"), justify="center")
#         self.clock.grid(row=0, column=1)
#         tk.Button(header, text="SEARCH", command=self._focus_voice,
#                   bg=PANEL2, fg=MUTED, activebackground="#16374a", relief="flat",
#                   font=("Segoe UI", 8), padx=12, pady=7).grid(row=0, column=2, padx=4)
#         tk.Label(header, text="OPERATOR  /  MAHI", bg=PANEL2, fg=TEXT,
#                  font=("Segoe UI", 8, "bold"), padx=10, pady=7).grid(row=0, column=3, padx=(4, 0))

#     def _build_dashboard(self):
#         self.dashboard = tk.Frame(self.content, bg=BG)
#         self.dashboard.grid(row=1, column=0, sticky="nsew", padx=7, pady=3)
#         for col, weight in enumerate((3, 6, 4)):
#             self.dashboard.grid_columnconfigure(col, weight=weight, uniform="dashcols")
#         for row, weight in enumerate((6, 4, 4)):
#             self.dashboard.grid_rowconfigure(row, weight=weight, uniform="dashrows")

#         overview = self._panel(self.dashboard, "AI Core Overview", row=0, column=0,
#                                sticky="nsew", padx=3, pady=3)
#         for icon, title, detail, color in (("O", "AI Core", "Active", CYAN),
#                                            ("M", "Memory", "Session ready", "#48b7f2"),
#                                            ("V", "Voice", "Online", GREEN),
#                                            ("A", "Assistant", "Listening on request", "#bc91ff"),
#                                            ("S", "System", "Optimal", GREEN)):
#             self._overview_row(overview.body, icon, title, detail, color)

#         hero = self._panel(self.dashboard, "JARVIS AI Core", "V 1.0", row=0, column=1,
#                            sticky="nsew", padx=3, pady=3)
#         self.core_panel = hero
#         hero.body.grid_rowconfigure(0, weight=1)
#         hero.body.grid_columnconfigure(0, weight=1)
#         self.core = HologramAvatar(hero.body, mode="core")
#         self.core.grid(row=0, column=0, sticky="nsew")

#         feed = self._panel(self.dashboard, "Live Intelligence Feed", "LIVE", row=0, column=2,
#                            sticky="nsew", padx=3, pady=3)
#         self.feed_rows = []
#         for icon, title, note, tag, color in (
#                 ("V", "Wake word active", "Say Hey Jarvis to talk", "VOICE", CYAN),
#                 ("W", "Wikipedia search", "Available by voice or command", "INFO", GREEN),
#                 ("T", "Time and date", "Ask Jarvis at any time", "TIP", "#48b7f2"),
#                 ("M", "Microphone", "Listening for wake word", "ACTIVE", AMBER)):
#             self._feed_row(feed.body, icon, title, note, tag, color)
#         self.activity_title = tk.Label(feed.body, text="JARVIS IS READY", bg=PANEL,
#                                        fg=CYAN, font=("Segoe UI", 8, "bold"),
#                                        wraplength=245, justify="left")
#         self.activity_title.pack(fill="x", padx=10, pady=(4, 8))

#         employees = self._panel(self.dashboard, "Team Employees", f"{len(self.agent_people)} MEMBERS",
#                                 row=1, column=0, columnspan=2, sticky="nsew", padx=3, pady=3)
#         self.dashboard_employee_body = employees.body
#         self._render_dashboard_employees()

#         timeline = self._panel(self.dashboard, "Mission Timeline", "TODAY", row=1, column=2,
#                                sticky="nsew", padx=3, pady=3)
#         for when, title, status in (("NOW", "Voice assistant", "Ready for a command"),
#                                     ("NEXT", "Your question", "Waiting for microphone"),
#                                     ("ON ASK", "Wikipedia lookup", "Available")):
#             self._timeline_row(timeline.body, when, title, status)
#         tk.Label(timeline.body, text="Commands are handled when you speak",
#                  bg=PANEL, fg=MUTED, font=("Segoe UI", 7)).pack(pady=(4, 9))

#         monitor = self._panel(self.dashboard, "System Monitor", "LOCAL", row=2, column=0,
#                               sticky="nsew", padx=3, pady=3)
#         for col in range(3):
#             monitor.body.grid_columnconfigure(col, weight=1)
#         for col, (key, name, color) in enumerate((("cpu", "CPU", CYAN),
#                                                    ("ram", "RAM", GREEN),
#                                                    ("disk", "DISK", "#bd91ff"))):
#             gauge = tk.Canvas(monitor.body, width=86, height=91, bg=PANEL, highlightthickness=0)
#             gauge.grid(row=0, column=col, padx=1, pady=1)
#             self.metrics[key] = (gauge, color, name)
#         self.metrics_hint = tk.Label(monitor.body, text="Live device readings", bg=PANEL,
#                                      fg=MUTED, font=("Segoe UI", 7))
#         self.metrics_hint.grid(row=1, column=0, columnspan=3, pady=(0, 5))

#         memory = self._panel(self.dashboard, "Memory Insights", "SESSION", row=2, column=1,
#                              sticky="nsew", padx=3, pady=3)
#         self.memory_graph = tk.Canvas(memory.body, height=75, bg=PANEL, highlightthickness=0)
#         self.memory_graph.pack(fill="x", padx=10, pady=(0, 3))
#         self._draw_memory_graph()
#         self.memory_note = tk.Label(memory.body, text="No conversation transcript is shown.\nJarvis replies by voice.",
#                                     bg=PANEL, fg=TEXT, justify="left", font=("Segoe UI", 8))
#         self.memory_note.pack(anchor="w", padx=12, pady=(0, 7))

#         command_panel = self._panel(self.dashboard, "Command Status", "OPEN ITEMS",
#                                     row=2, column=2, sticky="nsew", padx=3, pady=3)
#         self.command_latest = tk.Label(command_panel.body, text="Waiting for a command",
#                                        bg=PANEL, fg=MUTED, font=("Segoe UI", 8),
#                                        wraplength=240, justify="left", anchor="w")
#         self.command_latest.pack(fill="x", padx=9, pady=(4, 2))
#         self.command_result = tk.Label(command_panel.body, text="READY",
#                                        bg=PANEL, fg=CYAN, font=("Segoe UI", 7, "bold"),
#                                        anchor="w")
#         self.command_result.pack(fill="x", padx=9, pady=(0, 5))
#         command_list_wrap = tk.Frame(command_panel.body, bg=PANEL)
#         command_list_wrap.pack(fill="both", expand=True, padx=5, pady=(0, 4))
#         self.command_canvas = tk.Canvas(command_list_wrap, bg=PANEL,
#                                         highlightthickness=0, bd=0)
#         command_scroll = ttk.Scrollbar(command_list_wrap, orient="vertical",
#                                        command=self.command_canvas.yview)
#         self.command_canvas.configure(yscrollcommand=command_scroll.set)
#         self.command_canvas.pack(side="left", fill="both", expand=True)
#         command_scroll.pack(side="right", fill="y")
#         self.command_list = tk.Frame(self.command_canvas, bg=PANEL)
#         self.command_list_window = self.command_canvas.create_window(
#             (0, 0), window=self.command_list, anchor="nw")
#         self.command_list.bind("<Configure>", self._update_command_scroll_region)
#         self.command_canvas.bind("<Configure>", self._resize_command_list)
#         self.root.bind_all("<MouseWheel>", self._scroll_command_list)
#         self.command_rows = {}
#         self.command_empty = tk.Label(self.command_list, text="No open apps from Jarvis",
#                                       bg=PANEL, fg=MUTED, font=("Segoe UI", 7))
#         self.command_empty.pack(anchor="w", padx=4, pady=2)

#     def _build_footer(self):
#         footer = tk.Frame(self.content, bg="#081827", highlightbackground=EDGE, highlightthickness=1)
#         footer.grid(row=2, column=0, sticky="ew", padx=11, pady=(4, 10))
#         footer.grid_columnconfigure(1, weight=1)
#         self.talk_button = tk.Label(footer, text="SAY 'HEY JARVIS' TO TALK",
#                                     bg="#0b3449", fg=CYAN,
#                                     font=("Segoe UI", 10, "bold"), pady=10)
#         self.talk_button.grid(row=0, column=1, sticky="ew", padx=10, pady=6)

#     def _overview_row(self, parent, icon, title, detail, color):
#         row = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
#         row.pack(fill="x", padx=7, pady=3)
#         tk.Label(row, text=icon, bg="#103249", fg=color, width=3,
#                  font=("Segoe UI", 10, "bold")).pack(side="left", padx=5, pady=5)
#         labels = tk.Frame(row, bg=PANEL2)
#         labels.pack(side="left", fill="x", expand=True, pady=4)
#         tk.Label(labels, text=title, bg=PANEL2, fg=TEXT,
#                  font=("Segoe UI", 8, "bold")).pack(anchor="w")
#         tk.Label(labels, text=detail, bg=PANEL2, fg=color,
#                  font=("Segoe UI", 7)).pack(anchor="w")

#     def _feed_row(self, parent, icon, title, note, tag, color):
#         row = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
#         row.pack(fill="x", padx=6, pady=3)
#         tk.Label(row, text=icon, bg=PANEL2, fg=color, width=3,
#                  font=("Segoe UI", 10, "bold")).pack(side="left", padx=4, pady=5)
#         labels = tk.Frame(row, bg=PANEL2)
#         labels.pack(side="left", fill="x", expand=True, pady=4)
#         tk.Label(labels, text=title, bg=PANEL2, fg=TEXT,
#                  font=("Segoe UI", 7, "bold"), wraplength=205,
#                  justify="left").pack(anchor="w")
#         tk.Label(labels, text=note, bg=PANEL2, fg=MUTED,
#                  font=("Segoe UI", 7), wraplength=210,
#                  justify="left").pack(anchor="w")
#         tk.Label(row, text=tag, bg=PANEL2, fg=color,
#                  font=("Segoe UI", 6, "bold")).pack(side="right", padx=5)

#     def _agent_tile(self, parent, row, col, icon, name, detail, color):
#         tile = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
#         tile.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)
#         tk.Label(tile, text=f"{icon}   {name}", bg=PANEL2, fg=color,
#                  font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=8, pady=(6, 2))
#         tk.Label(tile, text=f"STATUS  /  {detail.upper()}", bg=PANEL2, fg=MUTED,
#                  font=("Segoe UI", 6, "bold")).pack(anchor="w", padx=8, pady=(0, 6))

#     def _render_dashboard_employees(self):
#         parent = getattr(self, "dashboard_employee_body", None)
#         if parent is None or not parent.winfo_exists():
#             return
#         for child in parent.winfo_children():
#             child.destroy()
#         for col in range(3):
#             parent.grid_columnconfigure(col, weight=1, uniform="team-employee-cols")
#         for index, person in enumerate(self.agent_people):
#             initials = "".join(part[0] for part in person["name"].split()[:2]).upper()
#             on_call = person["name"].casefold() in self.active_agent_calls
#             detail = "On call" if on_call else person["status"]
#             detail = "Offline" if detail == "Off" else detail
#             color = CYAN if on_call else {"Active": GREEN, "Idle": GREEN, "Break": AMBER, "Off": RED}.get(
#                 person["status"], MUTED)
#             row, col = divmod(index, 3)
#             self._agent_tile(parent, row, col, initials, person["name"], detail, color)

#     def _timeline_row(self, parent, when, title, status):
#         row = tk.Frame(parent, bg=PANEL)
#         row.pack(fill="x", padx=8, pady=5)
#         tk.Label(row, text=when, bg=PANEL, fg=CYAN, width=7, anchor="w",
#                  font=("Segoe UI", 7, "bold")).pack(side="left")
#         labels = tk.Frame(row, bg=PANEL)
#         labels.pack(side="left", fill="x", expand=True)
#         tk.Label(labels, text=title, bg=PANEL, fg=TEXT,
#                  font=("Segoe UI", 8, "bold")).pack(anchor="w")
#         tk.Label(labels, text=status, bg=PANEL, fg=MUTED,
#                  font=("Segoe UI", 7)).pack(anchor="w")

#     def _provider_row(self, parent, title, value, color):
#         row = tk.Frame(parent, bg=PANEL2)
#         row.pack(fill="x", padx=6, pady=3)
#         tk.Label(row, text=title, bg=PANEL2, fg=TEXT,
#                  font=("Segoe UI", 7)).pack(side="left", padx=7, pady=7)
#         tk.Label(row, text=value, bg=PANEL2, fg=color,
#                  font=("Segoe UI", 6, "bold")).pack(side="right", padx=6)

#     def _draw_memory_graph(self):
#         canvas = self.memory_graph
#         canvas.delete("all")
#         points = ((8, 49), (40, 37), (71, 46), (104, 20), (138, 34),
#                   (171, 25), (207, 43), (243, 19), (278, 30))
#         for first, second in zip(points, points[1:]):
#             canvas.create_line(*first, *second, fill=CYAN, width=2, smooth=True)
#         for x, y in points:
#             canvas.create_oval(x-2, y-2, x+2, y+2, fill="#9af3ff", outline="")

#     def _focus_voice(self):
#         self._set_activity("Wake word is active - say Hey Jarvis")

#     def _nav(self, label):
#         for button, text, name in self.nav_buttons:
#             active = name == label
#             button.configure(bg=PANEL2 if active else SIDEBAR,
#                              fg=CYAN if active else TEXT)
#         self._set_activity(f"{label} module selected")
#         if label == "Agents":
#             self._open_agent_tracker()

#     def _open_agent_tracker(self):
#         """Show the employee tracker aligned over the right side of the main window."""
#         if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
#             self.agent_tracker_window.deiconify()
#             self.agent_tracker_window.lift()
#             return

#         window = tk.Toplevel(self.root)
#         self.agent_tracker_window = window
#         window.title("Employees Team Tracker")
#         self.root.update_idletasks()
#         screen_width = window.winfo_screenwidth()
#         screen_height = window.winfo_screenheight()
#         root_x = self.root.winfo_rootx()
#         root_y = self.root.winfo_rooty()
#         left = root_x + min(400, max(300, self.root.winfo_width() // 3))
#         left = max(0, min(left, max(0, screen_width - 862)))
#         top = min(root_y + 82, max(0, screen_height - 612))
#         width = min(self.root.winfo_width() - (left - root_x) - 12,
#                     screen_width - left - 12)
#         height = min(self.root.winfo_height() - 100, screen_height - top - 12)
#         width = max(850, width)
#         height = max(600, height)
#         window.geometry(f"{width}x{height}+{left}+{top}")
#         window.minsize(850, 600)
#         window.configure(bg="#f2f5fa")
#         window.transient(self.root)
#         window.protocol("WM_DELETE_WINDOW", self._close_agent_tracker)

#         header = tk.Frame(window, bg="white", highlightbackground="#dce4ef", highlightthickness=1)
#         header.pack(fill="x", padx=12, pady=(12, 6))
#         tk.Label(header, text="Live Teams & Monitoring", bg="white", fg="#101828",
#                  font=("Segoe UI", 14, "bold")).pack(side="left", padx=12, pady=9)
#         tk.Label(header, text="● Live", bg="#e7f9f0", fg="#07875a",
#                  font=("Segoe UI", 8, "bold"), padx=8, pady=4).pack(side="left", pady=8)

#         summary = tk.Frame(window, bg="#f2f5fa")
#         summary.pack(fill="x", padx=10, pady=(0, 4))
#         self.tracker_summary = tk.Label(summary, bg="#f2f5fa", fg="#475467",
#                                         font=("Segoe UI", 8), anchor="w")
#         self.tracker_summary.pack(side="left", fill="x", expand=True, padx=4)
#         tk.Button(summary, text="+ ADD EMPLOYEE", command=lambda: self._add_tracker_employee(window),
#                   bg="white", fg="#1756bb", activebackground="#edf4ff", activeforeground="#1756bb",
#                   relief="solid", bd=1, highlightthickness=0, padx=10, pady=5,
#                   font=("Segoe UI", 8, "bold"),
#                   cursor="hand2").pack(side="right", padx=4)

#         filter_bar = tk.Frame(window, bg="#f2f5fa")
#         filter_bar.pack(fill="x", padx=10, pady=(0, 4))
#         self.employee_filter_bar = filter_bar

#         body = tk.Frame(window, bg="#f2f5fa")
#         body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
#         body.grid_columnconfigure(0, weight=1)
#         body.grid_rowconfigure(0, weight=1)
#         self.employee_rows = tk.Frame(body, bg="white", highlightbackground="#dce4ef", highlightthickness=1)
#         self.employee_rows.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
#         # Active calls are shown in the call popup and on the employee cards.
#         self.active_calls_panel = tk.Frame(window, bg="#f2f5fa")
#         self._render_tracker_sections()
#         window.deiconify()
#         window.lift()
#         window.focus_force()

#     def _render_tracker_sections(self):
#         if not (self.agent_tracker_window and self.agent_tracker_window.winfo_exists()):
#             return
#         for child in self.employee_rows.winfo_children():
#             child.destroy()
#         for child in self.employee_filter_bar.winfo_children():
#             child.destroy()

#         counts = {
#             "All": len(self.agent_people),
#             "Active": sum(person["status"] == "Active" for person in self.agent_people),
#             "Break": sum(person["status"] == "Break" for person in self.agent_people),
#             "Off": sum(person["status"] == "Off" for person in self.agent_people),
#         }
#         for label, count in counts.items():
#             selected = self.employee_filter == label
#             tk.Button(
#                 self.employee_filter_bar, text=f"{label} ({count})",
#                 command=lambda value=label: self._set_employee_filter(value),
#                 bg="#eaf2ff" if selected else "white",
#                 fg="#1756bb" if selected else "#475467",
#                 activebackground="#eaf2ff", activeforeground="#1756bb",
#                 relief="solid", bd=1, highlightthickness=0,
#                 padx=9, pady=4, font=("Segoe UI", 8, "bold"),
#                 cursor="hand2").pack(side="left", padx=2)
#         tk.Button(
#             self.employee_filter_bar, text="Team Call", command=self._start_team_call,
#             bg="#2365df", fg="white", activebackground="#1756bb",
#             activeforeground="white", relief="flat", padx=13, pady=5,
#             font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side="left", padx=(7, 3))

#         cards = tk.Frame(self.employee_rows, bg="white")
#         cards.pack(fill="both", expand=True, padx=5, pady=5)
#         for col in range(3):
#             cards.grid_columnconfigure(col, weight=1, uniform="employee-cards")
#         for row in range(2):
#             cards.grid_rowconfigure(row, weight=1, uniform="employee-card-rows")

#         visible_people = [
#             person for person in self.agent_people
#             if self.employee_filter == "All"
#             or (self.employee_filter == "Active" and person["status"] == "Active")
#             or person["status"] == self.employee_filter
#         ]
#         status_colors = {
#             "Active": ("#07966d", "#059669"),
#             "Idle": ("#07966d", "#059669"),
#             "Break": ("#ca8a04", "#d08b00"),
#             "Off": ("#c73545", "#d92d45"),
#         }
#         for index, employee in enumerate(visible_people):
#             row, col = divmod(index, 3)
#             key = employee["name"].casefold()
#             current_call = self.active_agent_calls.get(key)
#             selected = self.pending_call_employee is employee
#             border = "#2864f0" if selected else "#dce4ef"
#             card = tk.Frame(cards, bg="white", highlightbackground=border,
#                             highlightthickness=1, padx=5, pady=5)
#             card.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)

#             monitor = tk.Frame(card, bg="#111b2f", height=52)
#             monitor.pack(fill="x", pady=(0, 3))
#             monitor.pack_propagate(False)
#             monitor_header = tk.Frame(monitor, bg="#111b2f")
#             monitor_header.pack(fill="x", padx=5, pady=(3, 1))
#             tk.Label(monitor_header, text="?  ?  ?", bg="#111b2f", fg="#60708b",
#                      font=("Segoe UI", 7)).pack(side="left")
#             pill_color = "#07966d" if current_call else status_colors.get(
#                 employee["status"], ("#07966d", "#059669"))[0]
#             pill_text = "Active" if current_call else (
#                 "Offline" if employee["status"] == "Off" else employee["status"])
#             tk.Label(monitor_header, text=pill_text, bg=pill_color, fg="white",
#                      font=("Segoe UI", 7, "bold"), padx=5).pack(side="right")

#             preview = tk.Frame(monitor, bg="#111b2f")
#             preview.pack(fill="x", padx=7, pady=(1, 4))
#             initials = "".join(part[0] for part in employee["name"].split()[:2]).upper()
#             tk.Label(preview, text=initials, bg="#2463eb", fg="white", width=2,
#                      font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 6))
#             bars = tk.Frame(preview, bg="#111b2f")
#             bars.pack(side="left", fill="x", expand=True)
#             tk.Frame(bars, bg="#53627a", height=4, width=100).pack(anchor="w", pady=(3, 3))
#             tk.Frame(bars, bg="#3b4960", height=4, width=70).pack(anchor="w")

#             detail = tk.Frame(card, bg="white")
#             detail.pack(fill="x")
#             name_label = tk.Label(detail, text=employee["name"], bg="white", fg="#182230",
#                                   font=("Segoe UI", 8), anchor="w")
#             name_label.pack(side="left", fill="x", expand=True)
#             buttons = tk.Frame(detail, bg="white")
#             buttons.pack(side="right")
#             if current_call:
#                 tk.Button(buttons, text="End", command=lambda call_key=key: self._end_agent_call(call_key),
#                           bg="#fee4e2", fg="#b42318", activebackground="#fecdca",
#                           activeforeground="#b42318", relief="flat", padx=5, pady=2,
#                           font=("Segoe UI", 7, "bold"), cursor="hand2").pack(side="left", padx=2)
#             else:
#                 for icon, mode in (("?", "audio"), ("?", "video")):
#                     tk.Button(buttons, text=icon,
#                               command=lambda person=employee, call_mode=mode:
#                                   self._show_call_prototype(person, call_mode),
#                               bg="white", fg="#e11d72", activebackground="#fff1f5",
#                               activeforeground="#be185d", relief="solid", bd=1,
#                               highlightthickness=0, width=2,
#                               font=("Segoe UI Symbol", 8), cursor="hand2").pack(side="left", padx=2)

#             dept = employee.get("department", "General")
#             status_color = status_colors.get(employee["status"], ("#667085", "#667085"))[1]
#             status_text = "On Call" if current_call else (
#                 "Offline" if employee["status"] == "Off" else employee["status"])
#             presence = tk.Label(card, text=f"?  {dept}  |  {status_text}", bg="white",
#                                 fg=status_color if not current_call else "#059669",
#                                 font=("Segoe UI", 7), anchor="w")
#             presence.pack(fill="x", pady=(1, 0))
#             presence.bind("<Button-1>", lambda _event, person=employee:
#                           self._cycle_employee_status(person))
#             presence.bind("<Button-3>", lambda _event, person=employee:
#                           self._cycle_employee_status(person))
#             name_label.bind("<Button-3>", lambda _event, person=employee:
#                             self._cycle_employee_status(person))

#         self._render_active_calls()
#         self.tracker_summary.config(
#             text=f"{len(self.agent_people)} employees  |  {counts['Active']} active  |  "
#                  f"{counts['Break']} on break  |  {counts['Off']} off")

#     def _cycle_employee_status(self, employee):
#         values = ("Active", "Idle", "Break", "Off")
#         employee["status"] = values[(values.index(employee["status"]) + 1) % len(values)]
#         self._render_tracker_sections()
#         self._render_dashboard_employees()

#     def _set_employee_filter(self, value):
#         self.employee_filter = value
#         self._render_tracker_sections()

#     def _close_agent_tracker(self):
#         if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
#             self.agent_tracker_window.destroy()
#         self.agent_tracker_window = None
#         self._set_activity("Employee tracker closed")

#     def _start_team_call(self):
#         team = [person for person in self.agent_people if person["status"] in ("Active", "Idle")]
#         if team:
#             self._start_agent_call_by_name(team[0]["name"], "audio")
#         else:
#             self._set_activity("No present employees are available for a demo call")

#     def _set_employee_status(self, employee, status):
#         employee["status"] = status
#         self._render_tracker_sections()
#         self._render_dashboard_employees()

#     def _add_tracker_employee(self, parent):
#         dialog = tk.Toplevel(parent)
#         dialog.title("Add employee")
#         dialog.geometry("340x145")
#         dialog.configure(bg=PANEL)
#         dialog.transient(parent)
#         dialog.grab_set()
#         tk.Label(dialog, text="EMPLOYEE NAME", bg=PANEL, fg=CYAN,
#                  font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(14, 4))
#         name_input = tk.Entry(dialog, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
#                               relief="flat", font=("Segoe UI", 11))
#         name_input.pack(fill="x", padx=14, ipady=6)
#         name_input.focus_set()

#         def save_employee():
#             name = name_input.get().strip()
#             if not name:
#                 return
#             if any(person["name"].casefold() == name.casefold() for person in self.agent_people):
#                 dialog.destroy()
#                 return
#             self.agent_people.append({"name": name, "department": "General", "status": "Off"})
#             dialog.destroy()
#             self._render_tracker_sections()
#             self._render_dashboard_employees()

#         tk.Button(dialog, text="ADD", command=save_employee, bg="#123a4d", fg=CYAN,
#                   activebackground=PANEL2, activeforeground=CYAN, relief="flat",
#                   padx=16, pady=5, font=("Segoe UI", 8, "bold")).pack(anchor="e", padx=14, pady=10)
#         name_input.bind("<Return>", lambda _event: save_employee())

#     def _show_call_prototype(self, employee, mode):
#         if not (self.agent_tracker_window and self.agent_tracker_window.winfo_exists()):
#             self._open_agent_tracker()
#         key = employee["name"].casefold()
#         if key not in self.active_agent_calls and self.active_agent_calls:
#             active_name = next(iter(self.active_agent_calls.values()))["employee"]["name"]
#             self._set_activity(f"End the active call with {active_name} before starting another")
#             return False
#         if key in self.active_agent_calls:
#             current_window = self.agent_call_windows.get(key)
#             if current_window and current_window.winfo_exists():
#                 current_window.deiconify()
#                 current_window.lift()
#             return True
#         self.active_agent_calls[key] = {"employee": employee, "mode": mode}
#         self.pending_call_employee = None
#         if getattr(self, "assistant", None):
#             self.assistant.active_agent_call_name = employee["name"]
#         self._render_active_calls()
#         self._render_tracker_sections()
#         self._render_dashboard_employees()
#         self.agent_tracker_window.deiconify()
#         self.agent_tracker_window.lift()
#         self._open_agent_call_window(employee, mode, key)
#         self._set_activity(f"Demo {mode} call started with {employee['name']}")

#     def _open_agent_call_window(self, employee, mode, key):
#         existing = self.agent_call_windows.get(key)
#         if existing and existing.winfo_exists():
#             existing.deiconify()
#             existing.lift()
#             return
#         window = tk.Toplevel(self.root)
#         self.agent_call_windows[key] = window
#         window.title(f"Teams {mode.title()} Call | {employee['name']}")
#         width, height = (520, 450) if mode == "video" else (440, 380)
#         tracker = self.agent_tracker_window
#         placement_window = tracker if tracker and tracker.winfo_exists() else self.root
#         placement_window.update_idletasks()
#         x = placement_window.winfo_rootx() + max(0, (placement_window.winfo_width() - width) // 2)
#         y = placement_window.winfo_rooty() + max(0, (placement_window.winfo_height() - height) // 2)
#         window.geometry(f"{width}x{height}+{x}+{y}")
#         window.configure(bg="#f5f7fb")
#         window.transient(self.root)
#         window.protocol("WM_DELETE_WINDOW", lambda call_key=key: self._end_agent_call(call_key))

#         tk.Label(window, text=f"TEAMS {mode.upper()} CALL  •  DEMO", bg="#e5f9f0", fg="#07875a",
#                  font=("Segoe UI", 9, "bold"), padx=9, pady=4).pack(anchor="w", padx=18, pady=(15, 5))
#         tk.Label(window, text=employee["name"], bg="#f5f7fb", fg="#101828",
#                  font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(0, 2))
#         tk.Label(window, text=f"{employee.get('department', 'General')}  •  Demo call indicator active",
#                  bg="#f5f7fb", fg="#667085", font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 10))
#         if mode == "video":
#             preview = tk.Frame(window, bg="#08172d", height=180)
#             preview.pack(fill="x", padx=18, pady=(0, 10))
#             preview.pack_propagate(False)
#             tk.Label(preview, text="VIDEO PREVIEW  /  NOT CONNECTED", bg="#08172d", fg="#b5c3d6",
#                      font=("Segoe UI", 11, "bold")).pack(expand=True)
#         else:
#             tk.Label(window, text="AUDIO CALL  /  NOT CONNECTED", bg="#08172d", fg="#b5c3d6",
#                      font=("Segoe UI", 11, "bold"), height=5).pack(fill="x", padx=18, pady=(0, 10))
#         controls = tk.Frame(window, bg="#f5f7fb")
#         controls.pack(pady=(0, 7))

#         def toggle_control(button, on_text, off_text):
#             button.config(text=off_text if button.cget("text") == on_text else on_text)

#         mute_button = tk.Button(controls, text="Mute Mic", bg="white", fg="#182230",
#                                 relief="solid", bd=1, padx=8, pady=5,
#                                 font=("Segoe UI", 8, "bold"))
#         mute_button.config(command=lambda: toggle_control(mute_button, "Mute Mic", "Unmute Mic"))
#         mute_button.pack(side="left", padx=3)
#         camera_text = "Turn Camera Off" if mode == "video" else "Turn Camera On"
#         camera_button = tk.Button(controls, text=camera_text, bg="white", fg="#182230",
#                                   relief="solid", bd=1, padx=8, pady=5,
#                                   font=("Segoe UI", 8, "bold"))
#         next_mode = "audio" if mode == "video" else "video"
#         camera_button.config(command=lambda call_key=key, call_mode=next_mode:
#                              self._set_agent_call_mode(call_key, call_mode))
#         camera_button.pack(side="left", padx=3)
#         share_button = tk.Button(controls, text="Share Screen", bg="white", fg="#182230",
#                                  relief="solid", bd=1, padx=8, pady=5,
#                                  font=("Segoe UI", 8, "bold"))
#         share_button.config(command=lambda: toggle_control(
#             share_button, "Share Screen", "Stop Sharing"))
#         share_button.pack(side="left", padx=3)
#         tk.Label(window, text="Preview only - no microphone, camera, or network call is connected.",
#                  bg="#f5f7fb", fg="#98710b", font=("Segoe UI", 8)).pack(pady=(0, 4))
#         tk.Button(window, text="END CALL", command=lambda call_key=key: self._end_agent_call(call_key),
#                   bg="#e5484d", fg="white", activebackground="#c8343a", activeforeground="white",
#                   relief="flat", padx=22, pady=8, font=("Segoe UI", 9, "bold"),
#                   cursor="hand2").pack(pady=(1, 12))
#         window.deiconify()
#         window.lift()
#         window.focus_force()

#     def _render_active_calls(self):
#         if not hasattr(self, "active_calls_panel") or not self.active_calls_panel.winfo_exists():
#             return
#         for child in self.active_calls_panel.winfo_children():
#             child.destroy()
#         tk.Label(self.active_calls_panel, text="ACTIVE CALLS", bg=PANEL, fg=CYAN,
#                  font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(9, 5))
#         if not self.active_agent_calls:
#             tk.Label(self.active_calls_panel, text="No active demo calls. Start audio/video from an employee row.",
#                      bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=12, pady=(0, 8))
#             return
#         tiles = tk.Frame(self.active_calls_panel, bg=PANEL)
#         tiles.pack(fill="both", expand=True, padx=7, pady=(0, 7))
#         for index, (key, call) in enumerate(self.active_agent_calls.items()):
#             tile = tk.Frame(tiles, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
#             tile.grid(row=index // 3, column=index % 3, sticky="nsew", padx=3, pady=3)
#             tiles.grid_columnconfigure(index % 3, weight=1, uniform="calltiles")
#             employee = call["employee"]
#             mode = call["mode"]
#             tk.Label(tile, text=employee["name"], bg=PANEL2, fg=TEXT,
#                      font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=9, pady=(7, 1))
#             tk.Label(tile, text=f"ON CALL  /  {mode.upper()}", bg=PANEL2, fg=GREEN,
#                      font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=9, pady=1)
#             tk.Label(tile, text="DEMO — NOT CONNECTED", bg=PANEL2, fg=AMBER,
#                      font=("Segoe UI", 7)).pack(anchor="w", padx=9, pady=(1, 5))
#             if mode == "video":
#                 tk.Label(tile, text="VIDEO PREVIEW", bg="#102c3e", fg=MUTED,
#                          font=("Segoe UI", 8, "bold"), height=3).pack(fill="x", padx=8, pady=(0, 5))
#             tk.Button(tile, text="END CALL", command=lambda call_key=key: self._end_agent_call(call_key),
#                       bg="#542534", fg="#ff9baa", activebackground="#6a3043",
#                       activeforeground="white", relief="flat", padx=10, pady=4,
#                       font=("Segoe UI", 7, "bold"), cursor="hand2").pack(anchor="e", padx=8, pady=(0, 7))

#     def _end_agent_call(self, key):
#         call = self.active_agent_calls.pop(key, None)
#         call_window = self.agent_call_windows.pop(key, None)
#         if call_window and call_window.winfo_exists():
#             call_window.destroy()
#         if call and getattr(self, "assistant", None):
#             if self.assistant.active_agent_call_name and self.assistant.active_agent_call_name.casefold() == key:
#                 self.assistant.active_agent_call_name = None
#         self._render_active_calls()
#         self._render_tracker_sections()
#         self._render_dashboard_employees()
#         if call:
#             self._set_activity(f"Demo call ended with {call['employee']['name']}")

#     def _set_agent_call_mode(self, key, mode):
#         call = self.active_agent_calls.get(key)
#         if not call:
#             self._set_activity("There is no active call to change")
#             return False
#         if call["mode"] == mode:
#             return True
#         call["mode"] = mode
#         old_window = self.agent_call_windows.pop(key, None)
#         if old_window and old_window.winfo_exists():
#             old_window.destroy()
#         self._render_active_calls()
#         self._render_tracker_sections()
#         self._render_dashboard_employees()
#         self._open_agent_call_window(call["employee"], mode, key)
#         if getattr(self, "assistant", None):
#             self.assistant.active_agent_call_name = call["employee"]["name"]
#         self._set_activity(f"Demo call with {call['employee']['name']} changed to {mode}")
#         return True

#     def _start_agent_call_by_name(self, name, mode):
#         self.employee_filter = "All"
#         self._open_agent_tracker()
#         employee = self._find_demo_employee(name)
#         if employee is None:
#             if getattr(self, "assistant", None):
#                 self.assistant.active_agent_call_name = None
#             self._set_activity(f"Employee not found in demo roster: {name}")
#             return False
#         self._show_call_prototype(employee, mode)
#         return True

#     def _prepare_agent_call_by_name(self, name):
#         self.employee_filter = "All"
#         self._open_agent_tracker()
#         employee = self._find_demo_employee(name)
#         if employee is None:
#             self._set_activity(f"Employee not found in demo roster: {name}")
#             return False
#         self.pending_call_employee = employee
#         self._render_tracker_sections()
#         self.agent_tracker_window.deiconify()
#         self.agent_tracker_window.lift()
#         self._set_activity(f"{employee['name']} selected. Say call audio or call video.")
#         return True

#     def _find_demo_employee(self, name):
#         normalized = " ".join(name.casefold().replace(".", " ").split())
#         normalized = re.sub(r"^(?:me|the)\s+", "", normalized)
#         for person in self.agent_people:
#             candidate = person["name"].casefold()
#             if candidate == normalized or normalized in candidate or candidate in normalized:
#                 return person
#         from difflib import SequenceMatcher
#         matches = sorted(self.agent_people,
#                          key=lambda person: SequenceMatcher(
#                              None, normalized, person["name"].casefold()).ratio(),
#                          reverse=True)
#         if matches and SequenceMatcher(
#                 None, normalized, matches[0]["name"].casefold()).ratio() >= 0.58:
#             return matches[0]
#         return None

#     def _end_agent_call_by_name(self, name):
#         if name.strip().casefold() in {"all", "everyone", "all calls"}:
#             self.active_agent_calls.clear()
#             for window in self.agent_call_windows.values():
#                 if window.winfo_exists():
#                     window.destroy()
#             self.agent_call_windows.clear()
#             self.pending_call_employee = None
#             if getattr(self, "assistant", None):
#                 self.assistant.active_agent_call_name = None
#             self._render_active_calls()
#             self._render_tracker_sections()
#             self._render_dashboard_employees()
#             self._set_activity("All demo calls ended")
#             return True
#         if name.strip().casefold() == "active" and self.active_agent_calls:
#             key = next(iter(self.active_agent_calls))
#             self._end_agent_call(key)
#             return True
#         key = next((call_key for call_key, call in self.active_agent_calls.items()
#                     if name.strip().casefold() in call["employee"]["name"].casefold()), None)
#         if key is None:
#             self._set_activity(f"No active demo call found for {name}")
#             return False
#         self._end_agent_call(key)
#         return True

#     def _set_activity(self, text):
#         self.activity_title.config(text=text)

#     def _update_command_status(self, app, status, detail=""):
#         if status == "closed":
#             row = self.command_rows.pop(app, None)
#             if row:
#                 row.destroy()
#             if not self.command_rows:
#                 self.command_empty.pack(anchor="w", padx=4, pady=2)
#             return
#         self.command_empty.pack_forget()
#         row = self.command_rows.get(app)
#         if row is None:
#             row = tk.Frame(self.command_list, bg=PANEL2)
#             row.pack(fill="x", padx=2, pady=2)
#             name = tk.Label(row, text=app, bg=PANEL2, fg=TEXT,
#                             font=("Segoe UI", 7, "bold"), anchor="w")
#             name.pack(side="left", fill="x", expand=True, padx=6, pady=5)
#             state = tk.Label(row, bg=PANEL2, font=("Segoe UI", 7, "bold"))
#             state.pack(side="right", padx=6)
#             row.name_label = name
#             row.state_label = state
#             self.command_rows[app] = row
#         row.state_label.config(text=status.upper(),
#                                fg=GREEN if status == "open" else AMBER)
#         if status != "open" and detail:
#             row.name_label.config(text=f"{app}  /  {detail}")

#     def _update_command_scroll_region(self, _event=None):
#         self.command_canvas.configure(scrollregion=self.command_canvas.bbox("all"))

#     def _resize_command_list(self, event):
#         self.command_canvas.itemconfigure(self.command_list_window, width=event.width)

#     def _scroll_command_list(self, event):
#         left = self.command_canvas.winfo_rootx()
#         top = self.command_canvas.winfo_rooty()
#         right = left + self.command_canvas.winfo_width()
#         bottom = top + self.command_canvas.winfo_height()
#         if left <= event.x_root <= right and top <= event.y_root <= bottom:
#             self.command_canvas.yview_scroll(int(-event.delta / 120), "units")

#     def _set_state(self, state):
#         self.state = state
#         self.core.set_state(state)
#         if self.sidebar_hologram and self.sidebar_hologram.winfo_exists():
#             self.sidebar_hologram.set_state(state)
#         if self.hologram_status and self.hologram_status.winfo_exists():
#             status_text = {"idle": "HEY JARVIS  /  READY",
#                            "listening": "HEY JARVIS  /  LISTENING",
#                            "thinking": "JARVIS  /  THINKING",
#                            "speaking": "JARVIS  /  SPEAKING",
#                            "error": "VOICE  /  CHECK MICROPHONE"}
#             self.hologram_status.config(text=status_text.get(state, "HEY JARVIS  /  LISTENING"),
#                                         fg=RED if state == "error" else CYAN if state in ("thinking", "speaking") else GREEN)
#         if self.mini_avatar and self.mini_avatar.winfo_exists():
#             self.mini_avatar.set_state(state)
#         labels = {"idle": ("SYSTEM STATUS  /  OPTIMAL", GREEN),
#                   "listening": ("VOICE STATUS  /  LISTENING", CYAN),
#                   "thinking": ("AI CORE  /  PROCESSING", CYAN),
#                   "speaking": ("VOICE STATUS  /  SPEAKING", CYAN),
#                   "error": ("SYSTEM ALERT  /  CHECK VOICE", RED)}
#         text, color = labels.get(state, labels["idle"])
#         self.status_badge.config(text=text, fg=color)
#         if state == "listening":
#             self.talk_button.config(text="ALWAYS LISTENING  /  SAY 'HEY JARVIS'")
#         elif state == "thinking":
#             self.talk_button.config(text="JARVIS IS THINKING...")
#             self._set_activity("Voice input received - preparing a reply")
#         elif state == "speaking":
#             self.talk_button.config(text="JARVIS IS SPEAKING...")
#             self._set_activity("Jarvis is replying aloud")
#         elif state == "error":
#             self._set_activity("Check microphone access and internet connection")
#         elif state == "idle":
#             self.talk_button.config(text="WAKE WORD ACTIVE  /  SAY 'HEY JARVIS'")

#     def _process_events(self):
#         try:
#             while True:
#                 event = self.events.get_nowait()
#                 kind = event[0]
#                 if kind == "state":
#                     self._set_state(event[1])
#                 elif kind == "message":
#                     role, message = event[1], event[2]
#                     if role == "you":
#                         self.command_latest.config(text=message)
#                         self.command_result.config(text="PROCESSING", fg=CYAN)
#                         self._set_activity("I heard you - thinking of a reply")
#                     elif role == "jarvis":
#                         if self.command_result.cget("text") == "PROCESSING":
#                             self.command_result.config(text="COMPLETED", fg=GREEN)
#                         self._set_activity("Jarvis replied aloud")
#                     else:
#                         self._set_activity(message)
#                 elif kind == "command_status":
#                     self._update_command_status(event[1], event[2], event[3])
#                 elif kind == "error":
#                     self._set_activity(event[1])
#                     self._set_state("error")
#                 elif kind == "camera_photo":
#                     self._display_captured_photo(event[1])
#                 elif kind == "ui":
#                     if event[1] == "agent_tracker":
#                         self._open_agent_tracker()
#                     elif event[1] == "close_agent_tracker":
#                         self._close_agent_tracker()
#                     elif event[1] == "prepare_agent_call":
#                         self._prepare_agent_call_by_name(event[2])
#                     elif event[1] == "start_agent_call":
#                         self._start_agent_call_by_name(event[2], event[3])
#                     elif event[1] == "set_agent_call_mode":
#                         active_key = next(iter(self.active_agent_calls), None)
#                         if active_key:
#                             self._set_agent_call_mode(active_key, event[2])
#                     elif event[1] == "focus_agent_call":
#                         call_key = event[2].casefold()
#                         call_window = self.agent_call_windows.get(call_key)
#                         if call_window and call_window.winfo_exists():
#                             call_window.deiconify()
#                             call_window.lift()
#                     elif event[1] == "end_agent_call":
#                         self._end_agent_call_by_name(event[2])
#                     elif event[1] == "minimize":
#                         self._show_mini()
#                     elif event[1] == "restore":
#                         self._restore_main()
#                     elif event[1] == "maximize":
#                         self._maximize_main()
#                     elif event[1] == "start_camera":
#                         self._start_embedded_camera()
#                     elif event[1] == "stop_camera":
#                         self._stop_embedded_camera()
#                     elif event[1] == "member_gallery":
#                         self._open_member_gallery(autoplay=True)
#                     elif event[1] == "close_member_gallery":
#                         self._close_member_gallery()
#                     elif event[1] == "exit_jarvis":
#                         self.root.after(5000, self.close)
#                     elif event[1] == "restart_jarvis":
#                         self.root.after(5000, self._restart_jarvis)
#                 elif kind == "voice_done":
#                     self.voice_active = False
#                     if self.state != "error":
#                         self._set_state("error")
#         except queue.Empty:
#             pass
#         if not self.closed:
#             self.root.after(80, self._process_events)

#     def _refresh_clock_and_metrics(self):
#         if self.closed:
#             return
#         now = datetime.now()
#         self.clock.config(text=f"{now.strftime('%A, %d %B %Y')}\n{now.strftime('%I:%M:%S %p')}")
#         data = snapshot()
#         for key, (canvas, color, title) in self.metrics.items():
#             value = data.get(key, "N/A")
#             self._draw_gauge(canvas, title, value, color)
#         self.root.after(1500, self._refresh_clock_and_metrics)

#     def _on_minimize(self, _event=None):
#         self.root.after(120, self._check_minimized)

#     def _check_minimized(self):
#         if not self.closed and self.root.state() == "iconic":
#             self._show_mini()

#     def _track_main_window_state(self, _event=None):
#         state = self.root.state()
#         if not self.mini_mode and state in ("normal", "zoomed"):
#             self.main_window_state = state

#     def _show_mini(self):
#         if self.closed:
#             return
#         state = self.root.state()
#         if state in ("normal", "zoomed"):
#             self.main_window_state = state
#         if self.mini_window and self.mini_window.winfo_exists():
#             self.mini_mode = True
#             self.root.withdraw()
#             self.mini_window.deiconify()
#             self.mini_window.lift()
#             return
#         self.root.withdraw()
#         mini = tk.Toplevel(self.root)
#         self.mini_window = mini
#         self.mini_mode = True
#         mini.title("Jarvis")
#         x = max(8, self.root.winfo_screenwidth() - 240)
#         y = max(8, self.root.winfo_screenheight() - 320)
#         mini.geometry(f"220x270+{x}+{y}")
#         mini.resizable(False, False)
#         mini.configure(bg=BG)
#         mini.attributes("-topmost", True)
#         mini.protocol("WM_DELETE_WINDOW", self._restore_main)
#         photo_path = Path(__file__).parent / "assets" / "jarvis_hologram.jfif"
#         hologram = HologramAvatar(mini, mode="photo", image_path=photo_path,
#                                   width=220, height=270)
#         self.mini_avatar = hologram
#         hologram.pack(fill="both", expand=True, padx=2, pady=2)
#         menu = tk.Menu(mini, tearoff=False)
#         menu.add_command(label="Open Jarvis", command=self._restore_main)
#         menu.add_command(label="Quit Jarvis", command=self.close)
#         hologram.bind("<Button-3>", lambda event: menu.tk_popup(event.x_root, event.y_root))
#         hologram.bind("<ButtonPress-1>", self._start_mini_drag)
#         hologram.bind("<B1-Motion>", self._move_mini)
#         hologram.bind("<ButtonRelease-1>", self._finish_mini_drag)
#         mini.bind("<ButtonPress-1>", self._start_mini_drag)
#         mini.bind("<B1-Motion>", self._move_mini)
#         mini.bind("<ButtonRelease-1>", self._finish_mini_drag)

#     def _start_mini_drag(self, event):
#         self._mini_drag = (event.x_root, event.y_root,
#                            self.mini_window.winfo_x(), self.mini_window.winfo_y())

#     def _move_mini(self, event):
#         if not hasattr(self, "_mini_drag"):
#             return
#         start_x, start_y, window_x, window_y = self._mini_drag
#         dx, dy = event.x_root - start_x, event.y_root - start_y
#         self.mini_window.geometry(f"+{window_x + dx}+{window_y + dy}")

#     def _finish_mini_drag(self, event):
#         if not hasattr(self, "_mini_drag"):
#             return
#         start_x, start_y, _window_x, _window_y = self._mini_drag
#         moved = abs(event.x_root - start_x) + abs(event.y_root - start_y) > 8
#         del self._mini_drag
#         if not moved:
#             self._restore_main()

#     def _restore_main(self):
#         if self.mini_window and self.mini_window.winfo_exists():
#             self.mini_window.destroy()
#         self.mini_window = None
#         self.mini_avatar = None
#         self.mini_mode = False
#         self.root.deiconify()
#         self.root.state(self.main_window_state)
#         self.root.lift()

#     def _maximize_main(self):
#         self.main_window_state = "zoomed"
#         self._restore_main()
#         self.root.state("zoomed")

#     @staticmethod
#     def _draw_gauge(canvas, title, value, color):
#         canvas.delete("all")
#         canvas.create_oval(13, 7, 73, 67, outline="#19364a", width=6)
#         try:
#             amount = float(value.rstrip("%"))
#             extent = -min(359, max(0, amount*3.6))
#         except (ValueError, AttributeError):
#             amount, extent = 0, 0
#         canvas.create_arc(13, 7, 73, 67, start=90, extent=extent,
#                           style="arc", outline=color, width=6)
#         canvas.create_text(43, 31, text=value, fill=TEXT,
#                            font=("Segoe UI", 11, "bold"))
#         canvas.create_text(43, 48, text=title, fill=MUTED,
#                            font=("Segoe UI", 7, "bold"))

#     def close(self):
#         self.closed = True
#         if hasattr(self, "assistant"):
#             self.assistant.close()
#         if self.camera_process and self.camera_process.poll() is None:
#             try:
#                 self.camera_process.terminate()
#                 self.camera_process.wait(timeout=3)
#             except (OSError, subprocess.TimeoutExpired):
#                 try:
#                     self.camera_process.kill()
#                 except OSError:
#                     pass
#         if self.gallery_after_id:
#             self.root.after_cancel(self.gallery_after_id)
#             self.gallery_after_id = None
#         if self.mini_window and self.mini_window.winfo_exists():
#             self.mini_window.destroy()
#         self.root.destroy()

#     def _restart_jarvis(self):
#         app_script = Path(__file__).resolve()
#         app_folder = app_script.parent
#         self.close()
#         subprocess.Popen([sys.executable, str(app_script)], cwd=str(app_folder),
#                          close_fds=True)


# if __name__ == "__main__":
#     root = tk.Tk()
#     app = JarvisWindow(root)
#     root.mainloop()



"""JARVIS command-center desktop interface. Run with: python jarvis.py"""

from datetime import datetime, timedelta
import calendar
import ctypes
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import simpledialog
import urllib.request
import webbrowser
import zipfile
from tkinter import ttk
from PIL import Image, ImageOps, ImageTk
PROJECT_ROOT = Path(__file__).resolve().parents[2]

from components.data.jarvis_data import load_json, save_json

# Python 3.14 Windows bundles Tcl/Tk scripts in zip files. Tcl itself cannot
# read those archives as a script directory, so unpack them once into temp.
_tcl_root = Path(sys.base_prefix) / "tcl"
_tcl_runtime = Path(tempfile.gettempdir()) / f"jarvis-tcl-{sys.version_info.major}{sys.version_info.minor}"
for _archive_name, _member, _env_name, _entry in (
        ("libtcl*.zip", "tcl_library", "TCL_LIBRARY", "init.tcl"),
        ("libtk*.zip", "tk_library", "TK_LIBRARY", "tk.tcl")):
    _configured = Path(os.environ.get(_env_name, ""))
    if _configured.joinpath(_entry).is_file():
        continue
    _resource_dir = next((_path for _path in _tcl_root.glob(_archive_name)), None)
    if _resource_dir is None:
        _resource_dir = next((_path for _path in _tcl_root.iterdir()
                              if _path.is_dir() and (_path / _entry).is_file()), None)
        if _resource_dir is not None:
            os.environ[_env_name] = str(_resource_dir)
        continue
    _destination = _tcl_runtime / _member
    if not (_destination / _entry).is_file():
        _tcl_runtime.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(_resource_dir) as _archive:
            _archive.extractall(_tcl_runtime)
    os.environ[_env_name] = str(_destination)

from assistant import JarvisAssistant
from components.avatar.avatar import HologramAvatar
from components.system.system_info import snapshot


from components.theme.ui_theme import (
    AMBER, BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, SIDEBAR, TEXT,
)


class JarvisWindow(
        CameraWindowsMixin, ConversationWindowsMixin, PerformanceWindowsMixin,
        CalendarWindowsMixin, MeetingWindowsMixin, ProjectWindowsMixin,
        TaskWindowsMixin, AgentsWindowsMixin, WorkspaceWindowsMixin,
        MiniWindowsMixin, EmployeeIntelligenceMixin):
    def __init__(self, root):
        self.root = root
        self.root.withdraw()
        self.root.title("J.A.R.V.I.S. | Command Center")
        self.root.geometry("1536x900")
        self.root.minsize(1120, 720)
        self.root.configure(bg=BG)
        self.events = queue.Queue()
        self.state = "listening"
        self.voice_active = True
        self.conversation_path = PROJECT_ROOT / "assets" / "Jarvis_Task" / "jarvis_conversation.json"
        self.conversation_window = None
        self.conversation_text = None
        self.closed = False
        self.metrics = {}
        self.member_photo_dir = PROJECT_ROOT / "assets" / "member_photos"
        self.camera_preview_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.jpg"
        self.camera_status_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.status"
        self.camera_log_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.log"
        self.camera_stop_path = Path(tempfile.gettempdir()) / f"jarvis-camera-{os.getpid()}.stop"
        self.camera_process = None
        self.agent_tracker_window = None
        self.task_window = None
        self.task_items = []
        self.workspace_windows = {}
        self.workspace_widgets = {}
        self.voice_control_window = None
        self.voice_control_panel = None
        self.face_recognition_window = None
        self.face_recognition_view = None
        self.face_recognition_resume_camera = False
        self.hd_camera_window = None
        self.hd_camera_view = None
        self.hd_camera_resume_dashboard_camera = False
        json_dir = PROJECT_ROOT / "assets" / "json"
        json_dir.mkdir(parents=True, exist_ok=True)
        self.workspace_data_path = json_dir / "jarvis_workspace_data.json"
        self.task_data_path = json_dir / "jarvis_tasks.json"
        self.task_archive_path = json_dir / "jarvis_tasks_archive.json"
        self.workspace_data = self._load_workspace_data()
        self.task_items = self._load_task_data()
        self.task_archive = self._load_task_archive()
        self.agent_people = [
            {"emp_id": "EMP001", "name": "Munendra", "department": "IT", "status": "Active"},
            {"emp_id": "EMP002", "name": "Rahul Sharma", "department": "IT", "status": "Active"},
            {"emp_id": "EMP003", "name": "Priya Nair", "department": "HR", "status": "Break"},
            {"emp_id": "EMP004", "name": "Amit Sharma", "department": "Design", "status": "Active"},
            {"emp_id": "EMP005", "name": "Neha Verma", "department": "IT", "status": "Active"},
            {"emp_id": "EMP006", "name": "Sneha Reddy", "department": "Operations", "status": "Off"},
        ]
        self._merge_workspace_tasks()
        self.active_agent_calls = {}
        self.employee_filter = "All"
        self.pending_call_employee = None
        self.agent_call_windows = {}
        self.camera_deadline = None
        self.camera_capture_path = None
        self.camera_auto_saved = False
        self.camera_auto_capture_seconds = 0
        self.camera_preview_mtime = 0
        self.camera_preview_image = None
        self.camera_fullscreen_window = None
        self.camera_fullscreen_image = None
        self.camera_fullscreen_poll_id = None
        self.camera_poll_id = None
        self.gallery_window = None
        self.gallery_paths = []
        self.gallery_index = 0
        self.gallery_image = None
        self.gallery_after_id = None
        self.gallery_autoplay = False
        self.mini_avatar = None
        self.sidebar_hologram = None
        self.mini_mode = False
        self.main_window_state = "zoomed"
        self.meeting_joined = False
        self.meeting_muted = False
        self.meeting_camera_on = True
        self._set_theme()
        self._build_layout()
        self.assistant = JarvisAssistant(self.events.put)
        self.voice_service = VoiceCommandService(self.assistant)
        self._refresh_local_status()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<Unmap>", self._on_minimize)
        self.root.bind("<Configure>", self._track_main_window_state)
        self.mini_window = None
        self.root.after(80, self._process_events)
        self._refresh_clock_and_metrics()
        self.auth_window = FaceAuthenticationWindow(
            self.root, PROJECT_ROOT, self._on_face_authenticated, self.close,
            self._on_face_not_matched,
            employee_details=self._face_employee_details(),
            on_face_matched=self._on_face_matched,
            on_face_frame_matched=self._record_face_attendance)

    def _on_face_authenticated(self):
        auth_window = self.auth_window
        self.auth_window = None
        if auth_window:
            auth_window.close()
        if self.closed:
            return
        self.root.deiconify()
        self.root.state("zoomed")
        if getattr(self, "face_attendance_notice", None):
            self._set_activity(self.face_attendance_notice)
        self.assistant.startup_greeting()
        self.voice_service.start_listening()

    def _on_face_not_matched(self):
        if not self.closed:
            self.assistant.announce_face_mismatch()

    def _on_face_matched(self):
        if not self.closed:
            self.assistant.announce_face_match()

    def _record_face_attendance(self, employee_id, frame):
        if not employee_id:
            self.face_attendance_notice = (
                "Face login succeeded, but attendance was not recorded: "
                "no employee ID is linked to this face.")
            return
        try:
            service = self._get_employee_service()
            employee = service.get_employee(employee_id)
            if not employee.face_consent_at:
                self.face_attendance_notice = (
                    f"Face login succeeded, but attendance for {employee_id} "
                    "was not recorded: face consent is required.")
                return
            if not service.has_face_profile(employee_id):
                self.face_attendance_notice = (
                    f"Face login succeeded, but attendance for {employee_id} "
                    "was not recorded: enroll an employee Face ID first.")
                return

            record = service.current_attendance(employee_id)
            if record:
                if not service.face_matches(employee_id, frame):
                    self.face_attendance_notice = (
                        f"Face login succeeded, but the open attendance for "
                        f"{employee_id} belongs to a different face.")
                    return
                action = "Attendance already open"
            else:
                record = service.check_in(
                    employee_id, frame=frame, actor="startup-face-recognition")
                action = "Attendance checked in"

            start = datetime.fromisoformat(record.check_in_at)
            expected_end = start + timedelta(hours=9)
            self.face_attendance_notice = (
                f"{action}: {employee_id} at {start.strftime('%I:%M %p')}; "
                f"expected end {expected_end.strftime('%I:%M %p')}. "
                "Checkout remains open until the employee checks out.")
        except (EmployeeIntelligenceError, OSError, RuntimeError, ValueError) as exc:
            self.face_attendance_notice = (
                f"Face login succeeded, but attendance was not recorded: {exc}")

    def _face_employee_details(self):
        employee = next(
            (person for person in self.agent_people if person.get("emp_id") == "EMP001"),
            self.agent_people[0])
        open_tasks = sum(
            1 for task in self.task_items
            if task.get("status", "").casefold() != "done"
            and (task.get("assignee_emp_id") == employee["emp_id"]
                 or task.get("assignee", "").casefold() == employee["name"].casefold()))
        return {
            "name": "Munendra Singh",
            "role": "Software Engineer",
            "employee_id": employee["emp_id"],
            "department": employee["department"],
            "status": employee["status"],
            "open_tasks": open_tasks,
        }

    def _set_theme(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Vertical.TScrollbar", background=PANEL2, troughcolor=BG,
                        bordercolor=PANEL, arrowcolor=CYAN)

    def _panel(self, parent, title, subtitle=None, **grid_options):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        if grid_options:
            panel.grid(**grid_options)
        titlebar = tk.Frame(panel, bg=PANEL)
        titlebar.pack(fill="x", padx=11, pady=(9, 5))
        tk.Label(titlebar, text=title.upper(), bg=PANEL, fg="#a8c9d8",
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        if subtitle:
            tk.Label(titlebar, text=subtitle.upper(), bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 7, "bold")).pack(side="right")
        body = tk.Frame(panel, bg=PANEL)
        body.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        panel.body = body
        return panel

    def _build_layout(self):
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        self.sidebar = tk.Frame(self.root, width=260, bg=SIDEBAR,
                                highlightbackground=EDGE, highlightthickness=1)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        tk.Label(self.sidebar, text="J A R V I S", bg=SIDEBAR, fg=CYAN,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=13, pady=(11, 1))
        tk.Label(self.sidebar, text="C O M M A N D   C E N T E R", bg=SIDEBAR,
                 fg=MUTED, font=("Segoe UI", 6, "bold")).pack(anchor="w", padx=14, pady=(0, 8))

        self.sidebar_sections = tk.Frame(self.sidebar, bg=SIDEBAR,
                                        highlightbackground=EDGE, highlightthickness=1)
        self.sidebar_sections.pack(fill="x", expand=False, padx=7, pady=(0, 2))
        self.sidebar_sections.grid_columnconfigure(0, weight=1, uniform="sidebar-halves")
        self.sidebar_sections.grid_columnconfigure(1, weight=1, uniform="sidebar-halves")
        self.sidebar_sections.grid_rowconfigure(0, weight=1)
        menu_column = tk.Frame(self.sidebar_sections, bg=PANEL,
                               highlightbackground=EDGE, highlightthickness=1)
        menu_column.grid(row=0, column=0, sticky="nsew", padx=(5, 3), pady=5)
        status_column = tk.Frame(self.sidebar_sections, bg=PANEL,
                                 highlightbackground=EDGE, highlightthickness=1)
        status_column.grid(row=0, column=1, sticky="nsew", padx=(3, 5), pady=5)

        nav_icons = {
            "Command Center": "⌂", "AI Core": "◉",
            "Agents": "♟", "Task Management": "▣",
            "Project Tracking": "▥", "Performance Analytics": "▥",
            "Meetings & Calendar": "▦", "Alerts & Notifications": "♢",
            "Tools & Skills": "⚒", "Timesheet": "◷", "Profile": "●",
            "Employees": "♙",
        }
        self.nav_buttons = []
        for index, item in enumerate(("Command Center", "AI Core", "Agents", "Task Management",
                                      "Project Tracking", "Performance Analytics", "Meetings & Calendar",
                                      "Alerts & Notifications", "Tools & Skills", "Timesheet", "Profile",
                                      "Employees")):
            label = f"{nav_icons[item]}  {item}"
            if item == "Alerts & Notifications":
                label = f"{nav_icons[item]}  Alerts & Notifications   3"
            button = tk.Button(menu_column, text=label, anchor="w",
                               command=lambda text=item: self._nav(text),
                               bg=PANEL2 if index == 0 else SIDEBAR,
                               fg=CYAN if index == 0 else TEXT,
                               activebackground=PANEL2, activeforeground=CYAN,
                               relief="flat", bd=0, padx=7, pady=7,
                               font=("Segoe UI Symbol", 8, "bold" if index == 0 else "normal"),
                               cursor="hand2")
            button.pack(fill="x", padx=1, pady=1)
            self.nav_buttons.append((button, label, item))

        self._build_camera_panel(status_column)
        self._build_local_status(status_column)

        self._build_sidebar_hologram()

        self.content = tk.Frame(self.root, bg=BG)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(1, weight=1)

        self._build_header()
        self.workspace_area = tk.Frame(self.content, bg=BG)
        self.workspace_area.grid(row=1, column=0, sticky="nsew", padx=7, pady=3)
        self.workspace_area.grid_columnconfigure(0, weight=1)
        self.workspace_area.grid_rowconfigure(0, weight=1)
        self.window_manager = MDIWindowManager(
            self.workspace_area,
            on_show=self._show_mdi_workspace,
            on_dashboard=self._show_dashboard_view)
        self._build_dashboard()
        self._build_footer()
        self._ensure_holograms_visible()

    def _show_mdi_workspace(self):
        dashboard = getattr(self, "dashboard", None)
        if dashboard and dashboard.winfo_exists():
            dashboard.grid_remove()

    def _show_dashboard_view(self):
        dashboard = getattr(self, "dashboard", None)
        if dashboard and dashboard.winfo_exists():
            dashboard.grid()
            dashboard.tkraise()

    def _build_local_status(self, parent):
        """Use one bordered panel and match the menu column's height."""
        titlebar = tk.Frame(parent, bg=PANEL)
        titlebar.pack(fill="x", padx=8, pady=(12, 8))
        tk.Label(titlebar, text="LOCAL STATUS", bg=PANEL, fg="#a8c9d8",
                 font=("Segoe UI", 8, "bold")).pack(side="left")
        tk.Label(titlebar, text="●  LIVE", bg=PANEL, fg=GREEN,
                 font=("Segoe UI", 7, "bold")).pack(side="right")
        self.location_value = self._status_line(parent, "LOCATION", "Checking...", CYAN)
        self.weather_value = self._status_line(parent, "WEATHER", "Checking...", TEXT)
        self.internet_value = self._status_line(parent, "INTERNET", "Checking...", AMBER)

    @staticmethod
    def _status_line(parent, title, value, color):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", padx=4, pady=3)
        icons = {"LOCATION": "\U0001F4CD", "WEATHER": "\U0001F324", "INTERNET": "\U0001F310"}
        tk.Label(row, text=icons.get(title, ""), bg=PANEL, fg=CYAN,
                 font=("Segoe UI Emoji", 8)).pack(side="left", padx=(0, 4))
        tk.Label(row, text=title, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 6, "bold")).pack(side="left", anchor="w")
        value_label = tk.Label(row, text=value, bg=PANEL, fg=color,
                               font=("Segoe UI", 7, "bold"), anchor="w",
                               justify="left", wraplength=95)
        value_label.pack(fill="x", anchor="w")
        return value_label

    def _build_sidebar_hologram(self):
        panel = self._panel(self.sidebar, "JARVIS HOLOGRAM", "ACTIVE")
        panel.pack(side="top", fill="x", padx=6, pady=(5, 4))
        self.sidebar_hologram = HologramAvatar(panel.body, mode="human", height=185)
        self.sidebar_hologram.pack(fill="both", expand=True, padx=2, pady=2)
        self.hologram_status = tk.Label(panel.body, text="HEY JARVIS  /  LISTENING",
                                        bg=PANEL, fg=GREEN,
                                        font=("Segoe UI", 7, "bold"))
        self.hologram_status.pack(pady=(0, 6))

    def _ensure_holograms_visible(self):
        core = getattr(self, "core", None)
        if core and core.winfo_exists():
            core.grid()
            core.update_idletasks()
        sidebar = getattr(self, "sidebar_hologram", None)
        fullscreen = getattr(self, "camera_fullscreen_window", None)
        if sidebar and sidebar.winfo_exists():
            if not (fullscreen and fullscreen.winfo_exists()):
                sidebar.pack(fill="both", expand=True, padx=2, pady=2)
            sidebar.update_idletasks()

    def _refresh_local_status(self):
        """Fetch IP-based city, current weather and internet status off the UI thread."""
        if self.closed:
            return

        def fetch_status():
            location = JarvisAssistant._network_location()
            weather = "Unavailable"
            if location:
                report = JarvisAssistant._weather_summary(location)
                prefix = f"In {location}, it is "
                if report.startswith(prefix):
                    match = re.search(r"it is (.+?) and ([\d.]+) degrees Celsius", report)
                    if match:
                        weather = f"{match.group(2)} C {match.group(1).title()}"
                elif not report.startswith("I couldn't"):
                    weather = report[:28]
            try:
                request = urllib.request.Request(
                    "https://connectivitycheck.gstatic.com/generate_204",
                    headers={"User-Agent": "Jarvis/1.0"})
                with urllib.request.urlopen(request, timeout=5):
                    online = True
            except (OSError, TimeoutError):
                online = False
            try:
                self.root.after(0, lambda: self._show_local_status(location, weather, online))
            except tk.TclError:
                pass

        threading.Thread(target=fetch_status, daemon=True, name="jarvis-local-status").start()
        self.root.after(600000, self._refresh_local_status)

    def _show_local_status(self, location, weather, online):
        if self.closed:
            return
        self.location_value.config(text=location or "Unavailable", fg=CYAN if location else AMBER)
        self.weather_value.config(text=weather, fg=TEXT if location else AMBER)
        self.internet_value.config(text="Connected" if online else "Offline",
                                   fg=GREEN if online else RED)

    def _set_dashboard_camera(self, enabled):
        if enabled:
            self._start_embedded_camera(auto_capture=False)
        else:
            self._stop_embedded_camera()

    def _start_embedded_camera(self, auto_capture=True):
        if self.closed or (self.camera_process and self.camera_process.poll() is None):
            return
        helper = PROJECT_ROOT / "components" / "camera_feature" / "camera_capture.ps1"
        if not helper.is_file():
            self.camera_live_badge.config(text="UNAVAILABLE", fg=RED)
            self.camera_timer_label.config(text="CAMERA HELPER NOT FOUND", fg=RED)
            return
        try:
            self.camera_auto_capture_seconds = 30 if auto_capture else 0
            if auto_capture:
                self.member_photo_dir.mkdir(parents=True, exist_ok=True)
            for old_file in (self.camera_status_path, self.camera_preview_path, self.camera_stop_path):
                try:
                    old_file.unlink()
                except FileNotFoundError:
                    pass
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.camera_capture_path = self.member_photo_dir / f"Jarvis_{stamp}.jpg"
            self.camera_auto_saved = False
            self.camera_deadline = None
            command = [
                "powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                "-File", str(helper),
                "-PreviewPath", str(self.camera_preview_path),
                "-CapturePath", str(self.camera_capture_path),
                "-StatusPath", str(self.camera_status_path),
                "-StopPath", str(self.camera_stop_path),
                "-AutoCaptureSeconds", str(self.camera_auto_capture_seconds),
                "-IntervalMilliseconds", "1800",
            ]
            self.camera_process = subprocess.Popen(
                command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.camera_live_badge.config(text="STARTING", fg=AMBER)
            self.camera_preview_image = None
            self.camera_preview_label.config(text="Starting camera...", image="")
            self.camera_timer_label.config(text="CAMERA STARTING...", fg=CYAN)
            self.camera_settings_button.pack_forget()
            self.status_badge.config(text="CAMERA STARTING", fg=AMBER)
            if auto_capture:
                self._set_activity(
                    "Camera preview is active. Auto photo in 30 seconds; "
                    "say Stop Camera to turn it off.")
            else:
                self._set_activity(
                    "Dashboard camera preview is active. No photo is being saved.")
            if self.camera_poll_id:
                self.root.after_cancel(self.camera_poll_id)
            self._refresh_camera_panel()
        except (OSError, subprocess.SubprocessError) as exc:
            self.camera_process = None
            self.camera_deadline = None
            self.camera_auto_capture_seconds = 0
            self.camera_live_badge.config(text="CAMERA ERROR", fg=RED)
            self.camera_timer_label.config(text=str(exc)[:30], fg=RED)
            self.camera_preview_label.config(text="Camera could not start", image="")

    def _stop_embedded_camera(self):
        if getattr(self, "camera_fullscreen_window", None):
            self._close_camera_fullscreen()
        process = self.camera_process
        self.camera_deadline = None
        self.camera_process = None
        self.camera_auto_capture_seconds = 0
        if process and process.poll() is None:
            try:
                self.camera_stop_path.write_text("stop", encoding="utf-8")
                process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    process.kill()
                except OSError:
                    pass
        if self.camera_poll_id:
            try:
                self.root.after_cancel(self.camera_poll_id)
            except tk.TclError:
                pass
            self.camera_poll_id = None
        if hasattr(self, "camera_live_badge"):
            self.camera_live_badge.config(text="CAMERA OFF", fg=MUTED)
            self.camera_preview_image = None
            self.camera_preview_label.config(text="EMPTY", image="", fg=MUTED)
            self.camera_timer_label.config(text="CAMERA OFF", fg=AMBER)
            self.status_badge.config(text="CAMERA OFF", fg=MUTED)

    def _refresh_camera_panel(self):
        if self.closed:
            return
        try:
            metadata = self.camera_preview_path.stat()
            if metadata.st_mtime_ns != self.camera_preview_mtime:
                with Image.open(self.camera_preview_path) as source:
                    preview = ImageOps.fit(source.convert("RGB"), (112, 100))
                self.camera_preview_image = ImageTk.PhotoImage(preview)
                self.camera_preview_label.config(image=self.camera_preview_image, text="")
                self.camera_preview_mtime = metadata.st_mtime_ns
        except (FileNotFoundError, OSError, tk.TclError):
            pass

        process = self.camera_process
        if process is None:
            self.camera_poll_id = None
            return
        try:
            status = self.camera_status_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            status = ""
        if status.startswith("saved|") and not self.camera_auto_saved:
            self.camera_auto_saved = True
            self.camera_deadline = None
            self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
            self.status_badge.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
            self._set_activity(f"Photo saved in assets/member_photos: {self.camera_capture_path.name}")

        return_code = process.poll()
        if return_code is None:
            if status == "running" and not self.camera_auto_saved:
                self.camera_live_badge.config(text="CAMERA ON", fg=GREEN)
                if self.camera_auto_capture_seconds:
                    if self.camera_deadline is None:
                        self.camera_deadline = (
                            time.monotonic() + self.camera_auto_capture_seconds)
                    self.status_badge.config(
                        text="CAMERA ON  /  AUTO PHOTO ARMED", fg=GREEN)
                else:
                    self.camera_deadline = None
                    self.camera_timer_label.config(
                        text="CAMERA ON  /  VOICE CONTROL", fg=GREEN)
                    self.status_badge.config(text="CAMERA ON", fg=GREEN)
            if self.camera_deadline is not None:
                remaining = max(0, int(self.camera_deadline - time.monotonic()))
                self.camera_timer_label.config(text=f"AUTO PHOTO IN 00:{remaining:02d}")
            elif self.camera_auto_saved:
                self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA LIVE", fg=GREEN)
            elif status != "running":
                self.camera_timer_label.config(text="WAITING FOR CAMERA...", fg=AMBER)
            self.camera_poll_id = self.root.after(350, self._refresh_camera_panel)
            return

        self.camera_process = None
        self.camera_deadline = None
        self.camera_poll_id = None
        try:
            status = self.camera_status_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            status = "error|Camera helper exited without a status."
        self.camera_live_badge.config(text="CAMERA OFF", fg=MUTED)
        self.camera_preview_image = None
        self.camera_preview_label.config(text="EMPTY", image="", fg=MUTED)
        if status.startswith("saved|") and self.camera_capture_path and self.camera_capture_path.is_file():
            self.camera_timer_label.config(text="PHOTO SAVED  /  CAMERA OFF", fg=GREEN)
            self.status_badge.config(text="PHOTO SAVED  /  CAMERA OFF", fg=GREEN)
            self._set_activity(f"Photo saved in assets/member_photos: {self.camera_capture_path.name}")
        elif status.startswith("stopped"):
            self.camera_timer_label.config(text="CAMERA STOPPED", fg=AMBER)
        else:
            message = status.partition("|")[2] or f"Camera helper exited ({return_code})."
            self.camera_timer_label.config(text="CAMERA ERROR", fg=RED)
            self.camera_preview_label.config(text="Camera unavailable", image="")
            self.camera_settings_button.pack(fill="x", padx=6, pady=(0, 6))
            self.status_badge.config(text="CAMERA ERROR", fg=RED)
            self._set_activity(f"Camera failed to start: {message[:180]}")















    def _set_voice_muted(self, muted):
        if hasattr(self, "assistant"):
            self.assistant.set_microphone_muted(muted)
        self.voice_active = not muted
        voice_panel = getattr(self, "voice_control_panel", None)
        if voice_panel:
            voice_panel.set_state("paused" if muted else "listening")
        if muted:
            self.talk_button.config(text="VOICE PAUSED  /  SAY 'START LISTENING'")
            self.status_badge.config(text="VOICE STATUS  /  MUTED", fg=AMBER)
            self._set_activity("Voice commands paused - say Start Listening to resume")
        else:
            self.talk_button.config(text="MICROPHONE ACTIVE  /  SAY 'HEY JARVIS'")
            self.status_badge.config(text="VOICE STATUS  /  LISTENING", fg=CYAN)
            self._set_activity("Microphone unmuted - listening for commands")

    def _build_header(self):
        header = tk.Frame(self.content, bg=BG, height=54)
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(8, 4))
        header.grid_columnconfigure(1, weight=1)
        self.status_badge = tk.Label(header, text="SYSTEM STATUS  /  OPTIMAL", bg="#0b2c38",
                                     fg=GREEN, font=("Segoe UI", 8, "bold"), padx=11, pady=7)
        self.status_badge.grid(row=0, column=0, sticky="w")
        self.clock = tk.Label(header, text="", bg=BG, fg=CYAN,
                              font=("Segoe UI", 15, "bold"), justify="center")
        self.clock.grid(row=0, column=1)
        tk.Button(header, text="SEARCH", command=self._focus_voice,
                  bg=PANEL2, fg=MUTED, activebackground="#16374a", relief="flat",
                  font=("Segoe UI", 8), padx=12, pady=7).grid(row=0, column=2, padx=4)
        tk.Button(header, text="CONVERSATIONS", command=self._open_conversation_window,
                  bg=PANEL2, fg=CYAN, activebackground="#16374a", activeforeground=CYAN,
                  relief="flat", font=("Segoe UI", 8, "bold"),
                  padx=10, pady=7).grid(row=0, column=3, padx=4)
        tk.Button(header, text="VOICE CONTROL", command=self._open_voice_control,
                  bg=PANEL2, fg=CYAN, activebackground="#16374a",
                  activeforeground=CYAN, relief="flat",
                  font=("Segoe UI", 8, "bold"),
                  padx=10, pady=7).grid(row=0, column=4, padx=4)
        tk.Label(header, text="OPERATOR  /  MAHI", bg=PANEL2, fg=TEXT,
                 font=("Segoe UI", 8, "bold"), padx=10, pady=7).grid(row=0, column=5, padx=(4, 0))

    def _build_dashboard(self):
        self.dashboard = tk.Frame(self.workspace_area, bg=BG)
        self.dashboard.grid(row=0, column=0, sticky="nsew")
        for col, weight in enumerate((3, 6, 4)):
            self.dashboard.grid_columnconfigure(col, weight=weight, uniform="dashcols")
        for row, weight in enumerate((6, 4, 4)):
            self.dashboard.grid_rowconfigure(row, weight=weight, uniform="dashrows")

        overview = self._panel(self.dashboard, "AI Core Overview", row=0, column=0,
                               sticky="nsew", padx=3, pady=3)
        for icon, title, detail, color in (("O", "AI Core", "Active", CYAN),
                                           ("M", "Memory", "Session ready", "#48b7f2"),
                                           ("V", "Voice", "Online", GREEN),
                                           ("A", "Assistant", "Listening on request", "#bc91ff"),
                                           ("S", "System", "Optimal", GREEN)):
            self._overview_row(overview.body, icon, title, detail, color)

        hero = self._panel(self.dashboard, "JARVIS AI Core", "V 1.0", row=0, column=1,
                           sticky="nsew", padx=3, pady=3)
        self.core_panel = hero
        hero.body.grid_rowconfigure(0, weight=1)
        hero.body.grid_columnconfigure(0, weight=1)
        self.core = HologramAvatar(hero.body, mode="core")
        self.core.grid(row=0, column=0, sticky="nsew")

        feed = self._panel(self.dashboard, "Live Intelligence Feed", "LIVE", row=0, column=2,
                           sticky="nsew", padx=3, pady=3)
        self.feed_rows = []
        for icon, title, note, tag, color in (
                ("V", "Wake word active", "Say Hey Jarvis to talk", "VOICE", CYAN),
                ("W", "Wikipedia search", "Available by voice or command", "INFO", GREEN),
                ("T", "Time and date", "Ask Jarvis at any time", "TIP", "#48b7f2"),
                ("M", "Microphone", "Listening for wake word", "ACTIVE", AMBER)):
            self._feed_row(feed.body, icon, title, note, tag, color)
        self.activity_title = tk.Label(feed.body, text="JARVIS IS READY", bg=PANEL,
                                       fg=CYAN, font=("Segoe UI", 8, "bold"),
                                       wraplength=245, justify="left")
        self.activity_title.pack(fill="x", padx=10, pady=(4, 8))

        employees = self._panel(self.dashboard, "Team Employees", f"{len(self.agent_people)} MEMBERS",
                                row=1, column=0, columnspan=2, sticky="nsew", padx=3, pady=3)
        self.dashboard_employee_body = employees.body
        self._render_dashboard_employees()

        timeline = self._panel(self.dashboard, "Mission Timeline", "TODAY", row=1, column=2,
                               sticky="nsew", padx=3, pady=3)
        for when, title, status in (("NOW", "Voice assistant", "Ready for a command"),
                                    ("NEXT", "Your question", "Waiting for microphone"),
                                    ("ON ASK", "Wikipedia lookup", "Available")):
            self._timeline_row(timeline.body, when, title, status)
        tk.Label(timeline.body, text="Commands are handled when you speak",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 7)).pack(pady=(4, 9))

        monitor = self._panel(self.dashboard, "System Monitor", "LOCAL", row=2, column=0,
                              sticky="nsew", padx=3, pady=3)
        for col in range(3):
            monitor.body.grid_columnconfigure(col, weight=1)
        for col, (key, name, color) in enumerate((("cpu", "CPU", CYAN),
                                                   ("ram", "RAM", GREEN),
                                                   ("disk", "DISK", "#bd91ff"))):
            gauge = tk.Canvas(monitor.body, width=86, height=91, bg=PANEL, highlightthickness=0)
            gauge.grid(row=0, column=col, padx=1, pady=1)
            self.metrics[key] = (gauge, color, name)
        self.metrics_hint = tk.Label(monitor.body, text="Live device readings", bg=PANEL,
                                     fg=MUTED, font=("Segoe UI", 7))
        self.metrics_hint.grid(row=1, column=0, columnspan=3, pady=(0, 5))

        memory = self._panel(self.dashboard, "Memory Insights", "SESSION", row=2, column=1,
                             sticky="nsew", padx=3, pady=3)
        self.memory_graph = tk.Canvas(memory.body, height=75, bg=PANEL, highlightthickness=0)
        self.memory_graph.pack(fill="x", padx=10, pady=(0, 3))
        self._draw_memory_graph()
        self.memory_note = tk.Label(memory.body, text="No conversation transcript is shown.\nJarvis replies by voice.",
                                    bg=PANEL, fg=TEXT, justify="left", font=("Segoe UI", 8))
        self.memory_note.pack(anchor="w", padx=12, pady=(0, 7))

        command_panel = self._panel(self.dashboard, "Command Status", "OPEN ITEMS",
                                    row=2, column=2, sticky="nsew", padx=3, pady=3)
        self.command_latest = tk.Label(command_panel.body, text="Waiting for a command",
                                       bg=PANEL, fg=MUTED, font=("Segoe UI", 8),
                                       wraplength=240, justify="left", anchor="w")
        self.command_latest.pack(fill="x", padx=9, pady=(4, 2))
        self.command_result = tk.Label(command_panel.body, text="READY",
                                       bg=PANEL, fg=CYAN, font=("Segoe UI", 7, "bold"),
                                       anchor="w")
        self.command_result.pack(fill="x", padx=9, pady=(0, 5))
        command_list_wrap = tk.Frame(command_panel.body, bg=PANEL)
        command_list_wrap.pack(fill="both", expand=True, padx=5, pady=(0, 4))
        self.command_canvas = tk.Canvas(command_list_wrap, bg=PANEL,
                                        highlightthickness=0, bd=0)
        command_scroll = ttk.Scrollbar(command_list_wrap, orient="vertical",
                                       command=self.command_canvas.yview)
        self.command_canvas.configure(yscrollcommand=command_scroll.set)
        self.command_canvas.pack(side="left", fill="both", expand=True)
        command_scroll.pack(side="right", fill="y")
        self.command_list = tk.Frame(self.command_canvas, bg=PANEL)
        self.command_list_window = self.command_canvas.create_window(
            (0, 0), window=self.command_list, anchor="nw")
        self.command_list.bind("<Configure>", self._update_command_scroll_region)
        self.command_canvas.bind("<Configure>", self._resize_command_list)
        self.root.bind_all("<MouseWheel>", self._scroll_command_list)
        self.command_rows = {}
        self.command_empty = tk.Label(self.command_list, text="No open apps from Jarvis",
                                      bg=PANEL, fg=MUTED, font=("Segoe UI", 7))
        self.command_empty.pack(anchor="w", padx=4, pady=2)

    def _build_footer(self):
        footer = tk.Frame(self.content, bg="#081827", highlightbackground=EDGE, highlightthickness=1)
        footer.grid(row=2, column=0, sticky="ew", padx=11, pady=(4, 10))
        footer.grid_columnconfigure(1, weight=1)
        self.talk_button = tk.Label(footer, text="SAY 'HEY JARVIS' TO TALK",
                                    bg="#0b3449", fg=CYAN,
                                    font=("Segoe UI", 10, "bold"), pady=10)
        self.talk_button.grid(row=0, column=1, sticky="ew", padx=10, pady=6)

    def _overview_row(self, parent, icon, title, detail, color):
        row = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
        row.pack(fill="x", padx=7, pady=3)
        tk.Label(row, text=icon, bg="#103249", fg=color, width=3,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=5, pady=5)
        labels = tk.Frame(row, bg=PANEL2)
        labels.pack(side="left", fill="x", expand=True, pady=4)
        tk.Label(labels, text=title, bg=PANEL2, fg=TEXT,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(labels, text=detail, bg=PANEL2, fg=color,
                 font=("Segoe UI", 7)).pack(anchor="w")

    def _feed_row(self, parent, icon, title, note, tag, color):
        row = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
        row.pack(fill="x", padx=6, pady=3)
        tk.Label(row, text=icon, bg=PANEL2, fg=color, width=3,
                 font=("Segoe UI", 10, "bold")).pack(side="left", padx=4, pady=5)
        labels = tk.Frame(row, bg=PANEL2)
        labels.pack(side="left", fill="x", expand=True, pady=4)
        tk.Label(labels, text=title, bg=PANEL2, fg=TEXT,
                 font=("Segoe UI", 7, "bold"), wraplength=205,
                 justify="left").pack(anchor="w")
        tk.Label(labels, text=note, bg=PANEL2, fg=MUTED,
                 font=("Segoe UI", 7), wraplength=210,
                 justify="left").pack(anchor="w")
        tk.Label(row, text=tag, bg=PANEL2, fg=color,
                 font=("Segoe UI", 6, "bold")).pack(side="right", padx=5)

    def _agent_tile(self, parent, row, col, icon, name, detail, color):
        tile = tk.Frame(parent, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
        tile.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)
        tk.Label(tile, text=f"{icon}   {name}", bg=PANEL2, fg=color,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=8, pady=(6, 2))
        tk.Label(tile, text=f"STATUS  /  {detail.upper()}", bg=PANEL2, fg=MUTED,
                 font=("Segoe UI", 6, "bold")).pack(anchor="w", padx=8, pady=(0, 6))

    def _render_dashboard_employees(self):
        parent = getattr(self, "dashboard_employee_body", None)
        if parent is None or not parent.winfo_exists():
            return
        for child in parent.winfo_children():
            child.destroy()
        for col in range(3):
            parent.grid_columnconfigure(col, weight=1, uniform="team-employee-cols")
        for index, person in enumerate(self.agent_people):
            initials = "".join(part[0] for part in person["name"].split()[:2]).upper()
            on_call = person["name"].casefold() in self.active_agent_calls
            detail = "On call" if on_call else person["status"]
            detail = "Offline" if detail == "Off" else detail
            color = CYAN if on_call else {"Active": GREEN, "Idle": GREEN, "Break": AMBER, "Off": RED}.get(
                person["status"], MUTED)
            row, col = divmod(index, 3)
            self._agent_tile(parent, row, col, initials, person["name"], detail, color)

    def _timeline_row(self, parent, when, title, status):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", padx=8, pady=5)
        tk.Label(row, text=when, bg=PANEL, fg=CYAN, width=7, anchor="w",
                 font=("Segoe UI", 7, "bold")).pack(side="left")
        labels = tk.Frame(row, bg=PANEL)
        labels.pack(side="left", fill="x", expand=True)
        tk.Label(labels, text=title, bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(labels, text=status, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 7)).pack(anchor="w")

    def _provider_row(self, parent, title, value, color):
        row = tk.Frame(parent, bg=PANEL2)
        row.pack(fill="x", padx=6, pady=3)
        tk.Label(row, text=title, bg=PANEL2, fg=TEXT,
                 font=("Segoe UI", 7)).pack(side="left", padx=7, pady=7)
        tk.Label(row, text=value, bg=PANEL2, fg=color,
                 font=("Segoe UI", 6, "bold")).pack(side="right", padx=6)

    def _draw_memory_graph(self):
        canvas = self.memory_graph
        canvas.delete("all")
        points = ((8, 49), (40, 37), (71, 46), (104, 20), (138, 34),
                  (171, 25), (207, 43), (243, 19), (278, 30))
        for first, second in zip(points, points[1:]):
            canvas.create_line(*first, *second, fill=CYAN, width=2, smooth=True)
        for x, y in points:
            canvas.create_oval(x-2, y-2, x+2, y+2, fill="#9af3ff", outline="")

    def _focus_voice(self):
        self._set_activity("Wake word is active - say Hey Jarvis")

    def _nav(self, label):
        for button, text, name in self.nav_buttons:
            active = name == label
            button.configure(
                bg="#103249" if active else SIDEBAR,
                fg=CYAN if active else TEXT,
                relief="flat",
                highlightbackground=CYAN if active else SIDEBAR,
                highlightthickness=1 if active else 0)
        self._set_activity(f"{label} module selected")
        if label == "Command Center":
            self.window_manager.show_dashboard()
        elif label == "Agents":
            self._open_agent_tracker()
        elif label == "Employees":
            self._open_employee_intelligence()
        elif label in self._workspace_modules():
            self._open_workspace_window(label)
            if hasattr(self, "assistant"):
                self.assistant.active_workspace_module = label

    def _open_voice_control(self):
        handle = self.window_manager.open(
            "Voice Control", title="J.A.R.V.I.S. | Voice Control",
            width=820, height=560, min_width=560, min_height=360,
            on_close=self._voice_control_window_closed)
        self.voice_control_window = handle
        if not self.voice_control_panel:
            self.voice_control_panel = VoiceControlWindow(
                handle.content, self.voice_service)
        self.voice_control_panel.set_state(
            "listening" if self.voice_service.is_listening else "paused")

    def _voice_control_window_closed(self):
        if self.voice_control_panel:
            self.voice_control_panel.close()
        self.voice_control_panel = None
        self.voice_control_window = None

    def _open_settings(self):
        handle = self.window_manager.open(
            "Settings", title="J.A.R.V.I.S. | Settings",
            width=620, height=420, min_width=400, min_height=300)
        if getattr(handle, "_settings_built", False):
            return
        handle._settings_built = True
        panel = handle.content
        panel.configure(bg=BG)
        tk.Label(panel, text="VOICE & WORKSPACE SETTINGS", bg=BG, fg=CYAN,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=22, pady=(22, 8))
        tk.Label(
            panel,
            text="Voice recognition uses the existing Jarvis microphone and speech services. "
                 "Paused mode keeps only the start-listening phrase available.",
            bg=BG, fg=MUTED, justify="left", wraplength=520,
            font=("Segoe UI", 9)).pack(anchor="w", padx=22, pady=(0, 18))
        tk.Button(
            panel, text="OPEN VOICE CONTROL", command=self._open_voice_control,
            bg=PANEL2, fg=CYAN, activebackground="#16374a",
            relief="flat", padx=14, pady=8,
            font=("Segoe UI", 9, "bold"), cursor="hand2").pack(anchor="w", padx=22)

    def _open_managed_module(self, target):
        if target == "Dashboard":
            self.window_manager.show_dashboard()
        elif target == "Face Recognition":
            self._open_face_recognition()
        elif target == "HD Camera":
            self._open_hd_camera()
        elif target in ("Employee Management", "Attendance"):
            self._open_employee_intelligence()
        elif target == "Agents":
            self._open_agent_tracker()
        elif target == "Conversation History":
            self._open_conversation_window()
        elif target == "Voice Control":
            self._open_voice_control()
        elif target == "Settings":
            self._open_settings()
        else:
            module = {
                "Project Management": "Project Tracking",
                "Reports": "Performance Analytics",
                "Calendar": "Meetings & Calendar",
                "Meetings": "Meetings & Calendar",
            }.get(target, target)
            if module in self._workspace_modules():
                self._open_workspace_window(module)
            else:
                self._set_activity(f"{target} is not available in this Jarvis build.")

    def _close_managed_module(self, target):
        if target == "Dashboard":
            self.window_manager.show_dashboard()
        elif target == "Face Recognition":
            self.window_manager.close("Face Recognition")
        elif target == "HD Camera":
            self.window_manager.close("HD Camera")
        elif target in ("Employee Management", "Attendance"):
            if getattr(self, "employee_intelligence_view", None):
                self.employee_intelligence_view.close()
        elif target == "Agents":
            self._close_agent_tracker()
        elif target == "Conversation History":
            handle = self.conversation_window
            if handle:
                self.window_manager.close(handle)
        else:
            module = {
                "Project Management": "Project Tracking",
                "Reports": "Performance Analytics",
                "Calendar": "Meetings & Calendar",
                "Meetings": "Meetings & Calendar",
            }.get(target, target)
            self.window_manager.close(module)

    def _open_face_recognition(self):
        existing = self.face_recognition_window
        if existing and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_force()
            return

        employee_view = getattr(self, "employee_intelligence_view", None)
        if employee_view and employee_view.camera_thread and employee_view.camera_thread.is_alive():
            employee_view._stop_camera()
            self._set_activity("Employee camera paused for face recognition.")
        self.face_recognition_resume_camera = bool(
            self.camera_process and self.camera_process.poll() is None)
        self._stop_embedded_camera()
        handle = self.window_manager.open(
            "Face Recognition", title="J.A.R.V.I.S. | Face Recognition",
            width=900, height=610, min_width=620, min_height=420,
            on_close=self._face_recognition_closed)
        self.face_recognition_window = handle
        try:
            self.face_recognition_view = FaceRecognitionView(
                handle.content, PROJECT_ROOT, self.member_photo_dir)
        except tk.TclError as exc:
            self.window_manager.close(handle)
            messagebox.showerror("Face Recognition", str(exc), parent=self.root)
            return

    def _face_recognition_closed(self):
        view = self.face_recognition_view
        self.face_recognition_view = None
        self.face_recognition_window = None
        camera_released = True
        if view:
            camera_released = view.close()
        resume_camera = self.face_recognition_resume_camera
        self.face_recognition_resume_camera = False
        if resume_camera and camera_released and not self.closed:
            self.root.after(500, self._start_embedded_camera)
        elif resume_camera and not camera_released:
            self._set_activity("Face recognition camera did not release; the dashboard camera was not restarted.")

    def _open_hd_camera(self):
        existing = self.hd_camera_window
        if existing and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            existing.focus_force()
            return

        face_view = getattr(self, "face_recognition_view", None)
        if face_view and face_view.running:
            self._set_activity("Stop Face Recognition before opening the HD Camera.")
            return
        employee_view = getattr(self, "employee_intelligence_view", None)
        if employee_view and employee_view.camera_thread and employee_view.camera_thread.is_alive():
            self._set_activity("Stop the Employee camera action before opening the HD Camera.")
            return

        self.hd_camera_resume_dashboard_camera = bool(
            self.camera_process and self.camera_process.poll() is None)
        if self.hd_camera_resume_dashboard_camera:
            self._stop_embedded_camera()
        handle = self.window_manager.open(
            "HD Camera", title="J.A.R.V.I.S. | HD Camera",
            width=960, height=680, min_width=680, min_height=480,
            on_close=self._hd_camera_closed)
        self.hd_camera_window = handle
        try:
            self.hd_camera_view = HDCameraView(handle.content)
        except (OSError, RuntimeError, tk.TclError) as exc:
            self.window_manager.close(handle)
            messagebox.showerror("HD Camera", str(exc), parent=self.root)

    def _hd_camera_closed(self):
        view = self.hd_camera_view
        self.hd_camera_view = None
        self.hd_camera_window = None
        camera_released = True
        if view:
            camera_released = view.close()
        resume_camera = self.hd_camera_resume_dashboard_camera
        self.hd_camera_resume_dashboard_camera = False
        if resume_camera and camera_released and not self.closed:
            self.root.after(500, self._start_embedded_camera)
        elif resume_camera and not camera_released:
            self._set_activity("HD camera did not release; the dashboard camera was not restarted.")

    def _handle_window_action(self, action, target):
        if action == "open":
            self._open_managed_module(target)
        elif action == "close":
            self._close_managed_module(target)
        elif action == "close_all":
            self.window_manager.close_all()
        elif action == "close_active":
            if self.window_manager.active:
                self.window_manager.close(self.window_manager.active)
        elif action == "minimize_active":
            if self.window_manager.active:
                self.window_manager.minimize(self.window_manager.active)
        elif action == "maximize_active":
            if self.window_manager.active and not self.window_manager.active.maximized:
                self.window_manager.toggle_maximize(self.window_manager.active)
        elif action == "restore_active":
            if self.window_manager.active:
                active = self.window_manager.active
                if active.maximized:
                    self.window_manager.toggle_maximize(active)
                else:
                    self.window_manager.restore(active)
        elif action == "minimize_all":
            self.window_manager.minimize_all()
        elif action == "restore_all":
            self.window_manager.restore_all()
        elif action == "cascade":
            self.window_manager.cascade()
        elif action == "tile_horizontal":
            self.window_manager.tile_horizontal()
        elif action == "tile_vertical":
            self.window_manager.tile_vertical()
        elif action == "show_all":
            self.window_manager.restore_all()
            names = ", ".join(self.window_manager.open_names()) or "No module windows are open."
            self._set_activity(f"Open windows: {names}")
        elif action == "dashboard":
            self.window_manager.show_dashboard()

    @staticmethod
    def _workspace_modules():
        return (
            "Task Management", "Project Tracking", "Performance Analytics",
            "Meetings & Calendar", "Alerts & Notifications", "Tools & Skills",
            "Timesheet", "Profile",
        )

    def _load_workspace_data(self):
        payload = load_json(self.workspace_data_path, dict, {})
        return {name: items for name, items in payload.items()
                if isinstance(items, list)}

    def _persist_workspace_data(self):
        try:
            save_json(self.workspace_data_path, self.workspace_data)
        except OSError as exc:
            self._set_activity(f"Could not save workspace data: {exc}")

    def _load_task_data(self):
        return load_json(self.task_data_path, list, [])

    def _persist_task_data(self):
        try:
            save_json(self.task_data_path, self.task_items)
        except OSError as exc:
            self._set_activity(f"Could not save task data: {exc}")

    def _load_task_archive(self):
        return load_json(self.task_archive_path, list, [])

    def _persist_task_archive(self):
        try:
            save_json(self.task_archive_path, self.task_archive)
        except OSError as exc:
            self._set_activity(f"Could not save task archive: {exc}")

    def _merge_workspace_tasks(self):
        changed = False
        existing_keys = {
            f"{item.get('title','')}|{item.get('created_at','')}"
            for item in self.task_items
        }
        for item in self.workspace_data.get("Task Management", []):
            key = f"{item.get('title','')}|{item.get('created_at','')}"
            if key in existing_keys:
                continue
            task = dict(item)
            task["id"] = task.get("id") or f"task-{abs(hash(key))}"
            assignee_name = task.get("assignee", "")
            employee = next(
                (person for person in self.agent_people
                 if person["name"].casefold() == assignee_name.casefold()),
                None)
            task["assignee"] = employee["name"] if employee else assignee_name
            if employee:
                task["assignee_emp_id"] = employee["emp_id"]
            self.task_items.append(task)
            existing_keys.add(key)
            changed = True
        if changed:
            self._persist_task_data()


























































    def _show_volume_popup(self, percent):
        popup = getattr(self, "volume_popup_window", None)
        if popup and popup.winfo_exists():
            popup.destroy()
        popup = tk.Toplevel(self.root)
        self.volume_popup_window = popup
        popup.withdraw()
        popup.overrideredirect(True)
        popup.configure(bg="#10243a", highlightbackground="#25d8f2",
                        highlightthickness=2)
        popup.transient(self.root)

        card = tk.Frame(popup, bg="#10243a")
        card.pack(fill="both", expand=True, padx=14, pady=12)
        tk.Label(card, text="VOLUME", bg="#10243a", fg="#7894a8",
                 font=("Segoe UI", 7, "bold")).pack()
        tk.Label(card, text=f"{percent}%", bg="#10243a", fg="#d8eaf3",
                 font=("Segoe UI", 18, "bold")).pack(pady=(2, 8))

        track = tk.Frame(card, bg="#1a3b50", width=220, height=10)
        track.pack(fill="x")
        track.pack_propagate(False)
        tk.Frame(track, bg="#25d8f2").place(
            relx=0, rely=0, relwidth=max(0.02, percent / 100.0), relheight=1)

        self.root.update_idletasks()
        popup.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - 248) // 2
        y = max(8, self.root.winfo_rooty() + self.root.winfo_height() - 128)
        popup.geometry(f"248x92+{x}+{y}")
        popup.after_idle(lambda: (popup.deiconify(), popup.lift()))
        popup.after(10000, lambda: popup.destroy() if popup.winfo_exists() else None)

    def _set_activity(self, text):
        self.activity_title.config(text=text)

    def _update_command_status(self, app, status, detail=""):
        if status == "closed":
            row = self.command_rows.pop(app, None)
            if row:
                row.destroy()
            if not self.command_rows:
                self.command_empty.pack(anchor="w", padx=4, pady=2)
            return
        self.command_empty.pack_forget()
        row = self.command_rows.get(app)
        if row is None:
            row = tk.Frame(self.command_list, bg=PANEL2)
            row.pack(fill="x", padx=2, pady=2)
            name = tk.Label(row, text=app, bg=PANEL2, fg=TEXT,
                            font=("Segoe UI", 7, "bold"), anchor="w")
            name.pack(side="left", fill="x", expand=True, padx=6, pady=5)
            state = tk.Label(row, bg=PANEL2, font=("Segoe UI", 7, "bold"))
            state.pack(side="right", padx=6)
            row.name_label = name
            row.state_label = state
            self.command_rows[app] = row
        row.state_label.config(text=status.upper(),
                               fg=GREEN if status == "open" else AMBER)
        if status != "open" and detail:
            row.name_label.config(text=f"{app}  /  {detail}")

    def _update_command_scroll_region(self, _event=None):
        self.command_canvas.configure(scrollregion=self.command_canvas.bbox("all"))

    def _resize_command_list(self, event):
        self.command_canvas.itemconfigure(self.command_list_window, width=event.width)

    def _scroll_command_list(self, event):
        left = self.command_canvas.winfo_rootx()
        top = self.command_canvas.winfo_rooty()
        right = left + self.command_canvas.winfo_width()
        bottom = top + self.command_canvas.winfo_height()
        if left <= event.x_root <= right and top <= event.y_root <= bottom:
            self.command_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _set_state(self, state):
        self.state = state
        self.core.set_state(state)
        voice_panel = getattr(self, "voice_control_panel", None)
        if voice_panel:
            if hasattr(self, "assistant") and self.assistant.microphone_muted:
                voice_panel.set_state("paused")
            else:
                voice_panel.set_state(state)
        if self.sidebar_hologram and self.sidebar_hologram.winfo_exists():
            self.sidebar_hologram.set_state(state)
        if self.hologram_status and self.hologram_status.winfo_exists():
            status_text = {"idle": "HEY JARVIS  /  READY",
                           "listening": "HEY JARVIS  /  LISTENING",
                           "thinking": "JARVIS  /  THINKING",
                           "speaking": "JARVIS  /  SPEAKING",
                           "error": "VOICE  /  CHECK MICROPHONE"}
            self.hologram_status.config(text=status_text.get(state, "HEY JARVIS  /  LISTENING"),
                                        fg=RED if state == "error" else CYAN if state in ("thinking", "speaking") else GREEN)
        if self.mini_avatar and self.mini_avatar.winfo_exists():
            self.mini_avatar.set_state(state)
        labels = {"idle": ("SYSTEM STATUS  /  OPTIMAL", GREEN),
                  "listening": ("VOICE STATUS  /  LISTENING", CYAN),
                  "thinking": ("AI CORE  /  PROCESSING", CYAN),
                  "speaking": ("VOICE STATUS  /  SPEAKING", CYAN),
                  "error": ("SYSTEM ALERT  /  CHECK VOICE", RED)}
        text, color = labels.get(state, labels["idle"])
        if hasattr(self, "assistant") and self.assistant.microphone_muted:
            self.status_badge.config(text="VOICE STATUS  /  MUTED", fg=AMBER)
            self.talk_button.config(text="VOICE PAUSED  /  SAY 'START LISTENING'")
            return
        self.status_badge.config(text=text, fg=color)
        if state == "listening":
            self.talk_button.config(text="ALWAYS LISTENING  /  SAY 'HEY JARVIS'")
        elif state == "thinking":
            self.talk_button.config(text="JARVIS IS THINKING...")
            self._set_activity("Voice input received - preparing a reply")
        elif state == "speaking":
            self.talk_button.config(text="JARVIS IS SPEAKING...")
            self._set_activity("Jarvis is replying aloud")
        elif state == "error":
            self._set_activity("Check microphone access and internet connection")
        elif state == "idle":
            self.talk_button.config(text="WAKE WORD ACTIVE  /  SAY 'HEY JARVIS'")

    def _process_events(self):
        try:
            while True:
                event = self.events.get_nowait()
                kind = event[0]
                if kind == "state":
                    self._set_state(event[1])
                elif kind == "message":
                    role, message = event[1], event[2]
                    self._append_conversation(role, message)
                    voice_panel = getattr(self, "voice_control_panel", None)
                    if voice_panel:
                        speaker = "YOU" if role == "you" else "JARVIS" if role == "jarvis" else "SYSTEM"
                        voice_panel.add_history(speaker, message)
                    if role == "you":
                        self.command_latest.config(text=message)
                        self.command_result.config(text="PROCESSING", fg=CYAN)
                        self._set_activity("I heard you - thinking of a reply")
                    elif role == "jarvis":
                        if self.command_result.cget("text") == "PROCESSING":
                            self.command_result.config(text="COMPLETED", fg=GREEN)
                        self._set_activity("Jarvis replied aloud")
                    else:
                        self._set_activity(message)
                elif kind == "command_status":
                    self._update_command_status(event[1], event[2], event[3])
                elif kind == "error":
                    self._set_activity(event[1])
                    self._set_state("error")
                elif kind == "camera_photo":
                    self._display_captured_photo(event[1])
                elif kind == "ui":
                    if event[1] == "window_action":
                        self._handle_window_action(event[2], event[3])
                    elif event[1] == "voice_control_state":
                        voice_panel = getattr(self, "voice_control_panel", None)
                        if voice_panel:
                            voice_panel.set_state(event[2])
                    if event[1] == "volume_popup":
                        self._show_volume_popup(int(event[2]))
                    if event[1] == "open_meeting_details":
                        self._open_meeting_details(event[2])
                    if event[1] == "close_meeting_details":
                        self._close_meeting_details_window()
                    if event[1] == "join_meeting":
                        self._join_meeting()
                    if event[1] == "cancel_meeting":
                        self._cancel_meeting()
                    if event[1] == "meeting_mute":
                        self._set_meeting_mute(bool(event[2]))
                    if event[1] == "meeting_camera":
                        self._set_meeting_camera(bool(event[2]))
                    if event[1] == "copy_meeting_link":
                        details_window = getattr(self, "meeting_details_window", None)
                        if details_window and details_window.winfo_exists():
                            self._copy_meeting_link(
                                "https://teams.microsoft.com/meet/123456")
                    if event[1] == "move_meeting_calendar":
                        self._move_meeting_calendar_voice(int(event[2]))
                    if event[1] == "set_voice_muted":
                        muted = bool(event[2])
                        self._set_voice_muted(muted)
                    if event[1] == "agent_tracker":
                        self._open_agent_tracker()
                    elif event[1] == "close_agent_tracker":
                        self._close_agent_tracker()
                    elif event[1] == "task_window":
                        self._open_task_window()
                    elif event[1] == "close_task_window":
                        self._close_task_window()
                    elif event[1] == "open_workspace":
                        self._open_workspace_window(event[2])
                    elif event[1] == "close_workspace":
                        self._close_workspace_window(event[2])
                    elif event[1] == "workspace_draft":
                        self._set_workspace_draft(event[2], event[3])
                    elif event[1] == "save_workspace_item":
                        self._add_workspace_item(event[2], title=event[3])
                    elif event[1] == "complete_workspace_item":
                        self._complete_workspace_item(event[2], use_latest=True)
                    elif event[1] == "delete_workspace_item":
                        self._delete_workspace_item(event[2], use_latest=True)
                    elif event[1] == "clear_workspace_form":
                        self._clear_workspace_form(event[2])
                    elif event[1] == "prepare_agent_call":
                        self._prepare_agent_call_by_name(event[2])
                    elif event[1] == "start_agent_call":
                        self._start_agent_call_by_name(event[2], event[3])
                    elif event[1] == "set_agent_call_mode":
                        active_key = next(iter(self.active_agent_calls), None)
                        if active_key:
                            self._set_agent_call_mode(active_key, event[2])
                    elif event[1] == "focus_agent_call":
                        call_key = event[2].casefold()
                        call_window = self.agent_call_windows.get(call_key)
                        if call_window and call_window.winfo_exists():
                            call_window.deiconify()
                            call_window.lift()
                    elif event[1] == "end_agent_call":
                        self._end_agent_call_by_name(event[2])
                    elif event[1] == "minimize":
                        self._show_mini()
                    elif event[1] == "restore":
                        self._restore_main()
                    elif event[1] == "maximize":
                        self._maximize_main()
                    elif event[1] == "start_camera":
                        self._start_embedded_camera()
                    elif event[1] == "stop_camera":
                        self._stop_embedded_camera()
                    elif event[1] == "dashboard_camera":
                        self._set_dashboard_camera(bool(event[2]))
                    elif event[1] == "member_gallery":
                        self._open_member_gallery(autoplay=True)
                    elif event[1] == "close_member_gallery":
                        self._close_member_gallery()
                    elif event[1] == "camera_fullscreen":
                        self._open_camera_fullscreen()
                    elif event[1] == "camera_zoom":
                        self._open_camera_zoom()
                    elif event[1] == "camera_minimize":
                        self._close_camera_fullscreen()
                    elif event[1] == "exit_jarvis":
                        self.root.after(5000, self.close)
                    elif event[1] == "restart_jarvis":
                        self.root.after(5000, self._restart_jarvis)
                elif kind == "voice_done":
                    self.voice_active = False
                    if self.state != "error":
                        self._set_state("error")
        except queue.Empty:
            pass
        if not self.closed:
            self.root.after(80, self._process_events)

    def _refresh_clock_and_metrics(self):
        if self.closed:
            return
        now = datetime.now()
        self.clock.config(text=f"{now.strftime('%A, %d %B %Y')}\n{now.strftime('%I:%M:%S %p')}")
        data = snapshot()
        for key, (canvas, color, title) in self.metrics.items():
            value = data.get(key, "N/A")
            self._draw_gauge(canvas, title, value, color)
        self.root.after(1500, self._refresh_clock_and_metrics)










    @staticmethod
    def _draw_gauge(canvas, title, value, color):
        canvas.delete("all")
        canvas.create_oval(13, 7, 73, 67, outline="#19364a", width=6)
        try:
            amount = float(value.rstrip("%"))
            extent = -min(359, max(0, amount*3.6))
        except (ValueError, AttributeError):
            amount, extent = 0, 0
        canvas.create_arc(13, 7, 73, 67, start=90, extent=extent,
                          style="arc", outline=color, width=6)
        canvas.create_text(43, 31, text=value, fill=TEXT,
                           font=("Segoe UI", 11, "bold"))
        canvas.create_text(43, 48, text=title, fill=MUTED,
                           font=("Segoe UI", 7, "bold"))

    def close(self):
        self.closed = True
        auth_window = getattr(self, "auth_window", None)
        if auth_window:
            auth_window.close()
            self.auth_window = None
        if hasattr(self, "window_manager"):
            self.window_manager.close_all()
        if hasattr(self, "assistant"):
            self.assistant.close()
        if self.camera_process and self.camera_process.poll() is None:
            try:
                self.camera_process.terminate()
                self.camera_process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    self.camera_process.kill()
                except OSError:
                    pass
        if self.gallery_after_id:
            self.root.after_cancel(self.gallery_after_id)
            self.gallery_after_id = None
        if self.mini_window and self.mini_window.winfo_exists():
            self.mini_window.destroy()
        self.root.destroy()

    def _restart_jarvis(self):
        app_script = Path(__file__).resolve()
        app_folder = app_script.parent
        self.close()
        subprocess.Popen([sys.executable, str(app_script)], cwd=str(app_folder),
                         close_fds=True)


if __name__ == "__main__":
    root = tk.Tk()
    app = JarvisWindow(root)
    root.mainloop()
