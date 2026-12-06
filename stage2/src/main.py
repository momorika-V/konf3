"""Ассемблер учебной виртуальной машины (УВМ).

Этот файл - второй этап практической работы. В нём собрано всё, что
накопилось за два этапа:

  1. Читатель языка ассемблера. Понимает простой YAML-файл программы,
     не используя сторонние библиотеки.
  2. Ассемблер: переводит программу во внутреннее представление
     (список словарей с полями op, B, C, D).
  3. Кодировщик: собирает из полей 80-битное слово команды и пишет
     его в 10 байт (машинный код, bin-файл).

Запуск:
  python src/main.py                     - интерактивный режим
  python src/main.py asm a.yaml b.bin    - собрать программу в bin
  python src/main.py asm a.yaml b.bin --test - показать байты команд

Всё на стандартной библиотеке Python, без сторонних пакетов.
"""

import sys


COMMAND_SIZE = 10

OP_LOAD_CONST = 17
OP_READ = 43
OP_WRITE = 21
OP_ROTL = 57

OP_NAMES = {
    "load_const": OP_LOAD_CONST,
    "read": OP_READ,
    "write": OP_WRITE,
    "rotl": OP_ROTL,
}

OP_FIELDS = {
    OP_LOAD_CONST: ("B", "C"),
    OP_READ: ("B", "C"),
    OP_WRITE: ("B", "C", "D"),
    OP_ROTL: ("B", "C", "D"),
}

FIELD_LAYOUT = {
    OP_LOAD_CONST: {"B": (6, 24), "C": (30, 21)},
    OP_READ: {"B": (6, 24), "C": (30, 24)},
    OP_WRITE: {"B": (6, 24), "C": (30, 9), "D": (39, 24)},
    OP_ROTL: {"B": (6, 24), "C": (30, 24), "D": (54, 24)},
}

FIELD_NAMES = ("b", "c", "d")

TEXT_ENCODINGS = ("utf-8-sig", "cp1251")

ASM_ARG_COUNT = 2

USAGE_ASM = (
    "использование: python src/main.py asm <src.yaml> <out.bin> [--test]"
)


class YamlError(ValueError):
    """Не удалось разобрать текст программы."""


class AssemblerError(ValueError):
    """Не удалось перевести команду во внутреннее представление."""


class EncodeError(ValueError):
    """Не удалось перевести команду в машинный код."""


class UsageError(ValueError):
    """Неверные аргументы командной строки или REPL."""


def _strip_comment(raw):
    """Обрезает строку по первому знаку '#' (комментарий YAML)."""
    pos = raw.find("#")
    if pos == -1:
        return raw
    return raw[:pos]


def _meaningful_lines(text):
    """Возвращает список пар (номер строки, текст) без пустых и комментариев."""
    result = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = _strip_comment(raw).strip()
        if line:
            result.append((lineno, line))
    return result


def _check_number(lineno, name, value_text):
    """Преобразует текст значения в целое число и проверяет его."""
    try:
        value = int(value_text)
    except ValueError:
        raise YamlError(
            "строка %d: поле %s: %r не является целым числом"
            % (lineno, name, value_text)
        )
    if value < 0:
        raise YamlError(
            "строка %d: поле %s: отрицательное число" % (lineno, name)
        )
    return value


def _start_command(lineno, line):
    """Создаёт словарь новой команды по строке вида '- op: имя'."""
    name = line[len("- op:"):].strip()
    if not name:
        raise YamlError("строка %d: пустое имя операции" % lineno)
    return {"op": name}


def _add_field(lineno, line, command):
    """Добавляет поле b/c/d в текущую команду и проверяет его."""
    key, _, value_text = line.partition(":")
    key = key.strip().lower()
    if key not in FIELD_NAMES:
        raise YamlError("строка %d: неизвестное поле %r" % (lineno, key))
    if key in command:
        raise YamlError("строка %d: поле %s указано дважды" % (lineno, key))
    command[key] = _check_number(lineno, key, value_text.strip())


