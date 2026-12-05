"""Clave maestra (hash PBKDF2 guardado en los ajustes)."""
from __future__ import annotations

import hashlib
import hmac
import os

DEFAULT_PASSWORD = "MecaPro2026"


def _hash(pw: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, 200_000).hex()


def check_password(store, pw: str) -> bool:
    s = store.settings
    if not s.get("pw_hash"):
        return hmac.compare_digest(pw, DEFAULT_PASSWORD)
    return hmac.compare_digest(_hash(pw, bytes.fromhex(s["pw_salt"])), s["pw_hash"])


def set_password(store, pw: str):
    salt = os.urandom(16)
    store.settings["pw_salt"] = salt.hex()
    store.settings["pw_hash"] = _hash(pw, salt)
    store.save()
