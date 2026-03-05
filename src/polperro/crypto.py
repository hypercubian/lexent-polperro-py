"""AES-128-ECB encryption helpers for the Gree protocol."""

import base64

from Crypto.Cipher import AES


def _pad(data: bytes) -> bytes:
    """Apply PKCS7 padding to data for AES block size."""
    pad_len = 16 - (len(data) % 16)
    return data + bytes([pad_len] * pad_len)


def _unpad(data: bytes) -> bytes:
    """Remove PKCS7 padding from decrypted data."""
    pad_len = data[-1]
    return data[:-pad_len]


def encrypt(plaintext: str, key: str) -> str:
    """Encrypt a JSON string with AES-128-ECB and return base64-encoded
    result.

    Args:
        plaintext: JSON string to encrypt.
        key: 16-character AES key.

    Returns:
        Base64-encoded ciphertext.
    """
    cipher = AES.new(key.encode("utf-8"), AES.MODE_ECB)
    padded = _pad(plaintext.encode("utf-8"))
    encrypted = cipher.encrypt(padded)
    return base64.b64encode(encrypted).decode("utf-8")


def decrypt(ciphertext: str, key: str) -> str:
    """Decrypt a base64-encoded AES-128-ECB ciphertext.

    Args:
        ciphertext: Base64-encoded encrypted data.
        key: 16-character AES key.

    Returns:
        Decrypted JSON string.
    """
    cipher = AES.new(key.encode("utf-8"), AES.MODE_ECB)
    raw = base64.b64decode(ciphertext)
    decrypted = cipher.decrypt(raw)
    return _unpad(decrypted).decode("utf-8")
