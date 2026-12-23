import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

from features.employee_intelligence.models import (
    AttendanceConflictError,
    AttendanceRecord,
    Employee,
    EmployeeRepositoryError,
    EmployeeValidationError,
    FaceConsentRequiredError,
)
from features.employee_intelligence.employee_window import EmployeeIntelligenceWindow
from features.employee_intelligence.repository import JsonEmployeeRepository
from features.employee_intelligence.service import EmployeeService


class FakeFaceService:
    def __init__(self):
        self.profiles = set()
        self.match = True
        self.deleted = []

    def has_profile(self, employee_id):
        return employee_id in self.profiles

    def enroll(self, employee_id, _samples):
        self.profiles.add(employee_id)

    def matches(self, employee_id, _frame):
        return employee_id in self.profiles and self.match

    def delete_profile(self, employee_id):
        self.profiles.discard(employee_id)
        self.deleted.append(employee_id)


class EmployeeIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.data_path = Path(self.temp_dir.name) / "employees.json"
        self.repository = JsonEmployeeRepository(self.data_path)
        self.face_service = FakeFaceService()
        self.now = datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc)
        self.service = EmployeeService(
            self.repository, self.face_service, clock=lambda: self.now)
        self.service.seed_from_existing([{
            "emp_id": "EMP001",
            "name": "Asha Rao",
            "department": "IT",
            "status": "Active",
        }])

    def test_seeded_employees_start_offline_and_existing_data_is_not_overwritten(self):
        employee = self.service.get_employee("EMP001")
        self.assertEqual(employee.status, "Offline")
        self.service.create_employee("Ravi Shah", "HR", "Partner")

        reopened = EmployeeService(JsonEmployeeRepository(self.data_path))
        reopened.seed_from_existing([{
            "emp_id": "EMP001",
            "name": "Changed Name",
            "department": "Finance",
        }])

        self.assertEqual(len(reopened.list_employees()), 2)
        self.assertEqual(reopened.get_employee("EMP001").name, "Asha Rao")

    def test_team_name_is_optional_and_persists_across_updates(self):
        employee = self.service.create_employee(
            "Ravi Shah", "HR", "Partner", team_name="People Operations")
        self.assertEqual(employee.team_name, "People Operations")

        updated = self.service.update_employee(
            employee.employee_id, "Ravi Shah", "HR", "Partner",
            team_name="Talent")
        self.assertEqual(updated.team_name, "Talent")
        reopened = EmployeeService(JsonEmployeeRepository(self.data_path))
        self.assertEqual(
            reopened.get_employee(employee.employee_id).team_name, "Talent")

    def test_attendance_summary_shows_nine_hour_end_and_open_checkout(self):
        window = EmployeeIntelligenceWindow.__new__(EmployeeIntelligenceWindow)
        keys = (
            "employee_id", "name", "department", "team_name",
            "start", "expected_end", "check_out")
        window.attendance_summary_values = {key: Mock() for key in keys}
        employee = Employee(
            "EMP001", "Asha Rao", "IT", "Engineer", team_name="Platform")
        record = AttendanceRecord(
            "ATT001", "EMP001", "2026-02-01",
            "2026-02-01T09:00:00+00:00")

        window._update_attendance_summary(employee, record, True)

        window.attendance_summary_values["expected_end"].configure.assert_called_once_with(
            text="2026-02-01 06:00 PM")
        window.attendance_summary_values["check_out"].configure.assert_called_once_with(
            text="OPEN — checkout required")

    def test_check_in_and_check_out_preserve_each_verification_method(self):
        self.service.set_face_consent("EMP001", True)
        self.face_service.profiles.add("EMP001")
        check_in = self.service.check_in("EMP001", frame=object())

        with self.assertRaises(AttendanceConflictError):
            self.service.check_in("EMP001", manual_reason="duplicate attempt")

        self.service.change_status("EMP001", "Break", "Scheduled break")
        self.service.check_out("EMP001", manual_reason="Camera unavailable")
        record = self.service.attendance_history("EMP001")[0]

        self.assertEqual(check_in.verification_method, "face")
        self.assertEqual(record.verification_method, "face")
        self.assertEqual(record.check_out_method, "manual")
        self.assertIsNotNone(record.check_out_at)
        self.assertEqual(self.service.get_employee("EMP001").status, "Offline")
        checkout_event = next(
            event for event in self.service.audit_history()
            if event["action"] == "checked_out")
        self.assertEqual(
            checkout_event["detail"]["manual_reason"], "Camera unavailable")

    def test_status_changes_require_an_open_attendance_session(self):
        with self.assertRaises(EmployeeValidationError):
            self.service.change_status("EMP001", "Meeting", "Planning")

        self.service.check_in("EMP001", manual_reason="Manual check-in")
        with self.assertRaises(EmployeeValidationError):
            self.service.change_status("EMP001", "Offline", "End of day")

    def test_face_enrollment_and_verification_require_consent(self):
        with self.assertRaises(FaceConsentRequiredError):
            self.service.enroll_face("EMP001", [object()])

        self.service.set_face_consent("EMP001", True)
        self.service.enroll_face("EMP001", [object()])
        self.assertTrue(self.service.has_face_profile("EMP001"))

        self.face_service.match = False
        with self.assertRaises(FaceConsentRequiredError):
            self.service.check_in("EMP001", frame=object())

        self.service.set_face_consent("EMP001", False)
        self.assertFalse(self.service.has_face_profile("EMP001"))
        self.assertEqual(self.face_service.deleted, ["EMP001"])

    def test_shift_assignment_and_invalid_time_are_validated(self):
        with self.assertRaises(EmployeeValidationError):
            self.service.create_shift(
                "Day shift", "9 AM", "17:00", (0, 1, 2))

        shift = self.service.create_shift(
            "Day shift", "09:00", "17:00", (0, 1, 2))
        employee = self.service.assign_shift("EMP001", shift.shift_id)
        self.assertEqual(employee.shift_id, shift.shift_id)

    def test_corrupt_json_is_reported_instead_of_silently_reset(self):
        self.data_path.write_text("{broken", encoding="utf-8")
        with self.assertRaises(EmployeeRepositoryError):
            JsonEmployeeRepository(self.data_path)

    def test_employee_data_is_valid_json_after_atomic_persistence(self):
        self.service.create_employee("Ravi Shah", "HR", "Partner")
        with self.data_path.open("r", encoding="utf-8") as source:
            data = json.load(source)
        self.assertEqual(data["version"], 1)
        self.assertEqual(len(data["employees"]), 2)
        self.assertTrue(data["audit"])


if __name__ == "__main__":
    unittest.main()
