"""Local employee-photo path mapping; source image files remain unchanged."""

import json
import os
from pathlib import Path
import tempfile
import threading

from PIL import Image


SUPPORTED_PHOTO_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png", ".webp"}


class EmployeePhotoStore:
    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self._photos = self._load()

    def _load(self):
        if not self.path.exists():
            return {}
        try:
            with self.path.open("r", encoding="utf-8") as source:
                photos = json.load(source)
        except (OSError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"Could not read employee photo mappings at {self.path}: {exc}") from exc
        if (not isinstance(photos, dict)
                or any(not isinstance(key, str) or not isinstance(value, str)
                       for key, value in photos.items())):
            raise ValueError(f"Employee photo mappings are invalid in {self.path}.")
        return photos

    def get_path(self, employee_id):
        with self._lock:
            value = self._photos.get(employee_id)
        return Path(value) if value else None

    def set_path(self, employee_id, photo_path):
        source_path = Path(photo_path).expanduser().resolve(strict=True)
        if not source_path.is_file():
            raise ValueError("Select an image file for the employee photo.")
        if source_path.suffix.casefold() not in SUPPORTED_PHOTO_SUFFIXES:
            raise ValueError("Use a PNG, JPEG, BMP, or WebP employee photo.")
        try:
            with Image.open(source_path) as image:
                image.verify()
        except (OSError, ValueError) as exc:
            raise ValueError(f"Could not read the selected employee photo: {exc}") from exc

        with self._lock:
            updated = dict(self._photos)
            updated[employee_id] = str(source_path)
            self._write(updated)
            self._photos = updated

    def remove(self, employee_id):
        with self._lock:
            if employee_id not in self._photos:
                return False
            updated = dict(self._photos)
            updated.pop(employee_id)
            self._write(updated)
            self._photos = updated
            return True

    def _write(self, photos):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", newline="\n",
                    dir=self.path.parent, prefix=f".{self.path.name}.",
                    suffix=".tmp", delete=False) as target:
                temporary_path = Path(target.name)
                json.dump(photos, target, ensure_ascii=False, indent=2)
                target.write("\n")
                target.flush()
                os.fsync(target.fileno())
            os.replace(temporary_path, self.path)
        except OSError as exc:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()
            raise OSError(f"Could not save employee photo mappings: {exc}") from exc
