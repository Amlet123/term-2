#!/bin/sh
# Демонстрация вывода порядка загрузки (этап 4)
# Запуск: sh scripts/demo_load_order.sh (из любой папки)

PYTHON="${PYTHON:-python3}"
cd "$(dirname "$0")/.." || exit 1

depviz() {
    "$PYTHON" src/depviz.py "$@"
}

echo ""
echo "=== Порядок загрузки: ромб ==="
depviz --config configs/order_simple.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: широкий граф с общими зависимостями ==="
depviz --config configs/order_wide.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: простой цикл ==="
depviz --config configs/order_cycle.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: несколько циклов ==="
depviz --config configs/order_cycles.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: недоступная зависимость ==="
depviz --config configs/order_missing.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: цепочка, глубина 2 ==="
depviz --config configs/order_chain_depth2.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: реальный пакет chalk@4.1.2 ==="
depviz --config configs/order_real_chalk.json
echo "Код возврата: $?"

echo ""
echo "=== Порядок загрузки: реальный пакет express@4.21.2 ==="
depviz --config configs/order_real_express.json
echo "Код возврата: $?"

echo ""
echo "=== Неверный параметр show_load_order ==="
depviz --config configs/invalid/wrong_show_load_order.json
echo "Код возврата: $?"
