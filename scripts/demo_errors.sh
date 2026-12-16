#!/bin/sh
# Демонстрация обработки ошибок конфигурации (этап 1)
# Запуск: sh scripts/demo_errors.sh (из любой папки)

PYTHON="${PYTHON:-python3}"
cd "$(dirname "$0")/.." || exit 1

depviz() {
    "$PYTHON" src/depviz.py "$@"
}

echo ""
echo "=== Корректная конфигурация: реальный репозиторий ==="
depviz --config configs/real_express.json
echo "Код возврата: $?"

echo ""
echo "=== Корректная конфигурация: тестовый режим ==="
depviz --config configs/test_simple.json
echo "Код возврата: $?"

echo ""
echo "=== Файл не является JSON ==="
depviz --config configs/invalid/not_json.json
echo "Код возврата: $?"

echo ""
echo "=== Корень JSON не объект ==="
depviz --config configs/invalid/not_object.json
echo "Код возврата: $?"

echo ""
echo "=== Нет ни одного параметра ==="
depviz --config configs/invalid/empty.json
echo "Код возврата: $?"

echo ""
echo "=== Неизвестный параметр ==="
depviz --config configs/invalid/unknown_key.json
echo "Код возврата: $?"

echo ""
echo "=== Неверные типы всех параметров ==="
depviz --config configs/invalid/wrong_types.json
echo "Код возврата: $?"

echo ""
echo "=== Неверные значения параметров ==="
depviz --config configs/invalid/wrong_values.json
echo "Код возврата: $?"

echo ""
echo "=== Ошибки при включённом тестовом режиме ==="
depviz --config configs/invalid/wrong_test_mode.json
echo "Код возврата: $?"

echo ""
echo "=== Пустая версия, недопустимое имя файла, нецелая глубина ==="
depviz --config configs/invalid/wrong_version.json
echo "Код возврата: $?"

echo ""
echo "=== Файл конфигурации не найден ==="
depviz --config configs/not_exists.json
echo "Код возврата: $?"

echo ""
echo "=== Неизвестный параметр командной строки ==="
depviz --unknown
echo "Код возврата: $?"
