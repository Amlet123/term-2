"""Сравнение результатов с менеджером npm по его package-lock.json и логу."""

import re
from dataclasses import dataclass, field

MODULES_DIR = "node_modules/"
TARBALL = re.compile(r"https?://[^/\s]+/(.+?)/-/[^/\s]+\.tgz")


@dataclass
class Comparison:
    """Итог сравнения наборов пакетов: наш граф и lock-файл npm.

    common: пакеты, найденные и нами, и npm; only_ours: только нами;
    only_npm: только npm; other_versions: пакеты, для которых версия
    нашего графа не совпала ни с одной версией npm (имя и пара версий).
    """

    common: list = field(default_factory=list)
    only_ours: list = field(default_factory=list)
    only_npm: list = field(default_factory=list)
    other_versions: dict = field(default_factory=dict)


def package_name(path: str) -> str:
    """Выделяет имя пакета из пути lock-файла: последний node_modules/."""
    return path.rsplit(MODULES_DIR, 1)[-1]


def lock_packages(lock: dict) -> dict:
    """Возвращает пакеты lock-файла: имя и множество установленных версий.

    Корневой проект (пустой путь) не учитывается.
    """
    found: dict = {}
    for path, info in lock.get("packages", {}).items():
        if path:
            versions = found.setdefault(package_name(path), set())
            versions.add(info.get("version", ""))
    return found


def compare(versions: dict, lock: dict, root: str) -> Comparison:
    """Сравнивает пакеты нашего графа (имя и версия) с lock-файлом npm.

    Корневой пакет исключается с обеих сторон.
    """
    ours = {name: ver for name, ver in versions.items() if name != root}
    theirs = lock_packages(lock)
    theirs.pop(root, None)
    result = Comparison()
    result.common = sorted(set(ours) & set(theirs))
    result.only_ours = sorted(set(ours) - set(theirs))
    result.only_npm = sorted(set(theirs) - set(ours))
    for name in result.common:
        if ours[name] not in theirs[name]:
            result.other_versions[name] = (ours[name], sorted(theirs[name]))
    return result


def order_violations(order: list[str], edges: dict) -> list[tuple[str, str]]:
    """Находит рёбра, где зависимость в порядке стоит позже зависимого."""
    position = {name: index for index, name in enumerate(order)}
    violations = []
    for parent, children in edges.items():
        if parent not in position:
            continue
        for child in (name for name in children if name in position):
            if position[child] > position[parent]:
                violations.append((parent, child))
    return violations


def fetch_order(log: str) -> list[str]:
    """Достаёт из лога npm порядок скачивания архивов (без повторов)."""
    order: list[str] = []
    for match in TARBALL.finditer(log):
        name = match.group(1)
        if name not in order:
            order.append(name)
    return order
