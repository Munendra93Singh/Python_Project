"""Embedded live verification view using the existing local face profile."""

import queue
import threading
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageTk

from components.theme.ui_theme import BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, TEXT
from .face_recognizer import FaceRecognizer


class FaceRecognitionView:
    def __init__(self, parent, project_root, reference_photo_dir):
        self.parent = parent
        self.project_root = project_root
        self.reference_photo_dir = reference_photo_dir
        self.results = queue.Queue(maxsize=1)
        self.stop_event = None
        self.worker = None
        self.poll_id = None
        self.preview_image = None
        self.running = False
        self._build()

    def _build(self):
        self.parent.configure(bg=BG)
        self.parent.grid_columnconfigure(0, weight=3)
        self.parent.grid_columnconfigure(1, weight=2)
        self.parent.grid_rowconfigure(1, weight=1)
        tk.Label(self.parent, text="FACE RECOGNITION", bg=BG, fg=CYAN,
                 font=("Segoe UI", 17, "bold")).grid(
                     row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(16, 8))

        self.preview = tk.Label(
            self.parent, text="Camera is off", bg="#020912", fg=MUTED,
            highlightbackground=EDGE, highlightthickness=1,
            font=("Segoe UI", 11, "bold"))
        self.preview.grid(row=1, column=0, sticky="nsew", padx=(18, 8), pady=8)
        details = tk.Frame(
            self.parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        details.grid(row=1, column=1, sticky="nsew", padx=(8, 18), pady=8)
        tk.Label(details, text="LOCAL FACE MATCH", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(16, 8))
        tk.Label(
            details,
            text="Recognition uses the local admin face profile and existing reference photos. "
                 "Live frames stay in memory and are not saved.",
            bg=PANEL, fg=MUTED, justify="left", wraplength=300,
            font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(0, 14))
        self.status = tk.Label(
            details, text="READY", bg=PANEL, fg=TEXT,
            justify="left", wraplength=300, font=("Segoe UI", 10, "bold"))
        self.status.pack(anchor="w", padx=14, pady=(0, 14))
        self.start_button = tk.Button(
            details, text="START RECOGNITION", command=self.start,
            bg="#087e8b", fg="white", activebackground="#096b75",
            relief="flat", padx=12, pady=8, font=("Segoe UI", 9, "bold"),
            cursor="hand2")
        self.start_button.pack(anchor="w", padx=14, pady=4)
        self.stop_button = tk.Button(
            details, text="STOP CAMERA", command=self.stop,
            bg=PANEL2, fg=TEXT, activebackground="#16374a",
            relief="flat", padx=12, pady=8, font=("Segoe UI", 9, "bold"),
            cursor="hand2", state="disabled")
        self.stop_button.pack(anchor="w", padx=14, pady=4)

    def start(self):
        if self.worker and self.worker.is_alive():
            return
        self.stop_event = threading.Event()
        self.running = True
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self._set_status("Loading the local face profile and opening camera...", CYAN)
        self.worker = threading.Thread(
            target=self._camera_worker, args=(self.stop_event,),
            daemon=True, name="jarvis-face-recognition")
        self.worker.start()
        self.poll_id = self.parent.after(100, self._poll_results)

    def _camera_worker(self, stop_event):
        try:
            import cv2
        except ImportError as exc:
            self._put_result(("error", f"OpenCV is unavailable: {exc}"))
            return
        try:
            recognizer = FaceRecognizer(
                cv2,
                Path(self.project_root) / "assets" / "face_profiles" / "admin.yml",
                self.reference_photo_dir)
            if not recognizer.has_profile:
                self._put_result(("error", "No admin face profile or usable reference photo was found."))
                return

            capture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not capture.isOpened():
                capture.release()
                self._put_result(("error", "Could not open the camera."))
                return
            try:
                self._put_result(("status", "Scanning. Look toward the camera."))
                while not stop_event.is_set():
                    success, frame = capture.read()
                    if not success:
                        self._put_result(("error", "Could not read a camera frame."))
                        return
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    boxes, face = recognizer.detect(rgb)
                    if len(boxes) > 1:
                        status, color = "Only one face at a time.", (255, 190, 80)
                    elif face is None:
                        status, color = "No face detected. Look at the camera.", (37, 216, 242)
                    elif recognizer.matches(face):
                        status, color = "Face identity successfully matched.", (67, 223, 183)
                    else:
                        status, color = "Face identity did not match. Please try again.", (255, 82, 107)

                    for x, y, width, height in boxes:
                        cv2.rectangle(
                            rgb, (x, y), (x + width, y + height), color, 3)
                    self._put_result(("frame", Image.fromarray(rgb), status, color))
            finally:
                capture.release()
        except (OSError, RuntimeError, ValueError, cv2.error) as exc:
            self._put_result(("error", f"Face recognition could not start: {exc}"))

    def _put_result(self, result):
        try:
            self.results.put_nowait(result)
        except queue.Full:
            try:
                self.results.get_nowait()
            except queue.Empty:
                pass
            self.results.put_nowait(result)

    def _poll_results(self):
        self.poll_id = None
        try:
            while True:
                result = self.results.get_nowait()
                if result[0] == "status":
                    self._set_status(result[1], CYAN)
                elif result[0] == "error":
                    self._set_status(result[1], RED)
                    self._finish_camera()
                else:
                    _kind, image, message, color = result
                    if not self.parent.winfo_exists():
                        return
                    image.thumbnail((720, 520), Image.Resampling.LANCZOS)
                    self.preview_image = ImageTk.PhotoImage(image)
                    self.preview.configure(image=self.preview_image, text="")
                    self._set_status(message, color)
        except queue.Empty:
            pass
        if self.running and self.parent.winfo_exists():
            self.poll_id = self.parent.after(100, self._poll_results)

    def _set_status(self, message, color):
        if self.parent.winfo_exists():
            self.status.configure(text=message, fg=color)

    def stop(self):
        self.running = False
        if self.stop_event:
            self.stop_event.set()
        thread = self.worker
        if thread and thread.is_alive():
            thread.join(timeout=2)
        self.worker = None if not thread or not thread.is_alive() else thread
        camera_released = not thread or not thread.is_alive()
        self._finish_camera()
        if self.parent.winfo_exists():
            self.preview.configure(image="", text="Camera is off")
            self.preview_image = None
            self._set_status(
                "Camera stopped." if camera_released
                else "Waiting for camera to release...", MUTED)
        return camera_released

    def _finish_camera(self):
        self.running = False
        if self.poll_id:
            try:
                self.parent.after_cancel(self.poll_id)
            except tk.TclError:
                pass
        self.poll_id = None
        if self.parent.winfo_exists():
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")

    def close(self):
        return self.stop()
