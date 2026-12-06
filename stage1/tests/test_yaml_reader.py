"""Тесты читателя языка ассемблера (разбор YAML-файла программы)."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import main


class TestYamlReader(unittest.TestCase):
    """Разбор текста программы в список словарей команд."""

    def test_simple_program(self):
        text = "program:\n  - op: load_const\n    b: 67\n    c: 619\n"
        result = main.parse_program(text)
        self.assertEqual(result, [{"op": "load_const", "b": 67, "c": 619}])

    def test_two_commands(self):
        text = (
            "program:\n"
            "  - op: load_const\n    b: 1\n    c: 2\n"
            "  - op: read\n    b: 3\n    c: 4\n"
        )
        result = main.parse_program(text)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], {"op": "load_const", "b": 1, "c": 2})
        self.assertEqual(result[1], {"op": "read", "b": 3, "c": 4})

    def test_comments_and_blank_lines(self):
        text = (
            "# комментарий сверху\n"
            "program:\n"
            "\n"
            "  - op: read  # встроенный комментарий\n"
            "\n"
            "    b: 5\n"
        )
        result = main.parse_program(text)
        self.assertEqual(result, [{"op": "read", "b": 5}])

    def test_empty_file(self):
        with self.assertRaises(main.YamlError):
            main.parse_program("")

    def test_missing_header(self):
        text = "  - op: read\n    b: 1\n    c: 2\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_no_commands(self):
        with self.assertRaises(main.YamlError):
            main.parse_program("program:\n")

    def test_bad_number(self):
        text = "program:\n  - op: read\n    b: abc\n    c: 2\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_negative_number(self):
        text = "program:\n  - op: read\n    b: -1\n    c: 2\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_field_twice(self):
        text = "program:\n  - op: read\n    b: 1\n    b: 2\n    c: 3\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_unknown_field(self):
        text = "program:\n  - op: read\n    b: 1\n    c: 2\n    x: 3\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_field_before_command(self):
        text = "program:\n    b: 1\n  - op: read\n    c: 2\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_empty_op_name(self):
        text = "program:\n  - op:\n    b: 1\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)

    def test_unrecognized_line(self):
        text = "program:\n  - op: read\n    b 1\n    c: 2\n"
        with self.assertRaises(main.YamlError):
            main.parse_program(text)


class TestReadTextEncodings(unittest.TestCase):
    """Чтение YAML-файлов с BOM и в кодировке Windows-1251."""

    def _write_file(self, data):
        """Сохраняет байты во временный файл и убирает его после теста."""
        fd, path = tempfile.mkstemp(suffix=".yaml")
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        self.addCleanup(os.remove, path)
        return path

    def test_utf8_with_bom(self):
        text = "program:\n  - op: read\n    b: 1\n    c: 2\n"
        path = self._write_file(b"\xef\xbb\xbf" + text.encode("utf-8"))
        self.assertEqual(
            main.parse_program(main._read_text(path)),
            [{"op": "read", "b": 1, "c": 2}],
        )

    def test_windows_1251(self):
        text = (
            "# пример\n"
            "program:\n"
            "  - op: write\n"
            "    b: 1\n"
            "    c: 2\n"
            "    d: 3\n"
        )
        path = self._write_file(text.encode("cp1251"))
        self.assertEqual(
            main.parse_program(main._read_text(path)),
            [{"op": "write", "b": 1, "c": 2, "d": 3}],
        )


if __name__ == "__main__":
    unittest.main()
