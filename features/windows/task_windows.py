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


class TaskWindowsMixin:
    def _employee_photo_path(self, employee):
            photo_dir = getattr(self, "member_photo_dir", None)
            if photo_dir and photo_dir.exists():
                photos = sorted(photo_dir.glob("*.jpg"))
                if photos:
                    emp_id = str(employee.get("emp_id", "")).upper()
                    if emp_id.startswith("EMP") and emp_id[3:].isdigit():
                        index = int(emp_id[3:]) - 1
                    else:
                        try:
                            index = next(
                                i for i, person in enumerate(self.agent_people)
                                if person["name"].casefold() == employee["name"].casefold())
                        except (StopIteration, KeyError):
                            index = 0
                    return photos[index % len(photos)]
            return None

    def _task_member_photo(self, parent, employee, size=52):
            photo = tk.Label(parent, bg="#111b2f", text="", width=size // 8, height=3)
            photo.pack(side="left", padx=(0, 8))
            photo_path = self._employee_photo_path(employee)
            if photo_path:
                try:
                    with Image.open(photo_path) as source:
                        image = ImageOps.fit(source.convert("RGB"), (size, size),
                                             method=Image.Resampling.LANCZOS)
                        preview = ImageTk.PhotoImage(image)
                    photo.configure(image=preview, text="", width=size, height=size)
                    photo.image = preview
                except (OSError, ValueError):
                    pass
            if not getattr(photo, "image", None):
                initials = "".join(part[0] for part in employee["name"].split()[:2]).upper()
                photo.configure(text=initials, fg="white", bg="#2463eb",
                                width=5, height=2, font=("Segoe UI", 9, "bold"))
            return photo

    def _build_task_management_window(self, window):
            window.configure(bg="#06101c")
            window.title("J.A.R.V.I.S. | Task Management")

            header = tk.Frame(window, bg="#0a1a2b", highlightbackground="#1a3b50",
                              highlightthickness=1)
            header.pack(fill="x", padx=10, pady=(10, 8))
            header.configure(height=112)
            header.pack_propagate(False)

            stat_cards = {}
            for title, icon, color in (
                    ("Total Tasks", "▣", "#25d8f2"),
                    ("Completed", "✓", "#43dfb7"),
                    ("Pending", "◷", "#f5c15a"),
                    ("In Progress", "▶", "#bd91ff"),
                    ("Due", "▲", "#ff526b")):
                card = tk.Frame(header, bg="#0d2234", highlightbackground="#1a3b50",
                                highlightthickness=1)
                card.pack(side="left", fill="both", expand=True, padx=6, pady=8)
                tk.Label(card, text=icon, bg="#10243a", fg=color,
                         font=("Segoe UI Symbol", 20, "bold"),
                         width=2).pack(side="left", padx=(8, 7), pady=8)
                tk.Label(card, text=" " + title, bg="#0d2234", fg="#d8eaf3",
                         font=("Segoe UI", 9, "bold")).pack(side="left", padx=(3, 3), pady=8)
                value_label = tk.Label(card, text="0", bg="#0d2234", fg=color,
                                       font=("Segoe UI", 22, "bold"))
                value_label.pack(side="right", padx=10)
                stat_cards[title] = value_label

            body = tk.Frame(window, bg="#06101c")
            body.pack(fill="both", expand=True, padx=10, pady=(0, 8))
            body.grid_columnconfigure(0, weight=10)
            body.grid_columnconfigure(1, weight=2)
            body.grid_rowconfigure(0, weight=3)
            body.grid_rowconfigure(1, weight=1)

            monitoring = tk.Frame(body, bg="#0a1a2b", highlightbackground="#1a3b50",
                                  highlightthickness=1)
            monitoring.grid(row=0, column=0, sticky="nsew", padx=(0, 5), pady=(0, 5))
            monitor_header = tk.Frame(monitoring, bg="#0a1a2b")
            monitor_header.pack(fill="x", padx=10, pady=7)
            tk.Label(monitor_header, text="Live Teams & Monitoring", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(monitor_header, text="LIVE", bg="#064e3b", fg="#43dfb7",
                     font=("Segoe UI", 8, "bold"), padx=8, pady=3).pack(side="right")

            employee_grid = tk.Frame(monitoring, bg="#0a1a2b")
            employee_grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
            for col in range(3):
                employee_grid.grid_columnconfigure(col, weight=1, uniform="task-team")

            insights = tk.Frame(body, bg="#0a1a2b",
                                highlightbackground="#1a3b50", highlightthickness=1)
            insights.grid(row=1, column=0, sticky="nsew", padx=(0, 5), pady=(5, 0))
            tk.Label(insights, text="Business AI Insights", bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(7, 4))
            insight_body = tk.Frame(insights, bg="#0a1a2b")
            insight_body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
            for col in range(4):
                insight_body.grid_columnconfigure(col, weight=1)
            insight_cards = {}
            for col, (title, value, color) in enumerate((
                    ("Productivity", "92%", "#25d8f2"),
                    ("Team Activity", "87%", "#25d8f2"),
                    ("Project Progress", "78%", "#f5c15a"),
                    ("System Health", "100%", "#43dfb7"))):
                card = tk.Frame(insight_body, bg="#0d2234",
                                highlightbackground="#1a3b50", highlightthickness=1)
                card.grid(row=0, column=col, sticky="nsew", padx=3)
                tk.Label(card, text=title, bg="#0d2234", fg="#d8eaf3",
                         font=("Segoe UI", 7, "bold")).pack(anchor="w", padx=8, pady=(5, 2))
                value_label = tk.Label(card, text=value, bg="#0d2234", fg=color,
                                       font=("Segoe UI", 13, "bold"))
                value_label.pack(anchor="w", padx=8, pady=(0, 5))
                insight_cards[title] = value_label

            form = tk.Frame(body, bg="#0a1a2b", highlightbackground="#1a3b50",
                            highlightthickness=1)
            form.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(5, 0))
            form_header = tk.Frame(form, bg="#0a1a2b")
            form_header.pack(fill="x", padx=12, pady=(8, 6))
            tk.Label(form_header, text="Add New Task", bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 11, "bold")).pack(side="left")

            assignee_var = tk.StringVar(
                value=f"{self.agent_people[0]['emp_id']} - {self.agent_people[0]['name']}")
            fields = {}

            def field_label(text):
                tk.Label(form, text=text, bg="#0a1a2b", fg="#d8eaf3",
                         font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12, pady=(5, 3))

            field_label("Task Title *")
            title_entry = tk.Entry(form, font=("Segoe UI", 9), bg="#10243a", fg="#d8eaf3",
                                   insertbackground="#25d8f2", relief="flat", width=20)
            title_entry.pack(fill="x", padx=18, ipady=7)

            field_label("Assign Team Member *")
            assignee = ttk.Combobox(form, textvariable=assignee_var,
                                    values=[
                                        f"{person['emp_id']} - {person['name']}"
                                        for person in self.agent_people
                                    ],
                                    state="readonly", font=("Segoe UI", 9), width=20)
            assignee.pack(fill="x", padx=18, ipady=5)

            field_label("Description")
            details = tk.Text(form, height=3, wrap="word", font=("Segoe UI", 9),
                              bg="#10243a", fg="#d8eaf3", insertbackground="#25d8f2",
                              relief="flat", padx=7, pady=7, width=20)
            details.pack(fill="x", padx=18)

            field_label("Priority")
            priority_var = tk.StringVar(value="High")
            priority = ttk.Combobox(form, textvariable=priority_var,
                                    values=["High", "Medium", "Low"], state="readonly",
                                    font=("Segoe UI", 9), width=20)
            priority.pack(fill="x", padx=18, ipady=5)

            field_label("Due Date")
            date_entry = tk.Entry(form, font=("Segoe UI", 9), bg="#10243a", fg="#d8eaf3",
                                  insertbackground="#25d8f2", relief="flat", width=20)
            date_entry.pack(fill="x", padx=18, ipady=7)
            date_entry.insert(0, datetime.now().strftime("%d/%m/%Y"))
            date_entry.bind("<Button-1>",
                            lambda _event, entry=date_entry:
                            self._show_task_calendar(entry))

            controls = tk.Frame(form, bg="#0a1a2b")
            controls.pack(fill="x", padx=12, pady=(14, 8))
            tk.Button(controls, text="Save Task",
                      command=lambda: self._save_task_from_form(),
                      bg="#087e8b", fg="white", activebackground="#096b75",
                      relief="flat", padx=12, pady=7,
                      font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side="left")
            tk.Button(controls, text="Reset",
                      command=lambda: self._clear_task_form(),
                      bg="#10243a", fg="#d8eaf3", activebackground="#1a3b50",
                      relief="flat", padx=12, pady=7,
                      font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side="right")

            fields.update({"title": title_entry, "details": details, "date": date_entry,
                           "assignee": assignee_var, "priority": priority_var})
            self.workspace_widgets["Task Management"] = {
                "window": window, "title": title_entry, "details": details,
                "date": date_entry, "assignee": assignee_var,
                "priority": priority_var, "employee_grid": employee_grid,
                "stat_cards": stat_cards,
                "insight_cards": insight_cards,
            }

            self._refresh_task_management()
            title_entry.focus_set()

    def _clear_task_form(self):
            widgets = self.workspace_widgets.get("Task Management")
            if not widgets:
                return
            widgets["title"].delete(0, "end")
            widgets["details"].delete("1.0", "end")
            widgets["date"].delete(0, "end")
            widgets["date"].insert(0, datetime.now().strftime("%d/%m/%Y"))
            widgets["assignee"].set(
                f"{self.agent_people[0]['emp_id']} - {self.agent_people[0]['name']}")
            widgets["priority"].set("High")
            widgets["title"].focus_set()

    def _save_task_from_form(self):
            widgets = self.workspace_widgets.get("Task Management")
            if not widgets:
                return
            title = widgets["title"].get().strip()
            if not title:
                self._set_activity("Please enter a task title.")
                widgets["title"].focus_set()
                return
            details = widgets["details"].get("1.0", "end").strip()
            assignee_value = widgets["assignee"].get()
            selected_employee = next(
                (person for person in self.agent_people
                 if f"{person['emp_id']} - {person['name']}" == assignee_value),
                self.agent_people[0])
            assignee = selected_employee["name"]
            assignee_emp_id = selected_employee["emp_id"]
            priority = widgets["priority"].get()
            date_value = widgets["date"].get().strip()
            item = {
                "id": f"task-{int(time.time()*1000)}",
                "title": title,
                "details": details,
                "date": date_value,
                "status": "Pending",
                "assignee": assignee,
                "assignee_emp_id": assignee_emp_id,
                "priority": priority,
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            self.workspace_data.setdefault("Task Management", []).append(item)
            self.task_items.append(item)
            self._persist_workspace_data()
            self._persist_task_data()
            self._clear_task_form()
            self._refresh_task_management()
            self._render_dashboard_employees()
            if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
                self._render_tracker_sections()
            self._set_activity(f"Task saved and assigned to {assignee}")

    def _task_matches_id(self, task, task_id):
            if task.get("id"):
                return task.get("id") == task_id
            return f"{task.get('title','')}|{task.get('created_at','')}" == task_id

    def _toggle_task_status(self, task_id):
            for task in self.task_items:
                if self._task_matches_id(task, task_id):
                    task["status"] = "Done" if task.get("status") != "Done" else "Open"
                    if task["status"] == "Done":
                        task["completed_at"] = datetime.now().isoformat(timespec="seconds")
                    else:
                        task.pop("completed_at", None)
                    for workspace_task in self.workspace_data.get("Task Management", []):
                        if (workspace_task.get("title") == task.get("title")
                                and workspace_task.get("created_at") == task.get("created_at")):
                            workspace_task["status"] = task["status"]
                            break
                    break
            self._persist_task_data()
            self._persist_workspace_data()
            self._refresh_task_management()
            if self.agent_tracker_window and self.agent_tracker_window.winfo_exists():
                self._render_tracker_sections()

    def _toggle_task_due(self, task_id):
            for task in self.task_items:
                if self._task_matches_id(task, task_id):
                    task["due_marked"] = not task.get("due_marked", False)
                    break
            self._persist_task_data()
            self._refresh_task_management()

    def _set_task_status(self, task_id, status):
            for task in self.task_items:
                if self._task_matches_id(task, task_id):
                    task["status"] = status
                    if status == "Done":
                        task["completed_at"] = datetime.now().isoformat(timespec="seconds")
                    else:
                        task.pop("completed_at", None)
                    break
            for workspace_task in self.workspace_data.get("Task Management", []):
                if (workspace_task.get("title") == task.get("title")
                        and workspace_task.get("created_at") == task.get("created_at")):
                    workspace_task["status"] = status
                    break
            self._persist_task_data()
            self._persist_workspace_data()
            self._refresh_task_management()

    def _show_task_calendar(self, date_entry):
            popup = getattr(self, "_task_calendar_popup", None)
            if popup and popup.winfo_exists():
                popup.destroy()

            popup = tk.Toplevel(date_entry.winfo_toplevel())
            self._task_calendar_popup = popup
            popup.overrideredirect(True)
            popup.configure(bg="#10243a", highlightbackground="#25d8f2",
                            highlightthickness=1)
            popup.transient(date_entry.winfo_toplevel())

            month_value = [datetime.now().year, datetime.now().month]

            def render_calendar():
                for child in popup.winfo_children():
                    child.destroy()
                year, month = month_value
                header = tk.Frame(popup, bg="#10243a")
                header.pack(fill="x", padx=6, pady=5)
                tk.Button(header, text="<", command=previous_month,
                          bg="#10243a", fg="#25d8f2", relief="flat",
                          font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="left")
                tk.Label(header, text=datetime(year, month, 1).strftime("%B %Y"),
                         bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 9, "bold")).pack(side="left",
                                                             expand=True)
                tk.Button(header, text=">", command=next_month,
                          bg="#10243a", fg="#25d8f2", relief="flat",
                          font=("Segoe UI", 9, "bold"), cursor="hand2").pack(side="right")
                grid = tk.Frame(popup, bg="#10243a")
                grid.pack(padx=6, pady=(0, 6))
                for col, name in enumerate(("Mo", "Tu", "We", "Th", "Fr", "Sa", "Su")):
                    tk.Label(grid, text=name, bg="#10243a", fg="#7894a8",
                             font=("Segoe UI", 7, "bold"), width=4).grid(row=0, column=col)
                for week_index, week in enumerate(calendar.monthcalendar(year, month)):
                    for day_index, day in enumerate(week):
                        if day == 0:
                            continue
                        button = tk.Button(
                            grid, text=str(day), bg="#10243a", fg="#d8eaf3",
                            relief="flat", width=3,
                            font=("Segoe UI", 8),
                            cursor="hand2",
                            command=lambda selected_day=day:
                            select_date(selected_day))
                        if day == datetime.now().day and month == datetime.now().month:
                            button.configure(bg="#087e8b", fg="white")
                        button.grid(row=week_index + 1, column=day_index, padx=1, pady=1)

            def previous_month():
                month_value[1] -= 1
                if month_value[1] < 1:
                    month_value[1] = 12
                    month_value[0] -= 1
                render_calendar()

            def next_month():
                month_value[1] += 1
                if month_value[1] > 12:
                    month_value[1] = 1
                    month_value[0] += 1
                render_calendar()

            def select_date(day):
                date_entry.delete(0, "end")
                date_entry.insert(
                    0, f"{day:02d}/{month_value[1]:02d}/{month_value[0]}")
                popup.destroy()

            render_calendar()
            date_entry.update_idletasks()
            x = date_entry.winfo_rootx()
            y = date_entry.winfo_rooty() + date_entry.winfo_height()
            popup.update_idletasks()
            popup.geometry(f"+{x}+{y}")

    def _due_task_count(self):
            today = datetime.now().date()
            count = 0
            for task in self.task_items:
                if task.get("status") == "Done":
                    continue
                if task.get("due_marked"):
                    count += 1
                    continue
                date_text = str(task.get("date", "")).strip()
                if not date_text:
                    continue
                try:
                    due = datetime.strptime(date_text, "%d/%m/%Y").date()
                    if due < today:
                        count += 1
                except ValueError:
                    pass
            return count

    def _archive_completed_tasks(self):
            now = datetime.now()
            remaining = []
            changed = False
            for task in self.task_items:
                completed_at = task.get("completed_at")
                should_archive = False
                if task.get("status") == "Done" and completed_at:
                    try:
                        elapsed = now - datetime.fromisoformat(completed_at)
                        should_archive = elapsed.total_seconds() >= 12 * 60 * 60
                    except ValueError:
                        pass
                if should_archive:
                    archived = dict(task)
                    archived["archived_at"] = now.isoformat(timespec="seconds")
                    self.task_archive.append(archived)
                    changed = True
                else:
                    remaining.append(task)
            if changed:
                self.task_items = remaining
                self._persist_task_data()
                self._persist_task_archive()

    def _refresh_task_management(self):
            widgets = self.workspace_widgets.get("Task Management")
            if not widgets:
                return
            self._archive_completed_tasks()
            grid = widgets["employee_grid"]
            for child in grid.winfo_children():
                child.destroy()
            tasks = self.task_items
            completed = sum(task.get("status") == "Done" for task in tasks)
            pending = sum(task.get("status") == "Pending" for task in tasks)
            in_progress = sum(task.get("status") in ("Open", "In Progress") for task in tasks)
            due_count = self._due_task_count()
            stat_values = {
                "Total Tasks": len(tasks),
                "Completed": completed,
                "Pending": pending,
                "In Progress": in_progress,
                "Due": due_count,
            }
            for title, value in stat_values.items():
                widgets["stat_cards"][title].configure(text=str(value))
            total = len(tasks)
            productivity = round((completed / total * 100) if total else 0)
            active_assignees = len({
                task.get("assignee_emp_id") or task.get("assignee")
                for task in tasks
                if task.get("status") != "Done"
            })
            team_activity = round((active_assignees / max(len(self.agent_people), 1)) * 100)
            project_progress = round(
                ((completed + (in_progress * 0.5)) / total * 100) if total else 0)
            system_health = 100 if due_count == 0 else max(
                0, round(100 - (due_count / max(total, 1) * 100)))
            insight_values = {
                "Productivity": f"{productivity}%",
                "Team Activity": f"{team_activity}%",
                "Project Progress": f"{project_progress}%",
                "System Health": f"{system_health}%",
            }
            for title, value in insight_values.items():
                widgets["insight_cards"][title].configure(text=value)
            task_canvas = tk.Canvas(grid, bg="#0a1a2b", highlightthickness=0)
            task_scroll = ttk.Scrollbar(grid, orient="vertical", command=task_canvas.yview)
            task_xscroll = ttk.Scrollbar(grid, orient="horizontal", command=task_canvas.xview)
            task_canvas.configure(yscrollcommand=task_scroll.set, xscrollcommand=task_xscroll.set)
            task_canvas.pack(side="left", fill="both", expand=True)
            task_scroll.pack(side="right", fill="y")
            task_xscroll.pack(side="bottom", fill="x")
            card_grid = tk.Frame(task_canvas, bg="#0a1a2b")
            task_canvas.create_window((0, 0), window=card_grid, anchor="nw")
            card_grid.bind(
                "<Configure>",
                lambda _event, canvas=task_canvas: canvas.configure(scrollregion=canvas.bbox("all")))
            for col in range(5):
                card_grid.grid_columnconfigure(col, weight=1, uniform="task-card-columns")

            if not tasks:
                tk.Label(card_grid, text="No tasks saved yet",
                         bg="#0a1a2b", fg="#7894a8",
                         font=("Segoe UI", 9)).grid(row=0, column=0, columnspan=5, pady=30)

            for index, task in enumerate(tasks[::-1]):
                row, col = divmod(index, 5)
                assignee_name = task.get("assignee", "")
                assignee_emp_id = task.get("assignee_emp_id", "")
                employee = next(
                    (person for person in self.agent_people
                     if person["emp_id"] == assignee_emp_id
                     or person["name"].casefold() == assignee_name.casefold()),
                    {"emp_id": assignee_emp_id or "EMP000",
                     "name": assignee_name or "Unassigned",
                     "status": "Active"})
                card = tk.Frame(card_grid, bg="#0d2234",
                                highlightbackground="#1a3b50", highlightthickness=1)
                card.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
                top = tk.Frame(card, bg="#0d2234")
                top.pack(fill="x", padx=7, pady=7)
                self._task_member_photo(top, employee, 46)
                info = tk.Frame(top, bg="#0d2234")
                info.pack(side="left", fill="x", expand=True)
                tk.Label(info, text=employee["name"], bg="#0d2234", fg="#d8eaf3",
                         font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
                tk.Label(info, text=employee["emp_id"], bg="#0d2234", fg="#7894a8",
                         font=("Segoe UI", 7), anchor="w").pack(fill="x")
                raw_status = task.get("status", "Pending")
                status_text = {
                    "Done": "Completed",
                    "Pending": "Pending",
                    "Open": "In Progress",
                    "In Progress": "In Progress",
                }.get(raw_status, "Enabled")
                status_color = {
                    "Completed": "#43dfb7",
                    "Pending": "#f5c15a",
                    "In Progress": "#087e8b",
                    "Enabled": "#087e8b",
                }.get(status_text, "#7894a8")
                tk.Label(info, text=status_text, bg=status_color, fg="white",
                         font=("Segoe UI", 7, "bold"), padx=5).pack(anchor="w", pady=(3, 0))

                priority = task.get("priority", "Medium")
                priority_color = {"High": "#ff526b", "Medium": "#f5c15a",
                                  "Low": "#43dfb7"}.get(priority, "#7894a8")
                tk.Frame(card, bg=priority_color, height=3).pack(fill="x", padx=7)
                tk.Label(card, text=task.get("title", "Untitled"),
                         bg="#0d2234", fg="#d8eaf3",
                         font=("Segoe UI", 9, "bold"), anchor="w",
                         wraplength=220).pack(fill="x", padx=7, pady=(5, 2))
                tk.Label(card, text=f"Due: {task.get('date', '') or 'Not set'}",
                         bg="#0d2234", fg="#7894a8",
                         font=("Segoe UI", 8), anchor="w",
                         wraplength=220).pack(fill="x", padx=7)
                task_id = task.get("id") or f"{task.get('title','')}|{task.get('created_at','')}"
                controls = tk.Frame(card, bg="#0d2234")
                controls.pack(fill="x", padx=7, pady=(5, 7))
                tk.Button(controls, text="Enable",
                          command=lambda task_key=task_id: self._set_task_status(task_key, "Open"),
                          bg="#123c35", fg="#72e6bd", activebackground="#185346",
                          relief="flat", padx=5, pady=3,
                          font=("Segoe UI", 7, "bold"), cursor="hand2").pack(side="left")
                tk.Button(controls, text="Disable",
                          command=lambda task_key=task_id: self._set_task_status(task_key, "Done"),
                          bg="#421d2a", fg="#ff9aaa", activebackground="#5a2434",
                          relief="flat", padx=5, pady=3,
                          font=("Segoe UI", 7, "bold"), cursor="hand2").pack(side="left", padx=3)
                tk.Button(controls, text="Due",
                          command=lambda task_key=task_id: self._toggle_task_due(task_key),
                          bg="#421d2a" if task.get("due_marked") else "#10243a",
                          fg="#ff9aaa" if task.get("due_marked") else "#d8eaf3",
                          activebackground="#5a2434",
                          relief="flat", padx=5, pady=3,
                          font=("Segoe UI", 7, "bold"), cursor="hand2").pack(side="right")

    def _open_task_window(self):
            """Compatibility route: Task opens the shared right-side workspace."""
            self._open_workspace_window("Task Management")

    def _close_task_window(self):
            """Compatibility route: close the shared Task Management workspace."""
            self._close_workspace_window("Task Management")
