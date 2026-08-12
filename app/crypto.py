"""Encrypts secrets (the Jellyfin password) at rest, where the OS provides
a way to do so.

This is reversible encryption, not hashing -- Jellyfin's login API needs the
real password to authenticate, so a one-way hash would make login
impossible.

On Windows, DPAPI (CryptProtectData/CryptUnprotectData) encrypts the value
with a key derived from the current Windows user's login credentials, so
the encrypted blob in config.json is useless to anyone without access to
this Windows account (copying config.json elsewhere won't decrypt it).

DPAPI is a Windows-only API with no equivalent in the stdlib for other
platforms. On Linux/Mac, encrypt() is a no-op that returns the plaintext
password unchanged -- it's stored as-is in config.json on those platforms
(a real, documented limitation, not silently swept under the rug -- see
README's Jellyfin section and the in-app warning shown when saving a
password on a non-Windows build).
"""
import base64
import sys

PREFIX = "dpapi:"  # marks a value in config.json as a DPAPI-protected blob

IS_WINDOWS = sys.platform == "win32"

if IS_WINDOWS:
    import ctypes
    import ctypes.wintypes as wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _to_blob(data: bytes):
        buf = ctypes.create_string_buffer(data, len(data))
        blob = DATA_BLOB()
        blob.cbData = len(data)
        blob.pbData = ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))
        return blob, buf  # caller must keep buf alive until the API call returns

    def _from_blob(blob):
        try:
            return ctypes.string_at(blob.pbData, blob.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(blob.pbData)


def encrypt(plaintext: str) -> str:
    """Returns a "dpapi:<base64>" string on Windows, or the plaintext
    unchanged on platforms without a DPAPI equivalent. Empty input -> ""."""
    if not plaintext:
        return ""
    if not IS_WINDOWS:
        return plaintext
    in_blob, _buf = _to_blob(plaintext.encode("utf-8"))
    out_blob = DATA_BLOB()
    ok = ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(in_blob), "240-MP Jellyfin password", None, None, None, 0, ctypes.byref(out_blob)
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    encrypted = _from_blob(out_blob)
    return PREFIX + base64.b64encode(encrypted).decode("ascii")


def decrypt(value: str) -> str:
    """Reverses encrypt(). If `value` isn't a "dpapi:"-prefixed blob (e.g. a
    plaintext password saved before this feature existed, or one saved on a
    non-Windows platform), it's returned unchanged."""
    if not value or not value.startswith(PREFIX):
        return value
    data = base64.b64decode(value[len(PREFIX):])
    in_blob, _buf = _to_blob(data)
    out_blob = DATA_BLOB()
    ok = ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return _from_blob(out_blob).decode("utf-8")


def is_encrypted(value: str) -> bool:
    return bool(value) and value.startswith(PREFIX)
