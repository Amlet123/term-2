@echo off
rem Демонстрация обработки ошибок конфигурации
rem Запуск: scripts\demo_errors.bat (из любой папки)
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
if not defined PYTHON set PYTHON=python
cd /d "%~dp0.."

echo.
echo === Файл не является JSON ===
%PYTHON% src/depviz.py --config configs/invalid/not_json.json
echo Код возврата: %errorlevel%

echo.
echo === Корень JSON не объект ===
%PYTHON% src/depviz.py --config configs/invalid/not_object.json
echo Код возврата: %errorlevel%

echo.
echo === Нет ни одного параметра ===
%PYTHON% src/depviz.py --config configs/invalid/empty.json
echo Код возврата: %errorlevel%

echo.
echo === Неизвестный параметр ===
%PYTHON% src/depviz.py --config configs/invalid/unknown_key.json
echo Код возврата: %errorlevel%

echo.
echo === Неверные типы всех параметров ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_types.json
echo Код возврата: %errorlevel%

echo.
echo === Неверные значения параметров ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_values.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибки при включённом тестовом режиме ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_test_mode.json
echo Код возврата: %errorlevel%

echo.
echo === Пустая версия, недопустимое имя файла, нецелая глубина ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_version.json
echo Код возврата: %errorlevel%

echo.
echo === Режим порядка загрузки задан не булевым значением ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_show_load_order.json
echo Код возврата: %errorlevel%

echo.
echo === Файл конфигурации не найден ===
%PYTHON% src/depviz.py --config configs/not_exists.json
echo Код возврата: %errorlevel%

echo.
echo === Неизвестный параметр командной строки ===
%PYTHON% src/depviz.py --unknown
echo Код возврата: %errorlevel%

endlocal
