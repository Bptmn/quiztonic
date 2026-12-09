"""Browser sessions opened with the instance password (docs/api.md#browser-sessions, C-new).

The password itself is never kept. At startup the server derives two values from it:

- its SHA-256, compared in constant time with the SHA-256 of a password presented at sign-in;
- a signing key, by scrypt (about 128 MiB and a few tenths of a second, once), that signs the
  sessions. A stolen cookie gives no fast way to try passwords against its signature.

A session is a cookie value ``<end>.<signature>``: the end as Unix seconds, and the HMAC-SHA256 of
``session until <end>`` with the signing key. Nothing is stored: each request recomputes the
signature and checks the end. A new password changes the key, so every session ends at once.
"""

import hashlib
import hmac
from dataclasses import dataclass

SESSION_DAYS = 30
SESSION_SECONDS = SESSION_DAYS * 24 * 3600
MIN_PASSWORD_CHARS = 15
# The owner of what a browser session does (its quizzes in the memory, its log lines): not a key
# id, which is 8 hexadecimal digits, so the two never collide.
SESSION_KEY_ID = "session"

# scrypt cost: n=2^17, r=8 uses 128 MiB; the salt is fixed, so a restart keeps the sessions.
_SCRYPT = {"n": 2**17, "r": 8, "p": 1, "maxmem": 256 * 1024 * 1024, "dklen": 32}
_SALT = b"quiztonic-session-v1"


@dataclass(frozen=True, repr=False)
class SessionKeys:
    """What the server keeps of the password: never the password itself."""

    password_sha256: bytes
    signing_key: bytes


def derive_session_keys(password: str) -> SessionKeys:
    encoded = password.encode()
    return SessionKeys(
        password_sha256=hashlib.sha256(encoded).digest(),
        signing_key=hashlib.scrypt(encoded, salt=_SALT, **_SCRYPT),
    )


def password_matches(keys: SessionKeys, presented: str) -> bool:
    """Constant-time check of a presented password."""
    return hmac.compare_digest(hashlib.sha256(presented.encode()).digest(), keys.password_sha256)


def _signature(keys: SessionKeys, end: int) -> str:
    return hmac.new(keys.signing_key, f"session until {end}".encode(), hashlib.sha256).hexdigest()


def issue_session(keys: SessionKeys, now: float) -> str:
    """A new session cookie value, valid ``SESSION_DAYS`` from ``now``."""
    end = int(now) + SESSION_SECONDS
    return f"{end}.{_signature(keys, end)}"


def session_valid(keys: SessionKeys, value: str, now: float) -> bool:
    """Whether a cookie value is a session this password signed and that has not ended."""
    end_text, _, signature = value.partition(".")
    if not end_text.isdigit() or len(end_text) > 12:
        return False
    end = int(end_text)
    return hmac.compare_digest(signature, _signature(keys, end)) and now < end
