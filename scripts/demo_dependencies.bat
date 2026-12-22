@echo off
rem Демонстрация получения прямых зависимостей (этап 2)
rem Запуск: scripts\demo_dependencies.bat (из любой папки)
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8
if not defined PYTHON set PYTHON=python
cd /d "%~dp0.."

echo.
echo === express@4.21.2: много зависимостей ===
%PYTHON% src/depviz.py --config configs/real_express.json
echo Код возврата: %errorlevel%

echo.
echo === chalk@4.1.2: две зависимости ===
%PYTHON% src/depviz.py --config configs/real_chalk.json
echo Код возврата: %errorlevel%

echo.
echo === lodash@4.17.21: зависимостей нет ===
%PYTHON% src/depviz.py --config configs/real_lodash.json
echo Код возврата: %errorlevel%

echo.
echo === debug@^2.0.0: версия выбирается по диапазону ===
%PYTHON% src/depviz.py --config configs/real_range.json
echo Код возврата: %errorlevel%

echo.
echo === Пакет не найден (HTTP 404) ===
%PYTHON% src/depviz.py --config configs/repo_errors/not_found.json
echo Код возврата: %errorlevel%

echo.
echo === Нет версии под диапазон ===
%PYTHON% src/depviz.py --config configs/repo_errors/no_version.json
echo Код возврата: %errorlevel%

echo.
echo === Версия задана git-адресом (не поддерживается) ===
%PYTHON% src/depviz.py --config configs/repo_errors/unsupported_spec.json
echo Код возврата: %errorlevel%

echo.
echo === Реестр недоступен ===
%PYTHON% src/depviz.py --config configs/repo_errors/unreachable.json
echo Код возврата: %errorlevel%

echo.
echo === Адрес не является реестром npm ===
%PYTHON% src/depviz.py --config configs/repo_errors/not_a_registry.json
echo Код возврата: %errorlevel%

echo.
echo === Тестовый режим (появится на этапе 3) ===
%PYTHON% src/depviz.py --config configs/test_simple.json
echo Код возврата: %errorlevel%

endlocal
