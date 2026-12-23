"""Face enrollment and verification window shown before the JARVIS dashboard."""

import ctypes
import logging
import os
from pathlib import Path
import math
import queue
import subprocess
import tempfile
import threading
import time
import tkinter as tk
from datetime import datetime

import numpy as np
from PIL import Image, ImageDraw, ImageTk

from components.theme.ui_theme import (
    AMBER, BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, TEXT,
)
from features.face_recognition.face_recognizer import FaceRecognizer


STARTUP_TUNE_DURATION_MS = 20_000


class FaceAuthenticationWindow:
    """Runs local face verification and opens the dashboard after a match."""

    def __init__(self, root, project_root, on_authenticated, on_cancel,
                 on_face_not_matched=None, employee_details=None,
                 on_face_matched=None, on_face_frame_matched=None):
        self.root = root
        self.project_root = Path(project_root)
        self.on_authenticated = on_authenticated
        self.on_cancel = on_cancel
        self.on_face_not_matched = on_face_not_matched
        self.on_face_matched = on_face_matched
        self.on_face_frame_matched = on_face_frame_matched
        self.employee_details = employee_details or {}
        self.window = tk.Toplevel(root)
        self.window.withdraw()
        self.window.title("J.A.R.V.I.S. | Identity Verification")
        self.window.geometry("1120x720")
        self.window.minsize(960, 640)
        self.window.configure(bg=BG)
        self.window.protocol("WM_DELETE_WINDOW", self.on_cancel)

        self.cv2 = None
        try:
            import cv2
            self.cv2 = cv2
        except ImportError:
            pass

        token = f"jarvis-auth-{os.getpid()}"
        temp_dir = Path(tempfile.gettempdir())
        self.preview_path = temp_dir / f"{token}.jpg"
        self.status_path = temp_dir / f"{token}.status"
        self.stop_path = temp_dir / f"{token}.stop"
        self.capture_path = temp_dir / f"{token}-capture.jpg"
        self.camera_process = None
        self.poll_id = None
        self.last_frame_mtime = 0
        self.preview_image = None
        self.face_boxes = []
        self.enrollment_samples = []
        self.face_recognizer = None
        self.consecutive_matches = 0
        self.authenticating = False
        self.closed = False
        self.camera_error = None
        self.detail_seconds_remaining = 10
        self.matched_face_image = None
        self.splash_animation_id = None
        self.splash_transition_id = None
        self.scan_animation_id = None
        self.startup_tune_alias = f"jarvis_startup_{os.getpid()}"
        self.startup_tune_open = False
        self.mci_library = None
        self.detail_countdown_id = None
        self.clock_update_id = None
        self.profile_path = self.project_root / "assets" / "face_profiles" / "admin.yml"
        self.member_photo_dir = self.project_root / "assets" / "member_photos"
        self.profile_results = queue.Queue()
        self.last_mismatch_announcement = 0.0

        self._build_layout()
        self.window.after(100, self._center_window)
        self.clock_update_id = self.window.after(100, self._update_header_clock)
        if self.cv2 is None:
            self._set_status("OpenCV is required. Install project requirements to enable face recognition.",
                             RED)
            self.preview_label.config(text="FACE RECOGNITION UNAVAILABLE", fg=RED)
            self.enroll_button.config(state="disabled")
            self._set_camera_badge("CAMERA OFFLINE", RED)
            self._set_recognition_badge("UNAVAILABLE", RED)
        else:
            self._set_status("Initializing face recognition...", CYAN)

    def _prepare_face_profile(self):
        if self.closed:
            return
        threading.Thread(
            target=self._load_face_profile,
            daemon=True,
            name="jarvis-face-profile").start()
        self.poll_id = self.window.after(100, self._poll_face_profile)

    def _load_face_profile(self):
        try:
            recognizer = FaceRecognizer(
                self.cv2, self.profile_path, self.member_photo_dir)
            self.profile_results.put((recognizer, None))
        except (OSError, RuntimeError, self.cv2.error) as exc:
            self.profile_results.put((None, exc))

    def _poll_face_profile(self):
        if self.closed:
            return
        try:
            recognizer, error = self.profile_results.get_nowait()
        except queue.Empty:
            self.poll_id = self.window.after(100, self._poll_face_profile)
            return
        if error is not None:
            self._set_recognition_badge("PROFILE ERROR", RED)
            self._set_status(f"Could not prepare your face profile: {error}", RED)
            self.preview_label.config(text="FACE RECOGNITION UNAVAILABLE", fg=RED)
            self.enroll_button.config(state="disabled")
            return

        self.face_recognizer = recognizer
        if recognizer.reference_photo_count:
            self._set_status(
                f"Loaded your face from {recognizer.reference_photo_count} saved photos. Look at the camera.",
                CYAN)
        elif recognizer.has_profile:
            self._set_status("Using the saved local face profile. Look at the camera.", CYAN)
        else:
            self._set_status(
                "No clear face found in saved photos. Enroll the admin face to continue.",
                AMBER)
        self._set_camera_badge("CAMERA CONNECTING", AMBER)
        self._start_camera()
        self.poll_id = self.window.after(250, self._refresh_camera)

    def _build_layout(self):
        self.splash_frame = tk.Frame(self.window, bg="#000000")
        self.splash_frame.pack(fill="both", expand=True)
        self.splash_canvas = tk.Canvas(
            self.splash_frame, bg="#000000", highlightthickness=0)
        self.splash_canvas.pack(fill="both", expand=True)

        self.login_frame = tk.Frame(self.window, bg=BG)
        self.login_frame.grid_columnconfigure(0, weight=3, minsize=520)
        self.login_frame.grid_columnconfigure(1, weight=2, minsize=330)
        self.login_frame.grid_rowconfigure(1, weight=1)
        header = tk.Frame(self.login_frame, bg=BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew",
                    padx=28, pady=(18, 12))
        tk.Label(header, text="JARVIS AI", bg=BG, fg=CYAN,
                 font=("Segoe UI", 14, "bold")).pack(side="left", padx=(0, 18))
        tk.Label(header, text="◈  FACE RECOGNITION SYSTEM", bg=BG, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(side="left")
        self.camera_badge = tk.Label(
            header, text="●  CAMERA STARTING", bg=PANEL, fg=AMBER,
            font=("Segoe UI", 8, "bold"), padx=10, pady=6)
        self.camera_badge.pack(side="right", padx=(12, 0))
        self.clock_label = tk.Label(
            header, text="", bg=BG, fg=CYAN, justify="right",
            font=("Segoe UI", 9, "bold"))
        self.clock_label.pack(side="right", padx=(12, 0))

        content = tk.Frame(self.login_frame, bg=BG)
        content.grid(row=1, column=0, columnspan=2, sticky="nsew",
                     padx=28, pady=(0, 22))
        content.grid_columnconfigure(0, weight=3, minsize=520)
        content.grid_columnconfigure(1, weight=2, minsize=330)
        content.grid_rowconfigure(0, weight=1)

        left_column = tk.Frame(content, bg=BG)
        left_column.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left_column.grid_columnconfigure(0, weight=1)
        left_column.grid_rowconfigure(0, weight=1)
        camera_card = tk.Frame(
            left_column, bg="#020912", highlightbackground=EDGE,
            highlightthickness=1)
        camera_card.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        camera_card.grid_rowconfigure(1, weight=1)
        camera_card.grid_columnconfigure(0, weight=1)
        camera_header = tk.Frame(camera_card, bg="#071624", height=34)
        camera_header.grid(row=0, column=0, sticky="ew")
        camera_header.grid_propagate(False)
        tk.Label(camera_header, text="●  LIVE CAMERA FEED",
                 bg="#071624", fg=RED,
                 font=("Segoe UI", 8, "bold")).pack(side="left", padx=12)
        tk.Label(camera_header, text="FACE ID CHECK",
                 bg="#071624", fg=MUTED,
                 font=("Segoe UI", 8, "bold")).pack(side="right", padx=12)
        self.preview_label = tk.Label(
            camera_card, text="Waiting for camera feed...", bg="#020912",
            fg=MUTED, font=("Segoe UI", 11, "bold"))
        self.preview_label.grid(row=1, column=0, sticky="nsew", padx=12, pady=10)
        self.camera_status_label = tk.Label(
            camera_card, text="WAITING FOR CAMERA", bg="#020912", fg=CYAN,
            font=("Segoe UI", 8, "bold"))
        self.camera_status_label.grid(
            row=2, column=0, sticky="w", padx=14, pady=(0, 12))

        scan_panel = tk.Frame(
            left_column, bg=PANEL, highlightbackground=EDGE,
            highlightthickness=1)
        scan_panel.grid(row=1, column=0, sticky="ew")
        scan_panel.grid_columnconfigure(1, weight=1)
        self.scan_icon = tk.Canvas(
            scan_panel, width=52, height=52, bg=PANEL, highlightthickness=0)
        self.scan_icon.grid(row=0, column=0, rowspan=2, padx=10, pady=8)
        self.scan_icon.create_oval(5, 5, 47, 47, outline="#0872a7", width=2)
        self.scan_icon.create_oval(13, 13, 39, 39, outline=CYAN, width=2)
        self.scan_icon.create_oval(23, 23, 29, 29, fill=CYAN, outline="")
        self.scan_title_label = tk.Label(
            scan_panel, text="SCANNING FACE", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 9, "bold"))
        self.scan_title_label.grid(
            row=0, column=1, sticky="sw", padx=(2, 12), pady=(8, 0))
        self.scan_message_label = tk.Label(
            scan_panel, text="Please wait while we identify you.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 8))
        self.scan_message_label.grid(
            row=1, column=1, sticky="nw", padx=(2, 12), pady=(2, 4))
        self.scan_progress = tk.Canvas(
            scan_panel, height=9, bg="#06101c", highlightthickness=0)
        self.scan_progress.grid(
            row=2, column=1, sticky="ew", padx=(2, 12), pady=(0, 9))

        self.details = tk.Frame(content, bg=PANEL, highlightbackground=EDGE,
                                highlightthickness=1)
        self.details.grid(row=0, column=1, sticky="nsew")
        self.details.grid_columnconfigure(0, weight=1)
        self.details.grid_rowconfigure(3, weight=1)
        self._build_scanning_details()
        self.enroll_button = tk.Button(
            self.details, text="SET UP ADMIN FACE ID",
            command=self._begin_enrollment, bg="#0b3449", fg=CYAN,
            activebackground="#16475d", activeforeground=TEXT, relief="flat",
            padx=14, pady=10, font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.enroll_button.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 8))
        self.enroll_button.grid_remove()
        self.retry_button = tk.Button(
            self.details, text="RETRY CAMERA", command=self._retry_camera,
            bg=PANEL2, fg=TEXT, activebackground="#16475d", relief="flat",
            padx=14, pady=9, font=("Segoe UI", 9, "bold"), cursor="hand2")
        self.retry_button.grid(row=5, column=0, sticky="ew", padx=18, pady=(0, 8))
        self.retry_button.grid_remove()
        tk.Label(
            self.details, text="LOCAL FACE ID  •  DATA STAYS ON THIS DEVICE",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 7)).grid(
                row=6, column=0, sticky="w", padx=18, pady=(10, 14))

    def _build_scanning_details(self):
        header = tk.Frame(self.details, bg=PANEL)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        tk.Label(header, text="RECOGNITION RESULT", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        self.recognition_badge = tk.Label(
            header, text="READY", bg="#092d25", fg=GREEN,
            font=("Segoe UI", 7, "bold"), padx=8, pady=4)
        self.recognition_badge.pack(side="right")
        tk.Label(
            self.details, text="Face identity check", bg=PANEL, fg=TEXT,
            font=("Segoe UI", 17, "bold")).grid(
                row=1, column=0, sticky="w", padx=18, pady=(8, 3))
        self.status_label = tk.Label(
            self.details, text="Preparing face profile...", bg=PANEL, fg=CYAN,
            justify="left", wraplength=340, font=("Segoe UI", 9, "bold"))
        self.status_label.grid(
            row=2, column=0, sticky="w", padx=18, pady=(0, 10))
        identity = tk.Frame(
            self.details, bg=PANEL2, highlightbackground=EDGE,
            highlightthickness=1)
        identity.grid(row=3, column=0, sticky="nsew", padx=14, pady=(4, 10))
        identity.grid_columnconfigure(0, weight=1)
        tk.Label(
            identity, text="IDENTITY DETAILS APPEAR AFTER A MATCH",
            bg=PANEL2, fg=MUTED, justify="center",
            font=("Segoe UI", 8, "bold")).pack(expand=True, padx=12, pady=20)

    def _render_authenticated_details(self):
        for child in self.details.winfo_children():
            child.destroy()

        name = self.employee_details.get("name", "Munendra Singh")
        role = self.employee_details.get("role", "Software Engineer")
        department = self.employee_details.get("department", "IT")
        employee_id = self.employee_details.get("employee_id", "EMP001")
        status = self.employee_details.get("status", "Active")
        login_time = datetime.now().strftime("%I:%M %p")
        open_tasks = self.employee_details.get("open_tasks", 0)
        meetings = self.employee_details.get("meetings_today", 0)

        heading = tk.Frame(self.details, bg=PANEL)
        heading.pack(fill="x", padx=16, pady=(16, 8))
        tk.Label(heading, text="RECOGNITION RESULT", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(heading, text="●  VERIFIED", bg="#092d25", fg=GREEN,
                 font=("Segoe UI", 7, "bold"), padx=8, pady=4).pack(side="right")
        tk.Label(self.details, text="Face recognized", bg=PANEL, fg=GREEN,
                 font=("Segoe UI", 17, "bold")).pack(
                     anchor="w", padx=16, pady=(2, 1))
        tk.Label(self.details, text="ACCESS GRANTED", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 8, "bold")).pack(
                     anchor="w", padx=16, pady=(0, 10))

        identity = tk.Frame(self.details, bg=PANEL2,
                            highlightbackground=EDGE, highlightthickness=1)
        identity.pack(fill="x", padx=14, pady=(0, 10))
        avatar = tk.Label(
            identity, text="MS", width=7, height=4, bg="#06324a", fg=CYAN,
            font=("Segoe UI", 16, "bold"))
        avatar.pack(side="left", padx=10, pady=10)
        if self.matched_face_image is not None:
            avatar.config(image=self.matched_face_image, text="")
        identity_text = tk.Frame(identity, bg=PANEL2)
        identity_text.pack(side="left", fill="both", expand=True, padx=(4, 8))
        tk.Label(identity_text, text=name, bg=PANEL2, fg=TEXT,
                 font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(12, 3))
        tk.Label(identity_text, text=role, bg=PANEL2, fg=CYAN,
                 font=("Segoe UI", 8)).pack(anchor="w")
        tk.Label(identity_text, text=f"Employee ID  {employee_id}",
                 bg=PANEL2, fg=MUTED, font=("Segoe UI", 8)).pack(
                     anchor="w", pady=(5, 12))

        details = tk.Frame(
            self.details, bg="#071624", highlightbackground=EDGE,
            highlightthickness=1)
        details.pack(fill="x", padx=14, pady=(0, 10))
        for label, value, value_color in (
                ("DEPARTMENT", department, TEXT),
                ("ROLE", role, TEXT),
                ("STATUS", status, GREEN if status == "Active" else AMBER)):
            row = tk.Frame(details, bg="#071624")
            row.pack(fill="x", padx=10, pady=6)
            tk.Label(row, text=label, bg="#071624", fg=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(side="left")
            tk.Label(row, text=value, bg="#071624", fg=value_color,
                     font=("Segoe UI", 8, "bold")).pack(side="right")

        activity = tk.Frame(self.details, bg="#071624",
                            highlightbackground=EDGE, highlightthickness=1)
        activity.pack(fill="x", padx=14, pady=(0, 8))
        activity.grid_columnconfigure(0, weight=1)
        activity.grid_columnconfigure(1, weight=1)
        tk.Label(activity, text="TODAY'S ACTIVITY", bg="#071624", fg=CYAN,
                 font=("Segoe UI", 8, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 4))
        tk.Label(activity, text=f"LOGIN TIME   {login_time}", bg="#071624", fg=TEXT,
                 font=("Segoe UI", 8, "bold")).grid(
                     row=1, column=0, sticky="w", padx=10, pady=5)
        tk.Label(activity, text=f"OPEN TASKS   {open_tasks}", bg="#071624", fg=TEXT,
                 font=("Segoe UI", 8, "bold")).grid(
                     row=1, column=1, sticky="e", padx=10, pady=5)
        tk.Label(activity, text=f"MEETINGS   {meetings}", bg="#071624", fg=TEXT,
                 font=("Segoe UI", 8, "bold")).grid(
                     row=2, column=0, columnspan=2, sticky="w", padx=10, pady=(4, 8))

        self.countdown_label = tk.Label(
            self.details, text="Dashboard opens in 10 seconds",
            bg=PANEL, fg=CYAN, font=("Segoe UI", 9, "bold"))
        self.countdown_label.pack(anchor="w", padx=16, pady=(4, 2))
        tk.Label(self.details, text=f"Welcome back, {name}.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(
                     anchor="w", padx=16, pady=(3, 12))

    def _animate_splash(self):
        if self.closed:
            return
        if not self.splash_frame.winfo_ismapped():
            self.splash_animation_id = self.window.after(100, self._animate_splash)
            return
        canvas = self.splash_canvas
        width = max(canvas.winfo_width(), 500)
        height = max(canvas.winfo_height(), 500)
        center_x, center_y = width / 2, height / 2 - 35
        angle = (time.monotonic() * 95) % 360
        canvas.delete("hud")
        for radius in (42, 59, 77, 95, 112):
            canvas.create_oval(
                center_x - radius, center_y - radius,
                center_x + radius, center_y + radius,
                outline="#063b5d" if radius % 2 else "#0872a7",
                width=1, tags="hud")
        for offset, extent, radius, line_width in (
                (angle, 72, 110, 4),
                (-angle * 1.6, 48, 77, 4),
                (angle * 1.3, 90, 58, 3)):
            canvas.create_arc(
                center_x - radius, center_y - radius,
                center_x + radius, center_y + radius,
                start=offset, extent=extent, style="arc",
                outline="#13aaff", width=line_width, tags="hud")
        for dot in range(32):
            dot_angle = math.radians(dot * 11.25 + angle * 0.15)
            x = center_x + math.cos(dot_angle) * 99
            y = center_y + math.sin(dot_angle) * 99
            canvas.create_oval(x, y, x + 2, y + 2, fill="#149fe8",
                               outline="", tags="hud")
        canvas.create_oval(center_x - 8, center_y - 8, center_x + 8,
                           center_y + 8, outline="#1aaaff", width=1, tags="hud")
        canvas.create_text(
            center_x, min(height - 70, center_y + 205), text="Initializing...",
            fill="#f3f8ff", font=("Segoe UI", 19, "bold"), tags="hud")
        self.splash_animation_id = self.window.after(60, self._animate_splash)

    def _show_recognition_screen(self):
        if self.closed:
            return
        self._stop_startup_tune()
        if self.splash_animation_id:
            self.window.after_cancel(self.splash_animation_id)
            self.splash_animation_id = None
        self.splash_frame.pack_forget()
        self.login_frame.pack(fill="both", expand=True)
        self.scan_animation_id = self.window.after(80, self._animate_scan_progress)
        if self.cv2 is not None:
            self.poll_id = self.window.after(100, self._prepare_face_profile)

    def _animate_scan_progress(self):
        if self.closed or self.authenticating or not self.login_frame.winfo_ismapped():
            return
        canvas = self.scan_progress
        width = max(canvas.winfo_width(), 160)
        height = max(canvas.winfo_height(), 9)
        segment_width = max(36, width // 4)
        travel = width + segment_width
        start = int((time.monotonic() * 110) % travel) - segment_width
        canvas.delete("progress")
        canvas.create_rectangle(
            max(0, start), 1, min(width, start + segment_width), height - 1,
            fill=CYAN, outline="", tags="progress")
        self.scan_animation_id = self.window.after(35, self._animate_scan_progress)

    def _update_header_clock(self):
        if self.closed or not self.window.winfo_exists():
            return
        now = datetime.now()
        self.clock_label.config(
            text=f"{now.strftime('%I:%M %p')}\n{now.strftime('%b %d, %Y')}")
        self.clock_update_id = self.window.after(1000, self._update_header_clock)

    def _center_window(self):
        if self.closed or not self.window.winfo_exists():
            return
        self.window.update_idletasks()
        screen_width = self.window.winfo_screenwidth()
        screen_height = self.window.winfo_screenheight()
        self.window.geometry(f"{screen_width}x{screen_height}+0+0")
        self.window.attributes("-fullscreen", True)
        self.window.deiconify()
        self.window.attributes("-topmost", True)
        self.window.lift()
        self.window.focus_force()
        self.splash_animation_id = self.window.after(100, self._begin_splash)

    def _begin_splash(self):
        if self.closed or not self.window.winfo_exists():
            return
        if not self.splash_frame.winfo_ismapped():
            self.splash_animation_id = self.window.after(100, self._begin_splash)
            return
        self._animate_splash()
        try:
            tune_duration_ms = self._start_startup_tune()
        except (OSError, RuntimeError, ValueError):
            logging.getLogger(__name__).exception(
                "Could not start the JARVIS startup tune.")
            tune_duration_ms = STARTUP_TUNE_DURATION_MS
        self.splash_transition_id = self.window.after(
            tune_duration_ms, self._show_recognition_screen)

    def _start_startup_tune(self):
        tune_path = self.project_root / "assets" / "tune" / "jarvis_startup.mp3"
        if not tune_path.is_file():
            raise FileNotFoundError(f"JARVIS startup tune is missing: {tune_path}")

        alias = self.startup_tune_alias
        self._send_mci_command(
            f'open "{tune_path}" type mpegvideo alias {alias}')
        self.startup_tune_open = True
        try:
            self._send_mci_command(f"set {alias} time format milliseconds")
            source_duration_ms = int(
                self._send_mci_command(f"status {alias} length"))
            if source_duration_ms <= 0:
                raise RuntimeError("The startup tune has an invalid duration.")
            duration_ms = min(source_duration_ms, STARTUP_TUNE_DURATION_MS)
            self._send_mci_command(
                f"play {alias} from 0 to {duration_ms}")
        except (OSError, RuntimeError, ValueError):
            self._stop_startup_tune()
            raise
        return duration_ms

    def _send_mci_command(self, command):
        if self.mci_library is None:
            self.mci_library = ctypes.WinDLL("winmm")
            self.mci_library.mciSendStringW.argtypes = [
                ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_wchar),
                ctypes.c_uint, ctypes.c_void_p,
            ]
            self.mci_library.mciSendStringW.restype = ctypes.c_uint
            self.mci_library.mciGetErrorStringW.argtypes = [
                ctypes.c_uint, ctypes.POINTER(ctypes.c_wchar), ctypes.c_uint,
            ]
            self.mci_library.mciGetErrorStringW.restype = ctypes.c_int

        response = ctypes.create_unicode_buffer(256)
        error_code = self.mci_library.mciSendStringW(
            command, response, len(response), None)
        if error_code:
            error_message = ctypes.create_unicode_buffer(256)
            self.mci_library.mciGetErrorStringW(
                error_code, error_message, len(error_message))
            raise OSError(
                f"Windows audio error {error_code}: "
                f"{error_message.value or command}")
        return response.value

    def _stop_startup_tune(self):
        if not getattr(self, "startup_tune_open", False):
            return
        alias = self.startup_tune_alias
        for command in (f"stop {alias}", f"close {alias}"):
            try:
                self._send_mci_command(command)
            except OSError:
                logging.getLogger(__name__).exception(
                    "Could not release the JARVIS startup tune.")
        self.startup_tune_open = False

    def _start_camera(self):
        helper = self.project_root / "components" / "camera_feature" / "camera_capture.ps1"
        if not helper.is_file():
            self._camera_failed(f"Camera helper not found: {helper}")
            return
        try:
            for path in (self.preview_path, self.status_path, self.stop_path, self.capture_path):
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
            command = [
                "powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                "-File", str(helper), "-PreviewPath", str(self.preview_path),
                "-CapturePath", str(self.capture_path), "-StatusPath", str(self.status_path),
                "-StopPath", str(self.stop_path), "-AutoCaptureSeconds", "86400",
                "-IntervalMilliseconds", "700",
            ]
            self.camera_process = subprocess.Popen(
                command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError) as exc:
            self._camera_failed(f"Could not start camera: {exc}")

    def _refresh_camera(self):
        if self.closed or not self.window.winfo_exists():
            return
        if self.authenticating:
            return
        if self.camera_process is None:
            self.poll_id = self.window.after(500, self._refresh_camera)
            return
        if self.camera_process.poll() is not None:
            try:
                status = self.status_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                status = ""
            self._camera_failed(status.partition("|")[2] or "Camera helper stopped unexpectedly.")
            return
        try:
            if self.status_path.is_file():
                status = self.status_path.read_text(encoding="utf-8", errors="replace")
                if status.startswith("error|"):
                    self._camera_failed(status.partition("|")[2])
                    return
            metadata = self.preview_path.stat()
            if metadata.st_mtime_ns != self.last_frame_mtime:
                self.last_frame_mtime = metadata.st_mtime_ns
                with Image.open(self.preview_path) as source:
                    frame = np.asarray(source.convert("RGB"))
                self._set_camera_badge("CAMERA ONLINE", GREEN)
                self._process_frame(frame)
        except FileNotFoundError:
            pass
        except OSError as exc:
            self._camera_failed(f"Could not read the camera preview: {exc}")
            return
        except self.cv2.error as exc:
            self._set_status(f"Face detection failed: {exc}", RED)
        self.poll_id = self.window.after(250, self._refresh_camera)

    def _process_frame(self, frame):
        if self.face_recognizer is None:
            return
        boxes, face = self.face_recognizer.detect(frame)
        self.face_boxes = list(boxes)
        if len(boxes) > 1:
            self.consecutive_matches = 0
            self._set_recognition_badge("MULTIPLE FACES", AMBER)
            self._set_status("More than one face detected. Please stand alone in view.", AMBER)
            self.camera_status_label.config(text="ONE FACE AT A TIME", fg=AMBER)
        elif not len(boxes):
            self.consecutive_matches = 0
            self._set_recognition_badge("READY", GREEN)
            if not self.enrollment_samples:
                self._set_status("No face detected. Look toward the camera.", CYAN)
            self.camera_status_label.config(text="SCANNING FACE...", fg=CYAN)
        else:
            if self.enrollment_samples:
                self._collect_enrollment_sample(face)
            elif self.face_recognizer.has_profile and not self.authenticating:
                if self.face_recognizer.matches(face):
                    self.consecutive_matches += 1
                    self.last_mismatch_announcement = 0.0
                    self._set_recognition_badge("CHECKING IDENTITY", CYAN)
                    if self.matched_face_image is None:
                        avatar = Image.fromarray(face).convert("RGB").resize((76, 82))
                        self.matched_face_image = ImageTk.PhotoImage(avatar)
                    self._set_status("Admin face identified. Confirming identity...", GREEN)
                    self.camera_status_label.config(
                        text="ADMIN FACE IDENTIFIED", fg=GREEN)
                    if self.consecutive_matches >= 3:
                        self._confirm_match(frame)
                else:
                    self.consecutive_matches = 0
                    self._set_recognition_badge("TRY AGAIN", RED)
                    self._set_status(
                        "Face identity did not match. Please try again.", RED)
                    self.camera_status_label.config(
                        text="FACE ID MISMATCH  /  TRY AGAIN", fg=RED)
                    now = time.monotonic()
                    if (self.on_face_not_matched
                            and now - self.last_mismatch_announcement >= 5):
                        self.last_mismatch_announcement = now
                        self.on_face_not_matched()
            elif not self.face_recognizer.has_profile and not self.enrollment_samples:
                self._set_status("Face detected. Enroll this face to set up admin access.", AMBER)

        display = Image.fromarray(frame.copy())
        draw = ImageDraw.Draw(display)
        for x, y, w, h in boxes:
            center_x, center_y = x + w // 2, y + h // 2
            radius = max(w, h) // 2 + 12
            draw.ellipse(
                (center_x - radius, center_y - radius,
                 center_x + radius, center_y + radius),
                outline="#08baff", width=3)
            draw.arc(
                (center_x - radius - 8, center_y - radius - 8,
                 center_x + radius + 8, center_y + radius + 8),
                start=(time.monotonic() * 70) % 360, end=(time.monotonic() * 70) % 360 + 100,
                fill="#61ddff", width=2)
            draw.rectangle((x, y, x + w, y + h), outline="#25d8f2", width=2)
        display.thumbnail((700, 520), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(display)
        self.preview_label.config(image=self.preview_image, text="")
        if not self.face_recognizer.has_profile and not self.authenticating:
            self.enroll_button.grid()

    def _begin_enrollment(self):
        if self.cv2 is None or self.camera_process is None or self.camera_process.poll() is not None:
            self._set_status("Start the camera before enrolling an admin face.", RED)
            return
        if not self.face_boxes:
            self._set_status("No face detected. Move into the camera view first.", AMBER)
            return
        if len(self.face_boxes) != 1:
            self._set_status("Only one face can be enrolled at a time.", AMBER)
            return
        if self.face_recognizer.has_profile:
            self._set_status(
                "An admin face is already enrolled. Remove the local profile file to reset it.",
                AMBER)
            return
        self.enrollment_samples = []
        self.enroll_button.config(state="disabled", text="CAPTURING FACE SAMPLES...")
        self._set_status("Hold still while JARVIS captures several face angles...", CYAN)

    def _collect_enrollment_sample(self, face):
        self.enrollment_samples.append(face.copy())
        self._set_status(
            f"Registering admin face... {len(self.enrollment_samples)} / 12",
            CYAN)
        if len(self.enrollment_samples) < 12:
            return
        try:
            self.face_recognizer.enroll(self.enrollment_samples)
            self.enrollment_samples = []
            self.enroll_button.config(state="disabled")
            self.consecutive_matches = 0
            self._set_status("Admin face saved locally. Verifying your face...", GREEN)
        except (OSError, RuntimeError, self.cv2.error) as exc:
            self.enrollment_samples = []
            self.enroll_button.config(state="normal", text="TRY ADMIN ENROLLMENT AGAIN")
            self._set_status(f"Could not save the admin face profile: {exc}", RED)

    def _confirm_match(self, frame=None):
        if self.authenticating:
            return
        self.authenticating = True
        self._set_recognition_badge("ACCESS GRANTED", GREEN)
        self._set_camera_badge("IDENTITY VERIFIED", GREEN)
        self.camera_status_label.config(
            text="FACE RECOGNIZED  /  ACCESS GRANTED", fg=GREEN)
        self.scan_title_label.configure(
            text="FACE RECOGNIZED  /  ACCESS GRANTED", fg=GREEN)
        self.scan_message_label.configure(
            text=f"Welcome back, {self.employee_details.get('name', 'Boss')}.",
            fg=GREEN)
        if self.scan_animation_id:
            self.window.after_cancel(self.scan_animation_id)
            self.scan_animation_id = None
        self.scan_progress.delete("all")
        self.scan_progress.create_rectangle(
            1, 1, max(2, self.scan_progress.winfo_width() - 1), 8,
            fill=GREEN, outline="")
        if self.on_face_matched:
            self.on_face_matched()
        on_face_frame_matched = getattr(
            self, "on_face_frame_matched", None)
        if on_face_frame_matched and frame is not None:
            on_face_frame_matched(
                self.employee_details.get("employee_id"), frame.copy())
        self._stop_camera()
        self._render_authenticated_details()
        self.detail_seconds_remaining = 10
        self._update_detail_countdown()

    def _update_detail_countdown(self):
        if self.closed or not self.authenticating:
            return
        if self.detail_seconds_remaining <= 0:
            self._finish_authentication()
            return
        self.countdown_label.config(
            text=f"Dashboard opens in {self.detail_seconds_remaining} seconds")
        self.detail_seconds_remaining -= 1
        self.detail_countdown_id = self.window.after(
            1000, self._update_detail_countdown)

    def _finish_authentication(self):
        if self.closed:
            return
        self.on_authenticated()

    def _camera_failed(self, message):
        self.camera_error = message
        self._set_camera_badge("CAMERA OFFLINE", RED)
        self._set_recognition_badge("CAMERA UNAVAILABLE", RED)
        self._set_status(f"Camera unavailable: {message}", RED)
        self.preview_label.config(image="", text="CAMERA UNAVAILABLE", fg=RED)
        self.retry_button.grid()

    def _retry_camera(self):
        self._stop_camera()
        self.camera_error = None
        self.retry_button.grid_remove()
        self.preview_label.config(text="RECONNECTING CAMERA...", fg=MUTED)
        self._set_camera_badge("CAMERA CONNECTING", AMBER)
        self._start_camera()
        if self.poll_id:
            try:
                self.window.after_cancel(self.poll_id)
            except tk.TclError:
                pass
        self.poll_id = self.window.after(250, self._refresh_camera)

    def _set_status(self, text, color):
        if not self.closed and self.window.winfo_exists():
            self.status_label.config(text=text, fg=color)

    def _set_camera_badge(self, text, color):
        if not self.closed and self.window.winfo_exists():
            self.camera_badge.configure(text=f"●  {text}", fg=color)

    def _set_recognition_badge(self, text, color):
        if not self.closed and self.window.winfo_exists():
            backgrounds = {
                GREEN: "#092d25", CYAN: "#082c3e",
                AMBER: "#3a2a08", RED: "#3a1018",
            }
            self.recognition_badge.configure(
                text=text, fg=color, bg=backgrounds.get(color, PANEL2))

    def _stop_camera(self):
        process = self.camera_process
        self.camera_process = None
        if process and process.poll() is None:
            try:
                self.stop_path.write_text("stop", encoding="utf-8")
                process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.kill()
        for path in (self.preview_path, self.status_path, self.stop_path, self.capture_path):
            try:
                path.unlink()
            except FileNotFoundError:
                pass

    def close(self):
        if self.closed:
            return
        self.closed = True
        self._stop_startup_tune()
        for callback_id in (
                self.poll_id, self.splash_animation_id, self.splash_transition_id,
                self.scan_animation_id,
                self.detail_countdown_id, self.clock_update_id):
            if callback_id:
                try:
                    self.window.after_cancel(callback_id)
                except tk.TclError:
                    pass
        self._stop_camera()
        if self.window.winfo_exists():
            self.window.destroy()
