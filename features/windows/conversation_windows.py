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
from components.data.jarvis_data import load_json, save_json


class ConversationWindowsMixin:
    def _append_conversation(self, role, message):
            entries = load_json(self.conversation_path, list, [])
            entries.append({
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "role": "user" if role == "you" else "jarvis",
                "message": str(message),
            })
            try:
                save_json(self.conversation_path, entries)
            except OSError as exc:
                self._set_activity(f"Conversation could not be saved: {exc}")
            if self.conversation_window and self.conversation_window.winfo_exists():
                self._refresh_conversation_window()

    def _open_conversation_window(self):
            if self.conversation_window and self.conversation_window.winfo_exists():
                self.conversation_window.lift()
                self.conversation_window.focus_force()
                return
            handle = self.window_manager.open(
                "Conversation History", title="Jarvis Conversation History",
                width=760, height=620, min_width=420, min_height=300,
                on_close=self._conversation_window_closed)
            self.conversation_window = handle
            window = handle.content
            header = tk.Frame(window, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
            header.pack(fill="x", padx=10, pady=10)
            tk.Label(header, text="CONVERSATION HISTORY", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=10, pady=8)
            tk.Button(header, text="OPEN JSON FILE",
                      command=lambda: os.startfile(str(self.conversation_path)),
                      bg=PANEL2, fg=TEXT, relief="flat", font=("Segoe UI", 8, "bold"),
                      padx=8, pady=5).pack(side="right", padx=8, pady=6)
            text_frame = tk.Frame(window, bg=PANEL)
            text_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
            scroll = ttk.Scrollbar(text_frame)
            scroll.pack(side="right", fill="y")
            text = tk.Text(text_frame, bg="#020912", fg=TEXT, insertbackground=CYAN,
                           font=("Consolas", 10), yscrollcommand=scroll.set, wrap="word")
            text.pack(side="left", fill="both", expand=True)
            scroll.config(command=text.yview)
            self.conversation_text = text
            self._refresh_conversation_window()

    def _conversation_window_closed(self):
            self.conversation_window = None
            self.conversation_text = None

    def _refresh_conversation_window(self):
            if not self.conversation_text:
                return
            entries = load_json(self.conversation_path, list, [])
            self.conversation_text.config(state="normal")
            self.conversation_text.delete("1.0", "end")
            if not entries:
                self.conversation_text.insert("end", "No conversation saved yet.\n")
            else:
                for entry in entries:
                    role = "YOU" if entry.get("role") == "user" else "JARVIS"
                    timestamp = entry.get("timestamp", "")
                    message = entry.get("message", "")
                    self.conversation_text.insert(
                        "end", f"[{timestamp}] {role}: {message}\n\n")
            self.conversation_text.config(state="disabled")
            self.conversation_text.see("end")
