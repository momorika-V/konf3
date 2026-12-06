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
    """Подкоманда asm: тестовый режим, ошибки, отсутствие bin."""

    def test_test_mode_prints_fields(self):
        rc, out, err = run_cli("asm", SPEC_YAML, "spec4.bin", "--test")
        self.assertEqual(rc, 0, err)
        self.assertIn("команда 1 (load_const): A=17, B=67, C=619", out)
        self.assertIn("команда 2 (read): A=43, B=737, C=274", out)
        self.assertIn("команда 3 (write): A=21, B=662, C=337, D=305", out)
        self.assertIn("команда 4 (rotl): A=57, B=766, C=189, D=940", out)

    def test_normal_mode_no_binary(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dst = os.path.join(tmp, "spec4.bin")
            rc, out, err = run_cli("asm", SPEC_YAML, dst)
            self.assertEqual(rc, 0, err)
            self.assertIn("команд: 4", out)
            self.assertIn("этапе 2", out)
            self.assertFalse(os.path.exists(dst))

    def test_bom_yaml_file(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            bom = os.path.join(tmp, "bom.yaml")
            with open(SPEC_YAML, "rb") as handle:
                data = b"\xef\xbb\xbf" + handle.read()
            with open(bom, "wb") as handle:
                handle.write(data)
            rc, out, err = run_cli("asm", bom, os.path.join(tmp, "x.bin"))
            self.assertEqual(rc, 0, err)
            self.assertIn("команд: 4", out)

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
