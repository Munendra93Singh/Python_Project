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


class PerformanceWindowsMixin:
    def _build_performance_analytics_window(self, window):
            window.configure(bg="#06101c")
            window.title("J.A.R.V.I.S. | Performance Analytics")

            header = tk.Frame(window, bg="#06101c")
            header.pack(fill="x", padx=10, pady=(7, 6))
            header.configure(height=130)
            header.pack_propagate(False)

            title_row = tk.Frame(header, bg="#091827")
            title_row.pack(fill="x", pady=(0, 7))
            icon = tk.Canvas(title_row, width=30, height=34, bg="#091827",
                             highlightthickness=0)
            icon.pack(side="left", padx=(9, 4))
            icon.create_rectangle(3, 20, 8, 30, fill="#25d8f2", outline="")
            icon.create_rectangle(11, 13, 16, 30, fill="#25d8f2", outline="")
            icon.create_rectangle(19, 7, 24, 30, fill="#25d8f2", outline="")
            tk.Label(title_row, text="PERFORMANCE ANALYTICS",
                     bg="#091827", fg="#d8eaf3",
                     font=("Segoe UI", 12, "bold")).pack(side="left", pady=7)
            tk.Label(title_row, text="Track • Analyze • Optimize",
                     bg="#091827", fg="#7894a8",
                     font=("Segoe UI", 7)).pack(side="left", padx=(8, 0), pady=7)
            tk.Label(title_row, text="●  Live Workspace",
                     bg="#091827", fg="#43dfb7",
                     font=("Segoe UI", 7, "bold")).pack(side="right",
                                                         padx=12, pady=7)

            cards = tk.Frame(header, bg="#06101c")
            cards.pack(fill="both", expand=True)
            for index in range(4):
                cards.grid_columnconfigure(index, weight=1)
            card_data = (
                ("↗", "92%", "+7%", "Productivity", "#25d8f2"),
                ("◎", "88%", "+1%", "Focus Rate", "#43dfb7"),
                ("♛", "85%", "+12%", "Task Completion", "#f5c15a"),
                ("ϟ", "90%", "+4%", "Efficiency", "#bd91ff"),
            )
            for index, (icon, value, change, title, color) in enumerate(card_data):
                card = tk.Frame(cards, bg="#10243a",
                                highlightbackground="#1a3b50", highlightthickness=1)
                card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 5, 0))
                badge = tk.Canvas(card, width=52, height=52, bg="#10243a",
                                  highlightthickness=0)
                badge.pack(side="left", padx=(8, 4), pady=8)
                badge.create_oval(5, 5, 47, 47, fill="#16374f",
                                  outline=color, width=2)
                badge.create_text(26, 26, text=icon, fill=color,
                                  font=("Segoe UI Symbol", 16, "bold"))
                labels = tk.Frame(card, bg="#10243a")
                labels.pack(side="left", fill="both", expand=True, padx=(4, 8))
                tk.Label(labels, text=title, bg="#10243a", fg="#7894a8",
                         font=("Segoe UI", 7, "bold"), anchor="w").pack(
                             fill="x", pady=(10, 0))
                value_row = tk.Frame(labels, bg="#0d2234")
                value_row.pack(fill="x", pady=(1, 7))
                tk.Label(value_row, text=value, bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 17, "bold")).pack(side="left")
                tk.Label(value_row, text=f"{change}", bg="#10243a", fg="#43dfb7",
                         font=("Segoe UI", 7, "bold")).pack(side="left", padx=(7, 0),
                                                            pady=(4, 0))
                tk.Frame(card, bg=color, width=2).place(relx=1, rely=.18,
                                                         anchor="ne", height=42)

            body = tk.Frame(window, bg="#06101c")
            body.pack(fill="both", expand=True, padx=10, pady=(0, 8))
            body.grid_columnconfigure(0, weight=12)
            body.grid_columnconfigure(1, weight=7)
            body.grid_columnconfigure(2, weight=7)
            body.grid_rowconfigure(0, weight=1)

            productivity = tk.Frame(body, bg="#0a1a2b",
                                    highlightbackground="#1a3b50", highlightthickness=1)
            productivity.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
            trend_title = tk.Frame(productivity, bg="#0a1a2b")
            trend_title.pack(fill="x", padx=9, pady=(7, 1))
            tk.Label(trend_title, text="▥", bg="#10243a", fg="#25d8f2",
                     font=("Segoe UI", 9, "bold"), width=3).pack(side="left")
            tk.Label(trend_title, text="Monthly Productivity Trend",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 9, "bold")).pack(side="left")
            periods = tk.Frame(trend_title, bg="#0a1a2b")
            periods.pack(side="right")
            for period, active in (("1M", False), ("3M", False), ("6M", True), ("1Y", False)):
                tk.Label(periods, text=period, bg="#25d8f2" if active else "#10243a",
                         fg="#06101c" if active else "#7894a8",
                         font=("Segoe UI", 7, "bold"), padx=6, pady=3).pack(side="left", padx=2)
            trend = tk.Canvas(productivity, bg="#0a1a2b", height=190,
                              highlightthickness=0)
            trend.pack(fill="both", expand=True, padx=8, pady=(2, 8))

            distribution = tk.Frame(body, bg="#0a1a2b",
                                    highlightbackground="#1a3b50", highlightthickness=1)
            distribution.grid(row=0, column=1, sticky="nsew", padx=5)
            dist_title = tk.Frame(distribution, bg="#0a1a2b")
            dist_title.pack(fill="x", padx=9, pady=(7, 1))
            tk.Label(dist_title, text="◷", bg="#10243a", fg="#25d8f2",
                     font=("Segoe UI", 9, "bold"), width=3).pack(side="left")
            tk.Label(dist_title, text="Task Distribution",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 9, "bold")).pack(side="left")
            donut_row = tk.Frame(distribution, bg="#0a1a2b")
            donut_row.pack(fill="both", expand=True, padx=8, pady=(2, 8))
            donut = tk.Canvas(donut_row, bg="#0a1a2b", width=210, height=190,
                              highlightthickness=0)
            donut.pack(side="left", fill="both", expand=True)

            breakdown = tk.Frame(body, bg="#0a1a2b",
                                 highlightbackground="#1a3b50", highlightthickness=1)
            breakdown.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
            task_title = tk.Frame(breakdown, bg="#0a1a2b")
            task_title.pack(fill="x", padx=9, pady=(7, 4))
            tk.Label(task_title, text="▣", bg="#10243a", fg="#25d8f2",
                     font=("Segoe UI", 9, "bold"), width=3).pack(side="left")
            tk.Label(task_title, text="Task Completion",
                     bg="#0a1a2b", fg="#d8eaf3",
                     font=("Segoe UI", 9, "bold")).pack(side="left")

            bar_rows = (
                ("Development", 45, "#25d8f2"),
                ("Deep Work", 38, "#43dfb7"),
                ("Planning", 15, "#f5c15a"),
                ("Meetings", 15, "#bd91ff"),
                ("Others", 5, "#7894a8"),
            )
            bar_body = tk.Frame(breakdown, bg="#0a1a2b")
            bar_body.pack(fill="both", expand=True, padx=10, pady=(0, 8))
            bar_body.grid_columnconfigure(0, weight=1)
            for index, (label, percent, color) in enumerate(bar_rows):
                row = tk.Frame(bar_body, bg="#0a1a2b")
                row.grid(row=index, column=0, sticky="ew", pady=3)
                row.grid_columnconfigure(1, weight=1)
                tk.Label(row, text=label, bg="#0a1a2b", fg="#d8eaf3",
                         font=("Segoe UI", 8, "bold"), width=12,
                         anchor="w").grid(row=0, column=0, sticky="w")
                track = tk.Frame(row, bg="#10243a", height=10)
                track.grid(row=0, column=1, sticky="ew", padx=(8, 8))
                track.pack_propagate(False)
                fill = tk.Frame(track, bg=color)
                fill.place(relx=0, rely=0, relwidth=percent / 50)
                tk.Label(row, text=f"{percent}%", bg="#0a1a2b", fg="#7894a8",
                         font=("Segoe UI", 8, "bold"), width=5,
                         anchor="e").grid(row=0, column=2, sticky="e")

            footer = tk.Frame(window, bg="#06101c")
            footer.pack(fill="x", padx=10, pady=(0, 8))
            footer.grid_columnconfigure(0, weight=3)
            footer.grid_columnconfigure(1, weight=2)
            footer.grid_columnconfigure(2, weight=2)
            footer.grid_columnconfigure(3, weight=1)

            insight = tk.Frame(footer, bg="#10243a",
                               highlightbackground="#1a3b50", highlightthickness=1)
            insight.grid(row=0, column=0, sticky="nsew", padx=(0, 5), ipady=8)
            tk.Label(insight, text="◉", bg="#10243a", fg="#f5c15a",
                     font=("Segoe UI", 16, "bold"), padx=8).pack(side="left")
            insight_text = tk.Frame(insight, bg="#10243a")
            insight_text.pack(side="left", fill="both", expand=True)
            tk.Label(insight_text, text="AI Insight", bg="#10243a", fg="#f5c15a",
                     font=("Segoe UI", 8, "bold"), anchor="w").pack(fill="x")
            tk.Label(insight_text,
                     text="Your productivity is 12% higher than last month.",
                     bg="#10243a", fg="#d8eaf3", font=("Segoe UI", 7),
                     anchor="w").pack(fill="x")

            for column, icon, title, detail in (
                    (1, "◎", "Next Goal", "Achieve 95% Productivity"),
                    (2, "▦", "Target Date", "Dec 31, 2026")):
                strip = tk.Frame(footer, bg="#10243a",
                                 highlightbackground="#1a3b50", highlightthickness=1)
                strip.grid(row=0, column=column, sticky="nsew", padx=5)
                tk.Label(strip, text=icon, bg="#10243a", fg="#25d8f2",
                         font=("Segoe UI", 13, "bold"), padx=8).pack(side="left")
                text = tk.Frame(strip, bg="#10243a")
                text.pack(side="left", fill="both", expand=True, pady=8)
                tk.Label(text, text=title, bg="#10243a", fg="#7894a8",
                         font=("Segoe UI", 7, "bold"), anchor="w").pack(fill="x")
                tk.Label(text, text=detail, bg="#10243a", fg="#d8eaf3",
                         font=("Segoe UI", 7), anchor="w").pack(fill="x")

            report = tk.Button(footer, text="View Detailed Report  →",
                               bg="#087e8b", fg="#d8faff",
                               activebackground="#096b75", activeforeground="white",
                               relief="flat", font=("Segoe UI", 8, "bold"),
                               padx=10, pady=10, cursor="hand2")
            report.grid(row=0, column=3, sticky="nsew", padx=(5, 0))

            window.after_idle(lambda: self._draw_performance_charts(trend, donut))

    def _draw_performance_charts(self, trend, donut):
            trend.update_idletasks()
            width = max(trend.winfo_width(), 300)
            height = max(trend.winfo_height(), 150)
            trend.delete("all")
            left, right, top, bottom = 42, width - 16, 12, height - 24
            days = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
            values = (36, 28, 65, 79, 72, 88, 94)
            for i, label in enumerate(("100%", "80%", "60%", "40%", "20%", "0%")):
                y = top + i * (bottom - top) / 5
                trend.create_text(left - 8, y, text=label, fill="#7894a8",
                                  anchor="e", font=("Segoe UI", 7))
                trend.create_line(left, y, right, y, fill="#10243a", width=1)
            trend.create_line(left, top, left, bottom, fill="#1a3b50")
            points = []
            for i, value in enumerate(values):
                x = left + i * (right - left) / (len(values) - 1)
                y = bottom - value / 100 * (bottom - top)
                points.append((x, y))
                trend.create_text(x, bottom + 10, text=days[i],
                                  fill="#7894a8", font=("Segoe UI", 7))
            trend.create_line(left, bottom, right, bottom, fill="#1a3b50")
            trend.create_polygon(
                [(points[0][0], bottom)] + points + [(points[-1][0], bottom)],
                fill="#12364a", outline="")
            trend.create_line(points, fill="#25d8f2", width=3, smooth=True)
            labels = ("", "", "65%", "79%", "72%", "88%", "94%")
            for i, (x, y) in enumerate(points):
                trend.create_oval(x - 4, y - 4, x + 4, y + 4,
                                  fill="#43eaff", outline="#06101c", width=1)
                if labels[i]:
                    trend.create_text(x, y - 13, text=labels[i], fill="#d8eaf3",
                                      font=("Segoe UI", 7, "bold"))

            donut.update_idletasks()
            w = max(donut.winfo_width(), 210)
            h = max(donut.winfo_height(), 190)
            cx, cy = w * 0.38, h * 0.50
            radius = min(w * 0.27, h * 0.34)
            donut.delete("all")
            donut.create_oval(cx - radius, cy - radius,
                              cx + radius, cy + radius,
                              outline="#10243a", width=18)
            segments = (
                ("Development", 45, "#25d8f2"),
                ("Testing", 15, "#43dfb7"),
                ("Planning", 15, "#f5c15a"),
                ("Meetings", 15, "#bd91ff"),
                ("Others", 5, "#7894a8"),
            )
            start = 90
            for label, percent, color in segments:
                extent = -percent * 3.6
                donut.create_arc(cx - radius, cy - radius,
                                 cx + radius, cy + radius,
                                 start=start, extent=extent,
                                 style="arc", outline=color, width=18)
                start += extent
            donut.create_text(cx, cy - 2, text="85%", fill="#d8eaf3",
                              font=("Segoe UI", 20, "bold"))
            donut.create_text(cx, cy + 20, text="UTILIZED", fill="#7894a8",
                              font=("Segoe UI", 6, "bold"))
            legend_x = cx + radius + 18
            legend_y = cy - 52
            for label, percent, color in segments:
                donut.create_oval(legend_x - 8, legend_y - 3,
                                  legend_x - 2, legend_y + 3,
                                  fill=color, outline="")
                donut.create_text(legend_x + 50, legend_y,
                                  text=f"{label}  {percent}%",
                                  fill="#d8eaf3", anchor="e",
                                  font=("Segoe UI", 7, "bold"))
                legend_y += 28
