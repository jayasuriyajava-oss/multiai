"""
backend/security/crypto.py
──────────────────────────
Simple symmetric encryption helper for storing external API keys securely.
Uses Python's `cryptography` library (Fernet).  Falls back to a deterministic
key derived from a server secret when `cryptography` is unavailable.

The FULL raw API key is NEVER logged or returned to the frontend.
Only the masked version (first4 + dots + last4) is stored unencrypted.
"""

from __future__ import annotations

import base64
import hashlib
import os
import logging

logger = logging.getLogger(__name__)

# Try to use proper Fernet encryption.  If the library is absent, fall back to
# a simple XOR obfuscation so the module still works without extra installs.
try:
    from cryptography.fernet import Fernet
    _FERNET_AVAILABLE = True
except ImportError:
    _FERNET_AVAILABLE = False
    logger.warning(
        "cryptography library not installed – API keys will use XOR obfuscation. "
        "Install with: pip install cryptography"
    )


def _get_fernet_key() -> bytes:
    """
    Build a valid 32-byte URL-safe base64 Fernet key from the env secret.
    Falls back to a deterministic (but deterministic-only) key if not set.
    """
    raw_secret = os.getenv("CI_ENCRYPTION_KEY", "default-insecure-dev-key-change-me")
    # Derive exactly 32 bytes via SHA-256, then base64-encode for Fernet
    derived = hashlib.sha256(raw_secret.encode()).digest()
    return base64.urlsafe_b64encode(derived)


def encrypt_api_key(plain_key: str) -> str:
    """
    Encrypt a plain API key and return a base64-encoded ciphertext string.
    The result is safe to store in the database.
    """
    if not plain_key:
        raise ValueError("API key must not be empty")

    if _FERNET_AVAILABLE:
        fernet = Fernet(_get_fernet_key())
        token = fernet.encrypt(plain_key.encode())
        return token.decode()
    else:
        # XOR obfuscation fallback (not production-grade)
        key_bytes = _get_fernet_key()[:32]
        data = plain_key.encode()
        obfuscated = bytes(b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(data))
        return base64.urlsafe_b64encode(obfuscated).decode()


def decrypt_api_key(encrypted: str) -> str:
    """
    Decrypt a previously-encrypted API key.
    """
    if not encrypted:
        raise ValueError("Encrypted key must not be empty")

    if _FERNET_AVAILABLE:
        fernet = Fernet(_get_fernet_key())
        return fernet.decrypt(encrypted.encode()).decode()
    else:
        key_bytes = _get_fernet_key()[:32]
        data = base64.urlsafe_b64decode(encrypted.encode())
        return bytes(b ^ key_bytes[i % len(key_bytes)] for i, b in enumerate(data)).decode()


def mask_api_key(plain_key: str, visible: int = 4) -> str:
    """
    Return a masked representation, e.g. 'lk_l••••••••3056'.
    Shows up to `visible` characters at start and end.
    """
    if not plain_key or len(plain_key) <= visible * 2:
        return "••••••••"
    return plain_key[:visible] + "••••••••" + plain_key[-visible:]
