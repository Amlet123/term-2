"""Тесты модуля graph: обход в глубину, глубина, циклы, вывод."""

import unittest

import graph
from registry import RegistryRepository
from repository import RepositoryError
from testrepo import FileRepository
from tests.helpers import FakeFetch, make_document

BASE = "https://reg.example"


def build(packages: dict, root="A", depth=10) -> graph.Graph:
    """Строит граф тестового репозитория."""
    return graph.GraphBuilder(FileRepository(packages), depth).build(root)


class BuildTests(unittest.TestCase):
    """Проверки построения графа."""

    def test_diamond(self):
        """Общая зависимость попадает в граф один раз."""
        result = build({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []})
        self.assertEqual(list(result.edges), ["A", "B", "D", "C"])
        self.assertEqual(result.edges["A"], ["B", "C"])
        self.assertEqual(result.edges["C"], ["D"])
        self.assertEqual(result.cycles, [])

    def test_single_package(self):
        """Пакет без зависимостей даёт граф из одного узла."""
        result = build({"A": []})
        self.assertEqual(result.edges, {"A": []})

    def test_depth_limits_analysis(self):
        """Пакеты глубже предела не разбираются и помечаются."""
        chain = {"A": ["B"], "B": ["C"], "C": ["D"], "D": []}
        result = build(chain, depth=2)
        self.assertEqual(list(result.edges), ["A", "B", "C"])
        self.assertEqual(result.truncated, {"C"})
        self.assertEqual(result.edges["C"], [])

    def test_depth_one_is_direct_dependencies(self):
        """Глубина 1 даёт корень и его прямые зависимости."""
        result = build({"A": ["B", "C"], "B": ["D"], "C": [], "D": []}, depth=1)
        self.assertEqual(list(result.edges), ["A", "B", "C"])
        self.assertEqual(result.truncated, {"B"})

    def test_deep_enough_has_no_truncation(self):
        """Если глубины хватает, обрезанных пакетов нет."""
        chain = {"A": ["B"], "B": ["C"], "C": []}
        for depth in (2, 3, 10):
            with self.subTest(depth=depth):
                self.assertEqual(build(chain, depth=depth).truncated, set())

    def test_shorter_path_reexpands_truncated_package(self):
        """Пакет, обрезанный на длинном пути, дообходится по короткому."""
        packages = {
            "A": ["X", "N"], "X": ["Y"], "Y": ["N"], "N": ["M"], "M": [],
        }
        result = build(packages, depth=3)
        self.assertEqual(result.edges["N"], ["M"])
        self.assertIn("M", result.edges)
        self.assertEqual(result.truncated, set())

    def test_shorter_path_reexpands_whole_subtree(self):
        """Поддерево дообходится целиком, если пакет найден ближе к корню."""
        packages = {
            "A": ["X", "N"], "X": ["Y"], "Y": ["N"], "N": ["M"],
            "M": ["P"], "P": ["Q"], "Q": [],
        }
        result = build(packages, depth=4)
        self.assertEqual(result.truncated, set())
        self.assertIn("Q", result.edges)

    def test_unlimited_depth_visits_everything(self):
        """При большой глубине обходится весь достижимый граф."""
        packages = {"A": ["B"], "B": ["C"], "C": ["D"], "D": ["E"], "E": []}
        self.assertEqual(len(build(packages, depth=100).edges), 5)


class CycleTests(unittest.TestCase):
    """Проверки обработки циклических зависимостей."""

    def test_simple_cycle(self):
        """Цикл находится, обход завершается."""
        result = build({"A": ["B"], "B": ["C"], "C": ["A"]})
        self.assertEqual(result.cycles, [["A", "B", "C", "A"]])
        self.assertEqual(result.edges["C"], ["A"])

    def test_self_dependency(self):
        """Пакет, зависящий от самого себя."""
        result = build({"A": ["A"]})
        self.assertEqual(result.cycles, [["A", "A"]])

    def test_several_cycles_without_duplicates(self):
        """Несколько циклов записываются по одному разу."""
        packages = {
            "A": ["B", "C"], "B": ["C", "D"], "C": ["A", "D"],
            "D": ["D", "E"], "E": [],
        }
        result = build(packages)
        self.assertEqual(
            result.cycles,
            [["A", "B", "C", "A"], ["D", "D"], ["A", "C", "A"]],
        )

    def test_cycle_with_depth_limit(self):
        """Цикл за пределом глубины не обнаруживается."""
        result = build({"A": ["B"], "B": ["C"], "C": ["A"]}, depth=1)
        self.assertEqual(result.cycles, [])


