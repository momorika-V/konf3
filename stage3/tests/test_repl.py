"""Тесты интерактивного режима (REPL): load, run, dump, выход по exit/EOF."""
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import main

COPY_YAML = os.path.join(ROOT, "examples", "copy.yaml")


def build_copy_bin(tmp):
    """Собирает examples/copy.yaml в bin-файл в папке tmp."""
    with open(COPY_YAML, encoding="utf-8") as handle:
        text = handle.read()
    data = main.assemble_binary(main.assemble(text))
    path = os.path.join(tmp, "copy.bin")
    with open(path, "wb") as handle:
        handle.write(data)
    return path


def run_repl(lines):
    """Запускает REPL с заранее заданными строками ввода.

    Возвращает кортеж (код возврата, текст на экране).
    """
    out = io.StringIO()
    with mock.patch("builtins.input", side_effect=list(lines)):
        with mock.patch.object(sys, "stdout", out):
            rc = main.main([])
    return rc, out.getvalue()


class TestRepl(unittest.TestCase):
    """Интерактивный режим: команды и выход только по exit или EOF."""

    def test_help_and_exit(self):
        rc, out = run_repl(["help", "exit"])
        self.assertEqual(rc, 0)
        self.assertIn("команды:", out)
        self.assertIn("Пока!", out)

    def test_eof_ends_with_bye(self):
        out = io.StringIO()
        with mock.patch("builtins.input", side_effect=EOFError):
            with mock.patch.object(sys, "stdout", out):
                rc = main.main([])
        self.assertEqual(rc, 0)
        self.assertIn("Пока!", out.getvalue())

    def test_run_without_load(self):
        rc, out = run_repl(["run", "exit"])
        self.assertEqual(rc, 0)
        self.assertIn("сначала load", out)

    def test_dump_bad_range(self):
        rc, out = run_repl(["dump 204 200", "exit"])
        self.assertEqual(rc, 0)
        self.assertIn("больше конца", out)

    def test_full_session(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            bin_path = build_copy_bin(tmp)
            lines = [
                "load " + bin_path,
                "run",
                "dump 200 204",
                "nope",
                "exit",
            ]
            rc, out = run_repl(lines)
        self.assertEqual(rc, 0)
        self.assertIn("программа загружена", out)
        self.assertIn("выполнено шагов: 16", out)
        self.assertIn("200,10", out)
        self.assertIn("204,50", out)
        self.assertIn("неизвестная команда", out)
        self.assertIn("Пока!", out)


if __name__ == "__main__":
    unittest.main()