def _parse_body(lines):
    """Разбирает строки после заголовка 'program:' в список команд."""
    commands = []
    current = None
    for lineno, line in lines:
        if line.startswith("- op:"):
            current = _start_command(lineno, line)
            commands.append(current)
        elif line.startswith(("b:", "c:", "d:")):
            if current is None:
                raise YamlError("строка %d: поле до первой команды" % lineno)
            _add_field(lineno, line, current)
        else:
            raise YamlError(
                "строка %d: не распознана строка %r" % (lineno, line)
            )
    if not commands:
        raise YamlError("нет команд: после 'program:' нужна хотя бы одна")
    return commands


def parse_program(text):
    """Разбирает текст программы в список словарей команд.

    Каждый словарь содержит ключи: op (имя), и при наличии b, c, d.
    """
    lines = _meaningful_lines(text)
    if not lines:
        raise YamlError("пустой файл: не найден заголовок 'program:'")
    first_lineno, first = lines[0]
    if first != "program:":
        raise YamlError(
            "строка %d: ожидается заголовок 'program:'" % first_lineno
        )
    return _parse_body(lines[1:])


def _check_value(index, name, field, value, op):
    """Проверяет значение поля по ширине из раскладки операции."""
    if not isinstance(value, int) or value < 0:
        raise AssemblerError(
            "команда %d (%s): поле %s должно быть целым не меньше 0"
            % (index, name, field)
        )
    _shift, width = FIELD_LAYOUT[op][field]
    limit = (1 << width) - 1
    if value > limit:
        raise AssemblerError(
            "команда %d (%s): поле %s = %d, максимум %d"
            % (index, name, field, value, limit)
        )
    return value


def _assemble_command(index, command):
    """Проверяет одну команду и превращает её в словарь полей."""
    name = command["op"]
    if name not in OP_NAMES:
        raise AssemblerError(
            "команда %d: неизвестное имя операции %r" % (index, name)
        )
    op = OP_NAMES[name]
    allowed = OP_FIELDS[op]
    result = {"name": name, "op": op, "B": 0, "C": 0, "D": 0}
    for field in ("B", "C", "D"):
        key = field.lower()
        if key in command:
            if field not in allowed:
                raise AssemblerError(
                    "команда %d (%s): поле %s запрещено" % (index, name, field)
                )
            result[field] = _check_value(index, name, field, command[key], op)
        elif field in allowed:
            raise AssemblerError(
                "команда %d (%s): не указано поле %s" % (index, name, field)
            )
    return result


def assemble(text):
    """Транслирует текст программы во внутреннее представление.

    Возвращает список словарей: {"name", "op", "B", "C", "D"}.
    """
    return [
        _assemble_command(index, command)
        for index, command in enumerate(parse_program(text), start=1)
    ]


def encode_command(command):
    """Собирает 80-битное слово команды и упаковывает его в 10 байт."""
    op = command["op"]
    word = op
    for field in ("B", "C", "D"):
        value = command[field]
        if value == 0:
            continue
        layout = FIELD_LAYOUT[op]
        if field not in layout:
            raise EncodeError(
                "операция %r: поле %s не входит в раскладку"
                % (command["name"], field)
            )
        shift, _width = layout[field]
        word |= value << shift
    return word.to_bytes(COMMAND_SIZE, "little")


def assemble_binary(commands):
    """Собирает все команды в один bin-массив (10 байт на команду)."""
    return b"".join(encode_command(command) for command in commands)


def hex_bytes(data):
    """Форматирует байты как '0xD1, 0x10, ...' (формат теста спецификации)."""
    return ", ".join("0x%02X" % byte for byte in data)


def _fields_str(command):
    """Собирает строку 'A=.., B=.., C=..[, D=..]' по полям операции."""
    parts = ["A=%d" % command["op"]]
    for field in OP_FIELDS[command["op"]]:
        parts.append("%s=%d" % (field, command[field]))
    return ", ".join(parts)


