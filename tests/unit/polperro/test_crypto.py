"""Tests for AES-128-ECB encryption/decryption."""

import json

import pytest

from polperro.const import GENERIC_KEY
from polperro.crypto import decrypt, encrypt


class TestEncryptDecrypt:
    def test_roundtrip_with_generic_key(self) -> None:
        plaintext = '{"t":"scan"}'
        encrypted = encrypt(plaintext, GENERIC_KEY)
        decrypted = decrypt(encrypted, GENERIC_KEY)
        assert decrypted == plaintext

    def test_roundtrip_with_device_key(self) -> None:
        key = "xF4bR9z2Lm7vQ1kY"
        payload = json.dumps({"t": "status", "cols": ["Pow", "Mod"]})
        encrypted = encrypt(payload, key)
        decrypted = decrypt(encrypted, key)
        assert json.loads(decrypted) == json.loads(payload)

    def test_encrypted_output_is_base64(self) -> None:
        encrypted = encrypt("hello", GENERIC_KEY)
        # Should be valid base64 (no exceptions on decode)
        import base64

        base64.b64decode(encrypted)

    def test_different_keys_produce_different_output(self) -> None:
        plaintext = '{"t":"bind","mac":"aabbccddeeff"}'
        key_a = GENERIC_KEY
        key_b = "1234567890123456"
        assert encrypt(plaintext, key_a) != encrypt(plaintext, key_b)

    def test_empty_string_roundtrip(self) -> None:
        encrypted = encrypt("", GENERIC_KEY)
        assert decrypt(encrypted, GENERIC_KEY) == ""

    def test_long_payload_roundtrip(self) -> None:
        payload = json.dumps({"data": "x" * 500})
        encrypted = encrypt(payload, GENERIC_KEY)
        assert decrypt(encrypted, GENERIC_KEY) == payload

    def test_decrypt_with_wrong_key_produces_different_output(self) -> None:
        plaintext = "test data"
        encrypted = encrypt(plaintext, GENERIC_KEY)
        # AES-ECB with wrong key produces garbage, not the original
        try:
            result = decrypt(encrypted, "1234567890123456")
            assert result != plaintext
        except Exception:
            # Some wrong keys may cause padding errors — that's fine too
            pass
