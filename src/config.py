"""Чтение и проверка конфигурационного файла в формате JSON."""

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Optional
from urllib.parse import urlparse

PACKAGE_NAME_KEY = "package_name"
REPOSITORY_KEY = "repository"
TEST_MODE_KEY = "test_mode"
OUTPUT_FILE_KEY = "output_file"
MAX_DEPTH_KEY = "max_depth"
SHOW_LOAD_ORDER_KEY = "show_load_order"
CONFIG_ENCODING = "utf-8-sig"
MIN_DEPTH = 1
SCOPE_PART = r"(?:@[A-Za-z0-9~-][A-Za-z0-9._~-]*/)?"
NAME_PART = r"[A-Za-z0-9~-][A-Za-z0-9._~-]*"
NPM_NAME = re.compile(SCOPE_PART + NAME_PART)
TEST_NAME = re.compile(r"[A-Z]+")
URL_SCHEMES = ("http", "https")
OUTPUT_EXTENSION = ".png"
FORBIDDEN_FILE_CHARS = '<>:"|?*'
VERSION_SEPARATOR = "@"


class ConfigError(Exception):
    """Ошибка конфигурации со списком всех найденных проблем."""

    def __init__(self, problems: list[str]) -> None:
        """Запоминает список проблем и собирает из них текст ошибки."""
        super().__init__("; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Config:
    """Параметры работы инструмента, заданные в конфигурационном файле."""

    package_name: str
    repository: str
    test_mode: bool
    output_file: str
    max_depth: int
    show_load_order: bool = False


def split_package_spec(text: str) -> tuple[str, Optional[str]]:
    """Делит строку вида имя@версия на имя и версию.

    Работает и для имён с областью (@scope/имя). Если символа @ после
    имени нет, вместо версии возвращается None.
    """
    start = 1 if text.startswith(VERSION_SEPARATOR) else 0
    head, separator, tail = text[start:].partition(VERSION_SEPARATOR)
    name = text[:start] + head
    return name, (tail if separator else None)


def require_text(value: Any) -> str:
    """Проверяет, что значение это непустая строка, и убирает пробелы."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("ожидалась непустая строка")
    return value.strip()


def check_test_name(name: str, spec: Optional[str]) -> None:
    """Проверяет имя пакета тестового репозитория: A, B, ..., AB."""
    if spec is not None:
        raise ValueError("в тестовом режиме версия не указывается")
    if not TEST_NAME.fullmatch(name):
        raise ValueError(f"'{name}': нужны заглавные латинские буквы, как A")


def check_npm_name(name: str, spec: Optional[str]) -> None:
    """Проверяет имя npm-пакета и необязательную версию после @."""
    if not NPM_NAME.fullmatch(name):
        raise ValueError(f"'{name}' не похоже на имя npm-пакета")
    if spec is not None and (not spec or any(c.isspace() for c in spec)):
        raise ValueError("версия после @ не должна быть пустой или с пробелами")


def check_package_name(value: Any, test_mode: Optional[bool]) -> str:
    """Проверяет имя анализируемого пакета с учётом режима."""
    text = require_text(value)
    name, spec = split_package_spec(text)
    if test_mode is True:
        check_test_name(name, spec)
    elif test_mode is False:
        check_npm_name(name, spec)
    return text


def check_repository(value: Any, test_mode: Optional[bool]) -> str:
    """Проверяет URL репозитория или путь к файлу тестового репозитория."""
    text = require_text(value)
    if test_mode is True:
        if not os.path.exists(text):
            raise ValueError(f"файл '{text}' не найден")
        if not os.path.isfile(text):
            raise ValueError(f"'{text}' не является файлом")
    elif test_mode is False:
        parts = urlparse(text)
        if parts.scheme not in URL_SCHEMES or not parts.netloc:
            raise ValueError(f"'{text}' не URL вида https://адрес")
    return text


def check_flag(value: Any, test_mode: Optional[bool]) -> bool:
    """Проверяет, что параметр-переключатель это true или false."""
    if not isinstance(value, bool):
        raise ValueError("ожидалось true или false")
    return value


def has_forbidden_chars(name: str) -> bool:
    """Проверяет, есть ли в имени файла недопустимые символы."""
    return any(c in FORBIDDEN_FILE_CHARS or not c.isprintable() for c in name)


def check_output_file(value: Any, test_mode: Optional[bool]) -> str:
    """Проверяет имя файла с изображением: .png в существующей папке."""
    text = require_text(value)
    base = os.path.basename(text).lower()
    if not base.endswith(OUTPUT_EXTENSION) or base == OUTPUT_EXTENSION:
        raise ValueError("имя файла должно оканчиваться на .png")
    if has_forbidden_chars(base):
        raise ValueError(f"в имени файла нельзя {FORBIDDEN_FILE_CHARS}")
    folder = os.path.dirname(text) or os.curdir
    if not os.path.isdir(folder):
        raise ValueError(f"папка '{folder}' не существует")
    if os.path.isdir(text):
        raise ValueError(f"'{text}' это папка, а нужен файл")
    return text


def check_max_depth(value: Any, test_mode: Optional[bool]) -> int:
    """Проверяет максимальную глубину анализа: целое число не меньше 1."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("ожидалось целое число")
    if value < MIN_DEPTH:
        raise ValueError(f"минимальное значение {MIN_DEPTH}, получено {value}")
    return value


OPTIONAL_DEFAULTS = {SHOW_LOAD_ORDER_KEY: False}

CHECKS = (
    (TEST_MODE_KEY, check_flag),
    (PACKAGE_NAME_KEY, check_package_name),
    (REPOSITORY_KEY, check_repository),
    (OUTPUT_FILE_KEY, check_output_file),
    (MAX_DEPTH_KEY, check_max_depth),
    (SHOW_LOAD_ORDER_KEY, check_flag),
)


def use_default(key: str, values: dict, problems: list[str]) -> None:
    """Подставляет значение по умолчанию или записывает проблему."""
    if key in OPTIONAL_DEFAULTS:
        values[key] = OPTIONAL_DEFAULTS[key]
    else:
        problems.append(f"не задан обязательный параметр '{key}'")


def collect_values(raw: dict) -> tuple[dict, list[str]]:
    """Проверяет параметры по очереди и возвращает значения и проблемы."""
    known = {key for key, _ in CHECKS}
    problems = [f"неизвестный параметр '{k}'" for k in raw if k not in known]
    values: dict = {}
    test_mode: Optional[bool] = None
    for key, check in CHECKS:
        if key not in raw:
            use_default(key, values, problems)
            continue
        try:
            values[key] = check(raw[key], test_mode)
        except ValueError as error:
            problems.append(f"параметр '{key}': {error}")
        test_mode = values.get(TEST_MODE_KEY)
    return values, problems


def validate(raw: Any) -> Config:
    """Проверяет содержимое конфигурации и создаёт Config."""
    if not isinstance(raw, dict):
        raise ConfigError(["конфигурация должна быть JSON-объектом"])
    values, problems = collect_values(raw)
    if problems:
        raise ConfigError(problems)
    return Config(**values)


def read_json(path: str) -> Any:
    """Читает JSON-файл, превращая ошибки чтения в ConfigError."""
    try:
        with open(path, encoding=CONFIG_ENCODING) as handle:
            return json.load(handle)
    except json.JSONDecodeError as error:
        message = f"'{path}' не является корректным JSON: {error}"
        raise ConfigError([message]) from error
    except UnicodeDecodeError as error:
        raise ConfigError([f"'{path}' не в кодировке UTF-8"]) from error
    except OSError as error:
        reason = error.strerror or error
        message = f"не удалось прочитать '{path}': {reason}"
        raise ConfigError([message]) from error


def load_config(path: str) -> Config:
    """Читает и проверяет конфигурационный файл."""
    return validate(read_json(path))
