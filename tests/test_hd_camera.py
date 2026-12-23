import tempfile
import unittest
from pathlib import Path

from features.hd_camera.camera_service import configure_resolution
from features.hd_camera.face_quality import BlinkChallenge
from features.hd_camera.secure_capture_store import SecureCaptureStore


class _Frame:
    def __init__(self, width, height):
        self.shape = (height, width, 3)


class _CV2:
    CAP_PROP_FRAME_WIDTH = 3
    CAP_PROP_FRAME_HEIGHT = 4


class _Capture:
    def __init__(self, supported_size):
        self.supported_size = supported_size
        self.requested_width = 640
        self.requested_height = 480

    def set(self, prop, value):
        if prop == _CV2.CAP_PROP_FRAME_WIDTH:
            self.requested_width = int(value)
        elif prop == _CV2.CAP_PROP_FRAME_HEIGHT:
            self.requested_height = int(value)
        return True

    def read(self):
        if (self.requested_width, self.requested_height) == self.supported_size:
            width, height = self.supported_size
        else:
            width, height = 640, 480
        return True, _Frame(width, height)


class _FakeCV2:
    COLOR_BGR2GRAY = 1
    CV_64F = 2

    @staticmethod
    def cvtColor(frame, _code):
        return frame

    @staticmethod
    def mean(_frame):
        return (100, 0, 0, 0)

    @staticmethod
    def Laplacian(_frame, _depth):
        class _Sharpness:
            @staticmethod
            def var():
                return 80
        return _Sharpness()


class _FaceDetector:
    def __init__(self, boxes):
        self.boxes = boxes

    def detectMultiScale(self, *_args, **_kwargs):
        return self.boxes


class HDCameraTests(unittest.TestCase):
    def test_resolution_negotiation_uses_and_reports_actual_1080p(self):
        size, frame = configure_resolution(_Capture((1920, 1080)), _CV2)
        self.assertEqual(size, (1920, 1080))
        self.assertEqual(frame.shape, (1080, 1920, 3))

    def test_resolution_negotiation_falls_back_to_actual_720p(self):
        size, frame = configure_resolution(_Capture((1280, 720)), _CV2)
        self.assertEqual(size, (1280, 720))
        self.assertEqual(frame.shape, (720, 1280, 3))

    def test_resolution_negotiation_reports_camera_default_when_hd_is_unsupported(self):
        size, frame = configure_resolution(_Capture((640, 480)), _CV2)
        self.assertEqual(size, (640, 480))
        self.assertEqual(frame.shape, (480, 640, 3))

    def test_quality_gate_rejects_multiple_faces(self):
        from features.hd_camera.face_quality import inspect_frame

        frame = _Frame(640, 480)
        quality = inspect_frame(
            _FakeCV2, _FaceDetector(((10, 10, 150, 150), (300, 10, 150, 150))),
            frame)
        self.assertFalse(quality.acceptable)
        self.assertIn("Multiple faces", quality.message)

    def test_blink_challenge_requires_open_closed_then_open_sequence(self):
        challenge = BlinkChallenge(required_open_frames=2, required_closed_frames=2)
        self.assertFalse(challenge.update(True))
        self.assertFalse(challenge.update(True))
        self.assertFalse(challenge.update(False))
        self.assertFalse(challenge.update(False))
        self.assertTrue(challenge.update(True))
        self.assertTrue(challenge.verified)

    def test_capture_store_requires_explicit_consent_before_encryption(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SecureCaptureStore(Path(directory))
            with self.assertRaises(PermissionError):
                store.save(b"not-a-real-photo", consent_granted=False)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