class UnresolvedTests(unittest.TestCase):
    """Проверки пакетов, данные о которых получить не удалось."""

    def test_missing_dependency_is_recorded(self):
        """Недоступная зависимость не ломает граф."""
        result = build({"A": ["B", "Z"], "B": []})
        self.assertEqual(list(result.edges), ["A", "B", "Z"])
        self.assertIn("'Z' не найден", result.unresolved["Z"])

    def test_missing_root_raises(self):
        """Ошибка корневого пакета передаётся наверх."""
        with self.assertRaises(RepositoryError):
            build({"A": []}, root="Z")


def registry_graph(documents: dict, root="app", spec="", depth=10):
    """Строит граф поверх реестра с подставной загрузкой."""
    answers = {f"{BASE}/{name}": doc for name, doc in documents.items()}
    repository = RegistryRepository(BASE, FakeFetch(answers))
    return graph.GraphBuilder(repository, depth).build(root, spec)


class RegistryGraphTests(unittest.TestCase):
    """Проверки построения графа поверх реестра."""

    DOCUMENTS = {
        "app": make_document(
            {"1.0.0": {"lib": "^1.0.0", "util": "*"}}, latest="1.0.0"
        ),
        "lib": make_document(
            {"1.0.0": {}, "1.4.0": {"util": "^2.0.0"}, "2.0.0": {}},
            latest="2.0.0",
        ),
        "util": make_document({"2.0.0": {}, "3.0.0": {}}, latest="3.0.0"),
    }

    def test_versions_follow_ranges(self):
        """Версия зависимости выбирается по диапазону родителя."""
        result = registry_graph(self.DOCUMENTS)
        self.assertEqual(result.versions["app"], "1.0.0")
        self.assertEqual(result.versions["lib"], "1.4.0")
        self.assertEqual(result.versions["util"], "3.0.0")

    def test_unsupported_spec_is_unresolved(self):
        """Нерегистровая запись зависимости помечается недоступной."""
        documents = dict(self.DOCUMENTS)
        documents["app"] = make_document(
            {"1.0.0": {"lib": "git+https://x/y.git"}}, latest="1.0.0"
        )
        result = registry_graph(documents)
        self.assertIn("lib", result.unresolved)
        self.assertEqual(list(result.edges), ["app", "lib"])

    def test_missing_package_is_unresolved(self):
        """Зависимость, которой нет в реестре, помечается недоступной."""
        documents = {"app": self.DOCUMENTS["app"]}
        result = registry_graph(documents)
        self.assertEqual(set(result.unresolved), {"lib", "util"})

    def test_root_spec(self):
        """Версия корневого пакета задаётся записью."""
        documents = {
            "app": make_document({"1.0.0": {}, "2.0.0": {"x": "1"}}, "2.0.0")
        }
        result = registry_graph(documents, spec="1.0.0", depth=1)
        self.assertEqual(result.versions["app"], "1.0.0")
        self.assertEqual(result.edges["app"], [])

    def test_missing_root_raises(self):
        """Корневой пакет, которого нет в реестре, даёт ошибку."""
        with self.assertRaises(RepositoryError):
            registry_graph({}, root="nope")


