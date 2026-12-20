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


class WorkspaceWindowsMixin:
    def _open_workspace_window(self, module):
            if module not in self._workspace_modules():
                return
            existing = self.workspace_windows.get(module)
            if existing and existing.winfo_exists():
                existing.deiconify()
                existing.lift()
                existing.focus_force()
                return

            window = tk.Toplevel(self.root)
            self.workspace_windows[module] = window
            window.withdraw()
            window.title(f"J.A.R.V.I.S. | {module}")
            # Match the Agent Tracker overlay: occupy the right-side workspace area
            # above the JARVIS Core, rather than opening a small centered dialog.
            self.root.update_idletasks()
            screen_width = window.winfo_screenwidth()
            screen_height = window.winfo_screenheight()
            root_x = self.root.winfo_rootx()
            root_y = self.root.winfo_rooty()
            left = root_x + min(400, max(300, self.root.winfo_width() // 3))
            left = max(0, min(left, max(0, screen_width - 862)))
            top = min(root_y + 82, max(0, screen_height - 612))
            width = min(self.root.winfo_width() - (left - root_x) - 12,
                        screen_width - left - 12)
            height = min(self.root.winfo_height() - 100, screen_height - top - 12)
            width = max(850, width)
            height = max(600, height)
            if module == "Task Management":
                left = root_x + min(400, max(300, self.root.winfo_width() // 3))
                left = max(0, min(left, max(0, screen_width - 862)))
                top = min(root_y + 82, max(0, screen_height - 612))
                width = min(self.root.winfo_width() - (left - root_x) - 12,
                            screen_width - left - 12)
                height = min(self.root.winfo_height() - 100, screen_height - top - 12)
                width = max(850, width)
                height = max(600, height)
            window.geometry(f"{width}x{height}+{left}+{top}")
            window.minsize(850, 600)
            window.configure(bg=BG)
            window.transient(self.root)
            window.protocol("WM_DELETE_WINDOW", lambda name=module: self._close_workspace_window(name))
            window.after_idle(lambda: (window.deiconify(), window.lift(), window.focus_force()))

            if module == "Task Management":
                self._build_task_management_window(window)
                return
            if module == "Project Tracking":
                self._build_project_tracking_window(window)
                return
            if module == "Performance Analytics":
                self._build_performance_analytics_window(window)
                return
            if module == "Meetings & Calendar":
                self._build_meetings_calendar_window(window)
                return

            header = tk.Frame(window, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
            header.pack(fill="x", padx=14, pady=(14, 10))
            tk.Label(header, text=module.upper(), bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 15, "bold")).pack(side="left", padx=16, pady=14)
            tk.Label(header, text="JARVIS WORKSPACE", bg=PANEL2, fg=TEXT,
                     font=("Segoe UI", 8, "bold"), padx=10, pady=6).pack(side="left")
            # Use the single native title-bar close control, like the Agent Tracker.
            # WM_DELETE_WINDOW above routes it through the workspace cleanup method.

            body = tk.Frame(window, bg=BG)
            body.pack(fill="both", expand=True, padx=14, pady=(0, 14))
            body.grid_columnconfigure(0, weight=3)
            body.grid_columnconfigure(1, weight=2)
            body.grid_rowconfigure(0, weight=1)

            form = tk.Frame(body, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
            form.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
            list_panel = tk.Frame(body, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
            list_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

            descriptions = {
                "Task Management": ("Create and track personal or team tasks.", "TASK TITLE"),
                "Project Tracking": ("Track project milestones, owners and progress.", "PROJECT NAME"),
                "Performance Analytics": ("Record goals, achievements and review notes.", "METRIC / GOAL"),
                "Meetings & Calendar": ("Plan meetings, appointments and reminders.", "MEETING / EVENT"),
                "Alerts & Notifications": ("Keep important alerts and follow-up reminders.", "ALERT TITLE"),
                "Tools & Skills": ("Maintain your tools, skills and learning checklist.", "TOOL / SKILL"),
                "Timesheet": ("Record work entries and time spent.", "WORK ENTRY"),
                "Profile": ("Manage your personal and professional profile details.", "PROFILE FIELD"),
            }
            subtitle, title_label = descriptions[module]
            tk.Label(form, text="QUICK ENTRY", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=16, pady=(16, 3))
            tk.Label(form, text=subtitle, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 9), wraplength=520, justify="left").pack(anchor="w", padx=16, pady=(0, 14))
            tk.Label(form, text=title_label, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(0, 5))
            title_entry = tk.Entry(form, font=("Segoe UI", 11), bg="#0d2234", fg=TEXT,
                                   insertbackground=CYAN, relief="flat")
            title_entry.pack(fill="x", padx=16, ipady=10)
            tk.Label(form, text="DETAILS / DESCRIPTION", bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(14, 5))
            details = tk.Text(form, height=9, wrap="word", font=("Segoe UI", 10),
                              bg="#0d2234", fg=TEXT, insertbackground=CYAN, relief="flat",
                              padx=9, pady=8)
            details.pack(fill="both", expand=True, padx=16)
            tk.Label(form, text="DATE / TIME (OPTIONAL)", bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=16, pady=(12, 5))
            date_entry = tk.Entry(form, font=("Segoe UI", 10), bg="#0d2234", fg=TEXT,
                                  insertbackground=CYAN, relief="flat")
            date_entry.pack(fill="x", padx=16, ipady=8)
            date_entry.insert(0, "e.g. 2026-12-20 10:30 AM")
            date_entry.bind("<FocusIn>", lambda _e, w=date_entry:
                            w.delete(0, "end") if w.get().startswith("e.g.") else None)

            controls = tk.Frame(form, bg=PANEL)
            controls.pack(fill="x", padx=16, pady=16)
            tk.Button(controls, text="SAVE ENTRY", command=lambda name=module: self._add_workspace_item(name),
                      bg="#087e8b", fg="white", activebackground="#096b75",
                      relief="flat", padx=18, pady=10, font=("Segoe UI", 9, "bold"),
                      cursor="hand2").pack(side="left")
            tk.Button(controls, text="CLEAR", command=lambda: self._clear_workspace_form(module),
                      bg=PANEL2, fg=TEXT, activebackground=EDGE, relief="flat",
                      padx=16, pady=10, cursor="hand2").pack(side="left", padx=8)

            tk.Label(list_panel, text="SAVED ITEMS", bg=PANEL, fg=CYAN,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=14, pady=(16, 8))
            count = tk.Label(list_panel, text="", bg=PANEL, fg=MUTED,
                             font=("Segoe UI", 8))
            count.pack(anchor="w", padx=14, pady=(0, 8))
            list_body = tk.Frame(list_panel, bg=PANEL)
            list_body.pack(fill="both", expand=True, padx=12, pady=(0, 8))
            listbox = tk.Listbox(list_body, font=("Segoe UI", 9), bg="#0d2234", fg=TEXT,
                                 selectbackground="#15566a", selectforeground="white",
                                 relief="flat", activestyle="none")
            listbox.pack(side="left", fill="both", expand=True)
            scroll = ttk.Scrollbar(list_body, orient="vertical", command=listbox.yview)
            scroll.pack(side="right", fill="y")
            listbox.configure(yscrollcommand=scroll.set)
            actions = tk.Frame(list_panel, bg=PANEL)
            actions.pack(fill="x", padx=12, pady=(4, 12))
            tk.Button(actions, text="MARK DONE", command=lambda name=module: self._complete_workspace_item(name),
                      bg="#123c35", fg="#72e6bd", activebackground="#185346",
                      relief="flat", padx=10, pady=8, cursor="hand2").pack(side="left")
            tk.Button(actions, text="DELETE", command=lambda name=module: self._delete_workspace_item(name),
                      bg="#421d2a", fg="#ff9aaa", activebackground="#5a2434",
                      relief="flat", padx=10, pady=8, cursor="hand2").pack(side="left", padx=6)

            self.workspace_widgets[module] = {
                "window": window, "title": title_entry, "details": details,
                "date": date_entry, "list": listbox, "count": count,
            }
            self._refresh_workspace_list(module)
            title_entry.focus_set()

    def _clear_workspace_form(self, module):
            widgets = self.workspace_widgets.get(module)
            if not widgets:
                return
            if module == "Task Management":
                self._clear_task_form()
                return
            widgets["title"].delete(0, "end")
            widgets["details"].delete("1.0", "end")
            widgets["date"].delete(0, "end")
            widgets["title"].focus_set()

    def _add_workspace_item(self, module, title=None, details=None, date_value=None):
            widgets = self.workspace_widgets.get(module)
            if not widgets:
                self._open_workspace_window(module)
                widgets = self.workspace_widgets.get(module)
            if title is None:
                title = widgets["title"].get().strip()
                details = widgets["details"].get("1.0", "end").strip()
                date_value = widgets["date"].get().strip()
                if date_value.startswith("e.g."):
                    date_value = ""
            if not title:
                self._set_activity("Please fill the required title before saving.")
                if widgets:
                    widgets["title"].focus_set()
                return False
            items = self.workspace_data.setdefault(module, [])
            item = {"title": title, "details": details or "", "date": date_value or "",
                    "status": "Pending", "created_at": datetime.now().isoformat(timespec="seconds")}
            if module == "Task Management":
                assignee_value = widgets.get("assignee").get() if widgets.get("assignee") else ""
                selected = next(
                    (person for person in self.agent_people
                     if f"{person['emp_id']} - {person['name']}" == assignee_value),
                    self.agent_people[0])
                item["assignee"] = selected["name"]
                item["assignee_emp_id"] = selected["emp_id"]
                item["priority"] = widgets.get("priority").get() if widgets.get("priority") else "High"
                item["id"] = f"task-{int(time.time()*1000)}"
                self.task_items.append(dict(item))
                self._persist_task_data()
            items.append(item)
            self._persist_workspace_data()
            if module == "Task Management":
                self._refresh_task_management()
                self._render_dashboard_employees()
                if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
                    self._render_tracker_sections()
            else:
                self._refresh_workspace_list(module)
            self._clear_workspace_form(module)
            self._set_activity(f"Saved in {module}")
            return True

    def _refresh_workspace_list(self, module):
            widgets = self.workspace_widgets.get(module)
            if not widgets:
                return
            items = self.workspace_data.get(module, [])
            listing = widgets["list"]
            listing.delete(0, "end")
            for item in items:
                status = "✓" if item.get("status") == "Done" else "•"
                suffix = f"  [{item.get('date')}]" if item.get("date") else ""
                listing.insert("end", f"{status} {item.get('title', 'Untitled')}{suffix}")
            widgets["count"].configure(text=f"{len(items)} saved item(s)")

    def _complete_workspace_item(self, module, use_latest=False):
            widgets = self.workspace_widgets.get(module)
            if not widgets:
                return False
            selection = widgets["list"].curselection()
            if selection:
                index = selection[0]
            elif use_latest and self.workspace_data.get(module):
                index = len(self.workspace_data[module]) - 1
            else:
                self._set_activity("Select an item first, or say mark last item done.")
                return False
            self.workspace_data[module][index]["status"] = "Done"
            self._persist_workspace_data()
            self._refresh_workspace_list(module)
            self._set_activity(f"Marked latest/selected {module} item as done")
            return True

    def _delete_workspace_item(self, module, use_latest=False):
            widgets = self.workspace_widgets.get(module)
            if not widgets:
                return False
            selection = widgets["list"].curselection()
            if selection:
                index = selection[0]
            elif use_latest and self.workspace_data.get(module):
                index = len(self.workspace_data[module]) - 1
            else:
                self._set_activity("Select an item first, or say delete last item.")
                return False
            del self.workspace_data[module][index]
            self._persist_workspace_data()
            self._refresh_workspace_list(module)
            self._set_activity(f"Deleted latest/selected {module} item")
            return True

    def _set_workspace_draft(self, module, text):
            if module not in self._workspace_modules():
                return
            self._open_workspace_window(module)
            widgets = self.workspace_widgets.get(module)
            if widgets:
                widgets["title"].delete(0, "end")
                widgets["title"].insert(0, text)

    def _close_workspace_window(self, module):
            window = self.workspace_windows.get(module)
            if window and window.winfo_exists():
                window.destroy()
            self.workspace_windows.pop(module, None)
            self.workspace_widgets.pop(module, None)
