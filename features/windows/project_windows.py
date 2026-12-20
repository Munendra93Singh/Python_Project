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


class ProjectWindowsMixin:
    def _build_project_tracking_window(self, window):
            window.configure(bg="#06101c")
            window.title("J.A.R.V.I.S. | Project Tracking")

            header = tk.Frame(window, bg="#06101c")
            header.pack(fill="x", padx=8, pady=(7, 6))
            header.configure(height=92)
            header.pack_propagate(False)
            header.grid_columnconfigure(tuple(range(5)), weight=1)

            stat_cards = {}
            for index, (title, icon, color) in enumerate((
                    ("Total Projects", "▮▮", "#25d8f2"),
                    ("Completed", "✓", "#43dfb7"),
                    ("In Progress", "▶", "#f5a623"),
                    ("Upcoming", "▦", "#bd91ff"),
                    ("Overdue", "▲", "#ff526b"))):
                card = tk.Frame(header, bg="#0d2234",
                                highlightbackground="#1a3b50", highlightthickness=1)
                card.grid(row=0, column=index, sticky="nsew", padx=4)
                tk.Label(card, text=icon, bg="#10243a", fg=color,
                         font=("Segoe UI Symbol", 21, "bold"),
                         width=3).pack(side="left", padx=(8, 6), pady=9)
                tk.Label(card, text=title, bg="#0d2234", fg="#d8eaf3",
                         font=("Segoe UI", 10, "bold")).pack(side="left", padx=4)
                value = tk.Label(card, text="0", bg="#0d2234", fg=color,
                                 font=("Segoe UI", 21, "bold"))
                value.pack(side="right", padx=12)
                stat_cards[title] = value

            body = tk.Frame(window, bg="#06101c")
            body.pack(fill="both", expand=True, padx=8, pady=(0, 8))
            for col in range(12):
                body.grid_columnconfigure(col, weight=1)
            body.grid_rowconfigure(0, weight=42)
            body.grid_rowconfigure(1, weight=31)
            body.grid_rowconfigure(2, weight=27)

            overview = tk.Frame(body, bg="#0a1a2b",
                                highlightbackground="#1a3b50", highlightthickness=1)
            overview.grid(row=0, column=0, columnspan=6, sticky="nsew", padx=(0, 4), pady=(0, 5))
            overview_header = tk.Frame(overview, bg="#0a1a2b")
            overview_header.pack(fill="x", padx=9, pady=(7, 3))
            tk.Label(overview_header, text="Business Performance Overview",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 12, "bold")).pack(side="left")
            tk.Label(overview_header, text="This Month",
                     bg="#10243a", fg="#7894a8",
                     font=("Segoe UI", 9, "bold"), padx=9, pady=4).pack(side="right")
            chart = tk.Canvas(overview, bg="#0a1a2b", height=150,
                              highlightthickness=0)
            chart.pack(fill="both", expand=True, padx=9, pady=(2, 8))

            ai_panel = tk.Frame(body, bg="#0a1a2b",
                                highlightbackground="#1a3b50", highlightthickness=1)
            ai_panel.grid(row=0, column=6, columnspan=3, sticky="nsew", padx=4, pady=(0, 5))
            tk.Label(ai_panel, text="Business Insights (Powered by AI)",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(8, 5))

            ai_body = tk.Frame(ai_panel, bg="#0a1a2b")
            ai_body.pack(fill="both", expand=True, padx=10, pady=(2, 6))

            bulb = tk.Canvas(ai_body, bg="#0a1a2b", width=105, height=112,
                             highlightthickness=0)
            bulb.pack(side="left", padx=(0, 8))
            bulb.create_oval(23, 14, 82, 73, outline="#25d8f2", width=3)
            bulb.create_oval(31, 22, 74, 65, outline="#75eaff", width=1)
            bulb.create_text(52, 43, text="AI", fill="#25d8f2",
                             font=("Segoe UI", 19, "bold"))
            bulb.create_line(38, 73, 66, 73, fill="#25d8f2", width=4)
            bulb.create_line(41, 78, 63, 78, fill="#25d8f2", width=3)
            bulb.create_line(44, 83, 60, 83, fill="#25d8f2", width=3)
            bulb.create_line(47, 88, 57, 88, fill="#25d8f2", width=3)
            bulb.create_arc(10, 8, 95, 94, start=20, extent=140,
                            outline="#1c7f99", width=1, style="arc")
            bulb.create_arc(10, 8, 95, 94, start=200, extent=140,
                            outline="#1c7f99", width=1, style="arc")

            insight_rows = (
                ("Productivity increased by 18%\ncompared to last month."),
                ("Team collaboration is excellent"),
                ("On track to achieve quarterly goals"))
            insight_list = tk.Frame(ai_body, bg="#0a1a2b")
            insight_list.pack(side="left", fill="both", expand=True)
            for text in insight_rows:
                row = tk.Frame(insight_list, bg="#10243a")
                row.pack(fill="x", pady=3)
                tk.Label(row, text="✓", bg="#43dfb7", fg="#06101c",
                         font=("Segoe UI", 8, "bold"), width=2).pack(
                             side="left", padx=(5, 7), pady=6)
                tk.Label(row, text=text, bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 8, "bold"), wraplength=210,
                         justify="left").pack(side="left", fill="x", expand=True)

            tk.Button(ai_panel, text="View Detailed Report  →",
                      bg="#10243a", fg="#25d8f2",
                      activebackground="#16354a", activeforeground="#75eaff",
                      relief="flat", padx=12, pady=6,
                      font=("Segoe UI", 8, "bold"),
                      cursor="hand2").pack(anchor="e", padx=10, pady=(4, 8))

            productivity = tk.Frame(body, bg="#0a1a2b",
                                    highlightbackground="#1a3b50", highlightthickness=1)
            productivity.grid(row=1, column=0, columnspan=3, sticky="nsew",
                              padx=(0, 4), pady=(0, 5))
            productivity_title = tk.Frame(productivity, bg="#0a1a2b")
            productivity_title.pack(fill="x", padx=8, pady=(6, 2))
            tk.Label(productivity_title, text="⚙", bg="#10243a", fg="#25d8f2",
                     font=("Segoe UI Symbol", 12, "bold"), width=2).pack(
                         side="left", padx=(0, 5))
            tk.Label(productivity_title, text="Team Productivity", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 10, "bold")).pack(side="left")
            productivity_content = tk.Frame(productivity, bg="#0a1a2b")
            productivity_content.pack(fill="both", expand=True, padx=8, pady=(2, 6))
            productivity_canvas = tk.Canvas(productivity_content, bg="#0a1a2b",
                                            width=105, height=105,
                                            highlightthickness=0)
            productivity_canvas.pack(side="left", padx=(0, 8))
            productivity_value = tk.Label(productivity_canvas, text="87%",
                                           bg="#0a1a2b", fg="#25d8f2",
                                           font=("Segoe UI", 16, "bold"))
            productivity_canvas.create_window(52, 52, window=productivity_value)
            productivity_canvas.create_oval(10, 10, 94, 94,
                                             outline="#1a3b50", width=9)
            productivity_canvas.create_arc(10, 10, 94, 94,
                                           start=90, extent=-313,
                                           outline="#25d8f2", width=9,
                                           style="arc")
            productivity_canvas.create_oval(8, 8, 96, 96,
                                            outline="#25d8f2", width=1)
            productivity_stats = tk.Frame(productivity_content, bg="#0a1a2b")
            productivity_stats.pack(side="left", fill="both", expand=True)
            for label, value, color in (
                    ("Active", "6", "#25d8f2"),
                    ("On Break", "1", "#f5c15a"),
                    ("Offline", "1", "#7894a8")):
                row = tk.Frame(productivity_stats, bg="#0a1a2b")
                row.pack(fill="x", pady=3)
                tk.Frame(row, bg=color, width=7, height=7).pack(side="left", padx=(0, 5))
                tk.Label(row, text=label, bg="#0a1a2b", fg="#7894a8",
                         font=("Segoe UI", 8)).pack(side="left")
                tk.Label(row, text=value, bg="#0a1a2b", fg="#d8eaf3",
                         font=("Segoe UI", 8, "bold")).pack(side="right")

            status_panel = tk.Frame(body, bg="#0a1a2b",
                                    highlightbackground="#1a3b50", highlightthickness=1)
            status_panel.grid(row=1, column=3, columnspan=3, sticky="nsew",
                              padx=4, pady=(0, 5))
            status_title = tk.Frame(status_panel, bg="#0a1a2b")
            status_title.pack(fill="x", padx=8, pady=(6, 2))
            tk.Label(status_title, text="⚒", bg="#10243a", fg="#25d8f2",
                     font=("Segoe UI Symbol", 12, "bold"), width=2).pack(
                         side="left", padx=(0, 5))
            tk.Label(status_title, text="Project Status", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 10, "bold")).pack(side="left")
            status_values = tk.Frame(status_panel, bg="#0a1a2b")
            status_values.pack(fill="both", expand=True, padx=8, pady=5)

            revenue = tk.Frame(body, bg="#0a1a2b",
                               highlightbackground="#1a3b50", highlightthickness=1)
            revenue.grid(row=1, column=6, columnspan=3, sticky="nsew",
                         padx=4, pady=(0, 5))
            revenue_title = tk.Frame(revenue, bg="#0a1a2b")
            revenue_title.pack(fill="x", padx=8, pady=(6, 2))
            tk.Label(revenue_title, text="₹", bg="#10243a", fg="#f5a623",
                     font=("Segoe UI", 13, "bold"), width=2).pack(
                         side="left", padx=(0, 5))
            tk.Label(revenue_title, text="Revenue Insights", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 10, "bold")).pack(side="left")
            revenue_content = tk.Frame(revenue, bg="#0a1a2b")
            revenue_content.pack(fill="both", expand=True, padx=8, pady=(3, 6))
            tk.Label(revenue_content, text="₹18.5 Lakh", bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 17, "bold")).pack(anchor="w")
            tk.Label(revenue_content, text="↑ +22%", bg="#0a1a2b", fg="#43dfb7",
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            revenue_canvas = tk.Canvas(revenue_content, bg="#0a1a2b",
                                       height=44, highlightthickness=0)
            revenue_canvas.pack(side="right", fill="both", expand=True, padx=(8, 0))
            for index, height in enumerate((10, 14, 18, 24, 30, 38)):
                x = 7 + index * 13
                revenue_canvas.create_rectangle(
                    x, 42 - height, x + 7, 42,
                    fill="#25d8f2" if index < 4 else "#43dfb7",
                    outline="")

            strategy = tk.Frame(body, bg="#0a1a2b",
                                highlightbackground="#1a3b50", highlightthickness=1)
            strategy.grid(row=0, column=9, columnspan=3, rowspan=2,
                          sticky="nsew", padx=(4, 0), pady=(0, 5))
            tk.Label(strategy, text="Business Prospective",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=10, pady=(8, 5))
            for text, color in (
                    ("Increase project delivery", "#43dfb7"),
                    ("Improve team productivity", "#43dfb7"),
                    ("Expand client base", "#7894a8"),
                    ("Enhance AI solutions", "#7894a8")):
                tk.Label(strategy, text=f"●  {text}", bg="#0a1a2b", fg=color,
                         font=("Segoe UI", 9, "bold"), anchor="w").pack(
                             fill="x", padx=10, pady=4)
            tk.Label(strategy, text="Growth Strategy", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 10, "bold"),
                     anchor="w").pack(fill="x", padx=10, pady=(8, 3))
            tk.Label(strategy, text="Invest in AI & Automation",
                     bg="#0a1a2b", fg="#7894a8",
                     font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=10)
            tk.Label(strategy, text="Upskill Team in Latest Tech",
                     bg="#0a1a2b", fg="#7894a8",
                     font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x", padx=10)
            tk.Label(strategy, text="Business Opportunities", bg="#0a1a2b",
                     fg="#d8eaf3", font=("Segoe UI", 10, "bold"),
                     anchor="w").pack(fill="x", padx=10, pady=(8, 3))
            for text in ("Healthcare AI Solutions",
                         "Enterprise SaaS Platform",
                         "Cloud Migration Services"):
                tk.Label(strategy, text=f"●  {text}", bg="#0a1a2b", fg="#7894a8",
                         font=("Segoe UI", 8, "bold"), anchor="w").pack(
                             fill="x", padx=10)

            next_steps = tk.Frame(body, bg="#0a1a2b",
                                  highlightbackground="#1a3b50", highlightthickness=1)
            next_steps.grid(row=2, column=0, columnspan=12, sticky="nsew", pady=(0, 0))
            next_steps.configure(height=94)
            next_steps.pack_propagate(False)

            left_title = tk.Frame(next_steps, bg="#0a1a2b")
            left_title.pack(side="left", fill="y", padx=(12, 8), pady=8)
            tk.Label(left_title, text="Next Steps", bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 12, "bold")).pack(anchor="w")
            tk.Label(left_title, text="Munendra Singh", bg="#0a1a2b", fg="#7894a8",
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(2, 0))

            steps_area = tk.Frame(next_steps, bg="#0a1a2b")
            steps_area.pack(side="left", fill="both", expand=True, padx=(4, 8), pady=8)
            steps_area.grid_columnconfigure(tuple(range(7)), weight=1)
            for index, text in enumerate(
                    ("Complete pending tasks", "Review project progress",
                     "Analyze next quarter", "Plan team expansion"), 1):
                col = (index - 1) * 2
                step = tk.Frame(steps_area, bg="#10243a",
                                highlightbackground="#1a3b50", highlightthickness=1)
                step.grid(row=0, column=col, sticky="nsew", padx=3)
                badge = tk.Label(step, text=str(index), bg="#25d8f2", fg="#06101c",
                                 font=("Segoe UI", 10, "bold"), width=2)
                badge.place(relx=0.5, rely=0.18, anchor="n")
                tk.Label(step, text=text, bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 8, "bold"), wraplength=150,
                         justify="center").place(relx=0.5, rely=0.74, anchor="center")
                if index < 4:
                    tk.Label(steps_area, text="→", bg="#0a1a2b", fg="#25d8f2",
                             font=("Segoe UI", 14, "bold")).grid(
                                 row=0, column=col + 1)

            action = tk.Button(next_steps, text="+  Add Project",
                               command=self._add_project_tracking_item,
                               bg="#087e8b", fg="white", activebackground="#096b75",
                               relief="flat", padx=14, pady=10,
                               font=("Segoe UI", 9, "bold"),
                               cursor="hand2")
            action.pack(side="right", padx=(8, 10), pady=18)

            self.project_tracking_widgets = {
                "window": window,
                "header": stat_cards,
                "chart": chart,
                "status_values": status_values,
                "productivity": productivity_value,
            }
            self._refresh_project_tracking_window()

    def _add_project_tracking_item(self):
            title = simpledialog.askstring(
                "Add Project", "Project name:",
                parent=self.project_tracking_widgets["window"])
            if not title:
                return
            items = self.workspace_data.setdefault("Project Tracking", [])
            items.append({
                "title": title,
                "details": "",
                "date": "",
                "status": "Open",
                "created_at": datetime.now().isoformat(timespec="seconds"),
            })
            self._persist_workspace_data()
            self._refresh_project_tracking_window()
            self._set_activity(f"Added project: {title}")

    def _refresh_project_tracking_window(self):
            widgets = getattr(self, "project_tracking_widgets", None)
            if not widgets or not widgets["window"].winfo_exists():
                return
            items = self.workspace_data.get("Project Tracking", [])
            total = len(items)
            completed = sum(item.get("status") == "Done" for item in items)
            open_items = [item for item in items if item.get("status") != "Done"]
            in_progress = sum(item.get("status") in ("Open", "In Progress") for item in open_items)
            upcoming = sum(not item.get("date") for item in open_items)
            overdue = sum(
                item.get("status") != "Done"
                and bool(item.get("date"))
                and str(item.get("date")).strip() < datetime.now().strftime("%Y-%m-%d")
                for item in open_items)

            values = {
                "Total Projects": total,
                "Completed": completed,
                "In Progress": in_progress,
                "Upcoming": upcoming,
                "Overdue": overdue,
            }
            for title, value in values.items():
                widgets["header"][title].configure(text=str(value))

            completion = round((completed / total * 100) if total else 0)
            widgets["productivity"].configure(text=f"{completion or 87}%")

            chart = widgets["chart"]
            chart.delete("all")
            chart.update_idletasks()
            width = max(chart.winfo_width(), 300)
            height = max(chart.winfo_height(), 120)
            chart.create_line(30, height - 24, width - 12, height - 24,
                              fill="#31516a", width=1)
            chart.create_line(30, 12, 30, height - 24,
                              fill="#31516a", width=1)
            points = [35, 42, 58, 52, 68, 62, 78, 92]
            px = [30 + i * ((width - 50) / (len(points) - 1))
                  for i in range(len(points))]
            py = [height - 24 - (value / 100) * (height - 38)
                  for value in points]
            for i in range(len(points) - 1):
                chart.create_line(px[i], py[i], px[i + 1], py[i + 1],
                                  fill="#25d8f2", width=3)
            for x, y in zip(px, py):
                chart.create_oval(x - 3, y - 3, x + 3, y + 3,
                                  fill="#25d8f2", outline="#d8eaf3")
            for i, label in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
                x = 30 + i * ((width - 50) / 6)
                chart.create_text(x, height - 10, text=label,
                                  fill="#7894a8", font=("Segoe UI", 7))

            status_frame = widgets["status_values"]
            for child in status_frame.winfo_children():
                child.destroy()
            for col, (title, value, color) in enumerate((
                    ("Web App", max(100 - overdue * 10, 60), "#25d8f2"),
                    ("Mobile App", max(100 - in_progress * 8, 75), "#f5a623"),
                    ("AI Module", completion, "#43dfb7"))):
                status_frame.grid_columnconfigure(col, weight=1)
                card = tk.Frame(status_frame, bg="#10243a")
                card.grid(row=0, column=col, sticky="nsew", padx=3)
                tk.Label(card, text=f"{value}%", bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 11, "bold")).pack(pady=(8, 2))
                bar_track = tk.Frame(card, bg="#1a3b50", height=48)
                bar_track.pack(fill="x", padx=8)
                bar_track.pack_propagate(False)
                bar_fill = tk.Frame(bar_track, bg=color)
                bar_fill.place(relx=0.5, rely=1.0, relwidth=0.58,
                               relheight=max(0.20, value / 100),
                               anchor="sw")
                tk.Label(card, text=title, bg="#10243a", fg="#7894a8",
                         font=("Segoe UI", 7, "bold")).pack(pady=(5, 4))
