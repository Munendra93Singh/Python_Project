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
from .meeting_data import MEETING_DETAILS


class MeetingWindowsMixin:
    def _open_meeting_details(self, meeting_title="Team Standup Meeting"):
            existing = getattr(self, "meeting_details_window", None)
            if existing and existing.winfo_exists():
                existing.lift()
                existing.focus_force()
                existing.attributes("-topmost", True)
                calendar_window = self.workspace_windows.get("Meetings & Calendar")
                if calendar_window and calendar_window.winfo_exists():
                    calendar_window.update_idletasks()
                    existing.geometry(
                        f"{max(850, calendar_window.winfo_width())}x"
                        f"{max(600, calendar_window.winfo_height())}+"
                        f"{calendar_window.winfo_rootx()}+"
                        f"{max(0, calendar_window.winfo_rooty() - 18)}")
                    if calendar_window.winfo_viewable():
                        calendar_window.withdraw()
                return

            details = MEETING_DETAILS.get(
                meeting_title, MEETING_DETAILS["Team Standup Meeting"])
            window = tk.Toplevel(self.root)
            self.meeting_details_window = window
            window.withdraw()
            window.title(f"JARVIS - {meeting_title}")
            window.configure(bg="#eef3f8")
            window.attributes("-topmost", True)
            calendar_window = self.workspace_windows.get("Meetings & Calendar")
            if calendar_window and calendar_window.winfo_exists():
                calendar_window.update_idletasks()
                calendar_width = max(850, calendar_window.winfo_width())
                calendar_height = max(600, calendar_window.winfo_height())
                calendar_x = calendar_window.winfo_rootx()
                calendar_y = calendar_window.winfo_rooty()
                calendar_window.withdraw()
                window.geometry(
                    f"{calendar_width}x{calendar_height}+{calendar_x}+"
                    f"{max(0, calendar_y - 18)}")
                window.minsize(850, 600)
            else:
                window.geometry("920x600")
                window.minsize(850, 600)
            window.transient(self.root)
            window.after_idle(lambda: (window.deiconify(), window.lift(), window.focus_force()))
            window.protocol("WM_DELETE_WINDOW",
                            lambda: self._close_meeting_details_window())

            header = tk.Frame(window, bg="#f8fbff")
            header.pack(fill="x")
            tk.Label(header, text="JARVIS", bg="#f8fbff", fg="#246ee0",
                     font=("Segoe UI", 10, "bold"), padx=10, pady=8).pack(side="left")
            tk.Label(header, text="Meeting Details", bg="#f8fbff", fg="#17255a",
                     font=("Segoe UI", 9), pady=8).pack(side="left")

            nav = tk.Frame(window, bg="#eef3f8")
            nav.pack(fill="x", padx=12, pady=(8, 5))
            tk.Button(nav, text="‹  Back to Calendar",
                      command=self._close_meeting_details_window,
                      bg="#edf4ff", fg="#246ee0", relief="flat",
                      font=("Segoe UI", 8), padx=8, pady=5).pack(side="left")

            body = tk.Frame(window, bg="#eef3f8")
            body.pack(fill="both", expand=True, padx=12, pady=(0, 8))
            body.grid_columnconfigure(0, weight=1)
            body.grid_columnconfigure(1, weight=1)

            left = tk.Frame(body, bg="#eef3f8")
            left.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
            profile = tk.Frame(left, bg="white",
                               highlightbackground="#d8e2ef", highlightthickness=1)
            profile.pack(fill="x")
            avatar = tk.Canvas(profile, width=78, height=78, bg="white",
                               highlightthickness=0)
            avatar.pack(side="left", padx=12, pady=10)
            avatar.create_oval(12, 8, 66, 62, fill="#1e87b5", outline="#64d7ff", width=2)
            avatar.create_polygon(24, 24, 31, 17, 47, 17, 56, 25,
                                  52, 39, 43, 45, 34, 43, 24, 35,
                                  fill="#d9edff", outline="#64d7ff")
            avatar.create_oval(29, 18, 49, 38, fill="#bcdcf2", outline="")
            avatar.create_text(39, 67, text="JARVIS", fill="#64d7ff",
                               font=("Segoe UI", 7, "bold"))
            info = tk.Frame(profile, bg="white")
            info.pack(side="left", fill="both", expand=True, pady=12)
            tk.Label(info, text=meeting_title, bg="white", fg="#17255a",
                     font=("Segoe UI", 15, "bold"), anchor="w").pack(fill="x")
            tk.Label(info, text=details["department"], bg="white", fg="#246ee0",
                     font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
            tk.Label(info, text="✓ Scheduled", bg="#e7f5ef", fg="#07875a",
                     font=("Segoe UI", 8, "bold"), anchor="w",
                     padx=7, pady=4).pack(anchor="w", pady=(8, 0))

            details_card = tk.Frame(left, bg="white",
                                    highlightbackground="#d8e2ef", highlightthickness=1)
            details_card.pack(fill="both", expand=True, pady=8)
            detail_rows = (
                ("▦", "Date & Time", f"{details['date']}\n{details['time']}"),
                ("◉", "Meeting Type", "Online (Microsoft Teams)"),
                ("♟", "Organizer", "Munendra Singh"),
                ("▤", "Description", details["description"]),
            )
            for icon, label, value in detail_rows:
                row = tk.Frame(details_card, bg="white")
                row.pack(fill="x", padx=10, pady=5)
                tk.Label(row, text=icon, bg="#edf4ff", fg="#246ee0",
                         font=("Segoe UI", 11, "bold"), width=3).pack(side="left")
                text = tk.Frame(row, bg="white")
                text.pack(side="left", fill="x", expand=True)
                tk.Label(text, text=label, bg="white", fg="#69758a",
                         font=("Segoe UI", 7, "bold"), anchor="w").pack(fill="x")
                tk.Label(text, text=value, bg="white", fg="#35415a",
                         font=("Segoe UI", 8), anchor="w", justify="left",
                         wraplength=330).pack(fill="x")

            meeting_link = "https://teams.microsoft.com/meet/123456"
            link_row = tk.Frame(details_card, bg="white")
            link_row.pack(fill="x", padx=10, pady=5)
            teams_logo = tk.Canvas(link_row, width=30, height=30, bg="white",
                                   highlightthickness=0)
            teams_logo.pack(side="left", padx=(0, 5))
            teams_logo.create_oval(3, 3, 27, 27, fill="#6264a7", outline="#6264a7")
            teams_logo.create_text(15, 15, text="T", fill="white",
                                   font=("Segoe UI", 9, "bold"))
            link_text = tk.Frame(link_row, bg="white")
            link_text.pack(side="left", fill="x", expand=True)
            tk.Label(link_text, text="Meeting Link", bg="white", fg="#69758a",
                     font=("Segoe UI", 7, "bold"), anchor="w").pack(fill="x")
            tk.Label(link_text, text=meeting_link, bg="white", fg="#246ee0",
                     font=("Segoe UI", 8), anchor="w",
                     wraplength=260).pack(side="left", fill="x", expand=True)
            tk.Button(link_row, text="Copy", command=lambda:
                      self._copy_meeting_link(meeting_link),
                      bg="#edf4ff", fg="#246ee0", relief="flat",
                      font=("Segoe UI", 7, "bold"), padx=7, pady=4).pack(
                          side="right")

            suggestion = tk.Frame(left, bg="#fff3bd",
                                 highlightbackground="#eadb95", highlightthickness=1)
            suggestion.pack(fill="x")
            tk.Label(suggestion, text="AI Jarvis Suggestion", bg="#fff3bd", fg="#9a7b00",
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=9, pady=(5, 0))
            tk.Label(suggestion,
                     text="Please be on time. This meeting is important.",
                     bg="#fff3bd", fg="#35415a", font=("Segoe UI", 8),
                     justify="left").pack(anchor="w", padx=9, pady=(2, 7))

            actions = tk.Frame(left, bg="#eef3f8")
            actions.pack(fill="x", pady=(6, 0))
            action_style = {"relief": "flat", "font": ("Segoe UI", 8, "bold"),
                            "padx": 10, "pady": 7, "cursor": "hand2"}
            tk.Button(actions, text="●  Join Meeting", bg="#2f72d1", fg="white",
                      command=self._join_meeting,
                      **action_style).pack(side="left", padx=(0, 5))
            tk.Button(actions, text="▦  Reschedule", bg="#edf4ff", fg="#246ee0",
                      activebackground="#dcecff", activeforeground="#175cb2",
                      **action_style).pack(side="left", padx=5)
            tk.Button(actions, text="×  Cancel Meeting", bg="#ffe5e8", fg="#c43b50",
                      activebackground="#ffd4da", activeforeground="#a7283b",
                      command=self._cancel_meeting,
                      **action_style).pack(side="left", padx=5)

            right = tk.Frame(body, bg="white",
                             highlightbackground="#d8e2ef", highlightthickness=1)
            right.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
            tabs = tk.Frame(right, bg="white")
            tabs.pack(fill="x", padx=8, pady=8)
            tk.Button(tabs, text="♟  Attendees (5)", bg="#dcecff", fg="#175cb2",
                      relief="flat", font=("Segoe UI", 8, "bold"), padx=8, pady=7).pack(side="left")
            tk.Button(tabs, text="☷  Agenda", bg="#edf4ff", fg="#246ee0",
                      relief="flat", font=("Segoe UI", 8, "bold"), padx=8, pady=7).pack(side="left", padx=5)
            tk.Label(tabs, text="♢  Reminders", bg="white", fg="#69758a",
                     font=("Segoe UI", 8, "bold"), padx=8).pack(side="right")

            attendees = (
                ("Munendra Singh", "Organizer"),
                ("Priya Nair", "HR Specialist"),
                ("Rahul Sharma", "Project Manager"),
                ("Neha Verma", "Data Analyst"),
                ("Amit Sharma", "UI Designer"),
            )
            tk.Label(right, text="Attendees", bg="white", fg="#17255a",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12)
            for name, role in attendees:
                row = tk.Frame(right, bg="#dcecff",
                               highlightbackground="#b9cfe8", highlightthickness=1)
                row.pack(fill="x", padx=12, pady=2)
                tk.Label(row, text="●", bg="#dcecff", fg="#4a86d3",
                         font=("Segoe UI", 11), width=2).pack(side="left")
                text = tk.Frame(row, bg="#dcecff")
                text.pack(side="left", pady=5)
                tk.Label(text, text=name, bg="#dcecff", fg="#17345a",
                         font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
                tk.Label(text, text=role, bg="#dcecff", fg="#69758a",
                         font=("Segoe UI", 7), anchor="w").pack(fill="x")

            agenda = tk.Frame(right, bg="white")
            agenda.pack(fill="both", expand=True, padx=12, pady=(8, 4))
            tk.Label(agenda, text="▤  Meeting Agenda", bg="white", fg="#17255a",
                     font=("Segoe UI", 10, "bold")).pack(anchor="w")
            for item in (
                    "Review project progress",
                    "Discuss blockers and solutions",
                    "Plan next sprint tasks"):
                tk.Label(agenda, text=f"•  {item}", bg="white", fg="#35415a",
                         font=("Segoe UI", 8), anchor="w").pack(fill="x", pady=3)

            footer = tk.Frame(window, bg="white",
                              highlightbackground="#d8e2ef", highlightthickness=1)
            footer.pack(fill="x", padx=12, pady=(0, 8), ipady=2)
            action_style = {"relief": "flat", "font": ("Segoe UI", 8, "bold"),
                            "padx": 12, "pady": 7, "cursor": "hand2"}
            tk.Button(footer, text="↗  Share", bg="#edf4ff", fg="#246ee0",
                      activebackground="#dcecff", activeforeground="#175cb2",
                      **action_style).pack(side="right", padx=12)

    def _copy_meeting_link(self, meeting_link):
            self.root.clipboard_clear()
            self.root.clipboard_append(meeting_link)
            self._set_activity("Meeting link copied to clipboard")

    def _join_meeting(self):
            meeting_link = "https://teams.microsoft.com/meet/123456"
            webbrowser.open(meeting_link)
            self.meeting_joined = True
            self._set_activity("Teams meeting opened")

    def _cancel_meeting(self):
            details_window = getattr(self, "meeting_details_window", None)
            self._close_meeting_details_window()
            self.meeting_joined = False
            self._set_activity("Meeting cancelled")

    def _close_meeting_details_window(self):
            details_window = getattr(self, "meeting_details_window", None)
            if details_window and details_window.winfo_exists():
                details_window.destroy()
            self.meeting_details_window = None
            calendar_window = self.workspace_windows.get("Meetings & Calendar")
            if calendar_window and calendar_window.winfo_exists():
                calendar_window.deiconify()
                calendar_window.lift()
                calendar_window.focus_force()

    def _send_meeting_shortcut(self, keys):
            if not sys.platform.startswith("win"):
                return
            for key in keys:
                ctypes.windll.user32.keybd_event(key, 0, 0, 0)
            for key in reversed(keys):
                ctypes.windll.user32.keybd_event(key, 0, 2, 0)

    def _set_meeting_mute(self, muted):
            if not getattr(self, "meeting_joined", False):
                self._set_activity("Join the meeting before changing microphone controls")
                return
            self.meeting_muted = bool(muted)
            self._send_meeting_shortcut((0x11, 0x10, 0x4D))
            self._set_activity("Meeting microphone muted" if muted else "Meeting microphone unmuted")

    def _set_meeting_camera(self, enabled):
            if not getattr(self, "meeting_joined", False):
                self._set_activity("Join the meeting before changing camera controls")
                return
            self.meeting_camera_on = bool(enabled)
            self._send_meeting_shortcut((0x11, 0x10, 0x4F))
            self._set_activity("Meeting camera on" if enabled else "Meeting camera off")
