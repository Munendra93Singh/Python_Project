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
import re
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import simpledialog, ttk
from PIL import Image, ImageDraw, ImageOps, ImageTk
from components.avatar.avatar import HologramAvatar
from components.theme.ui_theme import *


class MiniWindowsMixin:
    def _on_minimize(self, _event=None):
            self.root.after(120, self._check_minimized)

    def _check_minimized(self):
            if not self.closed and self.root.state() == "iconic":
                self._show_mini()

    def _track_main_window_state(self, _event=None):
            state = self.root.state()
            if not self.mini_mode and state in ("normal", "zoomed"):
                self.main_window_state = state

    def _show_mini(self):
            if self.closed:
                return
            state = self.root.state()
            if state in ("normal", "zoomed"):
                self.main_window_state = state
            if getattr(self, "mini_window", None) and self.mini_window.winfo_exists():
                self.mini_mode = True
                self.root.withdraw()
                self.mini_window.deiconify()
                self.mini_window.lift()
                return

            self.root.withdraw()
            mini = tk.Toplevel(self.root)
            self.mini_window = mini
            self.mini_mode = True
            mini.title("Jarvis")
            x = max(8, mini.winfo_screenwidth() - 240)
            y = max(8, mini.winfo_screenheight() - 320)
            mini.geometry(f"220x270+{x}+{y}")
            mini.resizable(False, False)
            mini.configure(bg="#071421")
            mini.attributes("-topmost", True)
            mini.protocol("WM_DELETE_WINDOW", self._restore_main)

            project_root = Path(__file__).resolve().parents[2]
            photo_path = project_root / "assets" / "jarvis_hologram.jfif"
            hologram = HologramAvatar(
                mini,
                mode="photo",
                image_path=str(photo_path) if photo_path.is_file() else None,
                width=220,
                height=270,
            )
            self.mini_avatar = hologram
            hologram.pack(fill="both", expand=True)

    def _start_mini_drag(self, event):
            if not hasattr(self, "mini_window") or not self.mini_window:
                return
            self._mini_drag = (
                event.x_root,
                event.y_root,
                self.mini_window.winfo_x(),
                self.mini_window.winfo_y(),
            )

    def _move_mini(self, event):
            if not hasattr(self, "_mini_drag"):
                return
            start_x, start_y, window_x, window_y = self._mini_drag
            dx = event.x_root - start_x
            dy = event.y_root - start_y
            self.mini_window.geometry(f"+{window_x + dx}+{window_y + dy}")

    def _finish_mini_drag(self, event):
            if hasattr(self, "_mini_drag"):
                del self._mini_drag
            return

    def _restore_main(self):
            if self.mini_window and self.mini_window.winfo_exists():
                self.mini_window.destroy()
            self.mini_window = None
            self.mini_avatar = None
            self.mini_mode = False
            self.root.deiconify()
            self.root.state(self.main_window_state)
            self.root.lift()

    def _maximize_main(self):
            self.main_window_state = "zoomed"
            self._restore_main()
            self.root.state("zoomed")
