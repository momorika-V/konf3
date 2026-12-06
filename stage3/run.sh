#!/bin/sh
cd "$(dirname "$0")" || exit 1

check_py() {
    "$1" -c 'import sys; sys.exit(sys.version_info[0] != 3)' \
        >/dev/null 2>&1
}

if check_py python3; then
    PY=python3
elif check_py python; then
    PY=python
else
    echo "Ошибка: не найден Python 3." >&2
    exit 1
fi

pause() {
    if [ -t 0 ]; then
        printf '\nНажмите Enter, чтобы закрыть окно...'
        read -r _ || true
    fi
}

echo "[1/4] Ассемблер: тестовый режим (байты команд из спецификации)"
$PY src/main.py asm examples/spec4.yaml spec4.bin --test \
    || { pause; exit 1; }

echo
echo "[2/4] Сборка примера копирования массива в bin-файл"
$PY src/main.py asm examples/copy.yaml copy.bin || { pause; exit 1; }

echo
echo "[3/4] Интерпретатор: исполнение программы и дамп памяти"
$PY src/main.py eval copy.bin copy.csv 200 204 || { pause; exit 1; }
cat copy.csv

echo
echo "[4/4] Автоматические тесты"
$PY -m unittest discover -s tests -v || { pause; exit 1; }

echo
echo "Тесты пройдены. Переход в интерактивный режим (exit — выход)."
echo

$PY src/main.py
rc=$?

pause
exit $rc