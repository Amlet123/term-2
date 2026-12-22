"""Клиент реестра npm: прямые зависимости пакета по имени и версии."""

import json
from typing import Any, Callable
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from repository import Package, RepositoryError
from semver import resolve_version

REQUEST_TIMEOUT = 20
ACCEPT_HEADER = "application/vnd.npm.install-v1+json; q=1.0, application/json"
USER_AGENT = "depviz-study-project"
LATEST = "latest"
HTTP_NOT_FOUND = 404


def fetch_json(url: str) -> Any:
    """Загружает JSON по URL, превращая сбои в RepositoryError."""
    headers = {"Accept": ACCEPT_HEADER, "User-Agent": USER_AGENT}
    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT) as reply:
            return json.load(reply)
    except HTTPError as error:
        if error.code == HTTP_NOT_FOUND:
            raise RepositoryError(f"не найдено (HTTP 404): {url}") from error
        raise RepositoryError(f"HTTP {error.code}: {url}") from error
    except OSError as error:
        reason = getattr(error, "reason", error)
        raise RepositoryError(f"нет связи с {url}: {reason}") from error
    except ValueError as error:
        raise RepositoryError(f"ответ {url} не является JSON") from error


def clean_dependencies(manifest: Any) -> dict:
    """Берёт из описания версии зависимости (имя и диапазон) по алфавиту."""
    if not isinstance(manifest, dict):
        return {}
    dependencies = manifest.get("dependencies")
    if not isinstance(dependencies, dict):
        return {}
    return {str(name): str(dependencies[name]) for name in sorted(dependencies)}


def is_deprecated(manifest: Any) -> bool:
    """Проверяет, помечена ли версия пакета как устаревшая."""
    return isinstance(manifest, dict) and bool(manifest.get("deprecated"))


def is_package_document(document: Any) -> bool:
    """Проверяет, что ответ реестра содержит словарь versions."""
    return isinstance(document, dict) and isinstance(
        document.get("versions"), dict
    )


class RegistryRepository:
    """Реестр npm: читает метаданные пакетов по HTTP и кэширует их."""

    def __init__(
        self, base_url: str, fetch: Callable[[str], Any] = fetch_json
    ) -> None:
        """Запоминает адрес реестра и функцию загрузки JSON."""
        self.base_url = base_url.rstrip("/")
        self.fetch = fetch
        self.cache: dict = {}

    def metadata(self, name: str) -> dict:
        """Возвращает описание пакета со всеми версиями (из кэша или сети)."""
        if name not in self.cache:
            document = self.fetch(f"{self.base_url}/{quote(name, safe='@')}")
            if not is_package_document(document):
                raise RepositoryError(
                    f"ответ реестра для '{name}' не похож на описание пакета"
                )
            self.cache[name] = document
        return self.cache[name]

    def load(self, name: str, spec: str = "") -> Package:
        """Находит версию пакета по тегу или диапазону и читает зависимости.

        Без spec берётся версия с тегом latest. По диапазону, как и в npm,
        предпочитаются неустаревшие версии.
        """
        document = self.metadata(name)
        versions = document["versions"]
        tags = document.get("dist-tags") or {}
        wanted = spec or LATEST
        actual = [v for v in versions if not is_deprecated(versions[v])]
        version = resolve_version(wanted, actual, tags)
        if version is None:
            version = resolve_version(wanted, list(versions), tags)
        if version is None or version not in versions:
            raise RepositoryError(f"{name}: нет версии для '{wanted}'")
        return Package(name, version, clean_dependencies(versions[version]))
