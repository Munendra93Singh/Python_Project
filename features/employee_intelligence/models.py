"""Typed records and domain errors for employee intelligence."""

from dataclasses import dataclass


EMPLOYEE_STATUSES = ("Active", "Break", "Meeting", "Offline")


class EmployeeIntelligenceError(Exception):
    """Base error for employee-management operations."""


class EmployeeValidationError(EmployeeIntelligenceError, ValueError):
    """Raised when an employee, shift, or attendance value is invalid."""


class EmployeeNotFoundError(EmployeeIntelligenceError, LookupError):
    """Raised when an employee or shift does not exist."""


class AttendanceConflictError(EmployeeIntelligenceError):
    """Raised when attendance transitions are invalid."""


class FaceConsentRequiredError(EmployeeIntelligenceError):
    """Raised when face data is used without recorded employee consent."""


class EmployeeRepositoryError(EmployeeIntelligenceError):
    """Raised when employee data cannot be safely loaded or saved."""


@dataclass(frozen=True)
class Employee:
    employee_id: str
    name: str
    department: str
    role: str
    status: str = "Offline"
    shift_id: str | None = None
    face_consent_at: str | None = None
    created_at: str = ""
    team_name: str = ""


@dataclass(frozen=True)
class Shift:
    shift_id: str
    name: str
    start_time: str
    end_time: str
    weekdays: tuple[int, ...] = (0, 1, 2, 3, 4)


@dataclass(frozen=True)
class AttendanceRecord:
    attendance_id: str
    employee_id: str
    attendance_date: str
    check_in_at: str
    check_out_at: str | None = None
    verification_method: str = "manual"
    check_out_method: str | None = None
