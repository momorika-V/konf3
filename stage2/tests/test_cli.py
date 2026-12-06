"""Тесты командной строки: подкоманда asm и ошибки запуска."""
import copy
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = sys.executable
SPEC_YAML = os.path.join(ROOT, "examples", "spec4.yaml")


def run_cli(*args):
    """Запускает src/main.py с аргументами.

    Возвращает кортеж (код завершения, stdout, stderr).
    """
    env = copy.copy(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        [PYTHON, os.path.join("src", "main.py")] + list(args),
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    return completed.returncode, completed.stdout, completed.stderr


class TestAsmCli(unittest.TestCase):
    """Подкоманда asm: тестовый режим, запись bin, ошибки."""

    def test_test_mode_prints_spec_bytes(self):
        rc, out, err = run_cli("asm", SPEC_YAML, "spec4.bin", "--test")
        self.assertEqual(rc, 0, err)
        self.assertIn("0xD1, 0x10, 0x00, 0xC0, 0x9A", out)
        self.assertIn("0x6B, 0xB8, 0x00, 0x80, 0x44", out)
        self.assertIn("0x95, 0xA5, 0x00, 0x40, 0xD4", out)
        self.assertIn("0xB9, 0xBF, 0x00, 0x40, 0x2F", out)

    def test_binary_file_written(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dst = os.path.join(tmp, "spec4.bin")
            rc, out, err = run_cli("asm", SPEC_YAML, dst)
            self.assertEqual(rc, 0, err)
            self.assertIn("40 байт", out)
            with open(dst, "rb") as handle:
                data = handle.read()
        self.assertEqual(len(data), 40)

    def test_bom_yaml_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            bom = os.path.join(tmp, "bom.yaml")
            with open(SPEC_YAML, "rb") as handle:
                data = b"\xef\xbb\xbf" + handle.read()
            with open(bom, "wb") as handle:
                handle.write(data)
            dst = os.path.join(tmp, "spec4.bin")
            rc, out, err = run_cli("asm", bom, dst)
            self.assertEqual(rc, 0, err)
            self.assertTrue(os.path.exists(dst))

    def test_missing_yaml_file(self):
        rc, out, err = run_cli("asm", "no_such.yaml", "out.bin")
        self.assertEqual(rc, 1)
        self.assertIn("нельзя прочитать файл", err)

    def test_wrong_path_count(self):
        rc, out, err = run_cli("asm", "only_one.yaml")
        self.assertEqual(rc, 1)
        self.assertIn("использование", err)

    def test_bad_flag(self):
        rc, out, err = run_cli("asm", SPEC_YAML, "out.bin", "--bad")
        self.assertEqual(rc, 1)
        self.assertIn("неверный флаг", err)


class TestUnknownSubcommand(unittest.TestCase):
    """Неизвестная подкоманда должна даваться понятным сообщением."""

    def test_unknown_subcommand(self):
        rc, out, err = run_cli("asmx")
        self.assertEqual(rc, 1)
        self.assertIn("неизвестная команда", err)


if __name__ == "__main__":
    unittest.main()
