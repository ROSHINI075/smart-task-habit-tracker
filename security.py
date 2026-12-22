"""Security utilities: CSRF protection, password checks, and authenticated encryption.

Implements zero-dependency cryptographic primitives using Python's standard
library (``secrets``, ``hashlib``, ``hmac``, ``base64``) so sensitive user
records—such as optional AI API keys and AI conversation history—are encrypted
at rest in SQLite without requiring native C extensions.
"""

import base64
import hashlib
import hmac
import os
import secrets
from typing import Any, MutableMapping, Tuple

_ENC_PREFIX = "enc:v1:"


def _get_master_secret() -> bytes:
    """Return the server master secret bytes for key derivation."""
    raw = os.environ.get(
        "APP_ENCRYPTION_KEY",
        os.environ.get("SECRET_KEY", "smart-task-habit-tracker-secret-2026"),
    )
    return raw.encode("utf-8")


def _pbkdf2_sha256_fallback(password: bytes, salt: bytes, iterations: int, dklen: int) -> bytes:
    """Pure-Python RFC 8018 PBKDF2-HMAC-SHA256 for minimal Python builds."""
    blocks = []
    block_count = (dklen + 31) // 32
    for block_idx in range(1, block_count + 1):
        u = hmac.new(password, salt + block_idx.to_bytes(4, "big"), hashlib.sha256).digest()
        acc = bytearray(u)
        for _ in range(1, iterations):
            u = hmac.new(password, u, hashlib.sha256).digest()
            for j, b in enumerate(u):
                acc[j] ^= b
        blocks.append(bytes(acc))
    return b"".join(blocks)[:dklen]


def _derive_keys(master_secret: bytes, salt: bytes) -> Tuple[bytes, bytes]:
    """Derive separate 32-byte encryption and MAC keys via PBKDF2-HMAC-SHA256."""
    if hasattr(hashlib, "pbkdf2_hmac"):
        prk = hashlib.pbkdf2_hmac("sha256", master_secret, salt, 100_000, dklen=64)
    else:
        prk = _pbkdf2_sha256_fallback(master_secret, salt, 10_000, 64)
    return prk[:32], prk[32:]


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    """Generate a deterministic CTR-style SHA-256 HMAC keystream."""
    chunks = []
    counter = 0
    produced = 0
    while produced < length:
        block = hmac.new(
            enc_key,
            nonce + counter.to_bytes(4, "big"),
            hashlib.sha256,
        ).digest()
        chunks.append(block)
        produced += len(block)
        counter += 1
    return b"".join(chunks)[:length]


def encrypt_text(plaintext: str, master_secret: bytes = b"") -> str:
    """Encrypt a UTF-8 string with Encrypt-then-MAC authenticated encryption.

    Args:
        plaintext: Sensitive string to protect at rest.
        master_secret: Optional secret override (defaults to env/app secret).

    Returns:
        An encoded ``enc:v1:...`` ciphertext string, or ``""`` if empty.
    """
    if not plaintext:
        return ""
    secret = master_secret or _get_master_secret()
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = _derive_keys(secret, salt)

    raw = plaintext.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(raw))
    ciphertext = bytes(a ^ b for a, b in zip(raw, stream))
    tag = hmac.new(mac_key, b"v1" + salt + nonce + ciphertext, hashlib.sha256).digest()
    payload = base64.urlsafe_b64encode(salt + nonce + tag + ciphertext).decode("ascii")
    return f"{_ENC_PREFIX}{payload}"


def decrypt_text(token: str, master_secret: bytes = b"") -> str:
    """Verify integrity and decrypt an ``enc:v1:...`` ciphertext string.

    Legacy unencrypted values without the ``enc:v1:`` prefix are returned
    unchanged so existing databases remain readable.
    """
    if not token:
        return ""
    if not token.startswith(_ENC_PREFIX):
        return token

    secret = master_secret or _get_master_secret()
    try:
        blob = base64.urlsafe_b64decode(token[len(_ENC_PREFIX) :].encode("ascii"))
    except Exception:
        return ""

    if len(blob) < 64:
        return ""

    salt = blob[:16]
    nonce = blob[16:32]
    tag = blob[32:64]
    ciphertext = blob[64:]

    enc_key, mac_key = _derive_keys(secret, salt)
    expected_tag = hmac.new(
        mac_key,
        b"v1" + salt + nonce + ciphertext,
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(tag, expected_tag):
        return ""

    stream = _keystream(enc_key, nonce, len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
    return plaintext.decode("utf-8", errors="replace")


def mask_api_key(plaintext: str) -> str:
    """Return a non-sensitive masked preview of an API key for UI display."""
    cleaned = (plaintext or "").strip()
    if not cleaned:
        return ""
    if len(cleaned) <= 8:
        return "•" * len(cleaned)
    return f"{cleaned[:4]}{'•' * 6}{cleaned[-4:]}"


def generate_csrf_token(session_obj: MutableMapping[str, Any]) -> str:
    """Return or initialize a per-session CSRF token."""
    token = session_obj.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session_obj["_csrf_token"] = token
    return token


def validate_csrf_token(
    session_obj: MutableMapping[str, Any],
    submitted_token: str,
) -> bool:
    """Verify a submitted CSRF token against the session token."""
    expected = session_obj.get("_csrf_token", "")
    if not expected or not submitted_token:
        return False
    return hmac.compare_digest(str(expected), str(submitted_token))


def evaluate_password_strength(password: str) -> Tuple[str, int, str]:
    """Score password complexity on a 0-4 scale with actionable guidance."""
    pw = password or ""
    score = 0
    if len(pw) >= 8:
        score += 1
    if any(ch.islower() for ch in pw) and any(ch.isupper() for ch in pw):
        score += 1
    if any(ch.isdigit() for ch in pw):
        score += 1
    if any(not ch.isalnum() for ch in pw):
        score += 1

    if score <= 1:
        return "Weak", score, "Use 8+ characters with mixed case, digits, or symbols."
    if score <= 2:
        return "Fair", score, "Add numbers or symbols for stronger protection."
    return "Strong", score, "Strong password protection."
