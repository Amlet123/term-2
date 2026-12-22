"""Общие вспомогательные средства для тестов."""

import json
import os
import shutil
import tempfile
import threading
import unittest
from wsgiref.simple_server import WSGIRequestHandler, make_server

from repository import RepositoryError

LOCALHOST = "127.0.0.1"
POLL_INTERVAL = 0.01


def make_document(versions: dict, latest=None, tags=None) -> dict:
    """Строит описание пакета как в реестре: версии, зависимости, теги.

    versions: словарь версия и словарь зависимостей этой версии.
    """
    document = {
        "versions": {
            version: {"dependencies": dict(deps)}
            for version, deps in versions.items()
        },
        "dist-tags": dict(tags or {}),
    }
    if latest is not None:
        document["dist-tags"]["latest"] = latest
    return document


class FakeFetch:
    """Функция загрузки JSON, отвечающая из словаря и считающая вызовы."""

    def __init__(self, documents: dict) -> None:
        """Запоминает ответы по адресам."""
        self.documents = documents
        self.calls: list[str] = []

    def __call__(self, url: str):
        """Возвращает ответ для адреса или ошибку репозитория."""
        self.calls.append(url)
        if url not in self.documents:
            raise RepositoryError(f"не найдено: {url}")
        return self.documents[url]


class QuietHandler(WSGIRequestHandler):
    """Обработчик запросов, не печатающий журнал в консоль."""

    def log_message(self, *args):
        """Подавляет вывод журнала запросов."""


class RegistryServer:
    """Локальный HTTP-сервер, имитирующий реестр npm для тестов.

    documents: словарь имя пакета и ответ (словарь для JSON или готовая
    строка). Для неизвестных имён сервер отвечает 404.
    """

    def __init__(self, documents: dict) -> None:
        """Создаёт сервер на свободном порту, пока не запуская его."""
        self.documents = documents
        self.requests: list[str] = []
        self.server = make_server(
            LOCALHOST, 0, self.application, handler_class=QuietHandler
        )
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": POLL_INTERVAL},
            daemon=True,
        )

    def application(self, environ, start_response):
        """WSGI-приложение: отдаёт документ по имени пакета или 404."""
        name = environ["PATH_INFO"].lstrip("/")
        self.requests.append(name)
        document = self.documents.get(name)
        if document is None:
            start_response("404 Not Found", [("Content-Length", "0")])
            return [b""]
        if not isinstance(document, str):
            document = json.dumps(document)
        body = document.encode("utf-8")
        start_response("200 OK", [("Content-Length", str(len(body)))])
        return [body]

    @property
    def url(self) -> str:
        """Адрес сервера для параметра repository."""
        return f"http://{LOCALHOST}:{self.server.server_address[1]}"

    def start(self) -> None:
        """Запускает обработку запросов в отдельном потоке."""
        self.thread.start()

    def stop(self) -> None:
        """Останавливает сервер и освобождает порт."""
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


class TempDirTestCase(unittest.TestCase):
    """Основа для тестов, которым нужны временные файлы."""

    def make_folder(self) -> str:
        """Создаёт временную папку, удаляемую после теста."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def start_registry(self, documents: dict) -> RegistryServer:
        """Запускает сервер-имитацию реестра, останавливаемый после теста."""
        server = RegistryServer(documents)
        server.start()
        self.addCleanup(server.stop)
        return server

    def closed_registry_url(self) -> str:
        """Возвращает адрес, по которому никто не слушает."""
        server = RegistryServer({})
        url = server.url
        server.server.server_close()
        return url

    def write_file(self, text, name="file.txt", encoding="utf-8") -> str:
        """Записывает файл во временную папку и возвращает его путь."""
        path = os.path.join(self.make_folder(), name)
        with open(path, "w", encoding=encoding, newline="") as handle:
            handle.write(text)
        return path

    def write_config(self, **changes) -> str:
        """Записывает корректную конфигурацию с заменой отдельных полей."""
        folder = self.make_folder()
        data = {
            "package_name": "express",
            "repository": "https://registry.npmjs.org",
            "test_mode": False,
            "output_file": os.path.join(folder, "graph.png"),
            "max_depth": 3,
        }
        data.update(changes)
        path = os.path.join(folder, "config.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path
