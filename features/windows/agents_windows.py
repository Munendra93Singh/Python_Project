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

from components.theme.ui_theme import *


class AgentsWindowsMixin:
    def _open_agent_tracker(self):
            """Show the employee tracker aligned over the right side of the main window."""
            if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
                self.agent_tracker_window.deiconify()
                self.agent_tracker_window.lift()
                return

            window = tk.Toplevel(self.root)
            self.agent_tracker_window = window
            window.withdraw()
            window.title("Employees Team Tracker")
            self.root.update_idletasks()
            screen_width = window.winfo_screenwidth()
            screen_height = window.winfo_screenheight()
            root_x = self.root.winfo_rootx()
            root_y = self.root.winfo_rooty()
            left = root_x + min(400, max(300, self.root.winfo_width() // 3))
            left = max(0, min(left, max(0, screen_width - 862)))
            top = min(root_y + 82, max(0, screen_height - 512))
            width = min(self.root.winfo_width() - (left - root_x) - 12,
                        screen_width - left - 12)
            height = min(self.root.winfo_height() - 100, screen_height - top - 12)
            width = max(850, width)
            height = max(400, height)
            window.geometry(f"{width}x{height}+{left}+{top}")
            window.minsize(850, 600)
            window.configure(bg="#f2f5fa")
            window.transient(self.root)
            window.protocol("WM_DELETE_WINDOW", self._close_agent_tracker)

            header = tk.Frame(window, bg="white", highlightbackground="#dce4ef", highlightthickness=1)
            header.pack(fill="x", padx=12, pady=(12, 6))
            tk.Label(header, text="Live Teams & Monitoring", bg="white", fg="#101828",
                     font=("Segoe UI", 14, "bold")).pack(side="left", padx=12, pady=9)
            tk.Label(header, text="● Live", bg="#e7f9f0", fg="#07875a",
                     font=("Segoe UI", 8, "bold"), padx=8, pady=4).pack(side="left", pady=8)

            summary = tk.Frame(window, bg="#f2f5fa")
            summary.pack(fill="x", padx=10, pady=(0, 4))
            self.tracker_summary = tk.Label(summary, bg="#f2f5fa", fg="#475467",
                                            font=("Segoe UI", 8), anchor="w")
            self.tracker_summary.pack(side="left", fill="x", expand=True, padx=4)
            tk.Button(summary, text="+ ADD EMPLOYEE", command=lambda: self._add_tracker_employee(window),
                      bg="white", fg="#1756bb", activebackground="#edf4ff", activeforeground="#1756bb",
                      relief="solid", bd=1, highlightthickness=0, padx=10, pady=5,
                      font=("Segoe UI", 8, "bold"),
                      cursor="hand2").pack(side="right", padx=4)

            filter_bar = tk.Frame(window, bg="#f2f5fa")
            filter_bar.pack(fill="x", padx=10, pady=(0, 4))
            self.employee_filter_bar = filter_bar

            body = tk.Frame(window, bg="#f2f5fa")
            body.pack(fill="both", expand=True, padx=10, pady=(0, 10))
            body.grid_columnconfigure(0, weight=1)
            body.grid_rowconfigure(0, weight=1)
            self.employee_rows = tk.Frame(body, bg="white", highlightbackground="#dce4ef", highlightthickness=1)
            self.employee_rows.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
            # Active calls are shown in the call popup and on the employee cards.
            self.active_calls_panel = tk.Frame(window, bg="#f2f5fa")
            self._render_tracker_sections()
            window.after_idle(lambda: (window.deiconify(), window.lift(), window.focus_force()))

    def _render_tracker_sections(self):
            if not (self.agent_tracker_window and self.agent_tracker_window.winfo_exists()):
                return
            for child in self.employee_rows.winfo_children():
                child.destroy()
            for child in self.employee_filter_bar.winfo_children():
                child.destroy()

            counts = {
                "All": len(self.agent_people),
                "Active": sum(person["status"] == "Active" for person in self.agent_people),
                "Break": sum(person["status"] == "Break" for person in self.agent_people),
                "Off": sum(person["status"] == "Off" for person in self.agent_people),
            }
            for label, count in counts.items():
                selected = self.employee_filter == label
                tk.Button(
                    self.employee_filter_bar, text=f"{label} ({count})",
                    command=lambda value=label: self._set_employee_filter(value),
                    bg="#eaf2ff" if selected else "white",
                    fg="#1756bb" if selected else "#475467",
                    activebackground="#eaf2ff", activeforeground="#1756bb",
                    relief="solid", bd=1, highlightthickness=0,
                    padx=9, pady=4, font=("Segoe UI", 8, "bold"),
                    cursor="hand2").pack(side="left", padx=2)
            tk.Button(
                self.employee_filter_bar, text="Team Call", command=self._start_team_call,
                bg="#2365df", fg="white", activebackground="#1756bb",
                activeforeground="white", relief="flat", padx=13, pady=5,
                font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side="left", padx=(7, 3))

            cards = tk.Frame(self.employee_rows, bg="white")
            cards.pack(fill="both", expand=True, padx=5, pady=5)
            for col in range(3):
                cards.grid_columnconfigure(col, weight=1, uniform="employee-cards")
            for row in range(2):
                cards.grid_rowconfigure(row, weight=1, uniform="employee-card-rows")

            visible_people = [
                person for person in self.agent_people
                if self.employee_filter == "All"
                or (self.employee_filter == "Active" and person["status"] == "Active")
                or person["status"] == self.employee_filter
            ]
            status_colors = {
                "Active": ("#07966d", "#059669"),
                "Idle": ("#07966d", "#059669"),
                "Break": ("#ca8a04", "#d08b00"),
                "Off": ("#c73545", "#d92d45"),
            }
            for index, employee in enumerate(visible_people):
                row, col = divmod(index, 3)
                key = employee["name"].casefold()
                current_call = self.active_agent_calls.get(key)
                selected = self.pending_call_employee is employee
                border = "#2864f0" if selected else "#dce4ef"
                card = tk.Frame(cards, bg="white", highlightbackground=border,
                                highlightthickness=1, padx=5, pady=5)
                card.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)

                monitor = tk.Frame(card, bg="#111b2f", height=52)
                monitor.pack(fill="x", pady=(0, 3))
                monitor.pack_propagate(False)
                monitor_header = tk.Frame(monitor, bg="#111b2f")
                monitor_header.pack(fill="x", padx=5, pady=(3, 1))
                tk.Label(monitor_header, text="?  ?  ?", bg="#111b2f", fg="#60708b",
                         font=("Segoe UI", 7)).pack(side="left")
                pill_color = "#07966d" if current_call else status_colors.get(
                    employee["status"], ("#07966d", "#059669"))[0]
                pill_text = "Active" if current_call else (
                    "Offline" if employee["status"] == "Off" else employee["status"])
                tk.Label(monitor_header, text=pill_text, bg=pill_color, fg="white",
                         font=("Segoe UI", 7, "bold"), padx=5).pack(side="right")

                preview = tk.Frame(monitor, bg="#111b2f")
                preview.pack(fill="x", padx=7, pady=(1, 4))
                self._task_member_photo(preview, employee, 36)
                bars = tk.Frame(preview, bg="#111b2f")
                bars.pack(side="left", fill="x", expand=True)
                tk.Frame(bars, bg="#53627a", height=4, width=100).pack(anchor="w", pady=(3, 3))
                tk.Frame(bars, bg="#3b4960", height=4, width=70).pack(anchor="w")

                detail = tk.Frame(card, bg="white")
                detail.pack(fill="x")
                name_label = tk.Label(detail, text=employee["name"], bg="white", fg="#182230",
                                      font=("Segoe UI", 8), anchor="w")
                name_label.pack(side="left", fill="x", expand=True)
                buttons = tk.Frame(detail, bg="white")
                buttons.pack(side="right")
                if current_call:
                    tk.Button(buttons, text="End", command=lambda call_key=key: self._end_agent_call(call_key),
                              bg="#fee4e2", fg="#b42318", activebackground="#fecdca",
                              activeforeground="#b42318", relief="flat", padx=5, pady=2,
                              font=("Segoe UI", 7, "bold"), cursor="hand2").pack(side="left", padx=2)
                else:
                    for icon, mode in (("?", "audio"), ("?", "video")):
                        tk.Button(buttons, text=icon,
                                  command=lambda person=employee, call_mode=mode:
                                      self._show_call_prototype(person, call_mode),
                                  bg="white", fg="#e11d72", activebackground="#fff1f5",
                                  activeforeground="#be185d", relief="solid", bd=1,
                                  highlightthickness=0, width=2,
                                  font=("Segoe UI Symbol", 8), cursor="hand2").pack(side="left", padx=2)

                dept = employee.get("department", "General")
                status_color = status_colors.get(employee["status"], ("#667085", "#667085"))[1]
                status_text = "On Call" if current_call else (
                    "Offline" if employee["status"] == "Off" else employee["status"])
                presence = tk.Label(card, text=f"?  {dept}  |  {status_text}", bg="white",
                                    fg=status_color if not current_call else "#059669",
                                    font=("Segoe UI", 7), anchor="w")
                presence.pack(fill="x", pady=(1, 0))
                assigned_tasks = [
                    task for task in self.task_items
                    if task.get("assignee", "").casefold() == employee["name"].casefold()
                ]
                open_tasks = [task for task in assigned_tasks if task.get("status") != "Done"]
                latest = open_tasks[-1] if open_tasks else None
                working_text = f"Working on: {latest['title']}" if latest else "Working on: Available"
                tk.Label(card, text=working_text, bg="white", fg="#475467",
                         font=("Segoe UI", 7), anchor="w",
                         wraplength=220).pack(fill="x", pady=(2, 0))
                presence.bind("<Button-1>", lambda _event, person=employee:
                              self._cycle_employee_status(person))
                presence.bind("<Button-3>", lambda _event, person=employee:
                              self._cycle_employee_status(person))
                name_label.bind("<Button-3>", lambda _event, person=employee:
                                self._cycle_employee_status(person))

            self._render_active_calls()
            self.tracker_summary.config(
                text=f"{len(self.agent_people)} employees  |  {counts['Active']} active  |  "
                     f"{counts['Break']} on break  |  {counts['Off']} off")

    def _cycle_employee_status(self, employee):
            values = ("Active", "Idle", "Break", "Off")
            employee["status"] = values[(values.index(employee["status"]) + 1) % len(values)]
            self._render_tracker_sections()
            self._render_dashboard_employees()

    def _set_employee_filter(self, value):
            self.employee_filter = value
            self._render_tracker_sections()

    def _close_agent_tracker(self):
            if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
                self.agent_tracker_window.destroy()
            self.agent_tracker_window = None
            self._set_activity("Employee tracker closed")

    def _start_team_call(self):
            team = [person for person in self.agent_people if person["status"] in ("Active", "Idle")]
            if team:
                self._start_agent_call_by_name(team[0]["name"], "audio")
            else:
                self._set_activity("No present employees are available for a demo call")

    def _set_employee_status(self, employee, status):
            employee["status"] = status
            self._render_tracker_sections()
            self._render_dashboard_employees()

    def _add_tracker_employee(self, parent):
            dialog = tk.Toplevel(parent)
            dialog.title("Add employee")
            dialog.geometry("340x145")
            dialog.configure(bg=PANEL)
            dialog.transient(parent)
            dialog.grab_set()
            tk.Label(dialog, text="EMPLOYEE NAME", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(14, 4))
            name_input = tk.Entry(dialog, bg=PANEL2, fg=TEXT, insertbackground=TEXT,
                                  relief="flat", font=("Segoe UI", 11))
            name_input.pack(fill="x", padx=14, ipady=6)
            name_input.focus_set()

            def save_employee():
                name = name_input.get().strip()
                if not name:
                    return
                if any(person["name"].casefold() == name.casefold() for person in self.agent_people):
                    dialog.destroy()
                    return
                next_id = len(self.agent_people) + 1
                emp_id = f"EMP{next_id:03d}"
                self.agent_people.append({
                    "emp_id": emp_id,
                    "name": name,
                    "department": "General",
                    "status": "Off",
                })
                dialog.destroy()
                self._render_tracker_sections()
                self._render_dashboard_employees()

            tk.Button(dialog, text="ADD", command=save_employee, bg="#123a4d", fg=CYAN,
                      activebackground=PANEL2, activeforeground=CYAN, relief="flat",
                      padx=16, pady=5, font=("Segoe UI", 8, "bold")).pack(anchor="e", padx=14, pady=10)
            name_input.bind("<Return>", lambda _event: save_employee())

    def _show_call_prototype(self, employee, mode):
            if not (self.agent_tracker_window and self.agent_tracker_window.winfo_exists()):
                self._open_agent_tracker()
            key = employee["name"].casefold()
            if key not in self.active_agent_calls and self.active_agent_calls:
                active_name = next(iter(self.active_agent_calls.values()))["employee"]["name"]
                self._set_activity(f"End the active call with {active_name} before starting another")
                return False
            if key in self.active_agent_calls:
                current_window = self.agent_call_windows.get(key)
                if current_window and current_window.winfo_exists():
                    current_window.deiconify()
                    current_window.lift()
                return True
            self.active_agent_calls[key] = {"employee": employee, "mode": mode}
            self.pending_call_employee = None
            if getattr(self, "assistant", None):
                self.assistant.active_agent_call_name = employee["name"]
            self._render_active_calls()
            self._render_tracker_sections()
            self._render_dashboard_employees()
            self.agent_tracker_window.deiconify()
            self.agent_tracker_window.lift()
            self._open_agent_call_window(employee, mode, key)
            self._set_activity(f"Demo {mode} call started with {employee['name']}")

    def _open_agent_call_window(self, employee, mode, key):
            existing = self.agent_call_windows.get(key)
            if existing and existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                return
            window = tk.Toplevel(self.root)
            self.agent_call_windows[key] = window
            window.withdraw()
            window.title(f"Teams {mode.title()} Call | {employee['name']}")
            width, height = (520, 450) if mode == "video" else (440, 380)
            tracker = self.agent_tracker_window
            placement_window = tracker if tracker and tracker.winfo_exists() else self.root
            placement_window.update_idletasks()
            x = placement_window.winfo_rootx() + max(0, (placement_window.winfo_width() - width) // 2)
            y = placement_window.winfo_rooty() + max(0, (placement_window.winfo_height() - height) // 2)
            window.geometry(f"{width}x{height}+{x}+{y}")
            window.configure(bg="#f5f7fb")
            window.transient(self.root)
            window.protocol("WM_DELETE_WINDOW", lambda call_key=key: self._end_agent_call(call_key))

            tk.Label(window, text=f"TEAMS {mode.upper()} CALL  •  DEMO", bg="#e5f9f0", fg="#07875a",
                     font=("Segoe UI", 9, "bold"), padx=9, pady=4).pack(anchor="w", padx=18, pady=(15, 5))
            tk.Label(window, text=employee["name"], bg="#f5f7fb", fg="#101828",
                     font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=18, pady=(0, 2))
            tk.Label(window, text=f"{employee.get('department', 'General')}  •  Demo call indicator active",
                     bg="#f5f7fb", fg="#667085", font=("Segoe UI", 9)).pack(anchor="w", padx=18, pady=(0, 10))
            if mode == "video":
                preview = tk.Frame(window, bg="#08172d", height=180)
                preview.pack(fill="x", padx=18, pady=(0, 10))
                preview.pack_propagate(False)
                tk.Label(preview, text="VIDEO PREVIEW  /  NOT CONNECTED", bg="#08172d", fg="#b5c3d6",
                         font=("Segoe UI", 11, "bold")).pack(expand=True)
            else:
                tk.Label(window, text="AUDIO CALL  /  NOT CONNECTED", bg="#08172d", fg="#b5c3d6",
                         font=("Segoe UI", 11, "bold"), height=5).pack(fill="x", padx=18, pady=(0, 10))
            controls = tk.Frame(window, bg="#f5f7fb")
            controls.pack(pady=(0, 7))

            def toggle_control(button, on_text, off_text):
                button.config(text=off_text if button.cget("text") == on_text else on_text)

            mute_button = tk.Button(controls, text="Mute Mic", bg="white", fg="#182230",
                                    relief="solid", bd=1, padx=8, pady=5,
                                    font=("Segoe UI", 8, "bold"))
            mute_button.config(command=lambda: toggle_control(mute_button, "Mute Mic", "Unmute Mic"))
            mute_button.pack(side="left", padx=3)
            camera_text = "Turn Camera Off" if mode == "video" else "Turn Camera On"
            camera_button = tk.Button(controls, text=camera_text, bg="white", fg="#182230",
                                      relief="solid", bd=1, padx=8, pady=5,
                                      font=("Segoe UI", 8, "bold"))
            next_mode = "audio" if mode == "video" else "video"
            camera_button.config(command=lambda call_key=key, call_mode=next_mode:
                                 self._set_agent_call_mode(call_key, call_mode))
            camera_button.pack(side="left", padx=3)
            share_button = tk.Button(controls, text="Share Screen", bg="white", fg="#182230",
                                     relief="solid", bd=1, padx=8, pady=5,
                                     font=("Segoe UI", 8, "bold"))
            share_button.config(command=lambda: toggle_control(
                share_button, "Share Screen", "Stop Sharing"))
            share_button.pack(side="left", padx=3)
            tk.Label(window, text="Preview only - no microphone, camera, or network call is connected.",
                     bg="#f5f7fb", fg="#98710b", font=("Segoe UI", 8)).pack(pady=(0, 4))
            tk.Button(window, text="END CALL", command=lambda call_key=key: self._end_agent_call(call_key),
                      bg="#e5484d", fg="white", activebackground="#c8343a", activeforeground="white",
                      relief="flat", padx=22, pady=8, font=("Segoe UI", 9, "bold"),
                      cursor="hand2").pack(pady=(1, 12))
            window.after_idle(lambda: (window.deiconify(), window.lift(), window.focus_force()))

    def _render_active_calls(self):
            if not hasattr(self, "active_calls_panel") or not self.active_calls_panel.winfo_exists():
                return
            for child in self.active_calls_panel.winfo_children():
                child.destroy()
            tk.Label(self.active_calls_panel, text="ACTIVE CALLS", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=(9, 5))
            if not self.active_agent_calls:
                tk.Label(self.active_calls_panel, text="No active demo calls. Start audio/video from an employee row.",
                         bg=PANEL, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=12, pady=(0, 8))
                return
            tiles = tk.Frame(self.active_calls_panel, bg=PANEL)
            tiles.pack(fill="both", expand=True, padx=7, pady=(0, 7))
            for index, (key, call) in enumerate(self.active_agent_calls.items()):
                tile = tk.Frame(tiles, bg=PANEL2, highlightbackground=EDGE, highlightthickness=1)
                tile.grid(row=index // 3, column=index % 3, sticky="nsew", padx=3, pady=3)
                tiles.grid_columnconfigure(index % 3, weight=1, uniform="calltiles")
                employee = call["employee"]
                mode = call["mode"]
                tk.Label(tile, text=employee["name"], bg=PANEL2, fg=TEXT,
                         font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=9, pady=(7, 1))
                tk.Label(tile, text=f"ON CALL  /  {mode.upper()}", bg=PANEL2, fg=GREEN,
                         font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=9, pady=1)
                tk.Label(tile, text="DEMO — NOT CONNECTED", bg=PANEL2, fg=AMBER,
                         font=("Segoe UI", 7)).pack(anchor="w", padx=9, pady=(1, 5))
                if mode == "video":
                    tk.Label(tile, text="VIDEO PREVIEW", bg="#102c3e", fg=MUTED,
                             font=("Segoe UI", 8, "bold"), height=3).pack(fill="x", padx=8, pady=(0, 5))
                tk.Button(tile, text="END CALL", command=lambda call_key=key: self._end_agent_call(call_key),
                          bg="#542534", fg="#ff9baa", activebackground="#6a3043",
                          activeforeground="white", relief="flat", padx=10, pady=4,
                          font=("Segoe UI", 7, "bold"), cursor="hand2").pack(anchor="e", padx=8, pady=(0, 7))

    def _end_agent_call(self, key):
            call = self.active_agent_calls.pop(key, None)
            call_window = self.agent_call_windows.pop(key, None)
            if call_window and call_window.winfo_exists():
                call_window.destroy()
            if call and getattr(self, "assistant", None):
                if self.assistant.active_agent_call_name and self.assistant.active_agent_call_name.casefold() == key:
                    self.assistant.active_agent_call_name = None
            self._render_active_calls()
            self._render_tracker_sections()
            self._render_dashboard_employees()
            if call:
                self._set_activity(f"Demo call ended with {call['employee']['name']}")

    def _set_agent_call_mode(self, key, mode):
            call = self.active_agent_calls.get(key)
            if not call:
                self._set_activity("There is no active call to change")
                return False
            if call["mode"] == mode:
                return True
            call["mode"] = mode
            old_window = self.agent_call_windows.pop(key, None)
            if old_window and old_window.winfo_exists():
                old_window.destroy()
            self._render_active_calls()
            self._render_tracker_sections()
            self._render_dashboard_employees()
            self._open_agent_call_window(call["employee"], mode, key)
            if getattr(self, "assistant", None):
                self.assistant.active_agent_call_name = call["employee"]["name"]
            self._set_activity(f"Demo call with {call['employee']['name']} changed to {mode}")
            return True

    def _start_agent_call_by_name(self, name, mode):
            self.employee_filter = "All"
            self._open_agent_tracker()
            employee = self._find_demo_employee(name)
            if employee is None:
                if getattr(self, "assistant", None):
                    self.assistant.active_agent_call_name = None
                self._set_activity(f"Employee not found in demo roster: {name}")
                return False
            self._show_call_prototype(employee, mode)
            return True

    def _prepare_agent_call_by_name(self, name):
            self.employee_filter = "All"
            self._open_agent_tracker()
            employee = self._find_demo_employee(name)
            if employee is None:
                self._set_activity(f"Employee not found in demo roster: {name}")
                return False
            self.pending_call_employee = employee
            self._render_tracker_sections()
            self.agent_tracker_window.deiconify()
            self.agent_tracker_window.lift()
            self._set_activity(f"{employee['name']} selected. Say call audio or call video.")
            return True

    def _find_demo_employee(self, name):
            normalized = " ".join(name.casefold().replace(".", " ").split())
            normalized = re.sub(r"^(?:me|the)\s+", "", normalized)
            for person in self.agent_people:
                candidate = person["name"].casefold()
                if candidate == normalized or normalized in candidate or candidate in normalized:
                    return person
            from difflib import SequenceMatcher
            matches = sorted(self.agent_people,
                             key=lambda person: SequenceMatcher(
                                 None, normalized, person["name"].casefold()).ratio(),
                             reverse=True)
            if matches and SequenceMatcher(
                    None, normalized, matches[0]["name"].casefold()).ratio() >= 0.58:
                return matches[0]
            return None

    def _end_agent_call_by_name(self, name):
            if name.strip().casefold() in {"all", "everyone", "all calls"}:
                self.active_agent_calls.clear()
                for window in self.agent_call_windows.values():
                    if window.winfo_exists():
                        window.destroy()
                self.agent_call_windows.clear()
                self.pending_call_employee = None
                if getattr(self, "assistant", None):
                    self.assistant.active_agent_call_name = None
                self._render_active_calls()
                self._render_tracker_sections()
                self._render_dashboard_employees()
                self._set_activity("All demo calls ended")
                return True
            if name.strip().casefold() == "active" and self.active_agent_calls:
                key = next(iter(self.active_agent_calls))
                self._end_agent_call(key)
                return True
            key = next((call_key for call_key, call in self.active_agent_calls.items()
                        if name.strip().casefold() in call["employee"]["name"].casefold()), None)
            if key is None:
                self._set_activity(f"No active demo call found for {name}")
                return False
            self._end_agent_call(key)
            return True
