"""Тесты модуля registry: клиент реестра npm."""

import unittest

import registry
from repository import RepositoryError
from tests.helpers import FakeFetch, TempDirTestCase, make_document


BASE = "https://reg.example"
LIB = make_document(
    {"1.0.0": {"z": "1", "a": "^2"}, "1.5.0": {"b": "~1.0.0"}, "2.0.0": {}},
    latest="1.5.0",
)


class LoadTests(unittest.TestCase):
    """Проверки загрузки пакета с подстановкой версии."""

    def repo(self, documents=None):
        """Создаёт репозиторий с подставной загрузкой."""
        fetch = FakeFetch(documents or {f"{BASE}/lib": LIB})
        return registry.RegistryRepository(BASE + "/", fetch), fetch

    def test_default_is_latest_tag(self):
        """Без версии берётся тег latest, а не наибольшая версия."""
        package = self.repo()[0].load("lib")
        self.assertEqual(package.version, "1.5.0")
        self.assertEqual(package.dependencies, {"b": "~1.0.0"})

    def test_range_and_exact(self):
        """Диапазон и точная версия."""
        repo = self.repo()[0]
        self.assertEqual(repo.load("lib", "^1.0.0").version, "1.5.0")
        self.assertEqual(repo.load("lib", "1.0.0").version, "1.0.0")

    def test_dependencies_sorted(self):
        """Зависимости перечисляются по алфавиту."""
        package = self.repo()[0].load("lib", "1.0.0")
        self.assertEqual(list(package.dependencies), ["a", "z"])

    def test_deprecated_versions_are_avoided(self):
        """Из подходящих версий предпочитаются неустаревшие."""
        document = make_document({"1.0.0": {}, "1.1.0": {}, "1.2.0": {}})
        document["versions"]["1.2.0"]["deprecated"] = "use 1.1.0"
        repo = self.repo({f"{BASE}/lib": document})[0]
        self.assertEqual(repo.load("lib", "^1.0.0").version, "1.1.0")

    def test_deprecated_version_is_used_if_it_is_the_only_one(self):
        """Если других подходящих нет, берётся и устаревшая версия."""
        document = make_document({"1.0.0": {}})
        document["versions"]["1.0.0"]["deprecated"] = "old"
        repo = self.repo({f"{BASE}/lib": document})[0]
        self.assertEqual(repo.load("lib", "^1.0.0").version, "1.0.0")

    def test_metadata_is_cached(self):
        """Описание пакета запрашивается один раз."""
        repo, fetch = self.repo()
        repo.load("lib")
        repo.load("lib", "1.0.0")
        self.assertEqual(len(fetch.calls), 1)

    def test_scoped_name_is_encoded(self):
        """Слеш в имени с областью кодируется как %2F."""
        url = f"{BASE}/@scope%2Fpkg"
        repo, fetch = self.repo({url: LIB})
        repo.load("@scope/pkg")
        self.assertEqual(fetch.calls, [url])

    def test_no_matching_version(self):
        """Нет версии под диапазон: ошибка с именем пакета."""
        with self.assertRaisesRegex(RepositoryError, "lib: нет версии"):
            self.repo()[0].load("lib", "^9.0.0")

    def test_unsupported_spec(self):
        """Нерегистровые записи (git, файлы) не разрешаются."""
        with self.assertRaises(RepositoryError):
            self.repo()[0].load("lib", "github:user/repo")

    def test_not_a_package_document(self):
        """Ответ без versions не похож на описание пакета."""
        for document in ([], {"name": "x"}, {"versions": []}, "text"):
            with self.subTest(document=document):
                repo = self.repo({f"{BASE}/lib": document})[0]
                with self.assertRaises(RepositoryError):
                    repo.load("lib")

    def test_dependencies_of_wrong_type(self):
        """Некорректный список зависимостей считается пустым."""
        for manifest in ({"dependencies": ["a"]}, {}, None, "x"):
            with self.subTest(manifest=manifest):
                self.assertEqual(registry.clean_dependencies(manifest), {})


class FetchJsonTests(TempDirTestCase):
    """Проверки сетевой загрузки на локальном сервере."""

    def test_success(self):
        """Корректный ответ разбирается как JSON."""
        server = self.start_registry({"lib": LIB})
        result = registry.fetch_json(f"{server.url}/lib")
        self.assertIn("1.5.0", result["versions"])

    def test_not_found(self):
        """Ответ 404 превращается в понятную ошибку."""
        server = self.start_registry({})
        with self.assertRaisesRegex(RepositoryError, "404"):
            registry.fetch_json(f"{server.url}/nope")

    def test_not_json(self):
        """Ответ не в формате JSON."""
        server = self.start_registry({"lib": "<html>"})
        with self.assertRaisesRegex(RepositoryError, "JSON"):
            registry.fetch_json(f"{server.url}/lib")

    def test_no_connection(self):
        """Недоступный адрес даёт ошибку связи."""
        url = self.closed_registry_url()
        with self.assertRaisesRegex(RepositoryError, "нет связи"):
            registry.fetch_json(f"{url}/lib")

    def test_repository_over_http(self):
        """Репозиторий работает поверх реального HTTP-запроса."""
        server = self.start_registry({"lib": LIB})
        package = registry.RegistryRepository(server.url).load("lib", "1.0.0")
        self.assertEqual(package.dependencies, {"a": "^2", "z": "1"})


if __name__ == "__main__":
    unittest.main()
