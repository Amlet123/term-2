#!/bin/sh
# Демонстрация получения прямых зависимостей (этап 2)
# Запуск: sh scripts/demo_dependencies.sh (из любой папки)

PYTHON="${PYTHON:-python3}"
cd "$(dirname "$0")/.." || exit 1

depviz() {
    "$PYTHON" src/depviz.py "$@"
}

echo ""
echo "=== express@4.21.2: много зависимостей ==="
depviz --config configs/real_express.json
echo "Код возврата: $?"

echo ""
echo "=== chalk@4.1.2: две зависимости ==="
depviz --config configs/real_chalk.json
echo "Код возврата: $?"

echo ""
echo "=== lodash@4.17.21: зависимостей нет ==="
depviz --config configs/real_lodash.json
echo "Код возврата: $?"

echo ""
echo "=== debug@^2.0.0: версия выбирается по диапазону ==="
depviz --config configs/real_range.json
echo "Код возврата: $?"

echo ""
echo "=== Пакет не найден (HTTP 404) ==="
depviz --config configs/repo_errors/not_found.json
echo "Код возврата: $?"

echo ""
echo "=== Нет версии под диапазон ==="
depviz --config configs/repo_errors/no_version.json
echo "Код возврата: $?"

echo ""
echo "=== Версия задана git-адресом (не поддерживается) ==="
depviz --config configs/repo_errors/unsupported_spec.json
echo "Код возврата: $?"

echo ""
echo "=== Реестр недоступен ==="
depviz --config configs/repo_errors/unreachable.json
echo "Код возврата: $?"

echo ""
echo "=== Адрес не является реестром npm ==="
depviz --config configs/repo_errors/not_a_registry.json
echo "Код возврата: $?"

echo ""
echo "=== Тестовый режим (появится на этапе 3) ==="
depviz --config configs/test_simple.json
echo "Код возврата: $?"
