"""Validation and business rules for employee and attendance operations."""

from datetime import datetime
import os
from pathlib import Path
import re

from .models import (
    EMPLOYEE_STATUSES,
    Employee,
    EmployeeIntelligenceError,
    EmployeeNotFoundError,
    EmployeeRepositoryError,
    EmployeeValidationError,
    FaceConsentRequiredError,
    Shift,
)


def local_data_root():
    """Keep employee and biometric data outside the source repository."""
    app_data = os.environ.get("LOCALAPPDATA")
    if app_data:
        return Path(app_data) / "JarvisAI"
    return Path.home() / "AppData" / "Local" / "JarvisAI"


class EmployeeService:
    def __init__(self, repository, face_service=None, clock=None):
        self.repository = repository
        self.face_service = face_service
        self.clock = clock or (lambda: datetime.now().astimezone())

    def _now(self):
        return self.clock()

    def _timestamp(self):
        return self._now().isoformat(timespec="seconds")

    def seed_from_existing(self, people):
        seed = []
        for person in people:
            name = self._required_text(person.get("name"), "Employee name")
            employee_id = self._required_text(person.get("emp_id"), "Employee ID")
            if not re.fullmatch(r"[A-Za-z0-9_-]+", employee_id):
                raise EmployeeValidationError(
                    f"Employee ID {employee_id!r} contains unsupported characters.")
            seed.append(Employee(
                employee_id=employee_id,
                name=name,
                department=self._required_text(
                    person.get("department", "General"), "Department"),
                role=self._required_text(person.get("role", "Employee"), "Role"),
                status="Offline",
                created_at=self._timestamp(),
                team_name=self._optional_text(
                    person.get("team_name"), "Team name"),
            ))
        self.repository.seed_employees(seed)

    @staticmethod
    def _required_text(value, label, maximum=100):
        if not isinstance(value, str):
            raise EmployeeValidationError(f"{label} must be text.")
        cleaned = value.strip()
        if not cleaned:
            raise EmployeeValidationError(f"{label} is required.")
        if len(cleaned) > maximum:
            raise EmployeeValidationError(f"{label} must be {maximum} characters or fewer.")
        return cleaned

    @staticmethod
    def _optional_text(value, label, maximum=100):
        if value is None:
            return ""
        if not isinstance(value, str):
            raise EmployeeValidationError(f"{label} must be text.")
        cleaned = value.strip()
        if len(cleaned) > maximum:
            raise EmployeeValidationError(
                f"{label} must be {maximum} characters or fewer.")
        return cleaned

    def create_employee(self, name, department, role, actor="admin",
                        team_name=""):
        name = self._required_text(name, "Employee name")
        department = self._required_text(department, "Department")
        role = self._required_text(role, "Role")
        team_name = self._optional_text(team_name, "Team name")
        ids = [
            int(match.group(1))
            for employee in self.repository.list_employees()
            if (match := re.fullmatch(r"EMP(\d+)", employee.employee_id))
        ]
        employee_id = f"EMP{max(ids, default=0) + 1:03d}"
        employee = Employee(
            employee_id=employee_id,
            name=name,
            department=department,
            role=role,
            status="Offline",
            created_at=self._timestamp(),
            team_name=team_name,
        )
        return self.repository.add_employee(
            employee, actor, self._timestamp())

    def get_employee(self, employee_id):
        employee = self.repository.get_employee(employee_id)
        if employee is None:
            raise EmployeeNotFoundError(f"Employee {employee_id} was not found.")
        return employee

    def list_employees(self):
        return self.repository.list_employees()

    def update_employee(self, employee_id, name, department, role, actor="admin",
                        team_name=""):
        name = self._required_text(name, "Employee name")
        department = self._required_text(department, "Department")
        role = self._required_text(role, "Role")
        team_name = self._optional_text(team_name, "Team name")
        self.get_employee(employee_id)
        return self.repository.update_employee(
            employee_id, name, department, role, actor, self._timestamp(),
            team_name)

    def list_shifts(self):
        return self.repository.list_shifts()

    def create_shift(self, name, start_time, end_time, weekdays, actor="admin"):
        name = self._required_text(name, "Shift name")
        for label, value in (("Start time", start_time), ("End time", end_time)):
            try:
                datetime.strptime(value, "%H:%M")
            except (TypeError, ValueError) as exc:
                raise EmployeeValidationError(
                    f"{label} must use 24-hour HH:MM format.") from exc
        if start_time == end_time:
            raise EmployeeValidationError("Shift start and end times must differ.")
        if not weekdays or any(day not in range(7) for day in weekdays):
            raise EmployeeValidationError("Select at least one valid shift weekday.")
        shift_ids = [
            int(match.group(1))
            for shift in self.repository.list_shifts()
            if (match := re.fullmatch(r"SHIFT(\d+)", shift.shift_id))
        ]
        shift = Shift(
            shift_id=f"SHIFT{max(shift_ids, default=0) + 1:03d}",
            name=name,
            start_time=start_time,
            end_time=end_time,
            weekdays=tuple(sorted(set(weekdays))),
        )
        return self.repository.add_shift(shift, actor, self._timestamp())

    def assign_shift(self, employee_id, shift_id, actor="admin"):
        return self.repository.assign_shift(
            employee_id, shift_id, actor, self._timestamp())

    def change_status(self, employee_id, status, reason, actor="admin"):
        self.get_employee(employee_id)
        if status not in EMPLOYEE_STATUSES:
            raise EmployeeValidationError(
                f"Status must be one of: {', '.join(EMPLOYEE_STATUSES)}.")
        reason = self._required_text(reason, "Status-change reason", maximum=240)
        open_attendance = self.repository.get_open_attendance(employee_id)
        if status == "Offline" and open_attendance:
            raise EmployeeValidationError(
                "Check out before setting an employee to Offline.")
        if status != "Offline" and not open_attendance:
            raise EmployeeValidationError(
                "Check in before setting a working status.")
        return self.repository.update_status(
            employee_id, status, actor, self._timestamp(), reason)

    def set_face_consent(self, employee_id, consent, actor="admin"):
        if not isinstance(consent, bool):
            raise EmployeeValidationError("Face consent must be explicitly granted or revoked.")
        self.get_employee(employee_id)
        consent_at = self._timestamp() if consent else None
        employee = self.repository.set_face_consent(
            employee_id, consent_at, actor, self._timestamp())
        if not consent and self.face_service:
            try:
                self.face_service.delete_profile(employee_id)
            except OSError as exc:
                raise EmployeeRepositoryError(
                    "Face consent was revoked, but the stored template could "
                    f"not be deleted: {exc}") from exc
        return employee

    def enroll_face(self, employee_id, samples, actor="admin"):
        employee = self.get_employee(employee_id)
        if not employee.face_consent_at:
            raise FaceConsentRequiredError(
                "Record the employee's consent before face enrollment.")
        if not self.face_service:
            raise EmployeeValidationError("Face recognition is unavailable.")
        self.face_service.enroll(employee_id, samples)
        try:
            self.repository.record_face_enrollment(
                employee_id, actor, self._timestamp())
        except EmployeeIntelligenceError as exc:
            try:
                self.face_service.delete_profile(employee_id)
            except OSError as cleanup_error:
                raise EmployeeRepositoryError(
                    f"{exc}; face template cleanup also failed: "
                    f"{cleanup_error}") from cleanup_error
            raise

    def has_face_profile(self, employee_id):
        employee = self.get_employee(employee_id)
        return bool(
            employee.face_consent_at
            and self.face_service
            and self.face_service.has_profile(employee_id))

    def face_matches(self, employee_id, frame):
        employee = self.get_employee(employee_id)
        if not employee.face_consent_at:
            raise FaceConsentRequiredError(
                "The employee has not consented to face recognition.")
        if not self.face_service:
            raise EmployeeValidationError("Face recognition is unavailable.")
        return self.face_service.matches(employee_id, frame)

    def _attendance_method(self, employee_id, frame, manual_reason):
        employee = self.get_employee(employee_id)
        if frame is not None:
            if not employee.face_consent_at:
                raise FaceConsentRequiredError(
                    "The employee has not consented to face recognition.")
            if not self.face_service or not self.face_service.matches(employee_id, frame):
                raise FaceConsentRequiredError("The face did not match this employee.")
            return "face", None
        if not isinstance(manual_reason, str) or not manual_reason.strip():
            raise FaceConsentRequiredError(
                "A face match or a documented manual-attendance reason is required.")
        return "manual", self._required_text(
            manual_reason, "Manual-attendance reason", maximum=240)

    def check_in(self, employee_id, frame=None, manual_reason=None, actor="admin"):
        method, reason = self._attendance_method(
            employee_id, frame, manual_reason)
        now = self._now()
        return self.repository.check_in(
            employee_id, now.isoformat(timespec="seconds"),
            now.date().isoformat(), method, actor, reason)

    def check_out(self, employee_id, frame=None, manual_reason=None, actor="admin"):
        method, reason = self._attendance_method(
            employee_id, frame, manual_reason)
        now = self._timestamp()
        return self.repository.check_out(
            employee_id, now, method, actor, reason)

    def current_attendance(self, employee_id):
        self.get_employee(employee_id)
        return self.repository.get_open_attendance(employee_id)

    def attendance_history(self, employee_id, limit=100):
        self.get_employee(employee_id)
        return self.repository.list_attendance(employee_id, limit)

    def status_history(self, employee_id, limit=100):
        self.get_employee(employee_id)
        return self.repository.list_status_history(employee_id, limit)

    def audit_history(self, limit=100):
        return self.repository.list_audit_events(limit)
