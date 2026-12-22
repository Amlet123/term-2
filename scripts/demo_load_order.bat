@echo off
rem Демонстрация вывода порядка загрузки (этап 4)
rem Запуск: scripts\demo_load_order.bat (из любой папки)
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
if not defined PYTHON set PYTHON=python
cd /d "%~dp0.."

echo.
echo === Порядок загрузки: ромб ===
%PYTHON% src/depviz.py --config configs/order_simple.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: широкий граф с общими зависимостями ===
%PYTHON% src/depviz.py --config configs/order_wide.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: простой цикл ===
%PYTHON% src/depviz.py --config configs/order_cycle.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: несколько циклов ===
%PYTHON% src/depviz.py --config configs/order_cycles.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: недоступная зависимость ===
%PYTHON% src/depviz.py --config configs/order_missing.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: цепочка, глубина 2 ===
%PYTHON% src/depviz.py --config configs/order_chain_depth2.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: реальный пакет chalk@4.1.2 ===
%PYTHON% src/depviz.py --config configs/order_real_chalk.json
echo Код возврата: %errorlevel%

echo.
echo === Порядок загрузки: реальный пакет express@4.21.2 ===
%PYTHON% src/depviz.py --config configs/order_real_express.json
echo Код возврата: %errorlevel%

echo.
echo === Неверный параметр show_load_order ===
%PYTHON% src/depviz.py --config configs/invalid/wrong_show_load_order.json
echo Код возврата: %errorlevel%

endlocal
