import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock

from components.core.jarvis import JarvisWindow
from features.employee_intelligence.repository import JsonEmployeeRepository
from features.employee_intelligence.service import EmployeeService


class FakeFaceService:
    def __init__(self):
        self.profiles = set()
        self.match = True

    def has_profile(self, employee_id):
        return employee_id in self.profiles

    def matches(self, employee_id, _frame):
        return employee_id in self.profiles and self.match

    def delete_profile(self, employee_id):
        self.profiles.discard(employee_id)


class StartupFaceAttendanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.now = datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc)
        self.face_service = FakeFaceService()
        self.service = EmployeeService(
            JsonEmployeeRepository(Path(self.temp_dir.name) / "employees.json"),
            face_service=self.face_service,
            clock=lambda: self.now,
        )
        self.service.seed_from_existing([{
            "emp_id": "EMP001",
            "name": "Asha Rao",
            "department": "IT",
        }])
        self.window = JarvisWindow.__new__(JarvisWindow)
        self.window._get_employee_service = Mock(return_value=self.service)

    def _consent_and_enroll(self):
        self.service.set_face_consent("EMP001", True)
        self.face_service.profiles.add("EMP001")

    def test_face_login_checks_in_once_and_keeps_checkout_open(self):
        self._consent_and_enroll()

        self.window._record_face_attendance("EMP001", object())

        record = self.service.current_attendance("EMP001")
        self.assertEqual(record.verification_method, "face")
        self.assertIsNone(record.check_out_at)
        self.assertIn("expected end 06:00 PM", self.window.face_attendance_notice)

        self.window._record_face_attendance("EMP001", object())
        self.now += timedelta(hours=9)

        self.assertEqual(len(self.service.attendance_history("EMP001")), 1)
        self.assertIsNone(
            self.service.current_attendance("EMP001").check_out_at)

    def test_attendance_is_not_written_without_consent_or_employee_template(self):
        self.window._record_face_attendance("EMP001", object())
        self.assertIn("consent is required", self.window.face_attendance_notice)
        self.assertEqual(self.service.attendance_history("EMP001"), ())

        self.service.set_face_consent("EMP001", True)
        self.window._record_face_attendance("EMP001", object())
        self.assertIn("enroll an employee Face ID", self.window.face_attendance_notice)
        self.assertEqual(self.service.attendance_history("EMP001"), ())


if __name__ == "__main__":
    unittest.main()
