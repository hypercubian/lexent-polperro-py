"""Tests for device discovery (unit-level, no network)."""

import json

from polpero.const import GENERIC_KEY
from polpero.crypto import encrypt
from polpero.models import DeviceInfo


class TestDiscoveryParsing:
    """Test parsing of scan responses without actual network calls."""

    def test_parse_unencrypted_dev_response(self) -> None:
        data = {
            "t": "dev",
            "mac": "aabbccddeeff",
            "name": "Polperro-30L",
            "brand": "lexent",
            "mid": "polperro30",
            "ver": "V1.2.0",
        }
        info = DeviceInfo.from_scan_response(data, "192.168.1.50", 7000)
        assert info.mac == "aabbccddeeff"
        assert info.name == "Polperro-30L"
        assert info.ip == "192.168.1.50"

    def test_parse_encrypted_scan_response(self) -> None:
        """Simulate decrypting a scan response and parsing it."""
        inner = {
            "t": "dev",
            "mac": "112233445566",
            "name": "TestDevice",
            "brand": "gree",
            "mid": "model1",
            "ver": "V1.0.0",
        }
        encrypted = encrypt(json.dumps(inner), GENERIC_KEY)

        # In real flow, discovery.py would decrypt this
        from polpero.crypto import decrypt

        decrypted = json.loads(decrypt(encrypted, GENERIC_KEY))
        info = DeviceInfo.from_scan_response(
            decrypted, "10.0.0.5", 7000
        )
        assert info.mac == "112233445566"
        assert info.brand == "gree"
