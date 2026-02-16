"""Tests for Gree protocol message construction and parsing."""

import json

from polpero.const import GENERIC_KEY, STATUS_COLUMNS
from polpero.crypto import decrypt, encrypt
from polpero.protocol import (
    build_bind_packet,
    build_command_packet,
    build_scan_packet,
    build_status_packet,
    parse_response,
)


class TestBuildScanPacket:
    def test_is_json(self) -> None:
        packet = build_scan_packet()
        data = json.loads(packet.decode("utf-8"))
        assert data["t"] == "scan"


class TestBuildBindPacket:
    def test_structure(self) -> None:
        mac = "aabbccddeeff"
        packet = build_bind_packet(mac)
        outer = json.loads(packet.decode("utf-8"))

        assert outer["t"] == "pack"
        assert outer["i"] == 1
        assert outer["cid"] == "app"
        assert outer["tcid"] == mac

        # Decrypt the inner payload
        inner_json = decrypt(outer["pack"], GENERIC_KEY)
        inner = json.loads(inner_json)
        assert inner["t"] == "bind"
        assert inner["mac"] == mac
        assert inner["uid"] == 0


class TestBuildStatusPacket:
    def test_structure(self) -> None:
        mac = "aabbccddeeff"
        key = "xF4bR9z2Lm7vQ1kY"
        packet = build_status_packet(mac, key)
        outer = json.loads(packet.decode("utf-8"))

        assert outer["t"] == "pack"
        assert outer["tcid"] == mac

        inner_json = decrypt(outer["pack"], key)
        inner = json.loads(inner_json)
        assert inner["t"] == "status"
        assert inner["cols"] == STATUS_COLUMNS
        assert inner["mac"] == mac


class TestBuildCommandPacket:
    def test_single_option(self) -> None:
        mac = "aabbccddeeff"
        key = "xF4bR9z2Lm7vQ1kY"
        options = {"Pow": 1}
        packet = build_command_packet(mac, key, options)
        outer = json.loads(packet.decode("utf-8"))

        inner_json = decrypt(outer["pack"], key)
        inner = json.loads(inner_json)
        assert inner["t"] == "cmd"
        assert inner["opt"] == ["Pow"]
        assert inner["p"] == [1]

    def test_multiple_options(self) -> None:
        mac = "aabbccddeeff"
        key = "xF4bR9z2Lm7vQ1kY"
        options = {"Pow": 1, "Mod": 4, "Dwet": 55}
        packet = build_command_packet(mac, key, options)
        outer = json.loads(packet.decode("utf-8"))

        inner_json = decrypt(outer["pack"], key)
        inner = json.loads(inner_json)
        assert inner["opt"] == ["Pow", "Mod", "Dwet"]
        assert inner["p"] == [1, 4, 55]


class TestParseResponse:
    def test_parse_dev_response(self) -> None:
        """Scan responses with t=dev are returned as-is."""
        data = json.dumps(
            {"t": "dev", "mac": "aabbccddeeff", "name": "test"}
        ).encode("utf-8")
        result = parse_response(data)
        assert result["t"] == "dev"
        assert result["mac"] == "aabbccddeeff"

    def test_parse_encrypted_response(self) -> None:
        inner = {"t": "bindok", "key": "devicekey1234567", "mac": "aabb"}
        encrypted_pack = encrypt(json.dumps(inner), GENERIC_KEY)
        outer = json.dumps(
            {"t": "pack", "pack": encrypted_pack}
        ).encode("utf-8")

        result = parse_response(outer)
        assert result["t"] == "bindok"
        assert result["key"] == "devicekey1234567"

    def test_parse_with_device_key(self) -> None:
        device_key = "xF4bR9z2Lm7vQ1kY"
        inner = {"t": "dat", "cols": ["Pow"], "dat": [1]}
        encrypted_pack = encrypt(json.dumps(inner), device_key)
        outer = json.dumps(
            {"t": "pack", "pack": encrypted_pack}
        ).encode("utf-8")

        result = parse_response(outer, device_key)
        assert result["t"] == "dat"
        assert result["dat"] == [1]
