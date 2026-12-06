"""Тесты кодировщика: внутреннее представление -> машинный код."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import main

SPEC_YAML = (
    "program:\n"
    "  - op: load_const\n    b: 67\n    c: 619\n"
    "  - op: read\n    b: 737\n    c: 274\n"
    "  - op: write\n    b: 662\n    c: 337\n    d: 305\n"
    "  - op: rotl\n    b: 766\n    c: 189\n    d: 940\n"
)

EXPECTED_BYTES = [
    bytes.fromhex("D11000C09A0000000000"),
    bytes.fromhex("6BB80080440000000000"),
    bytes.fromhex("95A50040D49800000000"),
    bytes.fromhex("B9BF00402F0000EB0000"),
]


class TestEncode(unittest.TestCase):
    """Байты ассемблирования должны совпадать со спецификацией."""

    def test_spec_bytes(self):
        commands = main.assemble(SPEC_YAML)
        self.assertEqual(len(commands), len(EXPECTED_BYTES))
        for command, expected in zip(commands, EXPECTED_BYTES):
            with self.subTest(name=command["name"]):
                self.assertEqual(main.encode_command(command), expected)

    def test_binary_size(self):
        commands = main.assemble(SPEC_YAML)
        data = main.assemble_binary(commands)
        self.assertEqual(len(data), 40)

    def test_hex_bytes_format(self):
        self.assertEqual(main.hex_bytes(b"\xd1\x10\x00"), "0xD1, 0x10, 0x00")

    def test_field_not_in_layout(self):
        command = {"name": "load_const", "op": 17, "B": 1, "C": 2, "D": 3}
        with self.assertRaises(main.EncodeError):
            main.encode_command(command)


if __name__ == "__main__":
    unittest.main()
