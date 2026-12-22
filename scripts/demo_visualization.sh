#!/bin/sh
# Демонстрация визуализации: DOT и PNG для разных пакетов (этап 5)
# Запуск: sh scripts/demo_visualization.sh (из любой папки)

PYTHON="${PYTHON:-python3}"
cd "$(dirname "$0")/.." || exit 1

depviz() {
    "$PYTHON" src/depviz.py "$@"
}

echo ""
echo "=== Визуализация: chalk@4.1.2, небольшой граф ==="
depviz --config configs/viz_chalk.json
echo "Код возврата: $?"

echo ""
echo "=== Визуализация: yargs@17.7.2, средний граф с общими зависимостями ==="
depviz --config configs/viz_yargs.json
echo "Код возврата: $?"

echo ""
echo "=== Визуализация: express@4.21.2, большой граф ==="
depviz --config configs/viz_express.json
echo "Код возврата: $?"

echo ""
echo "=== Визуализация: тестовый репозиторий, широкий граф ==="
depviz --config configs/viz_test_wide.json
echo "Код возврата: $?"

echo ""
echo "=== Визуализация: тестовый репозиторий, циклы выделены красным ==="
depviz --config configs/viz_test_cycles.json
echo "Код возврата: $?"

echo ""
echo "=== Визуализация: тестовый репозиторий, недоступная зависимость ==="
depviz --config configs/viz_test_missing.json
echo "Код возврата: $?"
