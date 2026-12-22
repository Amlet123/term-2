"""Выбор версии npm-пакета по диапазону semver без сторонних библиотек."""

import operator
import re
from typing import Optional

Version = tuple[int, int, int]
Partial = tuple[int, ...]
Comparator = tuple[str, Version]

FULL_PARTS = 3
LATEST_TAG = "latest"
TILDE_MAX_INDEX = 1
ALTERNATIVE_SEPARATOR = "||"
WILDCARDS = ("x", "X", "*")
RELEASE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
OPERATOR_SPACING = re.compile(r"(\^|~>?|>=|<=|>|<|=)\s+")
HYPHEN_RANGE = re.compile(r"\s*(\S+)\s+-\s+(\S+)\s*")
COMPARATOR = re.compile(r"(\^|~>?|>=|<=|>|<|=)?v?(.*)")
OPERATORS = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
}


def parse_release(text: str) -> Optional[Version]:
    """Разбирает обычную версию x.y.z. Версии с суффиксами не принимаются."""
    match = RELEASE.fullmatch(text)
    if match is None:
        return None
    major, minor, patch = (int(group) for group in match.groups())
    return major, minor, patch


def parse_partial(text: str) -> Optional[Partial]:
    """Разбирает неполную версию: 1.2.x даёт (1, 2), * даёт ()."""
    core = text.split("-")[0].split("+")[0]
    parts = core.split(".")
    numbers: list[int] = []
    for part in parts:
        if part in WILDCARDS:
            break
        if not part.isdigit():
            return None
        numbers.append(int(part))
    if len(parts) > FULL_PARTS:
        return None
    return tuple(numbers)


def pad(partial: Partial) -> Version:
    """Дополняет неполную версию нулями: (1, 2) даёт (1, 2, 0)."""
    zeros = [0] * (FULL_PARTS - len(partial))
    major, minor, patch = list(partial) + zeros
    return major, minor, patch


def bump(version: Version, index: int) -> Version:
    """Увеличивает компонент версии и обнуляет следующие за ним."""
    parts = list(version)
    parts[index] += 1
    for later in range(index + 1, FULL_PARTS):
        parts[later] = 0
    major, minor, patch = parts
    return major, minor, patch


def caret(partial: Partial) -> list[Comparator]:
    """^1.2.3 даёт >=1.2.3 <2.0.0, граница по первому ненулевому числу."""
    index = len(partial) - 1
    for position, number in enumerate(partial):
        if number:
            index = position
            break
    low = pad(partial)
    return [(">=", low), ("<", bump(low, index))]


def tilde(partial: Partial) -> list[Comparator]:
    """~1.2.3 даёт >=1.2.3 <1.3.0, а ~1 даёт >=1.0.0 <2.0.0."""
    index = min(len(partial) - 1, TILDE_MAX_INDEX)
    low = pad(partial)
    return [(">=", low), ("<", bump(low, index))]


def equal(partial: Partial) -> list[Comparator]:
    """1.2.3 даёт ровно эту версию, 1.2 даёт любую версию 1.2.x."""
    low = pad(partial)
    return [(">=", low), ("<", bump(low, len(partial) - 1))]


def greater(partial: Partial) -> list[Comparator]:
    """>1.2.3 строго больше, >1.2 означает >=1.3.0."""
    low = pad(partial)
    if len(partial) == FULL_PARTS:
        return [(">", low)]
    return [(">=", bump(low, len(partial) - 1))]


def greater_equal(partial: Partial) -> list[Comparator]:
    """>=1.2 даёт >=1.2.0."""
    return [(">=", pad(partial))]


def less(partial: Partial) -> list[Comparator]:
    """<1.2 даёт <1.2.0."""
    return [("<", pad(partial))]


def less_equal(partial: Partial) -> list[Comparator]:
    """<=1.2.3 нестрого меньше, <=1.2 означает <1.3.0."""
    low = pad(partial)
    if len(partial) == FULL_PARTS:
        return [("<=", low)]
    return [("<", bump(low, len(partial) - 1))]


EXPANDERS = {
    "^": caret,
    "~": tilde,
    "~>": tilde,
    "": equal,
    "=": equal,
    ">": greater,
    ">=": greater_equal,
    "<": less,
    "<=": less_equal,
}


def parse_comparator(token: str) -> Optional[list[Comparator]]:
    """Превращает один компаратор (например ^1.2.3) в простые условия.

    Пустой список означает любую версию, None означает неверную запись.
    """
    match = COMPARATOR.fullmatch(token)
    partial = parse_partial(match.group(2))
    if partial is None:
        return None
    if not partial:
        return []
    return EXPANDERS[match.group(1) or ""](partial)


def parse_alternative(text: str) -> Optional[list[Comparator]]:
    """Разбирает набор компараторов через пробел или диапазон a - b."""
    hyphen = HYPHEN_RANGE.fullmatch(text)
    if hyphen:
        tokens = [">=" + hyphen.group(1), "<=" + hyphen.group(2)]
    else:
        tokens = OPERATOR_SPACING.sub(r"\1", text).split()
    conditions: list[Comparator] = []
    for token in tokens:
        parsed = parse_comparator(token)
        if parsed is None:
            return None
        conditions.extend(parsed)
    return conditions


def parse_range(spec: str) -> list[list[Comparator]]:
    """Разбирает диапазон с альтернативами через ||, отбрасывая неверные."""
    parts = (part.strip() for part in spec.split(ALTERNATIVE_SEPARATOR))
    parsed = [parse_alternative(part) for part in parts]
    return [alternative for alternative in parsed if alternative is not None]


def satisfies(version: Version, alternatives: list[list[Comparator]]) -> bool:
    """Проверяет, подходит ли версия хотя бы под одну альтернативу."""
    return any(
        all(OPERATORS[op](version, bound) for op, bound in alternative)
        for alternative in alternatives
    )


def resolve_version(
    spec: str, versions: list[str], tags: dict
) -> Optional[str]:
    """Выбирает версию пакета по тегу, точной версии или диапазону.

    Как и npm, при выборе по диапазону сначала проверяется версия с тегом
    latest: если она подходит, берётся она, иначе наибольшая из подходящих
    обычных версий. Версии с суффиксами (например 1.0.0-beta.1) выбираются
    только по тегу или точной записи. Если версии нет, возвращается None.
    """
    spec = spec.strip()
    if spec in tags:
        return tags[spec]
    if spec in versions:
        return spec
    releases = {}
    for text in versions:
        parsed = parse_release(text)
        if parsed is not None:
            releases[parsed] = text
    alternatives = parse_range(spec)
    found = [v for v in releases if satisfies(v, alternatives)]
    if not found:
        return None
    tagged = parse_release(str(tags.get(LATEST_TAG, "")))
    return releases[tagged] if tagged in found else releases[max(found)]
