import tempfile
import unittest
from pathlib import Path

from PIL import Image

from features.employee_intelligence.photo_store import EmployeePhotoStore


class EmployeePhotoStoreTests(unittest.TestCase):
    def test_photo_mapping_persists_by_employee_identity_without_copying_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "employee.png"
            Image.new("RGB", (20, 20), "#25d8f2").save(source)
            store_path = root / "data" / "employee_photos.json"

            store = EmployeePhotoStore(store_path)
            store.set_path("EMP001", source)

            reopened = EmployeePhotoStore(store_path)
            self.assertEqual(reopened.get_path("EMP001"), source.resolve())
            self.assertTrue(source.is_file())
            self.assertTrue(store_path.is_file())

    def test_remove_forgets_mapping_but_does_not_delete_original_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "employee.jpg"
            Image.new("RGB", (20, 20), "#25d8f2").save(source)
            store = EmployeePhotoStore(root / "employee_photos.json")
            store.set_path("EMP001", source)

            self.assertTrue(store.remove("EMP001"))
            self.assertIsNone(store.get_path("EMP001"))
            self.assertTrue(source.is_file())

    def test_invalid_photo_is_rejected_without_adding_a_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            invalid_photo = root / "not-an-image.png"
            invalid_photo.write_text("invalid", encoding="utf-8")
            store = EmployeePhotoStore(root / "employee_photos.json")

            with self.assertRaises(ValueError):
                store.set_path("EMP001", invalid_photo)
            self.assertIsNone(store.get_path("EMP001"))


if __name__ == "__main__":
    unittest.main()
