"""Local face detection, enrollment, and LBPH profile matching."""

from pathlib import Path

import numpy as np
from PIL import Image


class FaceRecognizer:
    """Keeps face detection and the local admin recognition profile together."""

    IMAGE_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png"}

    def __init__(self, cv2, profile_path, reference_photo_dir=None):
        if not hasattr(cv2, "face"):
            raise RuntimeError(
                "Install opencv-contrib-python-headless to enable face recognition.")
        self.cv2 = cv2
        self.profile_path = Path(profile_path)
        self.reference_photo_dir = Path(reference_photo_dir) if reference_photo_dir else None
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        self.detector = cv2.CascadeClassifier(str(cascade_path))
        if self.detector.empty():
            raise RuntimeError("OpenCV face detector data is unavailable.")
        self.model = cv2.face.LBPHFaceRecognizer_create()
        self.has_profile = False
        self.reference_photo_count = 0
        self.skipped_photo_count = 0
        if self.reference_photo_dir and self.reference_photo_dir.is_dir():
            self._train_from_reference_photos()
        if not self.has_profile and self.profile_path.is_file():
            self.model.read(str(self.profile_path))
            self.has_profile = True

    def detect(self, frame):
        """Return detected face boxes and a normalized crop when exactly one is found."""
        cv2 = self.cv2
        height, width = frame.shape[:2]
        gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
        boxes = self.detector.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
        if len(boxes) != 1:
            return boxes, None
        x, y, face_width, face_height = boxes[0]
        margin = int(max(face_width, face_height) * 0.12)
        left, top = max(0, x - margin), max(0, y - margin)
        right = min(width, x + face_width + margin)
        bottom = min(height, y + face_height + margin)
        face = cv2.equalizeHist(gray[top:bottom, left:right])
        return boxes, cv2.resize(face, (160, 160), interpolation=cv2.INTER_CUBIC)

    def _train_from_reference_photos(self):
        samples = []
        photo_paths = sorted(
            path for path in self.reference_photo_dir.iterdir()
            if path.is_file() and path.suffix.lower() in self.IMAGE_SUFFIXES)
        for photo_path in photo_paths:
            try:
                with Image.open(photo_path) as source:
                    frame = np.asarray(source.convert("RGB"))
            except OSError:
                self.skipped_photo_count += 1
                continue
            _boxes, face = self.detect(frame)
            if face is None:
                self.skipped_photo_count += 1
                continue
            samples.append(face)

        if not samples:
            return
        self.model.train(samples, np.ones(len(samples), dtype=np.int32))
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        self.model.write(str(self.profile_path))
        self.reference_photo_count = len(samples)
        self.has_profile = True

    def enroll(self, samples):
        if len(samples) != 12:
            raise ValueError("Admin enrollment requires exactly 12 face samples.")
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        self.model = self.cv2.face.LBPHFaceRecognizer_create()
        self.model.train(samples, np.full(len(samples), 1, dtype=np.int32))
        self.model.write(str(self.profile_path))
        self.has_profile = True

    def matches(self, face):
        if not self.has_profile:
            return False
        label, confidence = self.model.predict(face)
        return label == 1 and confidence <= 70
