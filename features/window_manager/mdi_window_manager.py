"""Canvas-hosted child windows for the Jarvis main workspace."""

import re
import tkinter as tk

from components.theme.ui_theme import BG, CYAN, EDGE, MUTED, PANEL, PANEL2, TEXT


class MDIWindowHandle:
    """Controls one embedded child while exposing the small Toplevel API in use."""

    def __init__(self, manager, name, title, shell, content, title_label, item_id,
                 width, height, min_width, min_height, on_close=None):
        self.manager = manager
        self.name = name
        self.shell = shell
        self.content = content
        self.title_label = title_label
        self.item_id = item_id
        self.width = width
        self.height = height
        self.min_width = min_width
        self.min_height = min_height
        self.on_close = on_close
        self.close_callback = None
        self.previous_geometry = None
        self.maximized = False
        self.minimized = False

    def winfo_exists(self):
        try:
            return bool(self.shell.winfo_exists())
        except tk.TclError:
            return False

    def title(self, value=None):
        if value is not None:
            self.name = self.name or value
            self.title_label.configure(text=value)
        return self.title_label.cget("text")

    def configure(self, **options):
        self.content.configure(**options)

    config = configure

    def geometry(self, value=None):
        if value is None:
            x, y = self.manager.canvas.coords(self.item_id)
            return f"{self.width}x{self.height}+{int(x)}+{int(y)}"
        match = re.fullmatch(r"(\d+)x(\d+)(?:\+(-?\d+)\+(-?\d+))?", value)
        if match:
            width = max(self.min_width, int(match.group(1)))
            height = max(self.min_height, int(match.group(2)))
            x = int(match.group(3) or 0)
            y = int(match.group(4) or 0)
            self.manager._set_geometry(self, x, y, width, height)
        return self.geometry()

    def minsize(self, width=None, height=None):
        if width is not None:
            self.min_width = max(1, int(width))
        if height is not None:
            self.min_height = max(1, int(height))

    def protocol(self, _name=None, callback=None):
        if callback is not None:
            self.close_callback = callback

    def transient(self, *_args, **_kwargs):
        return None

    def attributes(self, *_args, **_kwargs):
        return None

    def after_idle(self, callback, *args):
        return self.content.after_idle(callback, *args)

    def after(self, delay, callback=None, *args):
        return self.content.after(delay, callback, *args)

    def update_idletasks(self):
        self.content.update_idletasks()

    def winfo_width(self):
        return self.width

    def winfo_height(self):
        return self.height

    def winfo_rootx(self):
        return self.content.winfo_rootx()

    def winfo_rooty(self):
        return self.content.winfo_rooty()

    def winfo_viewable(self):
        return self.winfo_exists() and not self.minimized

    def deiconify(self):
        self.manager.restore(self)

    def lift(self):
        self.manager.activate(self)

    def focus_force(self):
        self.manager.activate(self)
        try:
            self.content.focus_set()
        except tk.TclError:
            pass

    def withdraw(self):
        self.manager.minimize(self)

    def destroy(self):
        self.manager.close(self.name)


