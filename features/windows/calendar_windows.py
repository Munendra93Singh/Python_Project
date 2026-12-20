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
from .meeting_data import month_title as calendar_month_title
from .meeting_data import month_weeks, shift_month


class CalendarWindowsMixin:
    def _build_meetings_calendar_window(self, window):
            window.configure(bg="#eef3f8")
            window.title("J.A.R.V.I.S. | Meetings & Calendar")

            header = tk.Frame(window, bg="#f8fbff", height=72)
            header.pack(fill="x")
            header.pack_propagate(False)
            badge = tk.Canvas(header, width=42, height=42, bg="#f8fbff",
                              highlightthickness=0)
            badge.pack(side="left", padx=(12, 8), pady=12)
            badge.create_rectangle(7, 7, 35, 35, fill="#1f68dc", outline="")
            badge.create_text(21, 21, text="▦", fill="white",
                              font=("Segoe UI Symbol", 15, "bold"))
            tk.Label(header, text="Meetings & Calendar", bg="#f8fbff", fg="#17255a",
                     font=("Segoe UI", 14, "bold")).pack(side="left", pady=(12, 0), anchor="n")
            tk.Label(header, text="Plan • Attend • Achieve", bg="#f8fbff", fg="#69758a",
                     font=("Segoe UI", 8)).place(x=62, y=43)
            tk.Label(header, text="●  Live Workspace", bg="#f8fbff", fg="#28a66a",
                     font=("Segoe UI", 8, "bold")).place(relx=1.0, x=-160, y=29)

            body = tk.Frame(window, bg="#eef3f8")
            body.pack(fill="both", expand=True, padx=10, pady=8)
            body.grid_columnconfigure(0, weight=1)
            body.grid_columnconfigure(1, weight=1)
            body.grid_rowconfigure(0, weight=1)

            left = tk.Frame(body, bg="#eef3f8")
            left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
            meetings = tk.Frame(left, bg="white",
                                 highlightbackground="#d8e2ef", highlightthickness=1)
            meetings.pack(fill="both", expand=True)

            meeting_title = tk.Frame(meetings, bg="#173b78")
            meeting_title.pack(fill="x", padx=8, pady=8)
            tk.Label(meeting_title, text="♟", bg="#173b78", fg="#dceaff",
                     font=("Segoe UI Symbol", 11, "bold"), width=3).pack(side="left")
            tk.Label(meeting_title, text="Upcoming Meetings", bg="#173b78", fg="white",
                     font=("Segoe UI", 10, "bold")).pack(side="left", pady=7)
            tk.Button(meeting_title, text="View All →", bg="#2f63b7", fg="white",
                      relief="flat", font=("Segoe UI", 7, "bold"),
                      padx=8, pady=4).pack(side="right", padx=7)

            meeting_data = (
                ("09:30 AM", "Team Standup Meeting", "Team", "Join"),
                ("11:00 AM", "Project Review", "Product Team", "View"),
                ("02:00 PM", "Client Discussion", "ABC Corp", "View"),
                ("04:30 PM", "Sprint Planning", "Development Team", "Join"),
            )
            for time, title, subtitle, action in meeting_data:
                row = tk.Frame(meetings, bg="#edf4ff",
                               highlightbackground="#dde7f5", highlightthickness=1)
                row.pack(fill="x", padx=8, pady=3)
                tk.Frame(row, bg="#246ee0", width=4).pack(side="left", fill="y")
                time_box = tk.Frame(row, bg="#edf4ff")
                time_box.pack(side="left", padx=(8, 7), pady=7)
                tk.Label(time_box, text=time, bg="#edf4ff", fg="#18234a",
                         font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
                tk.Label(time_box, text="Today", bg="#edf4ff", fg="#246ee0",
                         font=("Segoe UI", 7, "bold"), anchor="w").pack(fill="x")
                text_box = tk.Frame(row, bg="#edf4ff")
                text_box.pack(side="left", fill="x", expand=True, pady=7)
                tk.Label(text_box, text=title, bg="#edf4ff", fg="#18234a",
                         font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
                tk.Label(text_box, text=f"♟  {subtitle}", bg="#edf4ff", fg="#69758a",
                         font=("Segoe UI", 7), anchor="w").pack(fill="x")
                button_color = "#246ee0" if action == "Join" else "white"
                button_fg = "white" if action == "Join" else "#246ee0"
                tk.Button(row, text=f"  {action}  ", bg=button_color, fg=button_fg,
                          activebackground="#174da8", activeforeground="white",
                          relief="solid" if action == "View" else "flat",
                          bd=1 if action == "View" else 0,
                          highlightbackground="#bed0ec",
                          font=("Segoe UI", 7, "bold"),
                          padx=5, pady=4,
                          command=lambda meeting_title=title:
                          self._open_meeting_details(meeting_title)).pack(side="right", padx=8)

            quick = tk.Frame(left, bg="#173b78")
            quick.pack(fill="x", pady=(8, 0))
            tk.Label(quick, text="Quick Actions", bg="#173b78", fg="white",
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(7, 4))
            quick_items = (
                ("▦", "Schedule\nMeeting", "#256be3"),
                ("♟", "Invite\nParticipants", "#8757d7"),
                ("↻", "Sync\nCalendar", "#24a36a"),
                ("♢", "Set\nReminder", "#ef9d25"),
            )
            quick_row = tk.Frame(quick, bg="#173b78")
            quick_row.pack(fill="x", padx=7, pady=(0, 8))
            for icon, label, color in quick_items:
                item = tk.Frame(quick_row, bg="white")
                item.pack(side="left", fill="both", expand=True, padx=3)
                tk.Label(item, text=icon, bg="white", fg=color,
                         font=("Segoe UI Symbol", 12, "bold")).pack(pady=(6, 1))
                tk.Label(item, text=label, bg="white", fg="#35415a",
                         font=("Segoe UI", 7, "bold"), justify="center").pack(pady=(0, 6))

            right = tk.Frame(body, bg="#eef3f8")
            right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
            calendar_panel = tk.Frame(right, bg="white",
                                      highlightbackground="#d8e2ef", highlightthickness=1)
            calendar_panel.pack(fill="both", expand=True)
            calendar_header = tk.Frame(calendar_panel, bg="white")
            calendar_header.pack(fill="x", padx=10, pady=(10, 6))
            tk.Label(calendar_header, text="▦", bg="#edf4ff", fg="#246ee0",
                     font=("Segoe UI Symbol", 12, "bold"), width=3).pack(side="left")
            year, month = datetime.now().year, datetime.now().month
            month_title = tk.Label(calendar_header,
                                   text=calendar_month_title(year, month),
                                   bg="white", fg="#17255a",
                                   font=("Segoe UI", 11, "bold"))
            month_title.pack(side="left", padx=8)
            nav = tk.Frame(calendar_header, bg="white")
            nav.pack(side="right")
            calendar_state = {"year": year, "month": month}
            tk.Button(nav, text="‹", bg="#edf4ff", fg="#246ee0", relief="flat",
                      font=("Segoe UI", 12, "bold"), width=3,
                      command=lambda: self._move_meeting_calendar(
                          calendar_state, month_title, calendar_grid, -1)).pack(side="left", padx=2)
            tk.Button(nav, text="›", bg="#edf4ff", fg="#246ee0", relief="flat",
                      font=("Segoe UI", 12, "bold"), width=3,
                      command=lambda: self._move_meeting_calendar(
                          calendar_state, month_title, calendar_grid, 1)).pack(side="left", padx=2)

            calendar_grid = tk.Frame(calendar_panel, bg="white")
            calendar_grid.pack(fill="both", expand=True, padx=10, pady=(4, 8))
            for col, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
                calendar_grid.grid_columnconfigure(col, weight=1)
                tk.Label(calendar_grid, text=name, bg="#edf4ff", fg="#69758a",
                         font=("Segoe UI", 7, "bold"), pady=5).grid(
                             row=0, column=col, sticky="ew", padx=1)
            today = datetime.now().day
            for week_index, week in enumerate(month_weeks(year, month)):
                calendar_grid.grid_rowconfigure(week_index + 1, weight=1)
                for day_index, day in enumerate(week):
                    if day == 0:
                        continue
                    is_today = day == today
                    day_bg = "#246ee0" if is_today else "#edf4ff"
                    day_fg = "white" if is_today else "#35415a"
                    tk.Label(calendar_grid, text=str(day), bg=day_bg, fg=day_fg,
                             font=("Segoe UI", 8, "bold"), pady=5).grid(
                                 row=week_index + 1, column=day_index,
                                 sticky="nsew", padx=1, pady=1)
            self._meeting_calendar_state = calendar_state
            self._meeting_month_title = month_title
            self._meeting_calendar_grid = calendar_grid

            event_strip = tk.Frame(calendar_panel, bg="#edf4ff",
                                   highlightbackground="#d8e2ef", highlightthickness=1)
            event_strip.pack(fill="x", padx=10, pady=(0, 8))
            tk.Canvas(event_strip, width=24, height=34, bg="#edf4ff",
                      highlightthickness=0).place(x=8, y=8)
            tk.Label(event_strip, text="i", bg="#246ee0", fg="white",
                     font=("Segoe UI", 8, "bold"), width=2).place(x=11, y=12)
            tk.Label(event_strip, text="11 Dec 2026 - Project Review Meeting",
                     bg="#edf4ff", fg="#35415a",
                     font=("Segoe UI", 8, "bold")).place(x=42, y=7)
            tk.Label(event_strip, text="11:00 AM - 12:00 PM",
                     bg="#edf4ff", fg="#69758a",
                     font=("Segoe UI", 7)).place(x=42, y=24)
            tk.Button(event_strip, text="View Details  →", bg="#246ee0", fg="white",
                      relief="flat", font=("Segoe UI", 7, "bold"),
                      padx=8, pady=5,
                      command=lambda: self._open_meeting_details(
                          "Project Review")).place(relx=1.0, x=-104, y=10)

            footer = tk.Frame(right, bg="#dcecff",
                              highlightbackground="#bed0ec", highlightthickness=1)
            footer.pack(fill="x", pady=(8, 0))
            tk.Label(footer, text="⚡", bg="#dcecff", fg="#246ee0",
                     font=("Segoe UI", 12, "bold"), padx=9).pack(side="left")
            tk.Label(footer, text="Stay Organized!", bg="#dcecff", fg="#18234a",
                     font=("Segoe UI", 8, "bold")).pack(side="left")
            tk.Label(footer, text="Your next meeting is Today at 09:30 AM",
                     bg="#dcecff", fg="#69758a",
                     font=("Segoe UI", 7)).pack(side="right", padx=10)

    def _move_meeting_calendar_voice(self, offset):
            state = getattr(self, "_meeting_calendar_state", None)
            month_title = getattr(self, "_meeting_month_title", None)
            calendar_grid = getattr(self, "_meeting_calendar_grid", None)
            if state and month_title and calendar_grid:
                self._move_meeting_calendar(
                    state, month_title, calendar_grid, offset)

    def _move_meeting_calendar(self, state, month_title, calendar_grid, offset):
            state["year"], state["month"] = shift_month(
                state["year"], state["month"], offset)

            month_title.config(
                text=calendar_month_title(state["year"], state["month"]))
            for child in calendar_grid.winfo_children():
                if int(str(child.grid_info().get("row", "0"))) > 0:
                    child.destroy()

            weeks = month_weeks(state["year"], state["month"])
            today = datetime.now()
            for week_index, week in enumerate(weeks):
                calendar_grid.grid_rowconfigure(week_index + 1, weight=1)
                for day_index, day in enumerate(week):
                    if day == 0:
                        continue
                    is_today = (
                        state["year"] == today.year
                        and state["month"] == today.month
                        and day == today.day)
                    tk.Label(
                        calendar_grid, text=str(day),
                        bg="#246ee0" if is_today else "#edf4ff",
                        fg="white" if is_today else "#35415a",
                        font=("Segoe UI", 8, "bold"), pady=5).grid(
                            row=week_index + 1, column=day_index,
                            sticky="nsew", padx=1, pady=1)
