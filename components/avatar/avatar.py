"""A lightweight animated holographic bust drawn with Tkinter Canvas."""

import math
import random
import tkinter as tk
from PIL import Image, ImageDraw, ImageOps, ImageTk


class HologramAvatar(tk.Canvas):
    COLORS = {
        "idle": "#27d5f2",
        "listening": "#38e6ff",
        "thinking": "#48aaff",
        "speaking": "#50f2ff",
        "error": "#ff4d68",
    }

    def __init__(self, parent, mode="human", image_path=None, **kwargs):
        super().__init__(parent, bg="#071421", highlightthickness=0, **kwargs)
        self.mode = mode
        self.photo_source = Image.open(image_path).convert("RGB") if image_path else None
        self.photo_image = None
        self.photo_size = None
        self.state = "idle"
        self.phase = 0.0
        self.particles = [(random.random(), random.random(), random.uniform(0.3, 1.0))
                          for _ in range(38)]
        self.bind("<Configure>", lambda _event: self.draw())
        self.after(60, self.animate)

    def set_state(self, state):
        self.state = state if state in self.COLORS else "idle"
        self.draw()

    def animate(self):
        self.phase += 0.075 if self.state != "thinking" else 0.14
        self.draw()
        if self.winfo_exists():
            self.after(55, self.animate)

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        # Do not draw against a larger fallback canvas: the real widget is
        # shorter, which pushed the globe below the visible panel edge.
        if w < 2 or h < 2:
            return
        if self.mode == "photo" and self.photo_source is not None:
            self._draw_photo(w, h)
            return
        if self.mode == "core":
            self._draw_core(w, h)
            return
        cx, cy = w * 0.5, h * 0.43
        s = min(w * 0.66, h * 0.72, 390)
        color = self.COLORS[self.state]
        breath = 1 + math.sin(self.phase * 1.5) * (0.018 if self.state == "idle" else 0.008)
        rx, ry = s * .38 * breath, s * .43 * breath

        # Concentric HUD rings and orbital ticks.
        for factor, offset, color2 in ((1.32, self.phase * 24, "#12445b"),
                                       (1.47, -self.phase * 18, "#0e3349"),
                                       (1.65, self.phase * 9, "#102b40")):
            r = rx * factor
            self.create_oval(cx-r, cy-r*.91, cx+r, cy+r*.91,
                             outline=color2, width=1)
            for i in range(4):
                angle = math.radians(offset + i * 90)
                x1, y1 = cx + r * math.cos(angle), cy + r * .91 * math.sin(angle)
                x2, y2 = cx + (r+7) * math.cos(angle), cy + (r+7) * .91 * math.sin(angle)
                self.create_line(x1, y1, x2, y2, fill=color, width=2)

        # Dust motes drift around the hologram.
        for x, y, scale in self.particles:
            yy = (y + self.phase * .025 * scale) % 1.0
            px, py = w * (.12 + .76*x), h * (.08 + .78*yy)
            r = 1 + 1.4 * scale
            self.create_oval(px-r, py-r, px+r, py+r, fill="#35c9e7", outline="")

        # Shoulders and upper torso, built from translucent-looking blue layers.
        shoulder_y = cy + ry * .72
        self.create_polygon(cx-rx*1.28, shoulder_y+ry*.82,
                            cx-rx*1.04, shoulder_y+ry*.18,
                            cx-rx*.56, shoulder_y-ry*.08,
                            cx+rx*.56, shoulder_y-ry*.08,
                            cx+rx*1.04, shoulder_y+ry*.18,
                            cx+rx*1.28, shoulder_y+ry*.82,
                            cx+rx*.86, shoulder_y+ry*1.18,
                            cx-rx*.86, shoulder_y+ry*1.18,
                            fill="#0b2d42", outline="#1b90ac", width=2, smooth=True)
        self.create_polygon(cx-rx*.62, shoulder_y+ry*.1,
                            cx-rx*.36, shoulder_y+ry*.85,
                            cx, shoulder_y+ry*1.05,
                            cx+rx*.36, shoulder_y+ry*.85,
                            cx+rx*.62, shoulder_y+ry*.1,
                            fill="#0c3b50", outline="#17617b", width=1, smooth=True)
        self.create_oval(cx-rx*.18, shoulder_y+ry*.37, cx+rx*.18, shoulder_y+ry*.73,
                         outline=color, width=2)
        self.create_oval(cx-rx*.10, shoulder_y+ry*.45, cx+rx*.10, shoulder_y+ry*.65,
                         fill="#123e53", outline="#43e4f5", width=1)

        # Neck and holographic human-like head silhouette.
        neck_top = cy + ry*.48
        self.create_polygon(cx-rx*.30, neck_top, cx+rx*.30, neck_top,
                            cx+rx*.38, shoulder_y+ry*.35, cx, shoulder_y+ry*.54,
                            cx-rx*.38, shoulder_y+ry*.35,
                            fill="#10445a", outline="#2ac6e3", width=2)
        head_top, chin = cy-ry*.94, cy+ry*.57
        self.create_oval(cx-rx*.67, head_top, cx+rx*.67, chin,
                         fill="#0b3045", outline=color, width=2)
        # A clear hairline and temples make the hologram read as a person,
        # rather than a geometric AI core, even at the compact desktop size.
        self.create_polygon(cx-rx*.63, cy-ry*.18,
                            cx-rx*.66, cy-ry*.61,
                            cx-rx*.43, cy-ry*.88,
                            cx-rx*.12, cy-ry*.99,
                            cx+rx*.28, cy-ry*.91,
                            cx+rx*.57, cy-ry*.66,
                            cx+rx*.62, cy-ry*.22,
                            cx+rx*.43, cy-ry*.39,
                            cx+rx*.28, cy-ry*.58,
                            cx-rx*.03, cy-ry*.48,
                            cx-rx*.35, cy-ry*.40,
                            fill="#0a263a", outline="#2387a3", width=2, smooth=True)
        for side in (-1, 1):
            ear_x = cx + side * rx*.61
            self.create_oval(ear_x-rx*.09, cy-ry*.08, ear_x+rx*.09, cy+ry*.22,
                             fill="#0d3a50", outline="#36b9d4", width=1)
            self.create_arc(ear_x-rx*.04, cy, ear_x+rx*.06, cy+ry*.15,
                            start=75 if side < 0 else 105, extent=200,
                            style="arc", outline="#63eaff", width=1)
        # Face plate and temple contour create a stylized holographic face.
        self.create_polygon(cx-rx*.48, cy-ry*.22, cx-rx*.34, cy-ry*.67,
                            cx, cy-ry*.79, cx+rx*.34, cy-ry*.67,
                            cx+rx*.48, cy-ry*.22, cx+rx*.36, cy+ry*.40,
                            cx, cy+ry*.52, cx-rx*.36, cy+ry*.40,
                            fill="#0d3a50", outline="#33aeca", width=1, smooth=True)
        self.create_polygon(cx-rx*.42, cy-ry*.61,
                            cx-rx*.27, cy-ry*.75,
                            cx-rx*.02, cy-ry*.68,
                            cx+rx*.20, cy-ry*.72,
                            cx+rx*.38, cy-ry*.56,
                            cx+rx*.21, cy-ry*.60,
                            cx+rx*.02, cy-ry*.58,
                            cx-rx*.18, cy-ry*.55,
                            fill="#0a263a", outline="#2387a3", width=1, smooth=True)
        self.create_line(cx-rx*.52, cy-ry*.15, cx-rx*.59, cy+ry*.15, fill="#42d9ec", width=2)
        self.create_line(cx+rx*.52, cy-ry*.15, cx+rx*.59, cy+ry*.15, fill="#42d9ec", width=2)

        # Brows and emissive eyes.
        eye_y = cy - ry*.12
        eye_glow = "#d4ffff" if self.state in ("listening", "speaking") else color
        eye_w = rx * (.19 if self.state != "error" else .11)
        self.create_line(cx-rx*.45, eye_y-ry*.10, cx-rx*.12, eye_y-ry*.12,
                         fill="#1b7590", width=2)
        self.create_line(cx+rx*.12, eye_y-ry*.12, cx+rx*.45, eye_y-ry*.10,
                         fill="#1b7590", width=2)
        self.create_oval(cx-rx*.42, eye_y-ry*.035,
                         cx-rx*.42+eye_w, eye_y+ry*.035,
                         fill=eye_glow, outline="")
        self.create_oval(cx+rx*.42-eye_w, eye_y-ry*.035,
                         cx+rx*.42, eye_y+ry*.035,
                         fill=eye_glow, outline="")
        pupil_r = max(1.2, rx*.035)
        self.create_oval(cx-rx*.42+eye_w*.48-pupil_r, eye_y-pupil_r,
                         cx-rx*.42+eye_w*.48+pupil_r, eye_y+pupil_r,
                         fill="#f2ffff", outline="")
        self.create_oval(cx+rx*.42-eye_w*.48-pupil_r, eye_y-pupil_r,
                         cx+rx*.42-eye_w*.48+pupil_r, eye_y+pupil_r,
                         fill="#f2ffff", outline="")
        self.create_line(cx, eye_y+ry*.03, cx-rx*.035, cy+ry*.18,
                         cx+rx*.04, cy+ry*.22, fill="#37a9c5", width=2, smooth=True)
        self.create_line(cx-rx*.27, cy+ry*.20, cx-rx*.12, cy+ry*.24,
                         fill="#1c7892", width=1, smooth=True)
        self.create_line(cx+rx*.12, cy+ry*.24, cx+rx*.27, cy+ry*.20,
                         fill="#1c7892", width=1, smooth=True)

        mouth_y = cy + ry*.32
        if self.state == "speaking":
            mouth_h = ry * (.055 + .045 * (0.5 + 0.5 * math.sin(self.phase * 8)))
            self.create_oval(cx-rx*.17, mouth_y-mouth_h, cx+rx*.17, mouth_y+mouth_h,
                             fill="#061b29", outline=color, width=2)
            for i in range(9):
                x = cx-rx*.34 + i*rx*.085
                bar = 5 + 13*abs(math.sin(self.phase*5 + i*.9))
                self.create_line(x, h*.91-bar/2, x, h*.91+bar/2, fill=color, width=2)
        else:
            self.create_line(cx-rx*.17, mouth_y, cx+rx*.17, mouth_y,
                             fill="#59c9dc", width=2)
            self.create_line(cx-rx*.10, mouth_y+ry*.035, cx+rx*.10, mouth_y+ry*.035,
                             fill="#267c93", width=1)

        if self.state == "listening":
            for side in (-1, 1):
                for i in range(3):
                    offset = (self.phase*24 + i*18) % 54
                    self.create_arc(cx+side*rx*.85-14-offset/3, cy-ry*.18-offset/2,
                                    cx+side*rx*.85+14+offset/3, cy+ry*.18+offset/2,
                                    start=285 if side < 0 else 105, extent=150,
                                    style="arc", outline=color, width=2)
        elif self.state == "thinking":
            self.create_text(cx, cy-ry*1.2, text="PROCESSING", fill=color,
                             font=("Segoe UI", 8, "bold"))
        elif self.state == "error":
            self.create_text(cx, cy-ry*1.2, text="!  SYSTEM ALERT  !", fill=color,
                             font=("Segoe UI", 9, "bold"))

        self.create_text(cx, h*.965, text=f"J.A.R.V.I.S.  /  {self.state.upper()}",
                         fill=color, font=("Segoe UI", 8, "bold"))

    def _draw_photo(self, w, h):
        if self.photo_size != (w, h):
            image = ImageOps.fit(self.photo_source, (w, h), method=Image.Resampling.LANCZOS,
                                 centering=(.5, .48))
            tint = Image.new("RGB", image.size, "#087eaa")
            image = Image.blend(image, tint, .12)
            mask = Image.new("L", image.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((1, 1, w-2, h-2), radius=22, fill=255)
            image = image.convert("RGBA")
            image.putalpha(mask)
            self.photo_image = ImageTk.PhotoImage(image)
            self.photo_size = (w, h)

        speaking = self.state == "speaking"
        bob = math.sin(self.phase * 4.5) * (2.0 if speaking else .7)
        color = self.COLORS[self.state]
        self.create_oval(5, 5, w-5, h-5, outline="#12445b", width=2)
        self.create_oval(9, 9, w-9, h-9, outline="#0e3349", width=1)
        self.create_image(w/2, h/2+bob, image=self.photo_image)

        # A subtle animated scan beam keeps the still portrait holographic.
        scan_y = 18 + (self.phase * 23) % max(1, h-36)
        self.create_line(12, scan_y, w-12, scan_y, fill="#59e8ff", width=1)
        for x in (14, w-14):
            self.create_line(x, 22, x, 38, fill=color, width=2)
            self.create_line(x, h-38, x, h-22, fill=color, width=2)

        # Animate the portrait's mouth in step with the TTS speaking state.
        mouth_x, mouth_y = w*.50, h*.57+bob
        mouth_width = w*.065
        if speaking:
            mouth_height = 3 + 7 * abs(math.sin(self.phase * 8.5))
            self.create_oval(mouth_x-mouth_width, mouth_y-mouth_height,
                             mouth_x+mouth_width, mouth_y+mouth_height,
                             fill="#061522", outline="#9af5ff", width=2)
            self.create_line(mouth_x-mouth_width*.58, mouth_y-mouth_height*.25,
                             mouth_x+mouth_width*.58, mouth_y-mouth_height*.25,
                             fill="#e0ffff", width=1)
        else:
            self.create_arc(mouth_x-mouth_width, mouth_y-4,
                            mouth_x+mouth_width, mouth_y+5,
                            start=200, extent=140, style="arc",
                            outline="#8beaff", width=2)
        self.create_text(w/2, h-12, text="J.A.R.V.I.S.  /  VOICE ACTIVE",
                         fill="#c7f8ff", font=("Segoe UI", 7, "bold"))

    def _draw_core(self, w, h):
        cx, cy = w / 2, h / 2
        radius = min(w * .25, h * .31, 150)
        color = self.COLORS[self.state]
        pulse = 1 + .025 * math.sin(self.phase * 1.7)
        r = radius * pulse

        # Wide orbital HUD rings and sweeping indicators.
        self.create_oval(cx-r*1.8, cy-r*.77, cx+r*1.8, cy+r*.77,
                         outline="#164257", width=1)
        self.create_oval(cx-r*1.55, cy-r*.48, cx+r*1.55, cy+r*.48,
                         outline="#102f43", width=2)
        self.create_oval(cx-r*1.34, cy-r*.36, cx+r*1.34, cy+r*.36,
                         outline="#16435a", width=1)
        for i in range(3):
            angle = self.phase * (35 if self.state == "thinking" else 18) + i*120
            x = cx + r*1.8*math.cos(math.radians(angle))
            y = cy + r*.77*math.sin(math.radians(angle))
            self.create_oval(x-4, y-4, x+4, y+4, fill=color, outline="")

        # Wireframe globe, with meridians turning during the thinking state.
        self.create_oval(cx-r, cy-r, cx+r, cy+r, fill="#09263a", outline="#2784a1", width=2)
        for latitude in (-62, -40, -20, 0, 20, 40, 62):
            lat = math.radians(latitude)
            width = r * math.cos(lat)
            y = cy + r * math.sin(lat) * .70
            self.create_oval(cx-width, y-r*.18, cx+width, y+r*.18,
                             outline="#1b5870" if latitude else "#2a9bbb", width=1)
        turn = self.phase * (1.6 if self.state == "thinking" else .48)
        for i in range(5):
            width = r * abs(math.cos(math.radians(i*36 + turn)))
            if width < 2:
                width = 2
            self.create_oval(cx-width, cy-r, cx+width, cy+r,
                             outline="#16445b", width=1)

        # Connected data nodes across the visible globe.
        nodes = []
        for row in range(5):
            y = cy-r*.72 + row*r*.36
            for col in range(7):
                x = cx-r*.75 + col*r*.25 + (row % 2)*r*.12
                if ((x-cx)/r)**2 + ((y-cy)/(r*.92))**2 <= .9:
                    nodes.append((x, y))
        for i, (x, y) in enumerate(nodes):
            if i+1 < len(nodes):
                nx, ny = nodes[i+1]
                if abs(ny-y) < r*.45:
                    self.create_line(x, y, nx, ny, fill="#1a566f", width=1)
            if i+7 < len(nodes):
                nx, ny = nodes[i+7]
                self.create_line(x, y, nx, ny, fill="#143d55", width=1)
            self.create_oval(x-2, y-2, x+2, y+2, fill="#55dff4", outline="")

        # Free-floating data particles outside the core.
        for i, (px, py, speed) in enumerate(self.particles):
            angle = self.phase * speed + i*31
            x = cx + math.cos(angle) * r * (1.12 + .58*px)
            y = cy + math.sin(angle*.83) * r * (.88 + .38*py)
            dot = 1 + speed*1.5
            self.create_oval(x-dot, y-dot, x+dot, y+dot, fill="#38b9d9", outline="")

        text_color = "#d3ffff" if self.state in ("listening", "speaking") else color
        self.create_text(cx, cy-9, text="J A R V I S", fill=text_color,
                         font=("Segoe UI", max(17, int(r*.18)), "bold"))
        self.create_text(cx, cy+r*.20, text="A I   C O R E", fill="#9bd7e7",
                         font=("Segoe UI", 10, "bold"))
        self.create_text(cx, cy+r*.38, text="VOICE INTERFACE  •  ONLINE", fill="#7eabba",
                         font=("Segoe UI", 8, "bold"))
        if self.state == "listening":
            for i in range(20):
                x = cx-r*.62+i*r*.065
                bar = 5 + 17*abs(math.sin(self.phase*2.8+i*.72))
                self.create_line(x, cy+r*1.31-bar/2, x, cy+r*1.31+bar/2,
                                 fill=color, width=2)
        elif self.state == "error":
            self.create_text(cx, cy-r*1.22, text="VOICE INPUT ERROR", fill=color,
                             font=("Segoe UI", 9, "bold"))
