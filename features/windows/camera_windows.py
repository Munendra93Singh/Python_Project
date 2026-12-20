import calendar
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request
import webbrowser
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import simpledialog, ttk
from PIL import Image, ImageDraw, ImageOps, ImageTk

from components.theme.ui_theme import *


class CameraWindowsMixin:
    def _build_camera_panel(self, parent):
            panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                             highlightthickness=1, height=230)
            panel.pack(fill="x", padx=2, pady=(2, 6))
            panel.pack_propagate(False)
            titlebar = tk.Frame(panel, bg=PANEL)
            titlebar.pack(fill="x", padx=7, pady=(6, 3))
            tk.Label(titlebar, text="CAMERA", bg=PANEL, fg="#a8c9d8",
                     font=("Segoe UI", 8, "bold")).pack(side="left")
            self.camera_live_badge = tk.Label(titlebar, text="●  LIVE", bg=PANEL, fg=GREEN,
                                              font=("Segoe UI", 7, "bold"))
            self.camera_live_badge.pack(side="right")
            preview_frame = tk.Frame(panel, bg="#020912", height=112)
            preview_frame.pack(fill="x", padx=6, pady=3)
            preview_frame.pack_propagate(False)
            self.camera_preview_label = tk.Label(preview_frame, text="CAMERA STARTING",
                                                 bg="#020912", fg=MUTED,
                                                 font=("Segoe UI", 6, "bold"))
            self.camera_preview_label.pack(expand=True)
            self.camera_timer_label = tk.Label(panel, text="CAMERA STARTING...",
                                               bg=PANEL, fg=CYAN,
                                               font=("Segoe UI", 6, "bold"))
            self.camera_timer_label.pack(pady=(2, 3))
            tk.Button(panel, text="View Full Screen",
                      command=self._open_camera_fullscreen,
                      bg=PANEL2, fg=CYAN, activebackground="#16374a",
                      activeforeground=CYAN, relief="flat",
                      font=("Segoe UI", 7, "bold"), padx=5, pady=4,
                      cursor="hand2").pack(fill="x", padx=6, pady=(0, 6))
            tk.Label(panel, text="VOICE: START / STOP CAMERA", bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 6, "bold")).pack(pady=(0, 5))
            self.camera_settings_button = tk.Button(
                panel, text="CAMERA SETTINGS", command=self._open_camera_settings,
                bg=PANEL2, fg=TEXT, activebackground="#16374a", relief="flat",
                font=("Segoe UI", 6, "bold"), padx=4, pady=3, cursor="hand2")
            self.camera_settings_button.pack(fill="x", padx=6, pady=(0, 6))
            self.camera_settings_button.pack_forget()

    def _open_camera_settings(self):
            try:
                os.startfile("ms-settings:privacy-webcam")
                self._set_activity("Allow desktop apps to access the camera, then press Retry Camera.")
            except OSError as exc:
                self._set_activity(f"Could not open camera privacy settings: {exc}")

    def _open_member_gallery(self, autoplay=True, selected_path=None):
            self.member_photo_dir.mkdir(parents=True, exist_ok=True)
            suffixes = {".jpg", ".jpeg", ".png", ".bmp"}
            self.gallery_paths = sorted(
                (path for path in self.member_photo_dir.iterdir()
                 if path.is_file() and path.suffix.lower() in suffixes),
                key=lambda path: path.stat().st_mtime, reverse=True)
            if not self.gallery_paths:
                self._set_activity("No photos have been captured in the Jarvis camera panel yet.")
                return

            if not self.gallery_window or not self.gallery_window.winfo_exists():
                self.core.grid_remove()
                window = tk.Frame(self.core_panel.body, bg=PANEL)
                window.grid(row=0, column=0, sticky="nsew")
                self.gallery_window = window
                titlebar = tk.Frame(window, bg=PANEL)
                titlebar.pack(fill="x", padx=4, pady=(0, 4))
                tk.Label(titlebar, text="MEMBER PHOTOS", bg=PANEL, fg=CYAN,
                         font=("Segoe UI", 8, "bold")).pack(side="left")
                tk.Button(titlebar, text="X", command=self._close_member_gallery,
                          bg=PANEL2, fg=TEXT, relief="flat", padx=6, pady=1,
                          font=("Segoe UI", 7, "bold")).pack(side="right")
                gallery_body = tk.Frame(window, bg=PANEL)
                gallery_body.pack(fill="both", expand=True)
                list_panel = tk.Frame(gallery_body, bg=PANEL, width=125,
                                      highlightbackground=EDGE, highlightthickness=1)
                list_panel.pack(side="left", fill="y", padx=(0, 6))
                list_panel.pack_propagate(False)
                tk.Label(list_panel, text="SAVED PHOTOS", bg=PANEL, fg=MUTED,
                         font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=6, pady=5)
                list_frame = tk.Frame(list_panel, bg=PANEL)
                list_frame.pack(fill="both", expand=True, padx=4, pady=(0, 4))
                list_scroll = tk.Scrollbar(list_frame)
                list_scroll.pack(side="right", fill="y")
                self.gallery_listbox = tk.Listbox(
                    list_frame, bg=PANEL2, fg=TEXT, selectbackground="#0b5269",
                    selectforeground="white", relief="flat", activestyle="none",
                    font=("Segoe UI", 7), yscrollcommand=list_scroll.set,
                    exportselection=False)
                self.gallery_listbox.pack(side="left", fill="both", expand=True)
                list_scroll.config(command=self.gallery_listbox.yview)
                self.gallery_listbox.bind("<<ListboxSelect>>", self._gallery_select)

                viewer = tk.Frame(gallery_body, bg=PANEL,
                                  highlightbackground=EDGE, highlightthickness=1)
                viewer.pack(side="left", fill="both", expand=True)
                self.gallery_image_label = tk.Label(viewer, bg="#020912")
                self.gallery_image_label.pack(expand=True, padx=4, pady=(4, 1))
                self.gallery_caption = tk.Label(viewer, text="", bg=PANEL, fg=CYAN,
                                                font=("Segoe UI", 7, "bold"))
                self.gallery_caption.pack(fill="x", padx=4, pady=(0, 4))
                controls = tk.Frame(window, bg=PANEL)
                controls.pack(fill="x", pady=(4, 0))
                tk.Button(controls, text="PREVIOUS", command=lambda: self._gallery_step(-1),
                          bg=PANEL2, fg=TEXT, relief="flat", padx=8, pady=3,
                          font=("Segoe UI", 7)).pack(side="left")
                self.gallery_play_button = tk.Button(
                    controls, text="PAUSE", command=self._toggle_gallery_autoplay,
                    bg="#0b3449", fg=CYAN, relief="flat", padx=8, pady=3,
                    font=("Segoe UI", 7))
                self.gallery_play_button.pack(side="left", padx=8)
                tk.Button(controls, text="NEXT", command=lambda: self._gallery_step(1),
                          bg=PANEL2, fg=TEXT, relief="flat", padx=8, pady=3,
                          font=("Segoe UI", 7)).pack(side="left")
            elif self.gallery_after_id:
                self.root.after_cancel(self.gallery_after_id)
                self.gallery_after_id = None

            self.gallery_autoplay = autoplay
            self.gallery_play_button.config(text="PAUSE" if autoplay else "PLAY")
            self.gallery_listbox.delete(0, "end")
            for photo_path in self.gallery_paths:
                self.gallery_listbox.insert("end", photo_path.name)
            if selected_path:
                try:
                    self.gallery_index = self.gallery_paths.index(Path(selected_path))
                except ValueError:
                    self.gallery_index = 0
            else:
                self.gallery_index = 0
            self._show_gallery_image()

    def _show_gallery_image(self):
            if not self.gallery_window or not self.gallery_window.winfo_exists() or not self.gallery_paths:
                return
            path = self.gallery_paths[self.gallery_index]
            try:
                with Image.open(path) as source:
                    preview = ImageOps.contain(source.convert("RGB"), (220, 160))
                self.gallery_image = ImageTk.PhotoImage(preview)
                self.gallery_image_label.config(image=self.gallery_image, text="")
                self.gallery_caption.config(
                    text=f"{self.gallery_index + 1} / {len(self.gallery_paths)}    {path.name}")
                self.gallery_listbox.selection_clear(0, "end")
                self.gallery_listbox.selection_set(self.gallery_index)
                self.gallery_listbox.activate(self.gallery_index)
                self.gallery_listbox.see(self.gallery_index)
            except (OSError, tk.TclError) as exc:
                self.gallery_image_label.config(image="", text=f"Could not display photo: {exc}", fg=RED)
            if self.gallery_autoplay:
                self.gallery_after_id = self.root.after(2800, lambda: self._gallery_step(1))

    def _gallery_select(self, _event=None):
            if not hasattr(self, "gallery_listbox"):
                return
            selection = self.gallery_listbox.curselection()
            if selection and selection[0] != self.gallery_index:
                if self.gallery_after_id:
                    self.root.after_cancel(self.gallery_after_id)
                    self.gallery_after_id = None
                self.gallery_autoplay = False
                self.gallery_play_button.config(text="PLAY")
                self.gallery_index = selection[0]
                self._show_gallery_image()

    def _gallery_step(self, offset):
            if not self.gallery_paths:
                return
            if self.gallery_after_id:
                self.root.after_cancel(self.gallery_after_id)
                self.gallery_after_id = None
            self.gallery_index = (self.gallery_index + offset) % len(self.gallery_paths)
            self._show_gallery_image()

    def _toggle_gallery_autoplay(self):
            self.gallery_autoplay = not self.gallery_autoplay
            self.gallery_play_button.config(text="PAUSE" if self.gallery_autoplay else "PLAY")
            if self.gallery_after_id:
                self.root.after_cancel(self.gallery_after_id)
                self.gallery_after_id = None
            if self.gallery_autoplay:
                self.gallery_after_id = self.root.after(2800, lambda: self._gallery_step(1))

    def _close_member_gallery(self):
            if self.gallery_after_id:
                self.root.after_cancel(self.gallery_after_id)
                self.gallery_after_id = None
            if self.gallery_window and self.gallery_window.winfo_exists():
                self.gallery_window.destroy()
            self.gallery_window = None
            self.gallery_image = None
            if hasattr(self, "core") and self.core.winfo_exists():
                self.core.grid()

    def _open_camera_fullscreen(self):
            if not hasattr(self, "sidebar_hologram"):
                return
            if self.camera_fullscreen_window and self.camera_fullscreen_window.winfo_exists():
                self.camera_fullscreen_window.lift()
                self.camera_fullscreen_window.focus_force()
                return
            if self.camera_process is None:
                self._start_embedded_camera()

            try:
                self.sidebar_hologram.pack_forget()
            except tk.TclError:
                pass
            hologram_parent = self.sidebar_hologram.master
            window = tk.Frame(hologram_parent, bg="#020912")
            window.pack(fill="both", expand=True, padx=2, pady=2)
            self.camera_fullscreen_window = window

            titlebar = tk.Frame(window, bg="#071624")
            titlebar.pack(fill="x", padx=4, pady=4)
            tk.Label(titlebar, text="JARVIS CAMERA  /  LIVE",
                     bg="#071624", fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)
            tk.Button(titlebar, text="MINIMIZE",
                      command=self._close_camera_fullscreen,
                      bg="#103249", fg=CYAN,
                      activebackground="#16374a", activeforeground=CYAN,
                      relief="flat", padx=10, pady=5,
                      font=("Segoe UI", 8, "bold"),
                      cursor="hand2").pack(side="right")

            preview = tk.Label(window, text="CAMERA STARTING",
                               bg="#020912", fg=MUTED,
                               font=("Segoe UI", 10, "bold"))
            preview.pack(fill="both", expand=True)
            preview.bind("<Configure>", lambda _event:
                         self._refresh_camera_fullscreen(preview))
            self.camera_fullscreen_preview = preview
            self._refresh_camera_fullscreen(preview)
            if hasattr(self, "hologram_status") and self.hologram_status.winfo_exists():
                self.hologram_status.config(text="CAMERA LIVE  /  HOLOGRAM AREA", fg=CYAN)
            self._set_activity("Camera fullscreen mein Hologram panel cover kar raha hai.")

    def _refresh_camera_fullscreen(self, preview=None):
            preview = preview or getattr(self, "camera_fullscreen_preview", None)
            if not (preview and preview.winfo_exists()):
                return
            try:
                metadata = self.camera_preview_path.stat()
                if metadata.st_mtime_ns != getattr(self, "camera_fullscreen_mtime", 0):
                    preview.update_idletasks()
                    width = max(preview.winfo_width(), 320)
                    height = max(preview.winfo_height(), 240)
                    with Image.open(self.camera_preview_path) as source:
                        image = ImageOps.fit(source.convert("RGB"), (width, height),
                                             method=Image.Resampling.LANCZOS)
                    self.camera_fullscreen_image = ImageTk.PhotoImage(image)
                    preview.configure(image=self.camera_fullscreen_image, text="")
                    self.camera_fullscreen_mtime = metadata.st_mtime_ns
            except (FileNotFoundError, OSError, tk.TclError):
                pass
            if self.camera_fullscreen_window and self.camera_fullscreen_window.winfo_exists():
                self.camera_fullscreen_poll_id = self.root.after(
                    350, lambda: self._refresh_camera_fullscreen(preview))

    def _open_camera_zoom(self):
            self._stop_embedded_camera()
            if not hasattr(self, "sidebar_hologram"):
                return
            try:
                self.sidebar_hologram.pack_forget()
            except tk.TclError:
                pass
            hologram_parent = self.sidebar_hologram.master
            window = tk.Frame(hologram_parent, bg="#020912")
            window.pack(fill="both", expand=True, padx=2, pady=2)
            self.camera_fullscreen_window = window

            titlebar = tk.Frame(window, bg="#071624")
            titlebar.pack(fill="x", padx=4, pady=4)
            tk.Label(titlebar, text="JARVIS CAMERA  /  ZOOM",
                     bg="#071624", fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(side="left", padx=8)
            tk.Button(titlebar, text="MINIMIZE",
                      command=self._close_camera_fullscreen,
                      bg="#103249", fg=CYAN, relief="flat",
                      padx=10, pady=5, font=("Segoe UI", 8, "bold"),
                      cursor="hand2").pack(side="right")

            preview = tk.Label(window, text="Loading camera photo...",
                               bg="#020912", fg=MUTED,
                               font=("Segoe UI", 10, "bold"))
            preview.pack(fill="both", expand=True)
            source_path = self.camera_capture_path if (
                getattr(self, "camera_capture_path", None)
                and self.camera_capture_path.is_file()
            ) else self.camera_preview_path
            if source_path.is_file():
                try:
                    preview.update_idletasks()
                    width = max(preview.winfo_width(), 320)
                    height = max(preview.winfo_height(), 240)
                    with Image.open(source_path) as source:
                        image = ImageOps.fit(source.convert("RGB"), (width, height),
                                             method=Image.Resampling.LANCZOS)
                    self.camera_fullscreen_image = ImageTk.PhotoImage(image)
                    preview.configure(image=self.camera_fullscreen_image, text="")
                except (OSError, ValueError, tk.TclError):
                    preview.configure(text="Camera photo unavailable")
            else:
                preview.configure(text="No camera photo available")
            if hasattr(self, "hologram_status") and self.hologram_status.winfo_exists():
                self.hologram_status.config(text="CAMERA ZOOM  /  PHOTO", fg=CYAN)
            self._set_activity("Camera stopped and photo zoomed over the Hologram area.")

    def _close_camera_fullscreen(self):
            if self.camera_fullscreen_poll_id:
                self.root.after_cancel(self.camera_fullscreen_poll_id)
                self.camera_fullscreen_poll_id = None
            if self.camera_fullscreen_window and self.camera_fullscreen_window.winfo_exists():
                self.camera_fullscreen_window.destroy()
            self.camera_fullscreen_window = None
            self.camera_fullscreen_preview = None
            self.camera_fullscreen_image = None
            if hasattr(self, "sidebar_hologram") and self.sidebar_hologram.winfo_exists():
                self.sidebar_hologram.pack(fill="both", expand=True, padx=2, pady=2)
            if hasattr(self, "hologram_status") and self.hologram_status.winfo_exists():
                self.hologram_status.config(text="HEY JARVIS  /  LISTENING", fg=GREEN)
            self._set_activity("Camera Hologram se hide hokar sidebar preview mein wapas aa gayi.")

    def _display_captured_photo(self, path):
            self._set_activity(f"Photo saved locally: {Path(path).name}")
            self._open_member_gallery(autoplay=False, selected_path=path)