def _read_text(path):
    """Читает текст файла в кодировке UTF-8 (с BOM) или Windows-1251."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError:
        raise UsageError("нельзя прочитать файл: %s" % path)
    for encoding in TEXT_ENCODINGS:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UsageError(
        "файл %s: не распознана кодировка, сохраните файл в UTF-8" % path
    )


def _write_binary(path, data):
    """Записывает байты в bin-файл."""
    try:
        with open(path, "wb") as handle:
            handle.write(data)
    except OSError:
        raise UsageError("нельзя записать файл: %s" % path)


def _print_asm_test(text):
    """Режим тестирования: выводит байты каждой команды на экран."""
    for index, command in enumerate(assemble(text), start=1):
        print(
            "команда %d (%s): %s"
            % (index, command["name"], hex_bytes(encode_command(command)))
        )


def run_asm(args):
    """Обрабатывает подкоманду asm: собирает программу в bin-файл."""
    paths = []
    test = False
    for arg in args:
        if arg == "--test":
            test = True
        elif arg.startswith("-"):
            raise UsageError("неверный флаг %r" % arg)
        else:
            paths.append(arg)
    if len(paths) != ASM_ARG_COUNT:
        raise UsageError(USAGE_ASM)
    src, dst = paths
    text = _read_text(src)
    if test:
        _print_asm_test(text)
        return 0
    commands = assemble(text)
    data = assemble_binary(commands)
    _write_binary(dst, data)
    print("файл %s записан: %d байт" % (dst, len(data)))
    return 0


def _dispatch(argv):
    """Определяет подкоманду и вызывает нужный обработчик."""
    if not argv:
        return start_repl()
    sub = argv[0]
    if sub == "asm":
        return run_asm(argv[1:])
    raise UsageError("неизвестная команда %r: используйте asm" % sub)


def main(argv):
    """Точка входа. Возвращает код завершения процесса (0 или 1)."""
    try:
        return _dispatch(argv)
    except (
        UsageError,
        AssemblerError,
        YamlError,
        EncodeError,
        OSError,
    ) as exc:
        sys.stderr.write("ошибка: %s\n" % exc)
        return 1


def _repl_help():
    """Показывает список команд интерактивного режима."""
    print("команды:")
    print("  load <file.yaml>    загрузить и ассемблировать программу")
    print("  show                показать внутреннее представление")
    print("  bytes               показать машинный код команд")
    print("  save <file.bin>     записать машинный код в bin-файл")
    print("  help                эта подсказка")
    print("  exit                выйти из программы")


def _repl_load(args, state):
    """Читает YAML-программу и ассемблирует её."""
    if len(args) != 1:
        raise UsageError("load <file.yaml>")
    text = _read_text(args[0])
    state["commands"] = assemble(text)
    print("программа загружена: %s" % args[0])


def _repl_show(state):
    """Показывает внутреннее представление программы."""
    if not state["commands"]:
        raise UsageError("сначала load <file.yaml>")
    for index, command in enumerate(state["commands"], start=1):
        print(
            "команда %d (%s): %s"
            % (index, command["name"], _fields_str(command))
        )


def _repl_bytes(state):
    """Показывает машинный код каждой команды."""
    if not state["commands"]:
        raise UsageError("сначала load <file.yaml>")
    for index, command in enumerate(state["commands"], start=1):
        print(
            "команда %d (%s): %s"
            % (index, command["name"], hex_bytes(encode_command(command)))
        )


def _repl_save(args, state):
    """Записывает машинный код программы в bin-файл."""
    if len(args) != 1:
        raise UsageError("save <file.bin>")
    if not state["commands"]:
        raise UsageError("сначала load <file.yaml>")
    data = assemble_binary(state["commands"])
    _write_binary(args[0], data)
    print("файл %s записан: %d байт" % (args[0], len(data)))


def _repl_command(cmd, args, state):
    """Выполняет одну команду интерактивного режима."""
    if cmd == "help":
        _repl_help()
    elif cmd == "load":
        _repl_load(args, state)
    elif cmd == "show":
        _repl_show(state)
    elif cmd == "bytes":
        _repl_bytes(state)
    elif cmd == "save":
        _repl_save(args, state)
    else:
        raise UsageError("неизвестная команда %r" % cmd)


def start_repl():
    """Запускает интерактивный режим. Закрывается только по 'exit' или EOF."""
    print("Ассемблер УВМ (вариант 22): интерактивный режим.")
    print("Введите 'help' - список команд, 'exit' - выход.")
    state = {"commands": []}
    while True:
        try:
            line = input("asm> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nПока!")
            return 0
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        if cmd in ("exit", "quit"):
            print("Пока!")
            return 0
        try:
            _repl_command(cmd, parts[1:], state)
        except (
            UsageError,
            AssemblerError,
            YamlError,
            EncodeError,
            OSError,
        ) as exc:
            print("ошибка: %s" % exc)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
