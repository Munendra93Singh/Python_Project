"""Per-employee, consent-gated OpenCV face templates for attendance actions."""

from pathlib import Path
import os
import re
from uuid import uuid4

import numpy as np


class EmployeeFaceService:
    MATCH_THRESHOLD = 70
    REQUIRED_SAMPLES = 12

    def __init__(self, model_directory):
        self.model_directory = Path(model_directory)
        self._cv2 = None
        self._detector = None
        self._models = {}

    def _load_cv2(self):
        if self._cv2 is not None:
            return self._cv2
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError(
                "Install the project's OpenCV contribution package for face attendance.") from exc
        if not hasattr(cv2, "face"):
            raise RuntimeError("The installed OpenCV build does not provide LBPH recognition.")
        detector_path = (
            Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml")
        detector = cv2.CascadeClassifier(str(detector_path))
        if detector.empty():
            raise RuntimeError("OpenCV face detector data is unavailable.")
        self._cv2 = cv2
        self._detector = detector
        return cv2

    @staticmethod
    def _model_path(employee_id, directory):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", employee_id):
            raise ValueError("Employee ID contains unsupported characters.")
        return Path(directory) / f"{employee_id}.yml"

    def extract_face(self, frame):
        cv2 = self._load_cv2()
        try:
            height, width = frame.shape[:2]
            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            boxes = self._detector.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
            if len(boxes) != 1:
                return boxes, None
            x, y, face_width, face_height = boxes[0]
            margin = int(max(face_width, face_height) * 0.12)
            left, top = max(0, x - margin), max(0, y - margin)
            right = min(width, x + face_width + margin)
            bottom = min(height, y + face_height + margin)
            crop = cv2.equalizeHist(gray[top:bottom, left:right])
            return boxes, cv2.resize(
                crop, (160, 160), interpolation=cv2.INTER_CUBIC)
        except cv2.error as exc:
            raise RuntimeError(f"Could not process the camera frame: {exc}") from exc

    def enroll(self, employee_id, samples):
        cv2 = self._load_cv2()
        if len(samples) != self.REQUIRED_SAMPLES:
            raise ValueError(
                f"Face enrollment requires {self.REQUIRED_SAMPLES} clear samples.")
        if any(sample.shape != (160, 160) or sample.dtype != np.uint8
               for sample in samples):
            raise ValueError("Face samples must be normalized 160x160 grayscale images.")
        self.model_directory.mkdir(parents=True, exist_ok=True)
        model = cv2.face.LBPHFaceRecognizer_create()
        try:
            model.train(samples, np.ones(len(samples), dtype=np.int32))
        except cv2.error as exc:
            raise RuntimeError(f"Could not train the face template: {exc}") from exc
        final_path = self._model_path(employee_id, self.model_directory)
        temporary_path = final_path.with_name(
            f".{employee_id}.{uuid4().hex}.tmp.yml")
        try:
            model.write(str(temporary_path))
            os.replace(temporary_path, final_path)
        except (OSError, cv2.error) as exc:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            if isinstance(exc, cv2.error):
                raise RuntimeError(
                    f"Could not save the face template: {exc}") from exc
            raise
        self._models[employee_id] = model

    def has_profile(self, employee_id):
        return self._model_path(employee_id, self.model_directory).is_file()

    def matches(self, employee_id, frame):
        cv2 = self._load_cv2()
        if not self.has_profile(employee_id):
            return False
        _boxes, face = self.extract_face(frame)
        if face is None:
            return False
        model = self._models.get(employee_id)
        if model is None:
            model = cv2.face.LBPHFaceRecognizer_create()
            try:
                model.read(str(self._model_path(employee_id, self.model_directory)))
            except cv2.error as exc:
                raise RuntimeError(
                    f"Could not load the face template: {exc}") from exc
            self._models[employee_id] = model
        try:
            label, confidence = model.predict(face)
        except cv2.error as exc:
            raise RuntimeError(
                f"Could not compare the face template: {exc}") from exc
        return label == 1 and confidence <= self.MATCH_THRESHOLD

    def delete_profile(self, employee_id):
        path = self._model_path(employee_id, self.model_directory)
        self._models.pop(employee_id, None)
        try:
            path.unlink()
        except FileNotFoundError:
            pass
