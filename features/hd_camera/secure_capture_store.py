"""User-scoped Windows DPAPI storage for newly captured photo samples."""

import ctypes
import os
from ctypes import wintypes
from pathlib import Path
import tempfile
import uuid


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def protect_for_current_user(data):
    """Encrypt bytes with Windows DPAPI, bound to the current user account."""
    if os.name != "nt":
        raise OSError("Encrypted photo storage requires Windows DPAPI.")
    if not data:
        raise ValueError("Photo data is empty.")

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    crypt32.CryptProtectData.argtypes = (
        ctypes.POINTER(_DataBlob), wintypes.LPCWSTR, ctypes.c_void_p,
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(_DataBlob),
    )
    crypt32.CryptProtectData.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = (ctypes.c_void_p,)
    kernel32.LocalFree.restype = ctypes.c_void_p

    source_buffer = ctypes.create_string_buffer(data)
    source = _DataBlob(
        len(data), ctypes.cast(source_buffer, ctypes.POINTER(ctypes.c_byte)))
    encrypted = _DataBlob()
    if not crypt32.CryptProtectData(
            ctypes.byref(source), "Jarvis HD camera photo", None, None, None,
            0x1, ctypes.byref(encrypted)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(encrypted.pbData, encrypted.cbData)
    finally:
        kernel32.LocalFree(encrypted.pbData)


class SecureCaptureStore:
    def __init__(self, directory):
        self.directory = Path(directory)

    def save(self, png_data, consent_granted):
        if not consent_granted:
            raise PermissionError("Explicit photo-capture consent is required.")
        encrypted = protect_for_current_user(png_data)
        self.directory.mkdir(parents=True, exist_ok=True)
        destination = self.directory / f"capture_{uuid.uuid4().hex}.jdpapi"
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                    mode="wb", dir=self.directory, prefix=".capture_",
                    suffix=".tmp", delete=False) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(encrypted)
                temporary.flush()
                os.fsync(temporary.fileno())
            os.replace(temporary_path, destination)
        except OSError:
            if temporary_path and temporary_path.exists():
                temporary_path.unlink()
            raise
        return destination

    def remove(self, path):
        target = Path(path).resolve()
        if target.parent != self.directory.resolve() or target.suffix != ".jdpapi":
            raise ValueError("Refusing to remove a file outside the encrypted capture store.")
        target.unlink(missing_ok=True)
