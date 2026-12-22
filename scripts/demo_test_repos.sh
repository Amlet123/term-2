#!/bin/sh
# Демонстрация графа на тестовых репозиториях (этап 3)
# Запуск: sh scripts/demo_test_repos.sh (из любой папки)

PYTHON="${PYTHON:-python3}"
cd "$(dirname "$0")/.." || exit 1

depviz() {
    "$PYTHON" src/depviz.py "$@"
}

echo ""
echo "=== Тестовый репозиторий: ромб, общая зависимость ==="
depviz --config configs/test_simple.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: цепочка, глубина 2 (обрезание) ==="
depviz --config configs/test_chain_depth2.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: цепочка, глубина 10 (без обрезания) ==="
depviz --config configs/test_chain_depth10.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: простой цикл ==="
depviz --config configs/test_cycle.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: несколько циклов и самозависимость ==="
depviz --config configs/test_cycles.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: широкий граф с общими зависимостями ==="
depviz --config configs/test_wide.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: широкий граф, корень B ==="
depviz --config configs/test_wide_from_b.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: короткий путь к уже обрезанному пакету ==="
depviz --config configs/test_revisit.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: зависимость не описана в файле ==="
depviz --config configs/test_missing_dependency.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый репозиторий: корневой пакет не описан в файле ==="
depviz --config configs/test_missing_root.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: имя строчными буквами ==="
depviz --config configs/test_errors/lowercase.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: нет двоеточия ==="
depviz --config configs/test_errors/no_colon.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: пакет описан дважды ==="
depviz --config configs/test_errors/duplicate.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: неверное имя зависимости ==="
depviz --config configs/test_errors/bad_dependency.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: зависимость повторяется ==="
depviz --config configs/test_errors/repeated_dependency.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибка файла: пустой файл ==="
depviz --config configs/test_errors/empty.json
echo "Код возврата: $?"
