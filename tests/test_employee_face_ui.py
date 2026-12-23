import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from features.employee_intelligence.employee_window import (
    EmployeeIntelligenceWindow,
)


class EmployeeFaceUiTests(unittest.TestCase):
    def _window(self, employee, enrolled=False, camera_mode=None):
        window = EmployeeIntelligenceWindow.__new__(EmployeeIntelligenceWindow)
        window.employees = [employee] if employee else []
        window.selected_employee_id = employee.employee_id if employee else None
        window.service = Mock()
        window.service.has_face_profile.return_value = enrolled
        window.camera_mode = camera_mode
        window.face_state = Mock()
        window.face_action_button = Mock()
        window.revoke_face_button = Mock()
        window.camera_stop_button = Mock()
        return window

    def test_face_controls_explain_consent_as_the_first_step(self):
        employee = SimpleNamespace(
            employee_id="EMP001", face_consent_at=None)
        window = self._window(employee)

        window._update_face_controls()

        window.face_state.configure.assert_called_once_with(
            text="CONSENT REQUIRED", fg=unittest.mock.ANY)
        window.face_action_button.configure.assert_called_once_with(
            text="RECORD CONSENT", state="normal")
        window.revoke_face_button.configure.assert_called_once_with(
            state="disabled")
        window.camera_stop_button.pack_forget.assert_called_once_with()

    def test_enrolled_employee_gets_a_clear_replace_action(self):
        employee = SimpleNamespace(
            employee_id="EMP001", face_consent_at="2026-01-01T00:00:00Z")
        window = self._window(employee, enrolled=True)

        window._update_face_controls()

        window.face_state.configure.assert_called_once_with(
            text="FACE ID READY", fg=unittest.mock.ANY)
        window.face_action_button.configure.assert_called_once_with(
            text="REPLACE FACE ID", state="normal")
        window.revoke_face_button.configure.assert_called_once_with(
            state="normal")

    def test_consent_is_recorded_before_camera_enrollment_starts(self):
        employee = SimpleNamespace(
            employee_id="EMP001", name="Asha Rao", face_consent_at=None)
        window = EmployeeIntelligenceWindow.__new__(EmployeeIntelligenceWindow)
        window._selected_employee = Mock(return_value=employee)
        window.service = Mock()
        window.service.has_face_profile.return_value = False
        window.window = Mock()
        window._refresh_all = Mock()
        window.camera_status = Mock()
        window._start_camera = Mock()

        with patch(
                "features.employee_intelligence.employee_window.messagebox.askyesno",
                return_value=True):
            window._enroll_face()

        window.service.set_face_consent.assert_called_once_with(
            "EMP001", True)
        window._refresh_all.assert_called_once_with()
        window._start_camera.assert_not_called()
        window.camera_status.configure.assert_called_once_with(
            text="Consent recorded. Click START ENROLLMENT when ready.",
            fg=unittest.mock.ANY)

    def test_active_camera_disables_enrollment_and_offers_stop_control(self):
        employee = SimpleNamespace(
            employee_id="EMP001", face_consent_at="2026-01-01T00:00:00Z")
        window = self._window(employee, camera_mode="enroll")

        window._update_face_controls()

        window.face_action_button.configure.assert_called_once_with(
            text="ENROLLING...", state="disabled")
        window.revoke_face_button.configure.assert_called_once_with(
            state="disabled")
        window.camera_stop_button.pack.assert_called_once_with(
            side="right", padx=4)


if __name__ == "__main__":
    unittest.main()
