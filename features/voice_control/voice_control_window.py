"""Compact voice-command panel hosted inside the MDI workspace."""

import tkinter as tk

from components.theme.ui_theme import BG, CYAN, EDGE, GREEN, MUTED, PANEL, PANEL2, RED, TEXT


class VoiceControlWindow:
    def __init__(self, parent, service):
        self.parent = parent
        self.service = service
        self.state = "paused"
        self.waveform = None
        self.waveform_after_id = None
        self.wave_phase = 0
        self._build()

    def _build(self):
        self.parent.configure(bg=BG)
        self.parent.grid_columnconfigure(0, weight=1)
        self.parent.grid_rowconfigure(2, weight=1)

        header = tk.Frame(self.parent, bg=BG)
        header.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 8))
        tk.Label(header, text="GLOBAL VOICE CONTROL", bg=BG, fg=CYAN,
                 font=("Segoe UI", 16, "bold")).pack(side="left")
        self.status = tk.Label(header, text="PAUSED", bg=PANEL2, fg=MUTED,
                               font=("Segoe UI", 8, "bold"), padx=10, pady=6)
        self.status.pack(side="right")

        controls = tk.Frame(self.parent, bg=PANEL, highlightbackground=EDGE,
                            highlightthickness=1)
        controls.grid(row=1, column=0, sticky="ew", padx=18, pady=8)
        self.mic_button = tk.Button(
            controls, text="START LISTENING", command=self._toggle_listening,
            bg="#087e8b", fg="white", activebackground="#096b75",
            relief="flat", padx=16, pady=9, font=("Segoe UI", 9, "bold"),
            cursor="hand2")
        self.mic_button.pack(side="left", padx=12, pady=12)
        self.waveform = tk.Canvas(
            controls, width=220, height=42, bg=PANEL, highlightthickness=0)
        self.waveform.pack(side="left", padx=12, pady=8)
        voice_text = tk.Frame(controls, bg=PANEL)
        voice_text.pack(side="left", fill="x", expand=True, padx=12)
        self.recognized = tk.Label(
            voice_text, text="Recognized: waiting for voice input", bg=PANEL, fg=TEXT,
            anchor="w", justify="left", wraplength=420,
            font=("Segoe UI", 9))
        self.recognized.pack(fill="x", pady=(5, 2))
        self.response = tk.Label(
            voice_text, text="Jarvis response: —", bg=PANEL, fg=CYAN,
            anchor="w", justify="left", wraplength=420,
            font=("Segoe UI", 8))
        self.response.pack(fill="x", pady=(2, 5))

        history_panel = tk.Frame(
            self.parent, bg=PANEL, highlightbackground=EDGE, highlightthickness=1)
        history_panel.grid(row=2, column=0, sticky="nsew", padx=18, pady=(8, 18))
        history_panel.grid_columnconfigure(0, weight=1)
        history_panel.grid_rowconfigure(1, weight=1)
        tk.Label(history_panel, text="COMMAND HISTORY", bg=PANEL, fg=CYAN,
                 font=("Segoe UI", 9, "bold")).grid(
                     row=0, column=0, sticky="w", padx=14, pady=12)
        self.history = tk.Listbox(
            history_panel, bg="#06101c", fg=TEXT, selectbackground="#15566a",
            relief="flat", activestyle="none", font=("Segoe UI", 9))
        self.history.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))

        self.input = tk.Entry(
            history_panel, bg="#0d2234", fg=TEXT, insertbackground=CYAN,
            relief="flat", font=("Segoe UI", 10))
        self.input.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 10), ipady=8)
        self.input.bind("<Return>", self._submit_text)
        tk.Button(
            history_panel, text="SEND TEXT COMMAND", command=self._submit_text,
            bg=PANEL2, fg=CYAN, activebackground="#16374a",
            relief="flat", padx=10, pady=6, font=("Segoe UI", 8, "bold"),
            cursor="hand2").grid(row=3, column=0, sticky="e", padx=12, pady=(0, 12))
        self.set_state("listening" if self.service.is_listening else "paused")

    def _toggle_listening(self):
        if self.service.is_listening:
            self.service.stop_listening()
        else:
            self.service.start_listening()

    def _submit_text(self, _event=None):
        text = self.input.get().strip()
        if text:
            self.input.delete(0, "end")
            self.service.submit_text(text)

    def add_history(self, speaker, message):
        if not self.history.winfo_exists():
            return
        self.history.insert("end", f"{speaker}: {message}")
        if self.history.size() > 100:
            self.history.delete(0)
        self.history.see("end")
        if speaker == "YOU":
            self.recognized.configure(text=f"Recognized: {message}")
        elif speaker == "JARVIS":
            self.response.configure(text=f"Jarvis response: {message}")

    def set_state(self, state):
        self.state = state
        if state in ("listening", "idle"):
            self.status.configure(text="LISTENING", fg=GREEN)
            self.mic_button.configure(text="STOP LISTENING")
            self._animate_waveform()
        elif state in ("thinking", "processing"):
            self.status.configure(text="PROCESSING", fg=CYAN)
            self.mic_button.configure(text="STOP LISTENING")
            self._animate_waveform()
        elif state == "speaking":
            self.status.configure(text="SPEAKING", fg=CYAN)
            self._animate_waveform()
        elif state == "error":
            self.status.configure(text="VOICE ERROR", fg=RED)
            self._stop_waveform()
        else:
            self.status.configure(text="PAUSED", fg=MUTED)
            self.mic_button.configure(text="START LISTENING")
            self._stop_waveform()

    def _animate_waveform(self):
        if not self.waveform or not self.waveform.winfo_exists():
            return
        if self.waveform_after_id:
            return
        self.waveform.delete("all")
        bars = 26
        for index in range(bars):
            phase = (index + self.wave_phase) % 12
            half_height = 4 + abs(phase - 6) * 2
            x = 5 + index * 8
            self.waveform.create_line(
                x, 21 - half_height, x, 21 + half_height,
                fill=CYAN if index % 3 else "#6ce9ff", width=3)
        self.wave_phase += 1
        self.waveform_after_id = self.waveform.after(100, self._advance_waveform)

    def _advance_waveform(self):
        self.waveform_after_id = None
        if self.state in ("listening", "idle", "thinking", "processing", "speaking"):
            self._animate_waveform()

    def _stop_waveform(self):
        if self.waveform_after_id and self.waveform:
            try:
                self.waveform.after_cancel(self.waveform_after_id)
            except tk.TclError:
                pass
        self.waveform_after_id = None
        if self.waveform and self.waveform.winfo_exists():
            self.waveform.delete("all")

    def close(self):
        self._stop_waveform()
