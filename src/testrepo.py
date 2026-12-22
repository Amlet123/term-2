"""Тестовый репозиторий: граф пакетов, описанный в текстовом файле.

Формат файла: по одной строке на пакет, вида ПАКЕТ: ЗАВИСИМОСТЬ ЗАВИСИМОСТЬ.
Имена состоят из заглавных латинских букв. Пустые строки и текст после
символа # игнорируются.
"""

import re

from repository import Package, RepositoryError

FILE_ENCODING = "utf-8-sig"
COMMENT_PREFIX = "#"
SEPARATOR = ":"
NAME = re.compile(r"[A-Z]+")
LIST_SPLIT = re.compile(r"[\s,]+")


class FileRepository:
    """Репозиторий пакетов, загруженный из тестового файла."""

    def __init__(self, packages: dict) -> None:
        """Запоминает словарь: имя пакета и список его зависимостей."""
        self.packages = packages

    def load(self, name: str, spec: str = "") -> Package:
        """Возвращает пакет с прямыми зависимостями. Версии нет."""
        if name not in self.packages:
            raise RepositoryError(
                f"пакет '{name}' не найден в тестовом репозитории"
            )
        dependencies = {dep: "" for dep in self.packages[name]}
        return Package(name, None, dependencies)


def check_name(number: int, name: str, role: str) -> None:
    """Проверяет, что имя состоит из заглавных латинских букв."""
    if not NAME.fullmatch(name):
        raise RepositoryError(
            f"строка {number}: {role} '{name}' должен состоять из "
            "заглавных латинских букв"
        )


def parse_line(number: int, line: str) -> tuple[str, list[str]]:
    """Разбирает строку вида ПАКЕТ: ЗАВИСИМОСТИ в имя и список зависимостей."""
    name, separator, rest = line.partition(SEPARATOR)
    if not separator:
        raise RepositoryError(
            f"строка {number}: ожидалось 'ПАКЕТ: зависимости'"
        )
    name = name.strip()
    check_name(number, name, "пакет")
    dependencies = [item for item in LIST_SPLIT.split(rest.strip()) if item]
    for dependency in dependencies:
        check_name(number, dependency, "зависимость")
    if len(set(dependencies)) != len(dependencies):
        raise RepositoryError(f"строка {number}: зависимости повторяются")
    return name, dependencies


def parse_repository(text: str) -> dict:
    """Разбирает текст тестового файла в словарь пакетов."""
    packages: dict = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split(COMMENT_PREFIX)[0].strip()
        if not line:
            continue
        name, dependencies = parse_line(number, line)
        if name in packages:
            raise RepositoryError(
                f"строка {number}: пакет '{name}' описан повторно"
            )
        packages[name] = dependencies
    if not packages:
        raise RepositoryError("в файле нет ни одного пакета")
    return packages


def read_repository(path: str) -> FileRepository:
    """Читает тестовый файл и создаёт репозиторий."""
    try:
        with open(path, encoding=FILE_ENCODING) as handle:
            text = handle.read()
    except UnicodeDecodeError as error:
        raise RepositoryError(f"'{path}' не в кодировке UTF-8") from error
    except OSError as error:
        reason = error.strerror or error
        message = f"не удалось прочитать '{path}': {reason}"
        raise RepositoryError(message) from error
    try:
        return FileRepository(parse_repository(text))
    except RepositoryError as error:
        raise RepositoryError(f"{path}: {error}") from error
