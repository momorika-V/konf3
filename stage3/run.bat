@echo off
chcp 65001 >nul
cd /d %~dp0
setlocal

set "PY="
call :check_py python
if not defined PY call :check_py py -3
if not defined PY call :check_py python3
if not defined PY goto no_python

echo [1/4] Ассемблер: тестовый режим (байты из спецификации)
%PY% src\main.py asm examples\spec4.yaml spec4.bin --test
if errorlevel 1 goto fail

echo.
echo [2/4] Сборка примера копирования массива в bin-файл
%PY% src\main.py asm examples\copy.yaml copy.bin
if errorlevel 1 goto fail

echo.
echo [3/4] Интерпретатор: исполнение программы и дамп памяти
%PY% src\main.py eval copy.bin copy.csv 200 204
if errorlevel 1 goto fail
type copy.csv

echo.
echo [4/4] Автоматические тесты
%PY% -m unittest discover -s tests -v
if errorlevel 1 goto fail

echo.
echo Тесты пройдены. Переход в интерактивный режим (exit — выход).
echo.

%PY% src\main.py

echo.
echo Всё выполнено успешно.
endlocal
pause
exit /b 0

:check_py
%* -c "import sys; sys.exit(sys.version_info[0] != 3)" >nul 2>&1
if not errorlevel 1 set "PY=%*"
exit /b

:fail
echo.
echo ОШИБКА: один из шагов завершился с ошибкой.
endlocal
pause
exit /b 1

:no_python
echo.
echo Ошибка: не найден Python 3.
echo Установите Python 3 (python.org) и повторите запуск.
pause
exit /b 1