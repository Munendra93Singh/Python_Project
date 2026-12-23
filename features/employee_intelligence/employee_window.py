"""Dark Jarvis UI for employee profiles, attendance, shifts, and face consent."""

import queue
import threading
import time
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, simpledialog, ttk

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageTk

from components.theme.ui_theme import (
    AMBER, BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, TEXT,
)
from .face_attendance import EmployeeFaceService
from .models import EMPLOYEE_STATUSES, EmployeeIntelligenceError
from .photo_store import EmployeePhotoStore
from .repository import JsonEmployeeRepository
from .service import EmployeeService, local_data_root


class EmployeeIntelligenceMixin:
    """Adds an employee-intelligence entry point to the existing Jarvis window."""

    def _get_employee_service(self):
        service = getattr(self, "employee_service", None)
        if service is not None:
            return service
        data_root = local_data_root()
        service = EmployeeService(
            JsonEmployeeRepository(data_root / "employee_intelligence.json"),
            face_service=EmployeeFaceService(data_root / "employee_faces"),
        )
        service.seed_from_existing(getattr(self, "agent_people", []))
        self.employee_service = service
        return service

    def _open_employee_intelligence(self):
        window = getattr(self, "employee_intelligence_window", None)
        if window and window.winfo_exists():
            window.lift()
            window.focus_force()
            return
        face_view = getattr(self, "face_recognition_view", None)
        if face_view and face_view.running:
            face_view.stop()

        try:
            data_root = local_data_root()
            service = self._get_employee_service()
            photo_store = EmployeePhotoStore(data_root / "employee_photos.json")
        except (EmployeeIntelligenceError, OSError, ValueError) as exc:
            messagebox.showerror("Employee Intelligence", str(exc), parent=self.root)
            return

        camera_was_running = bool(
            self.camera_process and self.camera_process.poll() is None)
        self._stop_embedded_camera()

        def resume_embedded_camera(camera_released):
            self._employee_intelligence_closed(
                camera_was_running and camera_released)

        handle = self.window_manager.open(
            "Employee Management", title="J.A.R.V.I.S. | Employee Intelligence",
            width=1000, height=700, min_width=680, min_height=460)
        try:
            self.employee_intelligence_view = EmployeeIntelligenceWindow(
                handle.content,
                service,
                on_close=resume_embedded_camera,
                window_handle=handle,
                photo_store=photo_store,
            )
            self.employee_intelligence_window = handle
            handle.on_close = self.employee_intelligence_view.close
        except (OSError, ValueError, tk.TclError) as exc:
            self.window_manager.close(handle)
            self.employee_intelligence_window = None
            self.employee_intelligence_view = None
            if camera_was_running and not getattr(self, "closed", False):
                self._start_embedded_camera()
            messagebox.showerror("Employee Intelligence", str(exc), parent=self.root)

    def _employee_intelligence_closed(self, resume_camera):
        self.employee_intelligence_window = None
        self.employee_intelligence_view = None
        if resume_camera and not getattr(self, "closed", False):
            self._start_embedded_camera()


