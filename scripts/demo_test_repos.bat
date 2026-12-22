@echo off
rem Демонстрация графа на тестовых репозиториях (этап 3)
rem Запуск: scripts\demo_test_repos.bat (из любой папки)
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
if not defined PYTHON set PYTHON=python
cd /d "%~dp0.."

echo.
echo === Тестовый репозиторий: ромб, общая зависимость ===
%PYTHON% src/depviz.py --config configs/test_simple.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: цепочка, глубина 2 (обрезание) ===
%PYTHON% src/depviz.py --config configs/test_chain_depth2.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: цепочка, глубина 10 (без обрезания) ===
%PYTHON% src/depviz.py --config configs/test_chain_depth10.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: простой цикл ===
%PYTHON% src/depviz.py --config configs/test_cycle.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: несколько циклов и самозависимость ===
%PYTHON% src/depviz.py --config configs/test_cycles.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: широкий граф с общими зависимостями ===
%PYTHON% src/depviz.py --config configs/test_wide.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: широкий граф, корень B ===
%PYTHON% src/depviz.py --config configs/test_wide_from_b.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: короткий путь к уже обрезанному пакету ===
%PYTHON% src/depviz.py --config configs/test_revisit.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: зависимость не описана в файле ===
%PYTHON% src/depviz.py --config configs/test_missing_dependency.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый репозиторий: корневой пакет не описан в файле ===
%PYTHON% src/depviz.py --config configs/test_missing_root.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: имя строчными буквами ===
%PYTHON% src/depviz.py --config configs/test_errors/lowercase.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: нет двоеточия ===
%PYTHON% src/depviz.py --config configs/test_errors/no_colon.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: пакет описан дважды ===
%PYTHON% src/depviz.py --config configs/test_errors/duplicate.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: неверное имя зависимости ===
%PYTHON% src/depviz.py --config configs/test_errors/bad_dependency.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: зависимость повторяется ===
%PYTHON% src/depviz.py --config configs/test_errors/repeated_dependency.json
echo Код возврата: %errorlevel%

echo.
echo === Ошибка файла: пустой файл ===
%PYTHON% src/depviz.py --config configs/test_errors/empty.json
echo Код возврата: %errorlevel%

endlocal