class MDIWindowManager:
    """Manages overlapping, draggable and resizable child frames on a Canvas."""

    TITLE_HEIGHT = 34
    RESIZE_SIZE = 18

    def __init__(self, parent, on_show=None, on_dashboard=None):
        self.parent = parent
        self.on_show = on_show
        self.on_dashboard = on_dashboard
        self.windows = {}
        self.active = None
        self._drag = None
        self.surface = tk.Frame(parent, bg=BG)
        self.surface.grid(row=0, column=0, sticky="nsew")
        self.surface.grid_rowconfigure(0, weight=1)
        self.surface.grid_columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            self.surface, bg=BG, highlightthickness=0, bd=0,
            scrollregion=(0, 0, 1600, 1000))
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.taskbar = tk.Frame(
            self.surface, bg="#071421", highlightbackground=EDGE,
            highlightthickness=1, height=42)
        self.taskbar.grid(row=1, column=0, sticky="ew")
        self.taskbar.grid_propagate(False)
        self.taskbar_buttons = tk.Frame(self.taskbar, bg="#071421")
        self.taskbar_buttons.pack(side="left", fill="both", expand=True)
        controls = tk.Frame(self.taskbar, bg="#071421")
        controls.pack(side="right", padx=4)
        for label, callback in (
                ("CASCADE", self.cascade),
                ("TILE H", self.tile_horizontal),
                ("TILE V", self.tile_vertical),
                ("MIN ALL", self.minimize_all),
                ("RESTORE", self.restore_all)):
            tk.Button(
                controls, text=label, command=callback, bg=PANEL2, fg=CYAN,
                activebackground="#16374a", activeforeground=TEXT,
                relief="flat", padx=6, pady=4,
                font=("Segoe UI", 7, "bold"), cursor="hand2").pack(
                    side="left", padx=2, pady=4)
        self.surface.grid_remove()
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<Button-1>", self._activate_from_click, add="+")

    def open(self, name, title=None, builder=None, width=None, height=None,
             min_width=360, min_height=220, on_close=None):
        existing = self.windows.get(name)
        if existing and existing.winfo_exists():
            self.show()
            self.restore(existing)
            self.activate(existing)
            return existing

        self.show()
        self.canvas.update_idletasks()
        area_width = max(640, self.canvas.winfo_width())
        area_height = max(420, self.canvas.winfo_height())
        width = min(width or int(area_width * 0.72), area_width)
        height = min(height or int(area_height * 0.76), area_height)
        x = max(12, (area_width - width) // 2)
        y = max(12, (area_height - height) // 2)

        shell = tk.Frame(
            self.canvas, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        shell.pack_propagate(False)
        titlebar = tk.Frame(shell, bg="#0b2333", height=self.TITLE_HEIGHT)
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)
        title_label = tk.Label(
            titlebar, text=title or name, bg="#0b2333", fg=CYAN,
            anchor="w", font=("Segoe UI", 9, "bold"))
        title_label.pack(side="left", fill="both", expand=True, padx=10)
        buttons = tk.Frame(titlebar, bg="#0b2333")
        buttons.pack(side="right", fill="y")
        content = tk.Frame(shell, bg=BG)
        content.pack(fill="both", expand=True)
        resize_grip = tk.Label(
            shell, text="◢", bg=PANEL, fg=MUTED,
            font=("Segoe UI Symbol", 9), cursor="size_nw_se")
        resize_grip.place(relx=1.0, rely=1.0, anchor="se", width=self.RESIZE_SIZE,
                          height=self.RESIZE_SIZE)

        item_id = self.canvas.create_window(
            x, y, anchor="nw", window=shell, width=width, height=height)
        handle = MDIWindowHandle(
            self, name, title or name, shell, content, title_label, item_id,
            width, height, min_width, min_height, on_close)
        self.windows[name] = handle

        button_actions = (
            ("_", lambda child=handle: self.minimize(child)),
            ("□", lambda child=handle: self.toggle_maximize(child)),
            ("×", lambda child=handle: self.close(child.name)),
        )
        for text, callback in button_actions:
            tk.Button(
                buttons, text=text, command=callback, bg="#0b2333", fg=TEXT,
                activebackground="#16445c", activeforeground=CYAN,
                relief="flat", width=3, bd=0, cursor="hand2",
                font=("Segoe UI", 9, "bold")).pack(side="left", fill="y")

        for widget in (titlebar, title_label):
            widget.bind("<Button-1>", lambda event, child=handle: self._start_drag(event, child))
            widget.bind("<B1-Motion>", self._drag_window)
            widget.bind("<ButtonRelease-1>", self._finish_drag)
            widget.bind("<Double-Button-1>",
                        lambda _event, child=handle: self.toggle_maximize(child))
        resize_grip.bind("<Button-1>",
                         lambda event, child=handle: self._start_resize(event, child))
        resize_grip.bind("<B1-Motion>", self._resize_window)
        resize_grip.bind("<ButtonRelease-1>", self._finish_drag)
        shell.bind("<Button-1>", lambda _event, child=handle: self.activate(child), add="+")

        self._set_geometry(handle, x, y, width, height)
        self._render_taskbar()
        if builder:
            builder(content, handle)
        self.activate(handle)
        return handle

    def show(self):
        self.surface.grid()
        self.surface.tkraise()
        if self.on_show:
            self.on_show()

    def show_dashboard(self):
        self.surface.grid_remove()
        if self.on_dashboard:
            self.on_dashboard()

    def activate(self, handle):
        if handle is None:
            self.active = None
            for child in self.windows.values():
                child.shell.configure(highlightbackground=EDGE)
                child.title_label.master.configure(bg="#0b2333")
                child.title_label.configure(bg="#0b2333")
            self._render_taskbar()
            return
        if not handle.winfo_exists() or handle.minimized:
            return
        self.active = handle
        self.canvas.tag_raise(handle.item_id)
        for child in self.windows.values():
            color = CYAN if child is handle else EDGE
            title_color = "#10344a" if child is handle else "#0b2333"
            child.shell.configure(highlightbackground=color)
            child.title_label.master.configure(bg=title_color)
            child.title_label.configure(bg=title_color)
            for button in child.title_label.master.winfo_children():
                if isinstance(button, tk.Frame):
                    button.configure(bg=title_color)
                    for control in button.winfo_children():
                        control.configure(bg=title_color)

    def minimize(self, handle):
        if handle not in self.windows.values() or handle.minimized:
            return
        handle.minimized = True
        self.canvas.itemconfigure(handle.item_id, state="hidden")
        self._render_taskbar()
        self._activate_topmost()

    def minimize_all(self):
        for handle in list(self.windows.values()):
            self.minimize(handle)

    def restore(self, handle):
        if handle not in self.windows.values():
            return
        handle.minimized = False
        self.canvas.itemconfigure(handle.item_id, state="normal")
        self.show()
        self._render_taskbar()
        self.activate(handle)

    def restore_all(self):
        for handle in list(self.windows.values()):
            handle.minimized = False
            self.canvas.itemconfigure(handle.item_id, state="normal")
        if self.windows:
            self.show()
        self._render_taskbar()
        self._activate_topmost()

    def toggle_maximize(self, handle):
        if handle.maximized:
            handle.maximized = False
            if handle.previous_geometry:
                self._set_geometry(handle, *handle.previous_geometry)
            self.activate(handle)
            return
        x, y = self.canvas.coords(handle.item_id)
        handle.previous_geometry = (int(x), int(y), handle.width, handle.height)
        handle.maximized = True
        self.canvas.update_idletasks()
        self._set_geometry(
            handle, 0, 0, max(handle.min_width, self.canvas.winfo_width()),
            max(handle.min_height, self.canvas.winfo_height()))
        self.activate(handle)

    def close(self, name):
        handle = name if isinstance(name, MDIWindowHandle) else self.windows.get(name)
        if not handle or self.windows.get(handle.name) is not handle:
            return
        self.windows.pop(handle.name, None)
        self.canvas.delete(handle.item_id)
        try:
            if handle.on_close:
                on_close, handle.on_close = handle.on_close, None
                on_close()
        finally:
            if handle.winfo_exists():
                handle.shell.destroy()
            self._render_taskbar()
            if self.windows:
                self._activate_topmost()
            elif self.on_dashboard:
                self.show_dashboard()

    def close_all(self):
        for handle in list(self.windows.values()):
            self.close(handle)

    def cascade(self):
        handles = self._visible_windows()
        if not handles:
            return
        width = max(420, int(self.canvas.winfo_width() * 0.78))
        height = max(280, int(self.canvas.winfo_height() * 0.78))
        offset = 28
        for index, handle in enumerate(handles):
            x = (index * offset) % max(1, self.canvas.winfo_width() - offset)
            y = (index * offset) % max(1, self.canvas.winfo_height() - offset)
            self._set_geometry(handle, x, y, width, height)
            self.activate(handle)

    def tile_horizontal(self):
        self._tile(horizontal=True)

    def tile_vertical(self):
        self._tile(horizontal=False)

    def _tile(self, horizontal):
        handles = self._visible_windows()
        if not handles:
            return
        total_width = max(1, self.canvas.winfo_width())
        total_height = max(1, self.canvas.winfo_height())
        for index, handle in enumerate(handles):
            if horizontal:
                x, y = 0, index * total_height // len(handles)
                width = total_width
                height = total_height // len(handles)
            else:
                x, y = index * total_width // len(handles), 0
                width = total_width // len(handles)
                height = total_height
            self._set_geometry(handle, x, y, width, height)
        self.activate(handles[-1])

    def open_names(self):
        return [handle.title() for handle in self.windows.values()]

    def _set_geometry(self, handle, x, y, width, height):
        if not handle.winfo_exists():
            return
        canvas_width = max(1, self.canvas.winfo_width())
        canvas_height = max(1, self.canvas.winfo_height())
        width = min(max(handle.min_width, int(width)), canvas_width)
        height = min(max(handle.min_height, int(height)), canvas_height)
        x = max(0, min(int(x), canvas_width - width))
        y = max(0, min(int(y), canvas_height - height))
        handle.width, handle.height = width, height
        handle.shell.configure(width=width, height=height)
        self.canvas.coords(handle.item_id, x, y)
        self.canvas.itemconfigure(handle.item_id, width=width, height=height)

    def _visible_windows(self):
        return [handle for handle in self.windows.values() if not handle.minimized]

    def _activate_topmost(self):
        visible = self._visible_windows()
        self.activate(visible[-1] if visible else None)

    def _render_taskbar(self):
        for widget in self.taskbar_buttons.winfo_children():
            widget.destroy()
        for handle in self.windows.values():
            button = tk.Button(
                self.taskbar_buttons, text=handle.title(),
                command=lambda child=handle: self.restore(child),
                bg="#10344a" if handle is self.active else PANEL,
                fg=CYAN if handle is self.active else TEXT,
                activebackground="#16445c", activeforeground=CYAN,
                relief="flat", padx=10, pady=4,
                font=("Segoe UI", 8, "bold"), cursor="hand2")
            button.pack(side="left", padx=3, pady=4)

    def _start_drag(self, event, handle):
        self.activate(handle)
        if handle.maximized:
            return
        x, y = self.canvas.coords(handle.item_id)
        self._drag = ("move", handle, event.x_root - x, event.y_root - y)

    def _drag_window(self, event):
        if not self._drag or self._drag[0] != "move":
            return
        _kind, handle, offset_x, offset_y = self._drag
        self._set_geometry(
            handle, event.x_root - offset_x, event.y_root - offset_y,
            handle.width, handle.height)

    def _start_resize(self, event, handle):
        self.activate(handle)
        self._drag = ("resize", handle, event.x_root, event.y_root,
                      handle.width, handle.height)

    def _resize_window(self, event):
        if not self._drag or self._drag[0] != "resize":
            return
        _kind, handle, start_x, start_y, start_width, start_height = self._drag
        self._set_geometry(
            handle, *self.canvas.coords(handle.item_id),
            max(handle.min_width, start_width + event.x_root - start_x),
            max(handle.min_height, start_height + event.y_root - start_y))

    def _finish_drag(self, _event):
        self._drag = None

    def _on_canvas_configure(self, _event):
        for handle in self.windows.values():
            if handle.maximized:
                self._set_geometry(
                    handle, 0, 0, self.canvas.winfo_width(), self.canvas.winfo_height())

    def _activate_from_click(self, event):
        widget_path = str(getattr(event.widget, "_w", ""))
        for handle in self.windows.values():
            if widget_path == handle.shell._w or widget_path.startswith(handle.shell._w + "."):
                self.activate(handle)
                break
