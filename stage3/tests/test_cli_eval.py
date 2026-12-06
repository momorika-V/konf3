"""Тесты подкоманды eval: исполнение bin-программы и дамп памяти в CSV."""
import copy
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PYTHON = sys.executable
COPY_YAML = os.path.join(ROOT, "examples", "copy.yaml")

EXPECTED_DUMP = "address,value\n200,10\n201,20\n202,30\n203,40\n204,50\n"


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


def build_copy_bin(tmp):
    """Собирает examples/copy.yaml в bin-файл в папке tmp."""
    dst = os.path.join(tmp, "copy.bin")
    rc, out, err = run_cli("asm", COPY_YAML, dst)
    assert rc == 0, "не удалось собрать copy.bin: %s" % err
    return dst


class TestEvalCli(unittest.TestCase):
    """Подкоманда eval: успешный запуск и проверка ошибок."""

    def test_eval_runs_and_writes_csv(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            bin_path = build_copy_bin(tmp)
            csv_path = os.path.join(tmp, "dump.csv")
            rc, out, err = run_cli("eval", bin_path, csv_path, "200", "204")
            self.assertEqual(rc, 0, err)
            self.assertIn("выполнено шагов: 16", out)
            self.assertIn("дамп записан", out)
            with open(csv_path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), EXPECTED_DUMP)

    def test_missing_bin_file(self):
        rc, out, err = run_cli("eval", "no_such.bin", "d.csv", "0", "5")
        self.assertEqual(rc, 1)
        self.assertIn("нельзя прочитать bin-файл", err)

    def test_start_after_end(self):
        rc, out, err = run_cli("eval", "x.bin", "d.csv", "304", "300")
        self.assertEqual(rc, 1)
        self.assertIn("больше конца", err)

    def test_bad_address(self):
        rc, out, err = run_cli("eval", "x.bin", "d.csv", "abc", "5")
        self.assertEqual(rc, 1)
        self.assertIn("не является целым числом", err)

    def test_wrong_arg_count(self):
        rc, out, err = run_cli("eval", "x.bin", "d.csv", "0")
        self.assertEqual(rc, 1)
        self.assertIn("использование", err)


if __name__ == "__main__":
    unittest.main()
