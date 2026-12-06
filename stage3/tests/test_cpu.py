"""Тесты модели памяти и виртуальной машины (этап 3)."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

import main


def _copy_program_bytes():
    """Собирает тестовую программу копирования массива в байты."""
    path = os.path.join(ROOT, "examples", "copy.yaml")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    return main.assemble_binary(main.assemble(text))


class TestMemory(unittest.TestCase):
    """Разреженная модель памяти: ячейка хранит один байт."""

    def test_read_empty(self):
        memory = main.Memory()
        self.assertEqual(memory.read(0), 0)

    def test_write_truncates_to_byte(self):
        memory = main.Memory()
        memory.write(10, 300)
        self.assertEqual(memory.read(10), 44)

    def test_dump_rows(self):
        memory = main.Memory()
        memory.write(100, 1)
        memory.write(101, 2)
        self.assertEqual(memory.dump_rows(100, 101), ["100,1", "101,2"])


class TestVirtualMachine(unittest.TestCase):
    """Загрузка bin-файла, исполнение и ошибки."""

    def test_empty_binary(self):
        vm = main.VirtualMachine()
        with self.assertRaises(main.CpuError):
            vm.load_binary(b"")

    def test_bad_size(self):
        vm = main.VirtualMachine()
        with self.assertRaises(main.CpuError):
            vm.load_binary(b"\x00" * 11)

    def test_missing_file(self):
        vm = main.VirtualMachine()
        with self.assertRaises(main.CpuError):
            vm.load_binary_file("missing.bin")

    def test_copy_program(self):
        vm = main.VirtualMachine()
        vm.load_binary(_copy_program_bytes())
        steps = vm.run()
        self.assertEqual(steps, 16)
        for offset, value in enumerate([10, 20, 30, 40, 50]):
            with self.subTest(offset=offset):
                self.assertEqual(vm.memory.read(200 + offset), value)

    def test_unknown_op(self):
        vm = main.VirtualMachine()
        vm.load_binary(b"\x05" + b"\x00" * 9)
        with self.assertRaises(main.CpuError):
            vm.run()

    def test_rotl_not_implemented(self):
        vm = main.VirtualMachine()
        vm.load_binary(bytes.fromhex("B9BF00402F0000EB0000"))
        with self.assertRaises(main.CpuError):
            vm.run()

    def test_step_limit(self):
        vm = main.VirtualMachine()
        vm.load_binary((b"\x11" + b"\x00" * 9) * 10001)
        with self.assertRaises(main.CpuError):
            vm.run()


class TestCheckRange(unittest.TestCase):
    """Проверка диапазона адреса для дампа."""

    def test_start_greater_than_end(self):
        with self.assertRaises(main.CpuError):
            main.check_range(10, 5)

    def test_negative(self):
        with self.assertRaises(main.CpuError):
            main.check_range(-1, 5)

    def test_valid_range(self):
        main.check_range(5, 10)


class TestDumpCsv(unittest.TestCase):
    """Запись дампа памяти в CSV-файл."""

    def test_dump_content(self):
        vm = main.VirtualMachine()
        vm.memory.write(100, 1)
        vm.memory.write(101, 2)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = os.path.join(tmp, "dump.csv")
            vm.dump_csv(100, 101, path)
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
        self.assertEqual(content, "address,value\n100,1\n101,2\n")


if __name__ == "__main__":
    unittest.main()
