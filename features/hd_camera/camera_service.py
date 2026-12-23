"""OpenCV camera discovery, verified resolution negotiation, and preview worker."""

import math
import queue
import threading
import time

from .face_quality import BlinkChallenge, FrameQuality, inspect_frame


RESOLUTIONS = ((1920, 1080), (1280, 720))
CONTROL_PROPERTIES = {
    "Brightness": "CAP_PROP_BRIGHTNESS",
    "Contrast": "CAP_PROP_CONTRAST",
    "Exposure": "CAP_PROP_EXPOSURE",
    "Focus": "CAP_PROP_FOCUS",
}


def configure_resolution(capture, cv2):
    """Request 1080p then 720p, returning the dimensions actually read."""
    first_frame = None
    actual_size = (0, 0)
    for requested_width, requested_height in RESOLUTIONS:
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, requested_width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, requested_height)
        for _ in range(5):
            success, frame = capture.read()
            if success and frame is not None:
                actual_size = (int(frame.shape[1]), int(frame.shape[0]))
                first_frame = frame
                if actual_size[0] >= requested_width and actual_size[1] >= requested_height:
                    return actual_size, first_frame
        if requested_width == 1280 and first_frame is not None:
            break
    return actual_size, first_frame


class CameraService:
    def __init__(self, device_index, stop_event, frame_queue, event_queue,
                 command_queue):
        self.device_index = device_index
        self.stop_event = stop_event
        self.frame_queue = frame_queue
        self.event_queue = event_queue
        self.command_queue = command_queue

    @staticmethod
    def enumerate_devices(max_devices=6, stop_event=None):
        import cv2

        devices = []
        for index in range(max_devices):
            if stop_event and stop_event.is_set():
                break
            capture = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            try:
                if capture.isOpened():
                    devices.append(index)
            finally:
                capture.release()
        return devices

    def run(self):
        try:
            import cv2
        except ImportError as exc:
            self._emit(("error", f"OpenCV is unavailable: {exc}"))
            return

        cascade_path = cv2.data.haarcascades
        face_detector = cv2.CascadeClassifier(
            cascade_path + "haarcascade_frontalface_default.xml")
        eye_detector = cv2.CascadeClassifier(
            cascade_path + "haarcascade_eye_tree_eyeglasses.xml")
        if face_detector.empty():
            self._emit(("error", "OpenCV face detector data is unavailable."))
            return

        while not self.stop_event.is_set():
            capture = cv2.VideoCapture(self.device_index, cv2.CAP_DSHOW)
            if not capture.isOpened():
                capture.release()
                self._emit(("status", "Camera unavailable. Retrying connection..."))
                self.stop_event.wait(2)
                continue

            try:
                size, first_frame = configure_resolution(capture, cv2)
                capture.set(cv2.CAP_PROP_FPS, 30)
                if size[0] and size[1]:
                    self._emit((
                        "status",
                        f"Connected at {size[0]}×{size[1]}; FPS is measured live.",
                    ))
                else:
                    self._emit(("status", "Camera connected; waiting for a frame."))
                controls = self._probe_controls(capture, cv2)
                self._emit(("controls", controls))
                blink = BlinkChallenge()
                frame = first_frame
                frame_count = 0
                processed_frames = 0
                fps_started = time.monotonic()
                measured_fps = 0.0
                reconnect = False
                quality = None
                blink_verified = False

                while not self.stop_event.is_set():
                    self._apply_commands(capture, cv2)
                    if frame is None:
                        ok, frame = capture.read()
                        if not ok or frame is None:
                            reconnect = True
                            break
                    width, height = int(frame.shape[1]), int(frame.shape[0])
                    frame_count += 1
                    processed_frames += 1
                    if quality is None or processed_frames % 3 == 0:
                        detection_frame = frame
                        scale_x = scale_y = 1.0
                        if width > 960:
                            scale_x = 960 / width
                            scaled_height = max(1, int(height * scale_x))
                            scale_y = scaled_height / height
                            detection_frame = cv2.resize(
                                frame, (960, scaled_height),
                                interpolation=cv2.INTER_AREA)
                        detected = inspect_frame(
                            cv2, face_detector, detection_frame)
                        boxes = tuple(
                            (int(x / scale_x), int(y / scale_y),
                             int(face_width / scale_x), int(face_height / scale_y))
                            for x, y, face_width, face_height in detected.boxes)
                        quality = FrameQuality(
                            boxes=boxes,
                            acceptable=detected.acceptable,
                            message=detected.message,
                            brightness=detected.brightness,
                            sharpness=detected.sharpness,
                        )
                        eye_seen = False
                        if len(boxes) == 1 and not eye_detector.empty():
                            x, y, face_width, face_height = boxes[0]
                            face_gray = cv2.cvtColor(
                                frame[y:y + face_height, x:x + face_width],
                                cv2.COLOR_BGR2GRAY)
                            eyes = eye_detector.detectMultiScale(
                                face_gray, scaleFactor=1.1, minNeighbors=4,
                                minSize=(max(12, face_width // 8),) * 2)
                            eye_seen = len(eyes) > 0
                        blink_verified = blink.update(
                            eye_seen, face_present=len(boxes) == 1)
                    elapsed = time.monotonic() - fps_started
                    if elapsed >= 1.0:
                        measured_fps = frame_count / elapsed
                        frame_count = 0
                        fps_started = time.monotonic()
                    self._put_latest(self.frame_queue, (
                        frame.copy(), quality, (width, height), measured_fps,
                        blink_verified))
                    frame = None
            except (cv2.error, OSError, ValueError) as exc:
                self._emit(("error", f"Camera processing failed: {exc}"))
                reconnect = True
            finally:
                capture.release()

            if reconnect and not self.stop_event.is_set():
                self._emit(("status", "Camera connection lost. Reconnecting..."))
                self.stop_event.wait(1)
        self._emit(("status", "Camera stopped."))

    def _probe_controls(self, capture, cv2):
        controls = {}
        for label, property_name in CONTROL_PROPERTIES.items():
            prop = getattr(cv2, property_name, None)
            if prop is None:
                continue
            current = float(capture.get(prop))
            if math.isfinite(current) and capture.set(prop, current):
                controls[label] = current
        return controls

    def _apply_commands(self, capture, cv2):
        while True:
            try:
                action, label, amount = self.command_queue.get_nowait()
            except queue.Empty:
                return
            prop_name = CONTROL_PROPERTIES.get(label)
            prop = getattr(cv2, prop_name, None) if prop_name else None
            if prop is None:
                self._emit(("control_error", label, "This control is unavailable."))
                continue
            current = float(capture.get(prop))
            step = 0.1 if -1.0 <= current <= 1.0 else 1.0
            value = current + amount * step
            if capture.set(prop, value):
                self._emit(("control", label, float(capture.get(prop))))
            else:
                self._emit(("control_error", label, "This camera does not support that control."))

    @staticmethod
    def _put_latest(target, item):
        try:
            target.put_nowait(item)
        except queue.Full:
            try:
                target.get_nowait()
            except queue.Empty:
                pass
            target.put_nowait(item)

    def _emit(self, event):
        self.event_queue.put(event)