class EmployeeIntelligenceWindow:
    """An embedded employee view; camera frames and face samples stay in memory."""

    def __init__(self, parent, service, on_close=None, window_handle=None,
                 photo_store=None):
        self.root = parent.winfo_toplevel()
        self.service = service
        self.photo_store = photo_store or EmployeePhotoStore(
            local_data_root() / "employee_photos.json")
        self.on_close = on_close
        self.window_handle = window_handle
        self.window = parent
        self.window.configure(bg=BG)
        self._root_destroy_binding = self.root.bind(
            "<Destroy>", self._on_parent_destroy, add="+")

        self.employees = ()
        self.selected_employee_id = None
        self.current_image = None
        self.profile_photo_image = None
        self.employee_list_images = {}
        self.photo_load_errors = {}
        self.camera_queue = queue.Queue(maxsize=1)
        self.camera_stop_event = None
        self.camera_thread = None
        self.camera_poll_id = None
        self.camera_mode = None
        self.camera_employee_id = None
        self.face_samples = []
        self.face_match_count = 0
        self.last_sample_time = 0
        self.last_match_time = 0
        self._closed = False

        self._build()
        self._refresh_all()
        self._select_first_employee()

    def _build(self):
        self.window.grid_columnconfigure(0, weight=1)
        self.window.grid_rowconfigure(2, weight=1)

        header = tk.Frame(self.window, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 8))
        tk.Label(header, text="EMPLOYEE MANAGEMENT", bg=BG, fg=CYAN,
                 font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(header, text="Select a person to view their details",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(
                     side="left", padx=16, pady=(6, 0))
        tk.Button(header, text="CLOSE", command=self.close,
                  bg=PANEL2, fg=TEXT, activebackground="#16374a",
                  activeforeground=CYAN, relief="flat", padx=12, pady=6,
                  font=("Segoe UI", 8, "bold"), cursor="hand2").pack(side="right")

        self.summary = tk.Frame(self.window, bg=BG)
        self.summary.grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 10))
        self.summary_values = {}
        for index, (key, title, color) in enumerate((
                ("employees", "EMPLOYEES", CYAN),
                ("working", "CHECKED IN", GREEN),
                ("break", "ON BREAK", AMBER),
                ("meetings", "IN MEETING", CYAN))):
            card = tk.Frame(self.summary, bg=PANEL, highlightbackground=EDGE,
                            highlightthickness=1)
            card.grid(row=0, column=index, sticky="ew", padx=4)
            self.summary.grid_columnconfigure(index, weight=1)
            tk.Label(card, text=title, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12, pady=(9, 2))
            value = tk.Label(card, text="0", bg=PANEL, fg=color,
                             font=("Segoe UI", 18, "bold"))
            value.pack(anchor="w", padx=12, pady=(0, 8))
            self.summary_values[key] = value

        content = tk.Frame(self.window, bg=BG)
        content.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
        content.grid_columnconfigure(0, weight=2, minsize=300)
        content.grid_columnconfigure(1, weight=3, minsize=420)
        content.grid_rowconfigure(0, weight=1)

        directory = tk.Frame(content, bg=PANEL, highlightbackground=EDGE,
                             highlightthickness=1)
        directory.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        directory.grid_rowconfigure(2, weight=1)
        directory.grid_columnconfigure(0, weight=1)
        tk.Label(directory, text="EMPLOYEE LIST", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).grid(
                     row=0, column=0, sticky="w", padx=12, pady=(12, 6))
        self.employee_search_var = tk.StringVar()
        search = ttk.Entry(
            directory, textvariable=self.employee_search_var,
            font=("Segoe UI", 9))
        search.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))
        search.bind("<KeyRelease>", self._refresh_employee_list)

        list_frame = tk.Frame(directory, bg=PANEL)
        list_frame.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))
        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)
        style = ttk.Style(self.window)
        style.configure(
            "EmployeeList.Treeview", background=PANEL2, fieldbackground=PANEL2,
            foreground=TEXT, rowheight=44, font=("Segoe UI", 9))
        style.configure(
            "EmployeeList.Treeview.Heading", background=PANEL,
            foreground=CYAN, font=("Segoe UI", 8, "bold"))
        style.map(
            "EmployeeList.Treeview",
            background=[("selected", "#0b5269")],
            foreground=[("selected", "white")])
        self.employee_list = ttk.Treeview(
            list_frame, columns=("name", "employee_id", "status"),
            show="tree headings", selectmode="browse",
            style="EmployeeList.Treeview")
        self.employee_list.heading("#0", text="PHOTO")
        self.employee_list.column("#0", width=58, minwidth=52, stretch=False,
                                  anchor="center")
        for column, heading, width in (
                ("name", "NAME", 150), ("employee_id", "ID", 86),
                ("status", "STATUS", 86)):
            self.employee_list.heading(column, text=heading)
            self.employee_list.column(
                column, width=width, minwidth=62, anchor="w",
                stretch=column == "name")
        self.employee_list.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.employee_list.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.employee_list.configure(yscrollcommand=scrollbar.set)
        self.employee_list.bind("<<TreeviewSelect>>", self._on_employee_selected)
        self.add_employee_button = self._button(
            directory, "ADD EMPLOYEE", self._add_employee)
        self.add_employee_button.grid(
            row=3, column=0, sticky="ew", padx=10, pady=(0, 10))

        details = tk.Frame(content, bg=BG)
        details.grid(row=0, column=1, sticky="nsew")
        details.grid_columnconfigure(0, weight=1)
        details.grid_rowconfigure(0, weight=1)
        self.details_tabs = ttk.Notebook(details)
        self.details_tabs.grid(row=0, column=0, sticky="nsew")
        self.profile_tab = tk.Frame(self.details_tabs, bg=BG)
        self.attendance_tab = tk.Frame(self.details_tabs, bg=BG)
        self.face_tab = tk.Frame(self.details_tabs, bg=BG)
        self.details_tabs.add(self.profile_tab, text="Profile")
        self.details_tabs.add(self.attendance_tab, text="Attendance")
        self.details_tabs.add(self.face_tab, text="Face ID")
        for tab in (self.profile_tab, self.attendance_tab, self.face_tab):
            tab.grid_columnconfigure(0, weight=1)
        self.attendance_tab.grid_rowconfigure(2, weight=1)
        self.face_tab.grid_rowconfigure(0, weight=1)
        self._build_profile(self.profile_tab)
        self._build_attendance_actions(self.attendance_tab)
        self._build_attendance_summary(self.attendance_tab)
        self._build_history(self.attendance_tab)
        self._build_face_panel(self.face_tab)

    @staticmethod
    def _button(parent, text, command, primary=False):
        return tk.Button(
            parent, text=text, command=command,
            bg="#0b3449" if primary else PANEL2,
            fg=CYAN if primary else TEXT,
            activebackground="#16475d", activeforeground="white",
            relief="flat", padx=9, pady=7, font=("Segoe UI", 8, "bold"),
            cursor="hand2")

    def _build_profile(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                         highlightthickness=1)
        panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(panel, text="EMPLOYEE DETAILS", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(
                     anchor="w", padx=14, pady=(12, 8))
        body = tk.Frame(panel, bg=PANEL)
        body.pack(fill="x", padx=14, pady=(0, 12))
        photo_panel = tk.Frame(body, bg=PANEL)
        photo_panel.pack(side="left", anchor="n", padx=(0, 16))
        self.profile_photo_label = tk.Label(
            photo_panel, bg="#071624", highlightbackground=EDGE,
            highlightthickness=1)
        self.profile_photo_label.pack()
        self.profile_photo_image = self._make_placeholder_photo("?", (112, 112))
        self.profile_photo_label.configure(image=self.profile_photo_image)
        self.photo_status = tk.Label(
            photo_panel, text="No employee photo added", bg=PANEL, fg=MUTED,
            wraplength=112, justify="center", font=("Segoe UI", 7))
        self.photo_status.pack(pady=(5, 0))

        identity = tk.Frame(body, bg=PANEL)
        identity.pack(side="left", fill="both", expand=True)
        titlebar = tk.Frame(identity, bg=PANEL)
        titlebar.pack(fill="x")
        self.profile_status = tk.Label(
            titlebar, text="OFFLINE", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 8, "bold"))
        self.profile_status.pack(side="right")
        self.profile_name = tk.Label(
            identity, text="Select an employee", bg=PANEL, fg=CYAN,
            font=("Segoe UI", 17, "bold"))
        self.profile_name.pack(anchor="w", pady=(8, 3))
        self.profile_details = tk.Label(
            identity, text="", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 9), justify="left")
        self.profile_details.pack(anchor="w", pady=(0, 12))
        photo_controls = tk.Frame(identity, bg=PANEL)
        photo_controls.pack(anchor="w", fill="x")
        self._button(
            photo_controls, "ADD / CHANGE PHOTO",
            self._select_employee_photo, primary=True).pack(
                side="left", padx=(0, 6))
        self.remove_photo_button = self._button(
            photo_controls, "REMOVE PHOTO", self._remove_employee_photo)
        self.remove_photo_button.pack(side="left", padx=(0, 6))
        self._button(identity, "EDIT EMPLOYEE DETAILS", self._edit_employee).pack(
            anchor="w", pady=(8, 0))

        shift_panel = tk.Frame(
            parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        shift_panel.grid(row=1, column=0, sticky="ew")
        tk.Label(shift_panel, text="SHIFT", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor="w", padx=14, pady=(10, 5))
        controls = tk.Frame(shift_panel, bg=PANEL)
        controls.pack(fill="x", padx=10, pady=(0, 10))
        self.shift_choice = tk.StringVar()
        self.shift_select = ttk.Combobox(
            controls, textvariable=self.shift_choice, state="readonly",
            width=24, font=("Segoe UI", 9))
        self.shift_select.pack(side="left", padx=(0, 6), ipady=4)
        self._button(controls, "ASSIGN SHIFT", self._assign_shift).pack(
            side="left", padx=3)
        self._button(controls, "NEW SHIFT", self._create_shift).pack(
            side="left", padx=3)

    def _build_attendance_actions(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                         highlightthickness=1)
        panel.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(panel, text="ATTENDANCE", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(12, 8))
        controls = tk.Frame(panel, bg=PANEL)
        controls.pack(fill="x", padx=10, pady=(0, 10))
        self._button(controls, "CHECK IN", self._check_in, primary=True).pack(
            side="left", padx=4)
        self._button(controls, "CHECK OUT", self._check_out).pack(
            side="left", padx=4)
        self.status_choice = tk.StringVar(value="Active")
        self.status_select = ttk.Combobox(
            controls, textvariable=self.status_choice,
            values=EMPLOYEE_STATUSES, state="readonly", width=12,
            font=("Segoe UI", 8))
        self.status_select.pack(side="left", padx=(14, 4), ipady=3)
        self._button(controls, "UPDATE STATUS", self._change_status).pack(
            side="left", padx=4)

    def _build_attendance_summary(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                         highlightthickness=1)
        panel.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        tk.Label(panel, text="EMPLOYEE / 9-HOUR ATTENDANCE TIMELINE",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(
                     anchor="w", padx=12, pady=(9, 5))
        grid = tk.Frame(panel, bg=PANEL)
        grid.pack(fill="x", padx=7, pady=(0, 7))
        self.attendance_summary_values = {}
        fields = (
            ("employee_id", "EMPLOYEE ID"),
            ("name", "NAME"),
            ("department", "DEPARTMENT"),
            ("team_name", "TEAM"),
            ("start", "START TIME"),
            ("expected_end", "EXPECTED END (+9H)"),
            ("check_out", "ACTUAL CHECK-OUT"),
        )
        for index, (key, title) in enumerate(fields):
            card = tk.Frame(grid, bg=PANEL2)
            card.grid(
                row=index // 4, column=index % 4, sticky="nsew",
                padx=3, pady=3)
            grid.grid_columnconfigure(index % 4, weight=1)
            tk.Label(card, text=title, bg=PANEL2, fg=MUTED,
                     font=("Segoe UI", 7, "bold")).pack(
                         anchor="w", padx=7, pady=(5, 1))
            value = tk.Label(
                card, text="—", bg=PANEL2, fg=CYAN, anchor="w",
                justify="left", wraplength=125, font=("Segoe UI", 8, "bold"))
            value.pack(fill="x", padx=7, pady=(0, 5))
            self.attendance_summary_values[key] = value

    def _build_face_panel(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                         highlightthickness=1)
        panel.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        titlebar = tk.Frame(panel, bg=PANEL)
        titlebar.pack(fill="x", padx=12, pady=(9, 4))
        tk.Label(titlebar, text="EMPLOYEE FACE ID",
                 bg=PANEL, fg=TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        self.face_state = tk.Label(titlebar, text="SELECT EMPLOYEE", bg=PANEL,
                                   fg=AMBER, font=("Segoe UI", 8, "bold"))
        self.face_state.pack(side="right")
        controls = tk.Frame(panel, bg=PANEL)
        controls.pack(fill="x", padx=8, pady=(0, 5))
        self.face_action_button = self._button(
            controls, "RECORD CONSENT", self._enroll_face, primary=True)
        self.face_action_button.pack(side="left", padx=4)
        self.revoke_face_button = self._button(
            controls, "REMOVE FACE ID", self._revoke_face_consent)
        self.revoke_face_button.pack(side="left", padx=4)
        self.camera_stop_button = self._button(
            controls, "STOP CAMERA", self._cancel_camera_action)
        self.camera_stop_button.pack(side="right", padx=4)
        self.camera_stop_button.pack_forget()
        tk.Label(
            panel,
            text="1. Record consent.  2. Start enrollment.  Raw photos are not saved.",
            bg=PANEL, fg=MUTED, anchor="w", wraplength=520,
            font=("Segoe UI", 8)).pack(fill="x", padx=12, pady=(0, 6))
        self.camera_status = tk.Label(
            panel, text="Camera is off. Choose an employee to begin.",
            bg=PANEL, fg=MUTED, anchor="w", wraplength=520,
            font=("Segoe UI", 8))
        self.camera_status.pack(fill="x", padx=12, pady=(0, 8))
        self.camera_preview = tk.Label(
            panel, text="Camera preview will appear here.",
            bg="#020912", fg=MUTED, anchor="center", justify="center",
            wraplength=520, font=("Segoe UI", 10, "bold"))
        self.camera_preview.pack(
            fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_history(self, parent):
        panel = tk.Frame(parent, bg=PANEL, highlightbackground=EDGE,
                         highlightthickness=1)
        panel.grid(row=2, column=0, sticky="nsew")
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)
        tk.Label(panel, text="ATTENDANCE HISTORY", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 9, "bold")).grid(
                     row=0, column=0, sticky="w", padx=12, pady=(10, 5))
        table_frame = tk.Frame(panel, bg=PANEL)
        table_frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        columns = ("date", "start", "expected_end", "check_out", "method")
        self.history_table = ttk.Treeview(
            table_frame, columns=columns, show="headings", height=5,
            style="Employee.Treeview")
        style = ttk.Style(self.window)
        style.configure(
            "Employee.Treeview", background=PANEL2, fieldbackground=PANEL2,
            foreground=TEXT, rowheight=24)
        style.configure(
            "Employee.Treeview.Heading", background=PANEL, foreground=CYAN,
            font=("Segoe UI", 8, "bold"))
        for column, heading, width in (
                ("date", "DATE", 95), ("start", "START", 110),
                ("expected_end", "EXPECTED END (+9H)", 145),
                ("check_out", "ACTUAL CHECK-OUT", 160),
                ("method", "VERIFIED BY", 125)):
            self.history_table.heading(column, text=heading)
            self.history_table.column(column, width=width, anchor="w")
        self.history_table.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.history_table.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.history_table.xview)
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        self.history_table.configure(
            yscrollcommand=scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set)

    def _refresh_all(self):
        self.employees = self.service.list_employees()
        self._refresh_employee_list()
        self._refresh_summary()
        self._refresh_shift_choices()
        self._refresh_selected_employee()

    def _refresh_employee_list(self, _event=None):
        children = self.employee_list.get_children()
        if children:
            self.employee_list.delete(*children)
        self.employee_list_images.clear()
        query = self.employee_search_var.get().strip().casefold()
        for employee in self.employees:
            search_text = f"{employee.name} {employee.employee_id}".casefold()
            if query and query not in search_text:
                continue
            image = self._employee_photo_image(employee, (36, 36))
            self.employee_list_images[employee.employee_id] = image
            self.employee_list.insert(
                "", "end", iid=employee.employee_id, image=image,
                values=(employee.name, employee.employee_id, employee.status))
        if self.selected_employee_id in self.employee_list.get_children():
            self.employee_list.selection_set(self.selected_employee_id)
            self.employee_list.focus(self.selected_employee_id)

    def _employee_photo_image(self, employee, size):
        photo_path = self.photo_store.get_path(employee.employee_id)
        if photo_path:
            if photo_path.is_file():
                try:
                    with Image.open(photo_path) as source:
                        image = ImageOps.fit(
                            source.convert("RGB"), size,
                            method=Image.Resampling.LANCZOS)
                    draw = ImageDraw.Draw(image)
                    draw.rectangle(
                        (0, 0, size[0] - 1, size[1] - 1),
                        outline=CYAN, width=max(1, size[0] // 36))
                    self.photo_load_errors.pop(employee.employee_id, None)
                    return ImageTk.PhotoImage(image)
                except (OSError, ValueError) as exc:
                    self.photo_load_errors[employee.employee_id] = str(exc)
            else:
                self.photo_load_errors[employee.employee_id] = "Photo file not found."
        else:
            self.photo_load_errors.pop(employee.employee_id, None)
        return self._make_placeholder_photo(
            self._employee_initials(employee.name), size)

    @staticmethod
    def _employee_initials(name):
        words = [word for word in name.split() if word]
        return "".join(word[0].upper() for word in words[:2]) or "?"

    @staticmethod
    def _make_placeholder_photo(initials, size):
        width, height = size
        image = Image.new("RGB", size, "#071624")
        draw = ImageDraw.Draw(image)
        inset = max(2, width // 18)
        draw.ellipse(
            (inset, inset, width - inset - 1, height - inset - 1),
            fill="#0b3449", outline=CYAN, width=max(1, width // 36))
        try:
            font = ImageFont.truetype("arial.ttf", max(10, width // 3))
        except OSError:
            font = ImageFont.load_default()
        bounds = draw.textbbox((0, 0), initials, font=font)
        text_width = bounds[2] - bounds[0]
        text_height = bounds[3] - bounds[1]
        draw.text(
            ((width - text_width) / 2, (height - text_height) / 2 - bounds[1]),
            initials, fill=CYAN, font=font)
        return ImageTk.PhotoImage(image)

    def _refresh_summary(self):
        counts = {
            "employees": len(self.employees),
            "working": sum(employee.status == "Active"
                           for employee in self.employees),
            "break": sum(employee.status == "Break"
                         for employee in self.employees),
            "meetings": sum(employee.status == "Meeting"
                            for employee in self.employees),
        }
        for key, value in counts.items():
            self.summary_values[key].configure(text=str(value))

    def _refresh_shift_choices(self):
        self.shifts = self.service.list_shifts()
        self.shift_select["values"] = [
            f"{shift.name} ({shift.start_time}-{shift.end_time})"
            for shift in self.shifts]
        employee = self._selected_employee()
        if employee and employee.shift_id:
            shift = next((item for item in self.shifts
                          if item.shift_id == employee.shift_id), None)
            if shift:
                self.shift_choice.set(
                    f"{shift.name} ({shift.start_time}-{shift.end_time})")
                return
        self.shift_choice.set("")

    def _refresh_selected_employee(self):
        employee = self._selected_employee()
        for item in self.history_table.get_children():
            self.history_table.delete(item)
        if not employee:
            self.profile_name.configure(text="Select an employee")
            self.profile_details.configure(text="")
            self.profile_status.configure(text="OFFLINE", fg=MUTED)
            self._update_face_controls()
            self.profile_photo_image = self._make_placeholder_photo("?", (112, 112))
            self.profile_photo_label.configure(image=self.profile_photo_image)
            self.photo_status.configure(text="No employee photo added", fg=MUTED)
            self.remove_photo_button.configure(state="disabled")
            self._update_attendance_summary(None, None, False)
            return
        self.profile_name.configure(text=employee.name)
        self.profile_details.configure(
            text=(f"{employee.employee_id}   /   {employee.department}   /   "
                  f"{employee.team_name or 'Team not set'}   /   {employee.role}"))
        self.profile_photo_image = self._employee_photo_image(employee, (112, 112))
        self.profile_photo_label.configure(image=self.profile_photo_image)
        photo_path = self.photo_store.get_path(employee.employee_id)
        photo_error = self.photo_load_errors.get(employee.employee_id)
        if photo_error:
            self.photo_status.configure(
                text=f"Photo unavailable: {photo_error}", fg=RED)
        elif photo_path:
            self.photo_status.configure(
                text=f"Photo: {photo_path.name}", fg=GREEN)
        else:
            self.photo_status.configure(
                text="No photo added; initials shown", fg=MUTED)
        self.remove_photo_button.configure(
            state="normal" if photo_path else "disabled")
        status_colors = {
            "Active": GREEN, "Break": AMBER, "Meeting": CYAN, "Offline": MUTED,
        }
        self.profile_status.configure(
            text=employee.status.upper(), fg=status_colors[employee.status])
        self._update_face_controls()
        history = self.service.attendance_history(employee.employee_id)
        open_record = self.service.current_attendance(employee.employee_id)
        self._update_attendance_summary(
            employee, open_record or (history[0] if history else None),
            bool(open_record))
        for record in history:
            method = f"IN: {record.verification_method.upper()}"
            if record.check_out_method:
                method += f" / OUT: {record.check_out_method.upper()}"
            start = self._parse_attendance_timestamp(record.check_in_at)
            expected_end = (
                (start + timedelta(hours=9)).strftime("%I:%M %p")
                if start else "Invalid time")
            self.history_table.insert(
                "", "end",
                values=(
                    record.attendance_date,
                    start.strftime("%I:%M %p") if start else "Invalid time",
                    expected_end,
                    self._format_attendance_timestamp(record.check_out_at)
                    if record.check_out_at else "OPEN — checkout required",
                    method))

    @staticmethod
    def _parse_attendance_timestamp(value):
        try:
            return datetime.fromisoformat(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _format_attendance_timestamp(cls, value):
        parsed = cls._parse_attendance_timestamp(value)
        return parsed.strftime("%I:%M %p") if parsed else "Invalid time"

    def _update_attendance_summary(self, employee, record, is_open):
        values = {
            "employee_id": employee.employee_id if employee else "—",
            "name": employee.name if employee else "—",
            "department": employee.department if employee else "—",
            "team_name": (
                (employee.team_name or "Not set") if employee else "—"),
            "start": "—",
            "expected_end": "—",
            "check_out": "—",
        }
        if record:
            start = self._parse_attendance_timestamp(record.check_in_at)
            if start:
                values["start"] = start.strftime("%Y-%m-%d %I:%M %p")
                values["expected_end"] = (
                    start + timedelta(hours=9)).strftime("%Y-%m-%d %I:%M %p")
            else:
                values["start"] = "Invalid time"
                values["expected_end"] = "Invalid time"
            values["check_out"] = (
                "OPEN — checkout required" if is_open
                else self._format_attendance_timestamp(record.check_out_at)
                if record.check_out_at else "—")
        for key, value in values.items():
            self.attendance_summary_values[key].configure(text=value)

    def _update_face_controls(self):
        employee = self._selected_employee()
        if not employee:
            self.face_state.configure(text="SELECT EMPLOYEE", fg=MUTED)
            self.face_action_button.configure(
                text="SELECT EMPLOYEE", state="disabled")
            self.revoke_face_button.configure(state="disabled")
            self.camera_stop_button.pack_forget()
            return

        enrolled = self.service.has_face_profile(employee.employee_id)
        consented = bool(employee.face_consent_at)
        if enrolled:
            self.face_state.configure(text="FACE ID READY", fg=GREEN)
            action_text = "REPLACE FACE ID"
        elif consented:
            self.face_state.configure(text="CONSENT RECORDED", fg=AMBER)
            action_text = "START ENROLLMENT"
        else:
            self.face_state.configure(text="CONSENT REQUIRED", fg=AMBER)
            action_text = "RECORD CONSENT"

        camera_active = self.camera_mode is not None
        if camera_active:
            action_text = (
                "ENROLLING..." if self.camera_mode == "enroll"
                else "CAMERA ACTIVE")
            self.camera_stop_button.pack(side="right", padx=4)
        else:
            self.camera_stop_button.pack_forget()
        self.face_action_button.configure(
            text=action_text,
            state="disabled" if camera_active else "normal")
        self.revoke_face_button.configure(
            state="normal" if consented and not camera_active else "disabled")

    def _selected_employee(self):
        if not self.selected_employee_id:
            return None
        return next((employee for employee in self.employees
                     if employee.employee_id == self.selected_employee_id), None)

    def _select_first_employee(self):
        visible_employees = self.employee_list.get_children()
        if visible_employees:
            self.employee_list.selection_set(visible_employees[0])
            self.employee_list.focus(visible_employees[0])
            self._on_employee_selected()

    def _on_employee_selected(self, _event=None):
        selection = self.employee_list.selection()
        if not selection:
            return
        self.selected_employee_id = selection[0]
        self._refresh_selected_employee()
        self._refresh_shift_choices()

    def _select_employee_photo(self):
        employee = self._selected_employee()
        if not employee:
            messagebox.showinfo(
                "Employee photo", "Select an employee first.", parent=self.window)
            return
        selected_path = filedialog.askopenfilename(
            parent=self.window,
            title=f"Choose a photo for {employee.name}",
            filetypes=(
                ("Image files", "*.png *.jpg *.jpeg *.bmp *.webp"),
                ("All files", "*.*"),
            ))
        if not selected_path:
            return
        try:
            self.photo_store.set_path(employee.employee_id, selected_path)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Employee photo", str(exc), parent=self.window)
            return
        self._refresh_employee_list()
        self._refresh_selected_employee()

    def _remove_employee_photo(self):
        employee = self._selected_employee()
        if not employee or not self.photo_store.get_path(employee.employee_id):
            return
        approved = messagebox.askyesno(
            "Remove employee photo",
            f"Remove {employee.name}'s photo from this employee list? "
            "The original image file will not be deleted.",
            parent=self.window)
        if not approved:
            return
        try:
            self.photo_store.remove(employee.employee_id)
        except OSError as exc:
            messagebox.showerror("Employee photo", str(exc), parent=self.window)
            return
        self._refresh_employee_list()
        self._refresh_selected_employee()

    def _add_employee(self):
        self._employee_form()

    def _edit_employee(self):
        employee = self._selected_employee()
        if employee:
            self._employee_form(employee)

    def _employee_form(self, employee=None):
        title = "Edit Employee" if employee else "Add Employee"
        existing = self.window_handle.manager.windows.get("Employee Form")
        if existing and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            return
        form_handle = self.window_handle.manager.open(
            "Employee Form", title=title, width=480, height=340,
            min_width=420, min_height=300)
        form = form_handle.content
        form.configure(bg=PANEL)
        fields = {}
        for row, (label, key, initial) in enumerate((
                ("Name", "name", employee.name if employee else ""),
                ("Department", "department", employee.department if employee else ""),
                ("Team name", "team_name",
                 employee.team_name if employee else ""),
                ("Role", "role", employee.role if employee else "Employee"))):
            tk.Label(form, text=label, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 9)).grid(
                         row=row, column=0, sticky="w", padx=12, pady=7)
            entry = tk.Entry(form, bg=PANEL2, fg=TEXT, insertbackground=CYAN,
                             relief="flat", width=32, font=("Segoe UI", 9))
            entry.insert(0, initial)
            entry.grid(row=row, column=1, padx=12, pady=7, ipady=5)
            fields[key] = entry

        def save():
            try:
                values = {key: entry.get() for key, entry in fields.items()}
                if employee:
                    self.service.update_employee(
                        employee.employee_id, **values)
                else:
                    created = self.service.create_employee(**values)
                    self.selected_employee_id = created.employee_id
                self._refresh_all()
                self.window_handle.manager.close(form_handle)
            except EmployeeIntelligenceError as exc:
                messagebox.showerror("Employee details", str(exc), parent=form)

        self._button(form, "SAVE", save, primary=True).grid(
            row=4, column=0, columnspan=2, padx=12, pady=(5, 12), sticky="ew")
        form.bind("<Return>", lambda _event: save())
        fields["name"].focus_set()

    def _create_shift(self):
        if not self._selected_employee():
            messagebox.showinfo("Shift", "Select an employee first.", parent=self.window)
            return
        existing = self.window_handle.manager.windows.get("Shift Form")
        if existing and existing.winfo_exists():
            existing.deiconify()
            existing.lift()
            return
        form_handle = self.window_handle.manager.open(
            "Shift Form", title="Create Shift", width=460, height=360,
            min_width=400, min_height=300)
        form = form_handle.content
        form.configure(bg=PANEL)
        fields = {}
        for row, (label, key, value) in enumerate((
                ("Name", "name", "Day shift"),
                ("Start time (HH:MM)", "start", "09:00"),
                ("End time (HH:MM)", "end", "17:00"))):
            tk.Label(form, text=label, bg=PANEL, fg=TEXT).grid(
                row=row, column=0, sticky="w", padx=12, pady=6)
            entry = tk.Entry(form, bg=PANEL2, fg=TEXT, insertbackground=CYAN,
                             relief="flat", width=22)
            entry.insert(0, value)
            entry.grid(row=row, column=1, padx=12, pady=6, ipady=4)
            fields[key] = entry
        tk.Label(form, text="Weekdays (Mon,Tue,Wed,Thu,Fri)",
                 bg=PANEL, fg=TEXT).grid(
                     row=3, column=0, sticky="w", padx=12, pady=6)
        days = tk.Entry(form, bg=PANEL2, fg=TEXT, insertbackground=CYAN,
                        relief="flat", width=22)
        days.insert(0, "Mon,Tue,Wed,Thu,Fri")
        days.grid(row=3, column=1, padx=12, pady=6, ipady=4)
        day_numbers = {
            "mon": 0, "tue": 1, "wed": 2, "thu": 3,
            "fri": 4, "sat": 5, "sun": 6,
        }

        def save():
            try:
                weekdays = tuple(
                    day_numbers[day.strip().lower()[:3]]
                    for day in days.get().split(",") if day.strip())
                self.service.create_shift(
                    fields["name"].get(), fields["start"].get(),
                    fields["end"].get(), weekdays)
                self._refresh_all()
                self.window_handle.manager.close(form_handle)
            except (EmployeeIntelligenceError, KeyError) as exc:
                messagebox.showerror(
                    "Shift details", f"Enter valid days and shift details. {exc}",
                    parent=form)

        self._button(form, "CREATE SHIFT", save, primary=True).grid(
            row=4, column=0, columnspan=2, padx=12, pady=(5, 12), sticky="ew")

    def _assign_shift(self):
        employee = self._selected_employee()
        selection = self.shift_select.current()
        if not employee:
            return
        if selection < 0:
            messagebox.showinfo("Shift", "Create or select a shift first.",
                                parent=self.window)
            return
        try:
            self.service.assign_shift(employee.employee_id,
                                      self.shifts[selection].shift_id)
            self._refresh_all()
        except EmployeeIntelligenceError as exc:
            messagebox.showerror("Shift assignment", str(exc), parent=self.window)

    def _change_status(self):
        employee = self._selected_employee()
        if not employee:
            return
        reason = simpledialog.askstring(
            "Status change", "Enter the reason for this status change:",
            initialvalue="Updated by administrator", parent=self.window)
        if reason is None:
            return
        try:
            self.service.change_status(
                employee.employee_id, self.status_choice.get(), reason)
            self._refresh_all()
        except EmployeeIntelligenceError as exc:
            messagebox.showerror("Status change", str(exc), parent=self.window)

    def _manual_reason(self, action):
        return simpledialog.askstring(
            f"Manual {action}", "Enter an auditable reason for this manual "
            "attendance action:", parent=self.window)

    def _record_manual_attendance(self, mode, employee_id):
        reason = self._manual_reason(mode.replace("_", " "))
        if reason is None:
            return
        try:
            if mode == "check_in":
                self.service.check_in(employee_id, manual_reason=reason)
            else:
                self.service.check_out(employee_id, manual_reason=reason)
            self._refresh_all()
        except EmployeeIntelligenceError as exc:
            messagebox.showerror("Manual attendance", str(exc), parent=self.window)

    def _check_in(self):
        employee = self._selected_employee()
        if not employee:
            return
        if self.service.has_face_profile(employee.employee_id):
            self._start_camera("check_in", employee.employee_id)
            return
        self._record_manual_attendance("check_in", employee.employee_id)

    def _check_out(self):
        employee = self._selected_employee()
        if not employee:
            return
        if self.service.has_face_profile(employee.employee_id):
            self._start_camera("check_out", employee.employee_id)
            return
        self._record_manual_attendance("check_out", employee.employee_id)

    def _offer_manual_attendance(self, mode, employee_id):
        if mode not in ("check_in", "check_out") or not employee_id:
            return
        proceed = messagebox.askyesno(
            "Face camera unavailable",
            "Face verification could not be completed. Record this attendance "
            "manually with an audit reason?",
            parent=self.window)
        if proceed:
            self._record_manual_attendance(mode, employee_id)

    def _enroll_face(self):
        employee = self._selected_employee()
        if not employee:
            return
        existing_profile = self.service.has_face_profile(employee.employee_id)
        if not employee.face_consent_at:
            approved = messagebox.askyesno(
                "Employee face consent",
                f"Confirm {employee.name} has explicitly consented to face "
                "recognition for attendance. A biometric template will be "
                "stored locally; raw photos are not retained.",
                parent=self.window)
            if not approved:
                return
            try:
                self.service.set_face_consent(employee.employee_id, True)
            except EmployeeIntelligenceError as exc:
                messagebox.showerror("Face consent", str(exc), parent=self.window)
                return
            self._refresh_all()
            self.camera_status.configure(
                text="Consent recorded. Click START ENROLLMENT when ready.",
                fg=GREEN)
            return
        elif existing_profile:
            replace = messagebox.askyesno(
                "Replace face template",
                "Replace this employee's existing biometric template?",
                parent=self.window)
            if not replace:
                return
        self._refresh_all()
        self._start_camera("enroll", employee.employee_id)

    def _revoke_face_consent(self):
        employee = self._selected_employee()
        if not employee or not employee.face_consent_at:
            return
        approved = messagebox.askyesno(
            "Revoke face consent",
            f"Revoke {employee.name}'s face-recognition consent and delete "
            "the stored template?",
            parent=self.window)
        if not approved:
            return
        try:
            self.service.set_face_consent(employee.employee_id, False)
            self._refresh_all()
        except EmployeeIntelligenceError as exc:
            self._refresh_all()
            messagebox.showerror("Face consent", str(exc), parent=self.window)

    def _start_camera(self, mode, employee_id):
        if self.camera_thread and self.camera_thread.is_alive():
            messagebox.showinfo("Camera", "Finish the current camera action first.",
                                parent=self.window)
            return
        self.camera_queue = queue.Queue(maxsize=1)
        self.camera_stop_event = threading.Event()
        self.camera_mode = mode
        self.camera_employee_id = employee_id
        self.face_samples = []
        self.face_match_count = 0
        self.last_sample_time = 0
        self.last_match_time = 0
        self._update_face_controls()
        self.camera_status.configure(
            text="Starting camera. Keep one face centered in the frame.",
            fg=CYAN)
        self.camera_thread = threading.Thread(
            target=self._camera_worker,
            args=(self.camera_stop_event, self.camera_queue),
            name="employee-face-camera",
            daemon=True,
        )
        self.camera_thread.start()
        self._poll_camera()

    def _camera_worker(self, stop_event, output_queue):
        try:
            import cv2
        except ImportError as exc:
            self._queue_camera_result(output_queue, ("error", str(exc)))
            return
        capture = None
        try:
            capture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not capture.isOpened():
                self._queue_camera_result(
                    output_queue, ("error", "Could not open the camera."))
                return
            while not stop_event.is_set():
                ok, frame = capture.read()
                if not ok:
                    self._queue_camera_result(
                        output_queue, ("error", "Could not read a camera frame."))
                    return
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                self._queue_camera_result(output_queue, ("frame", rgb))
        except (cv2.error, OSError) as exc:
            self._queue_camera_result(output_queue, ("error", str(exc)))
        finally:
            if capture:
                try:
                    capture.release()
                except cv2.error as exc:
                    self._queue_camera_result(output_queue, ("error", str(exc)))

    @staticmethod
    def _queue_camera_result(output_queue, result):
        try:
            output_queue.put_nowait(result)
        except queue.Full:
            try:
                output_queue.get_nowait()
            except queue.Empty:
                pass
            output_queue.put_nowait(result)

    def _poll_camera(self):
        if self._closed or not self.camera_stop_event:
            return
        try:
            while True:
                kind, payload = self.camera_queue.get_nowait()
                if kind == "error":
                    mode = self.camera_mode
                    employee_id = self.camera_employee_id
                    self.camera_status.configure(text=payload, fg=RED)
                    self._stop_camera()
                    self._offer_manual_attendance(mode, employee_id)
                    return
                self._process_camera_frame(payload)
        except queue.Empty:
            pass
        if self.camera_stop_event.is_set():
            return
        if self.camera_thread and self.camera_thread.is_alive():
            self.camera_poll_id = self.window.after(50, self._poll_camera)
        else:
            self._stop_camera()
            self.camera_status.configure(
                text="Camera stopped. No changes were made.", fg=MUTED)

    def _process_camera_frame(self, frame):
        image = Image.fromarray(frame)
        draw = ImageDraw.Draw(image)
        try:
            boxes, face = self.service.face_service.extract_face(frame)
        except (RuntimeError, ValueError) as exc:
            mode = self.camera_mode
            employee_id = self.camera_employee_id
            self.camera_status.configure(text=str(exc), fg=RED)
            self._stop_camera()
            self._offer_manual_attendance(mode, employee_id)
            return
        if len(boxes) == 1:
            x, y, width, height = boxes[0]
            draw.rectangle((x, y, x + width, y + height), outline="#25d8f2", width=3)

        if self.camera_mode == "enroll":
            now = time.monotonic()
            if face is not None and now - self.last_sample_time >= 0.35:
                self.face_samples.append(face.copy())
                self.last_sample_time = now
                self.camera_status.configure(
                    text=f"Enrollment samples: {len(self.face_samples)}/"
                         f"{self.service.face_service.REQUIRED_SAMPLES}",
                    fg=CYAN)
                if len(self.face_samples) >= self.service.face_service.REQUIRED_SAMPLES:
                    try:
                        self.service.enroll_face(
                            self.camera_employee_id, self.face_samples)
                    except (EmployeeIntelligenceError, OSError, ValueError,
                            RuntimeError) as exc:
                        self.camera_status.configure(text=str(exc), fg=RED)
                        self._stop_camera()
                    else:
                        self._stop_camera()
                        self._refresh_all()
                        self.camera_status.configure(
                            text="Face ID enrolled. Raw photos were not saved.",
                            fg=GREEN)
                        return
        elif self.camera_mode in ("check_in", "check_out"):
            try:
                matches = face is not None and self.service.face_matches(
                    self.camera_employee_id, frame)
            except (EmployeeIntelligenceError, OSError, RuntimeError,
                    ValueError) as exc:
                mode = self.camera_mode
                employee_id = self.camera_employee_id
                self.camera_status.configure(text=str(exc), fg=RED)
                self._stop_camera()
                self._offer_manual_attendance(mode, employee_id)
                return
            if matches:
                now = time.monotonic()
                if now - self.last_match_time >= 0.35:
                    self.face_match_count += 1
                    self.last_match_time = now
                    self.camera_status.configure(
                        text=f"Face verified ({self.face_match_count}/3). Hold still.",
                        fg=GREEN)
                if self.face_match_count >= 3:
                    try:
                        if self.camera_mode == "check_in":
                            self.service.check_in(
                                self.camera_employee_id, frame=frame)
                        else:
                            self.service.check_out(
                                self.camera_employee_id, frame=frame)
                    except EmployeeIntelligenceError as exc:
                        self.camera_status.configure(text=str(exc), fg=RED)
                        self._stop_camera()
                    except (OSError, RuntimeError, ValueError) as exc:
                        mode = self.camera_mode
                        employee_id = self.camera_employee_id
                        self.camera_status.configure(text=str(exc), fg=RED)
                        self._stop_camera()
                        self._offer_manual_attendance(mode, employee_id)
                    else:
                        self.camera_status.configure(
                            text=f"{self.camera_mode.replace('_', ' ').title()} "
                                 "verified and recorded.",
                            fg=GREEN)
                        self._stop_camera()
                        self._refresh_all()
            else:
                self.face_match_count = 0
                self.camera_status.configure(
                    text="Face did not match. Please try again.",
                    fg=RED)

        image.thumbnail((560, 315), Image.Resampling.LANCZOS)
        self.current_image = ImageTk.PhotoImage(image)
        self.camera_preview.configure(image=self.current_image, text="")

    def _cancel_camera_action(self):
        if self.camera_mode is None:
            return
        self._stop_camera()
        self.camera_status.configure(
            text="Camera stopped. No enrollment or attendance was recorded.",
            fg=MUTED)

    def _stop_camera(self):
        if self.camera_stop_event:
            self.camera_stop_event.set()
        if self.camera_poll_id:
            try:
                self.window.after_cancel(self.camera_poll_id)
            except tk.TclError:
                pass
            self.camera_poll_id = None
        thread = self.camera_thread
        if thread and thread.is_alive():
            thread.join(timeout=3)
        if not thread or not thread.is_alive():
            self.camera_thread = None
        self.camera_mode = None
        self.camera_employee_id = None
        self.face_samples = []
        self.current_image = None
        self.camera_preview.configure(
            image="", text="Camera preview will appear here.")
        self._update_face_controls()

    def _on_parent_destroy(self, event):
        if event.widget is self.root and not self._closed:
            self.close()

    def close(self):
        if self._closed:
            return
        self._closed = True
        for form_name in ("Employee Form", "Shift Form"):
            form = self.window_handle.manager.windows.get(form_name)
            if form:
                self.window_handle.manager.close(form)
        if self.camera_stop_event:
            self.camera_stop_event.set()
        if self.camera_poll_id:
            try:
                self.window.after_cancel(self.camera_poll_id)
            except tk.TclError:
                pass
            self.camera_poll_id = None
        thread = self.camera_thread
        if thread and thread.is_alive():
            thread.join(timeout=3)
        camera_released = not thread or not thread.is_alive()
        try:
            if self._root_destroy_binding:
                self.root.unbind("<Destroy>", self._root_destroy_binding)
        except tk.TclError:
            pass
        if self.window_handle and self.window_handle.winfo_exists():
            self.window_handle.on_close = None
            self.window_handle.manager.close(self.window_handle)
        elif self.window.winfo_exists():
            self.window.destroy()
        if self.on_close:
            self.on_close(camera_released)
