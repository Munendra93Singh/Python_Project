"""Atomic JSON persistence for employee profiles and attendance history."""

from copy import deepcopy
from datetime import datetime
import json
import os
from pathlib import Path
import re
import threading
from uuid import uuid4

from .models import (
    AttendanceRecord,
    AttendanceConflictError,
    EMPLOYEE_STATUSES,
    Employee,
    EmployeeNotFoundError,
    EmployeeRepositoryError,
    Shift,
)


DATA_VERSION = 1
COLLECTIONS = ("employees", "shifts", "attendance", "status_history", "audit")


def _empty_document():
    return {
        "version": DATA_VERSION,
        "employees": [],
        "shifts": [],
        "attendance": [],
        "status_history": [],
        "audit": [],
    }


def _employee_from_dict(value):
    return Employee(**value)


def _shift_from_dict(value):
    return Shift(
        shift_id=value["shift_id"],
        name=value["name"],
        start_time=value["start_time"],
        end_time=value["end_time"],
        weekdays=tuple(value.get("weekdays", (0, 1, 2, 3, 4))),
    )


def _attendance_from_dict(value):
    return AttendanceRecord(**value)


class JsonEmployeeRepository:
    """Stores the new employee domain separately from existing Jarvis JSON files."""

    def __init__(self, path):
        self.path = Path(path)
        self._lock = threading.RLock()
        self._document = self._load()

    def _load(self):
        if not self.path.exists():
            return _empty_document()
        try:
            with self.path.open("r", encoding="utf-8") as source:
                document = json.load(source)
        except (OSError, json.JSONDecodeError) as exc:
            raise EmployeeRepositoryError(
                f"Could not read employee data at {self.path}: {exc}") from exc
        if not isinstance(document, dict) or document.get("version") != DATA_VERSION:
            raise EmployeeRepositoryError(
                f"Unsupported employee data format in {self.path}.")
        if any(not isinstance(document.get(key), list) for key in COLLECTIONS):
            raise EmployeeRepositoryError(
                f"Employee data collections are invalid in {self.path}.")
        try:
            employees = [_employee_from_dict(row)
                         for row in document["employees"]]
            for employee in employees:
                if not re.fullmatch(r"[A-Za-z0-9_-]+", employee.employee_id):
                    raise ValueError(
                        f"Invalid employee ID {employee.employee_id!r}.")
                if employee.status not in EMPLOYEE_STATUSES:
                    raise ValueError(f"Unknown status {employee.status}.")
            for row in document["shifts"]:
                _shift_from_dict(row)
            for row in document["attendance"]:
                _attendance_from_dict(row)
            for collection in ("status_history", "audit"):
                if any(not isinstance(row, dict) for row in document[collection]):
                    raise TypeError(f"{collection} entries must be objects.")
        except (KeyError, TypeError, ValueError) as exc:
            raise EmployeeRepositoryError(
                f"Employee data records are invalid in {self.path}: {exc}") from exc
        return document

    def _commit(self, change):
        with self._lock:
            updated = deepcopy(self._document)
            result = change(updated)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary_path = self.path.with_name(
                f".{self.path.name}.{uuid4().hex}.tmp")
            try:
                with temporary_path.open("w", encoding="utf-8", newline="\n") as target:
                    json.dump(updated, target, ensure_ascii=False, indent=2)
                    target.write("\n")
                    target.flush()
                    os.fsync(target.fileno())
                os.replace(temporary_path, self.path)
            except OSError as exc:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass
                raise EmployeeRepositoryError(
                    f"Could not save employee data at {self.path}: {exc}") from exc
            self._document = updated
            return result

    @staticmethod
    def _require_employee(document, employee_id):
        employee = next(
            (row for row in document["employees"]
             if row["employee_id"] == employee_id), None)
        if employee is None:
            raise EmployeeNotFoundError(f"Employee {employee_id} was not found.")
        return employee

    @staticmethod
    def _audit(document, actor, action, employee_id, occurred_at, detail=None):
        document["audit"].append({
            "event_id": uuid4().hex,
            "occurred_at": occurred_at,
            "actor": actor,
            "action": action,
            "employee_id": employee_id,
            "detail": detail or {},
        })

    @staticmethod
    def _set_status(document, employee, status, occurred_at, actor, reason):
        previous = employee["status"]
        employee["status"] = status
        if previous != status:
            document["status_history"].append({
                "event_id": uuid4().hex,
                "employee_id": employee["employee_id"],
                "previous_status": previous,
                "status": status,
                "occurred_at": occurred_at,
                "actor": actor,
                "reason": reason,
            })

    def seed_employees(self, employees):
        now = datetime.now().astimezone().isoformat(timespec="seconds")

        def change(document):
            if document["employees"]:
                return False
            for employee in employees:
                data = employee.__dict__.copy()
                data["created_at"] = data.get("created_at") or now
                document["employees"].append(data)
            return bool(employees)

        return self._commit(change)

    def list_employees(self):
        with self._lock:
            return tuple(_employee_from_dict(row) for row in self._document["employees"])

    def get_employee(self, employee_id):
        with self._lock:
            row = next(
                (item for item in self._document["employees"]
                 if item["employee_id"] == employee_id), None)
            return _employee_from_dict(row) if row else None

    def add_employee(self, employee, actor, occurred_at):
        def change(document):
            if any(row["employee_id"] == employee.employee_id
                   for row in document["employees"]):
                raise EmployeeRepositoryError(
                    f"Employee ID {employee.employee_id} already exists.")
            if any(row["name"].casefold() == employee.name.casefold()
                   for row in document["employees"]):
                raise EmployeeRepositoryError(
                    f"Employee {employee.name} already exists.")
            document["employees"].append(employee.__dict__.copy())
            self._audit(document, actor, "employee_created",
                        employee.employee_id, occurred_at)
            return employee

        return self._commit(change)

    def update_employee(self, employee_id, name, department, role, actor,
                        occurred_at, team_name=""):
        def change(document):
            employee = self._require_employee(document, employee_id)
            duplicate = next(
                (row for row in document["employees"]
                 if row["employee_id"] != employee_id
                 and row["name"].casefold() == name.casefold()), None)
            if duplicate:
                raise EmployeeRepositoryError(
                    f"Employee {name} already exists.")
            employee.update({
                "name": name,
                "department": department,
                "role": role,
                "team_name": team_name,
            })
            self._audit(document, actor, "employee_updated", employee_id,
                        occurred_at)
            return _employee_from_dict(employee)

        return self._commit(change)

    def update_status(self, employee_id, status, actor, occurred_at, reason):
        def change(document):
            employee = self._require_employee(document, employee_id)
            self._set_status(
                document, employee, status, occurred_at, actor, reason)
            self._audit(document, actor, "status_changed", employee_id,
                        occurred_at, {"status": status, "reason": reason})
            return _employee_from_dict(employee)

        return self._commit(change)

    def set_face_consent(self, employee_id, consent_at, actor, occurred_at):
        def change(document):
            employee = self._require_employee(document, employee_id)
            employee["face_consent_at"] = consent_at
            action = "face_consent_granted" if consent_at else "face_consent_revoked"
            self._audit(document, actor, action, employee_id, occurred_at)
            return _employee_from_dict(employee)

        return self._commit(change)

    def record_face_enrollment(self, employee_id, actor, occurred_at):
        def change(document):
            self._require_employee(document, employee_id)
            self._audit(document, actor, "face_template_enrolled",
                        employee_id, occurred_at,
                        {"raw_photos_retained": False})

        self._commit(change)

    def list_shifts(self):
        with self._lock:
            return tuple(_shift_from_dict(row) for row in self._document["shifts"])

    def add_shift(self, shift, actor, occurred_at):
        def change(document):
            if any(row["shift_id"] == shift.shift_id
                   for row in document["shifts"]):
                raise EmployeeRepositoryError(
                    f"Shift ID {shift.shift_id} already exists.")
            if any(row["name"].casefold() == shift.name.casefold()
                   for row in document["shifts"]):
                raise EmployeeRepositoryError(
                    f"Shift {shift.name} already exists.")
            row = shift.__dict__.copy()
            row["weekdays"] = list(shift.weekdays)
            document["shifts"].append(row)
            self._audit(document, actor, "shift_created", "", occurred_at,
                        {"shift_id": shift.shift_id, "name": shift.name})
            return shift

        return self._commit(change)

    def assign_shift(self, employee_id, shift_id, actor, occurred_at):
        def change(document):
            employee = self._require_employee(document, employee_id)
            shift = next(
                (row for row in document["shifts"]
                 if row["shift_id"] == shift_id), None) if shift_id else None
            if shift_id and shift is None:
                raise EmployeeNotFoundError(f"Shift {shift_id} was not found.")
            employee["shift_id"] = shift_id
            self._audit(document, actor, "shift_assigned", employee_id,
                        occurred_at, {"shift_id": shift_id})
            return _employee_from_dict(employee)

        return self._commit(change)

    def check_in(self, employee_id, occurred_at, attendance_date,
                 verification_method, actor, manual_reason=None):
        def change(document):
            employee = self._require_employee(document, employee_id)
            open_record = next(
                (row for row in document["attendance"]
                 if row["employee_id"] == employee_id
                 and row["check_out_at"] is None), None)
            if open_record:
                raise AttendanceConflictError(
                    f"{employee['name']} already has an open attendance session.")
            record = AttendanceRecord(
                attendance_id=uuid4().hex,
                employee_id=employee_id,
                attendance_date=attendance_date,
                check_in_at=occurred_at,
                verification_method=verification_method,
            )
            document["attendance"].append(record.__dict__.copy())
            self._set_status(
                document, employee, "Active", occurred_at, actor, "check_in")
            self._audit(document, actor, "checked_in", employee_id,
                        occurred_at, {
                            "method": verification_method,
                            "manual_reason": manual_reason,
                        })
            return record

        return self._commit(change)

    def check_out(self, employee_id, occurred_at, verification_method, actor,
                  manual_reason=None):
        def change(document):
            employee = self._require_employee(document, employee_id)
            open_record = next(
                (row for row in reversed(document["attendance"])
                 if row["employee_id"] == employee_id
                 and row["check_out_at"] is None), None)
            if open_record is None:
                raise AttendanceConflictError(
                    f"{employee['name']} has no open attendance session.")
            open_record["check_out_at"] = occurred_at
            open_record["check_out_method"] = verification_method
            self._set_status(
                document, employee, "Offline", occurred_at, actor, "check_out")
            self._audit(document, actor, "checked_out", employee_id,
                        occurred_at, {
                            "method": verification_method,
                            "manual_reason": manual_reason,
                        })
            return _attendance_from_dict(open_record)

        return self._commit(change)

    def get_open_attendance(self, employee_id):
        with self._lock:
            row = next(
                (item for item in reversed(self._document["attendance"])
                 if item["employee_id"] == employee_id
                 and item["check_out_at"] is None), None)
            return _attendance_from_dict(row) if row else None

    def list_attendance(self, employee_id, limit=100):
        with self._lock:
            rows = [
                row for row in self._document["attendance"]
                if row["employee_id"] == employee_id
            ]
            rows.sort(key=lambda row: row["check_in_at"], reverse=True)
            return tuple(_attendance_from_dict(row) for row in rows[:limit])

    def list_status_history(self, employee_id, limit=100):
        with self._lock:
            rows = [
                row for row in self._document["status_history"]
                if row["employee_id"] == employee_id
            ]
            rows.sort(key=lambda row: row["occurred_at"], reverse=True)
            return tuple(deepcopy(rows[:limit]))

    def list_audit_events(self, limit=100):
        with self._lock:
            return tuple(deepcopy(self._document["audit"][-limit:][::-1]))
