"""Тесты ассемблера: перевод текста во внутреннее представление."""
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


class TestAssembler(unittest.TestCase):
    """Поля каждой команды должны совпадать с тестами спецификации."""

    def test_spec_commands(self):
        commands = main.assemble(SPEC_YAML)
        self.assertEqual(len(commands), 4)
        self.assertEqual(
            commands[0],
            {"name": "load_const", "op": 17, "B": 67, "C": 619, "D": 0},
        )
        self.assertEqual(
            commands[1],
            {"name": "read", "op": 43, "B": 737, "C": 274, "D": 0},
        )
        self.assertEqual(
            commands[2],
            {"name": "write", "op": 21, "B": 662, "C": 337, "D": 305},
        )
        self.assertEqual(
            commands[3],
            {"name": "rotl", "op": 57, "B": 766, "C": 189, "D": 940},
        )

    def test_unknown_op(self):
        text = "program:\n  - op: jump\n    b: 1\n    c: 2\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("jump", str(ctx.exception))

    def test_missing_field(self):
        text = "program:\n  - op: read\n    b: 1\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("C", str(ctx.exception))

    def test_extra_field(self):
        text = "program:\n  - op: read\n    b: 1\n    c: 2\n    d: 3\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("D", str(ctx.exception))

    def test_write_c_too_big(self):
        text = "program:\n  - op: write\n    b: 1\n    c: 512\n    d: 3\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("511", str(ctx.exception))

    def test_load_const_c_too_big(self):
        text = "program:\n  - op: load_const\n    b: 1\n    c: 2097152\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("2097151", str(ctx.exception))

    def test_read_b_too_big(self):
        text = "program:\n  - op: read\n    b: 16777216\n    c: 2\n"
        with self.assertRaises(main.AssemblerError) as ctx:
            main.assemble(text)
        self.assertIn("16777215", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