class LoadOrderTests(unittest.TestCase):
    """Проверки порядка загрузки."""

    def order(self, packages, root="A", depth=10):
        """Возвращает порядок загрузки для тестового репозитория."""
        return graph.load_order(build(packages, root, depth))

    def test_diamond(self):
        """Зависимости идут раньше зависимых."""
        packages = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
        self.assertEqual(self.order(packages), ["D", "B", "C", "A"])

    def test_single_package(self):
        """У одного пакета порядок состоит из него самого."""
        self.assertEqual(self.order({"A": []}), ["A"])

    def test_chain_is_reversed(self):
        """Цепочка загружается с конца."""
        packages = {"A": ["B"], "B": ["C"], "C": []}
        self.assertEqual(self.order(packages), ["C", "B", "A"])

    def test_every_package_after_its_dependencies(self):
        """В широком графе нет рёбер, нарушающих порядок."""
        packages = {
            "A": ["B", "C", "D"], "B": ["E", "F"], "C": ["F", "G"],
            "D": ["G", "H"], "E": ["I"], "F": ["I"], "G": ["J"],
            "H": ["J"], "I": [], "J": [],
        }
        result = build(packages)
        order = graph.load_order(result)
        self.assertEqual(sorted(order), sorted(packages))
        position = {name: index for index, name in enumerate(order)}
        for parent, children in result.edges.items():
            for child in children:
                self.assertLess(position[child], position[parent])

    def test_cycle_does_not_hang(self):
        """В цикле порядок условный, но каждый пакет есть один раз."""
        order = self.order({"A": ["B"], "B": ["C"], "C": ["A"]})
        self.assertEqual(order, ["C", "B", "A"])

    def test_depth_limit_is_respected(self):
        """Пакеты за пределом глубины в порядок не попадают."""
        packages = {"A": ["B"], "B": ["C"], "C": []}
        self.assertEqual(self.order(packages, depth=1), ["B", "A"])

    def test_unresolved_package_is_listed(self):
        """Недоступный пакет остаётся в порядке с пометкой в выводе."""
        text = graph.format_load_order(build({"A": ["Z"]}))
        self.assertIn("1. Z (недоступен)", text)
        self.assertIn("2. A", text)

    def test_format(self):
        """Вывод нумеруется, номера выровнены по ширине."""
        names = [chr(ord("B") + index) for index in range(9)]
        packages = {"A": names, **{name: [] for name in names}}
        lines = graph.format_load_order(build(packages)).splitlines()
        self.assertEqual(
            lines[0], "Порядок загрузки (зависимости раньше зависимых):"
        )
        self.assertEqual(lines[1], "   1. B")
        self.assertEqual(lines[-1], "  10. A")

    def test_cycle_warning(self):
        """При циклах выводится предупреждение."""
        text = graph.format_load_order(build({"A": ["A"]}))
        self.assertIn("есть циклы", text)

    def test_versions_in_format(self):
        """Для пакетов из реестра в порядке указаны версии."""
        documents = {
            "app": make_document({"1.0.0": {"lib": "^1"}}, latest="1.0.0"),
            "lib": make_document({"1.4.0": {}}, latest="1.4.0"),
        }
        text = graph.format_load_order(registry_graph(documents))
        self.assertEqual(
            text.splitlines()[1:], ["  1. lib@1.4.0", "  2. app@1.0.0"]
        )


class FormatTests(unittest.TestCase):
    """Проверки текстового вывода графа."""

    def test_diamond_output(self):
        """Вывод содержит узлы, итоги и не содержит секции циклов."""
        text = graph.format_graph(
            build({"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}, depth=3)
        )
        self.assertEqual(
            text.splitlines(),
            [
                "Граф зависимостей A (максимальная глубина 3):",
                "  A -> B C",
                "  B -> D",
                "  D",
                "  C -> D",
                "Пакетов: 4, зависимостей: 4",
            ],
        )

    def test_cycles_and_truncation_are_shown(self):
        """Циклы и предел глубины отмечены в выводе."""
        cyc = graph.format_graph(build({"A": ["B"], "B": ["A"]}))
        self.assertIn("Циклические зависимости (1):", cyc)
        self.assertIn("  A -> B -> A", cyc)
        chain = {"A": ["B"], "B": ["C"], "C": []}
        cut = graph.format_graph(build(chain, depth=1))
        self.assertIn("B (глубина 1 достигнута)", cut)

    def test_unresolved_is_shown(self):
        """Недоступный пакет выводится с причиной."""
        text = graph.format_graph(build({"A": ["Z"]}))
        self.assertIn("Z (недоступен: пакет 'Z' не найден", text)

    def test_versions_are_shown(self):
        """Для пакетов из реестра выводится версия."""
        documents = {"app": make_document({"1.2.3": {}}, latest="1.2.3")}
        text = graph.format_graph(registry_graph(documents))
        self.assertIn("Граф зависимостей app@1.2.3", text)
        self.assertIn("  app@1.2.3\n", text + "\n")


if __name__ == "__main__":
    unittest.main()
