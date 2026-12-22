@echo off
rem Демонстрация визуализации: DOT и PNG для разных пакетов (этап 5)
rem Запуск: scripts\demo_visualization.bat (из любой папки)
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
if not defined PYTHON set PYTHON=python
cd /d "%~dp0.."

echo.
echo === Визуализация: chalk@4.1.2, небольшой граф ===
%PYTHON% src/depviz.py --config configs/viz_chalk.json
echo Код возврата: %errorlevel%

echo.
echo === Визуализация: yargs@17.7.2, средний граф с общими зависимостями ===
%PYTHON% src/depviz.py --config configs/viz_yargs.json
echo Код возврата: %errorlevel%

echo.
echo === Визуализация: express@4.21.2, большой граф ===
%PYTHON% src/depviz.py --config configs/viz_express.json
echo Код возврата: %errorlevel%

echo.
echo === Визуализация: тестовый репозиторий, широкий граф ===
%PYTHON% src/depviz.py --config configs/viz_test_wide.json
echo Код возврата: %errorlevel%

echo.
echo === Визуализация: тестовый репозиторий, циклы выделены красным ===
%PYTHON% src/depviz.py --config configs/viz_test_cycles.json
echo Код возврата: %errorlevel%

echo.
echo === Визуализация: тестовый репозиторий, недоступная зависимость ===
%PYTHON% src/depviz.py --config configs/viz_test_missing.json
echo Код возврата: %errorlevel%

endlocal
