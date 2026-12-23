"""Embedded Jarvis HD camera preview with consent-gated encrypted captures."""

from io import BytesIO
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw, ImageTk

from components.theme.ui_theme import (
    AMBER, BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, TEXT,
)
from features.employee_intelligence.service import local_data_root

from .camera_service import CameraService
from .secure_capture_store import SecureCaptureStore


class HDCameraView:
    def __init__(self, parent):
        self.parent = parent
        self.results = queue.Queue()
        self.frames = queue.Queue(maxsize=1)
        self.commands = queue.Queue()
        self.stop_event = None
        self.device_scan_stop = threading.Event()
        self.worker = None
        self.device_scan_thread = None
        self.poll_id = None
        self.preview_image = None
        self.latest_frame = None
        self.latest_quality = None
        self.latest_blink_verified = False
        self.saved_path = None
        self.running = False
        self.closed = False
        self.store = SecureCaptureStore(
            local_data_root() / "hd_camera" / "captures")
        self.devices = []
        self._build()
        self._start_device_scan()
        self.poll_id = self.parent.after(80, self._poll)

    def _build(self):
        self.parent.configure(bg=BG)
        self.parent.grid_columnconfigure(0, weight=3)
        self.parent.grid_columnconfigure(1, weight=2)
        self.parent.grid_rowconfigure(1, weight=1)
        tk.Label(
            self.parent, text="HD CAMERA • SECURE CAPTURE", bg=BG, fg=CYAN,
            font=("Segoe UI", 16, "bold")).grid(
                row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        self.preview = tk.Label(
            self.parent, text="Select a camera and start preview",
            bg="#020912", fg=MUTED, highlightbackground=EDGE,
            highlightthickness=1, font=("Segoe UI", 11, "bold"))
        self.preview.grid(row=1, column=0, sticky="nsew", padx=(16, 8), pady=8)
        panel = tk.Frame(
            self.parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        panel.grid(row=1, column=1, sticky="nsew", padx=(8, 16), pady=8)
        panel.grid_columnconfigure(0, weight=1)

        tk.Label(
            panel, text="CAMERA DEVICE", bg=PANEL, fg=CYAN,
            font=("Segoe UI", 9, "bold")).grid(
                row=0, column=0, sticky="w", padx=12, pady=(12, 4))
        self.device_var = tk.StringVar()
        self.device_picker = ttk.Combobox(
            panel, textvariable=self.device_var, state="disabled",
            values=(), width=24)
        self.device_picker.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))
        self.device_picker.bind("<<ComboboxSelected>>", self._device_selected)
        self.camera_status = tk.Label(
            panel, text="Detecting available cameras...", bg=PANEL, fg=MUTED,
            justify="left", wraplength=250, font=("Segoe UI", 9))
        self.camera_status.grid(row=2, column=0, sticky="w", padx=12, pady=4)
        self.metrics = tk.Label(
            panel, text="Resolution: —    FPS: —", bg=PANEL, fg=TEXT,
            justify="left", font=("Segoe UI", 9, "bold"))
        self.metrics.grid(row=3, column=0, sticky="w", padx=12, pady=4)
        self.quality_status = tk.Label(
            panel, text="Face quality: waiting for camera", bg=PANEL, fg=MUTED,
            justify="left", wraplength=260, font=("Segoe UI", 9, "bold"))
        self.quality_status.grid(row=4, column=0, sticky="w", padx=12, pady=4)
        self.blink_status = tk.Label(
            panel, text="Liveness: advisory blink check not started",
            bg=PANEL, fg=MUTED, justify="left", wraplength=260,
            font=("Segoe UI", 8))
        self.blink_status.grid(row=5, column=0, sticky="w", padx=12, pady=4)

        self.controls_panel = tk.Frame(panel, bg=PANEL)
        self.controls_panel.grid(row=6, column=0, sticky="ew", padx=8, pady=5)
        tk.Label(
            self.controls_panel, text="SUPPORTED CAMERA CONTROLS",
            bg=PANEL, fg=CYAN, font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=4)
        self.control_labels = {}
        for name in ("Brightness", "Contrast", "Exposure", "Focus"):
            row = tk.Frame(self.controls_panel, bg=PANEL)
            row.pack(fill="x", pady=1)
            label = tk.Label(
                row, text=f"{name}: unsupported", bg=PANEL, fg=MUTED,
                anchor="w", font=("Segoe UI", 8))
            label.pack(side="left", fill="x", expand=True)
            self.control_labels[name] = label
            for symbol, amount in (("−", -1), ("+", 1)):
                tk.Button(
                    row, text=symbol,
                    command=lambda control=name, step=amount: self._adjust_control(control, step),
                    bg=PANEL2, fg=CYAN, relief="flat", width=2,
                    font=("Segoe UI", 8, "bold"), cursor="hand2").pack(
                        side="right", padx=1)

        consent_frame = tk.Frame(panel, bg=PANEL)
        consent_frame.grid(row=7, column=0, sticky="ew", padx=12, pady=(4, 2))
        self.consent_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            consent_frame,
            text="I have the employee's consent for this photo.",
            variable=self.consent_var, bg=PANEL, fg=TEXT,
            activebackground=PANEL, activeforeground=CYAN,
            selectcolor=PANEL2, wraplength=250, justify="left",
            font=("Segoe UI", 8)).pack(anchor="w")
        self.capture_status = tk.Label(
            panel,
            text="Photos are encrypted for this Windows user. No identity profile is created.",
            bg=PANEL, fg=MUTED, justify="left", wraplength=260,
            font=("Segoe UI", 8))
        self.capture_status.grid(row=8, column=0, sticky="w", padx=12, pady=4)

        buttons = tk.Frame(panel, bg=PANEL)
        buttons.grid(row=9, column=0, sticky="ew", padx=8, pady=(4, 12))
        self.start_button = self._button(buttons, "START PREVIEW", self.start)
        self.stop_button = self._button(buttons, "STOP", self.stop, PANEL2)
        self.capture_button = self._button(
            buttons, "CAPTURE PHOTO", self.capture_photo, "#087e8b")
        self.retake_button = self._button(
            buttons, "RETAKE", self.retake_photo, PANEL2)
        self.stop_button.configure(state="disabled")
        self.capture_button.configure(state="disabled")
        self.retake_button.configure(state="disabled")

    @staticmethod
    def _button(parent, text, command, background="#087e8b"):
        button = tk.Button(
            parent, text=text, command=command, bg=background, fg="white",
            activebackground="#096b75", relief="flat", padx=8, pady=7,
            font=("Segoe UI", 8, "bold"), cursor="hand2")
        button.pack(fill="x", padx=4, pady=2)
        return button

    def _start_device_scan(self):
        def scan():
            try:
                devices = CameraService.enumerate_devices(
                    stop_event=self.device_scan_stop)
            except (OSError, RuntimeError, ImportError) as exc:
                self.results.put(("scan_error", str(exc)))
                return
            self.results.put(("devices", devices))

        self.device_scan_thread = threading.Thread(
            target=scan, daemon=True, name="jarvis-camera-device-scan")
        self.device_scan_thread.start()

    def _device_selected(self, _event=None):
        if self.running:
            released = self.stop()
            if released:
                self.parent.after(150, self.start)
            else:
                self.camera_status.configure(
                    text="Waiting for the previous camera session to release. "
                         "Start preview again once it has stopped.",
                    fg=AMBER)

    def start(self):
        if self.closed or self.worker and self.worker.is_alive():
            return
        selected = self.device_var.get()
        if not selected.startswith("Camera "):
            self.camera_status.configure(
                text="No camera selected or detected.", fg=RED)
            return
        try:
            device_index = int(selected.removeprefix("Camera "))
        except ValueError:
            self.camera_status.configure(text="Invalid camera selection.", fg=RED)
            return
        self.stop_event = threading.Event()
        self.running = True
        self.latest_frame = None
        self.latest_quality = None
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.capture_button.configure(state="disabled")
        self.camera_status.configure(text="Opening camera...", fg=CYAN)
        service = CameraService(
            device_index, self.stop_event, self.frames, self.results, self.commands)
        self.worker = threading.Thread(
            target=service.run, daemon=True, name="jarvis-hd-camera")
        self.worker.start()

    def _adjust_control(self, name, amount):
        if not self.running:
            return
        try:
            self.commands.put_nowait(("adjust", name, amount))
        except queue.Full:
            self.camera_status.configure(text="Camera control queue is busy.", fg=RED)

    def capture_photo(self):
        if not self.consent_var.get():
            self.capture_status.configure(
                text="Capture blocked: employee consent must be confirmed first.", fg=RED)
            return
        if self.latest_frame is None or not self.latest_quality or not self.latest_quality.acceptable:
            self.capture_status.configure(
                text="Capture blocked: improve face framing and image quality first.", fg=RED)
            return
        frame = self.latest_frame.copy()
        rgb = frame[:, :, ::-1]
        buffer = BytesIO()
        Image.fromarray(rgb).save(buffer, format="PNG")
        png_data = buffer.getvalue()
        self.capture_button.configure(state="disabled")
        self.capture_status.configure(text="Encrypting photo for this Windows user...", fg=CYAN)

        def save():
            try:
                path = self.store.save(png_data, consent_granted=True)
                self.results.put(("saved", path))
            except (OSError, PermissionError, ValueError) as exc:
                self.results.put(("save_error", str(exc)))

        threading.Thread(
            target=save, daemon=True, name="jarvis-encrypted-photo-save").start()

    def retake_photo(self):
        if not self.saved_path:
            return
        try:
            self.store.remove(self.saved_path)
        except (OSError, ValueError) as exc:
            self.capture_status.configure(
                text=f"Could not remove previous encrypted capture: {exc}", fg=RED)
            return
        self.saved_path = None
        self.retake_button.configure(state="disabled")
        self.capture_status.configure(
            text="Previous encrypted capture removed. You can take another photo.",
            fg=MUTED)
        self._update_capture_button()

    def stop(self):
        self.running = False
        if self.stop_event:
            self.stop_event.set()
        thread = self.worker
        if thread and thread.is_alive():
            thread.join(timeout=2)
        released = not thread or not thread.is_alive()
        if released:
            self.worker = None
        if not self.closed and self.parent.winfo_exists():
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.capture_button.configure(state="disabled")
            self.preview.configure(image="", text="Camera is off")
            self.preview_image = None
            self.latest_frame = None
            self.latest_quality = None
        return released

    def close(self):
        self.closed = True
        self.device_scan_stop.set()
        if self.poll_id:
            try:
                self.parent.after_cancel(self.poll_id)
            except tk.TclError:
                pass
            self.poll_id = None
        camera_released = self.stop()
        scan_thread = self.device_scan_thread
        if scan_thread and scan_thread.is_alive():
            scan_thread.join(timeout=2)
        return camera_released and (not scan_thread or not scan_thread.is_alive())

    def _poll(self):
        self.poll_id = None
        if self.closed or not self.parent.winfo_exists():
            return
        try:
            while True:
                event = self.results.get_nowait()
                self._handle_event(event)
        except queue.Empty:
            pass
        try:
            frame_data = self.frames.get_nowait()
        except queue.Empty:
            frame_data = None
        if frame_data:
            self._show_frame(*frame_data)
        if not self.closed and self.parent.winfo_exists():
            self.poll_id = self.parent.after(80, self._poll)

    def _handle_event(self, event):
        kind = event[0]
        if kind == "devices":
            self.devices = event[1]
            if self.devices:
                values = [f"Camera {index}" for index in self.devices]
                self.device_picker.configure(values=values, state="readonly")
                if not self.device_var.get():
                    self.device_var.set(values[0])
                self.start_button.configure(state="normal")
                self.camera_status.configure(
                    text=f"{len(values)} camera device(s) found.", fg=GREEN)
            else:
                self.camera_status.configure(text="No camera devices detected.", fg=RED)
        elif kind == "scan_error":
            self.camera_status.configure(text=f"Camera scan failed: {event[1]}", fg=RED)
        elif kind == "status":
            self.camera_status.configure(text=event[1], fg=CYAN)
            if event[1] == "Camera stopped.":
                self.running = False
                self.start_button.configure(state="normal")
                self.stop_button.configure(state="disabled")
        elif kind == "error":
            self.camera_status.configure(text=event[1], fg=RED)
            self.running = False
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
        elif kind == "controls":
            supported = event[1]
            for name, label in self.control_labels.items():
                value = supported.get(name)
                label.configure(
                    text=f"{name}: {value:.2f}" if value is not None
                    else f"{name}: unsupported",
                    fg=TEXT if value is not None else MUTED)
        elif kind == "control":
            _kind, name, value = event
            self.control_labels[name].configure(text=f"{name}: {value:.2f}", fg=TEXT)
        elif kind == "control_error":
            self.camera_status.configure(
                text=f"{event[1]} control: {event[2]}", fg=RED)
        elif kind == "saved":
            self.saved_path = event[1]
            self.capture_status.configure(
                text="Photo encrypted and saved to the local user profile.",
                fg=GREEN)
            self.retake_button.configure(state="normal")
        elif kind == "save_error":
            self.capture_status.configure(text=f"Photo was not saved: {event[1]}", fg=RED)
        self._update_capture_button()

    def _show_frame(self, frame, quality, resolution, fps, blink_verified):
        self.latest_frame = frame
        self.latest_quality = quality
        self.latest_blink_verified = blink_verified
        width, height = resolution
        self.metrics.configure(
            text=f"Resolution: {width}×{height}    Measured FPS: {fps:.1f}")
        self.quality_status.configure(
            text=f"Face quality: {quality.message}",
            fg=GREEN if quality.acceptable else AMBER if len(quality.boxes) else MUTED)
        self.blink_status.configure(
            text=("Liveness advisory: blink detected; not an anti-spoof guarantee."
                  if blink_verified else
                  "Liveness advisory: blink once; this is not an access check."),
            fg=GREEN if blink_verified else MUTED)

        image = Image.fromarray(frame[:, :, ::-1])
        image.thumbnail((760, 560), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(image)
        scale_x = image.width / max(1, width)
        scale_y = image.height / max(1, height)
        color = "#43dfb7" if quality.acceptable else "#25d8f2"
        for x, y, box_width, box_height in quality.boxes:
            draw.rectangle(
                (x * scale_x, y * scale_y,
                 (x + box_width) * scale_x, (y + box_height) * scale_y),
                outline=color, width=3)
        scan_y = int((time.monotonic() * 65) % max(1, image.height))
        draw.line((0, scan_y, image.width, scan_y), fill="#25d8f2", width=1)
        self.preview_image = ImageTk.PhotoImage(image)
        self.preview.configure(image=self.preview_image, text="")
        self._update_capture_button()

    def _update_capture_button(self):
        enabled = (
            self.running and self.latest_frame is not None
            and self.latest_quality is not None and self.latest_quality.acceptable
            and self.consent_var.get() and not self.saved_path
        )
        self.capture_button.configure(state="normal" if enabled else "disabled")
