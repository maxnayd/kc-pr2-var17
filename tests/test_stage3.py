"""Тесты этапа 3: граф, глубина, фильтр, циклы, semver."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

import graph as gr  # noqa: E402
import semver  # noqa: E402
from sources import TestSource  # noqa: E402


def make(name, repo, depth, text=""):
    """Построить граф для тестового файла."""
    source = TestSource(os.path.join(ROOT, "examples", repo))
    resolver = gr.Resolver(source, False)
    return gr.build_graph(
        (name, ""), resolver.children, depth,
        lambda node: bool(text) and text in node[0])


def names(nodes):
    """Имена вершин списком."""
    return [node[0] for node in nodes]


class GraphTest(unittest.TestCase):
    """Проверка построения графа."""

    def test_transitive(self):
        """Транзитивные зависимости попадают в граф."""
        graph = make("A", "repo_basic.txt", 10)
        self.assertEqual(
            sorted(names(graph.depth)), ["A", "B", "C", "D", "E", "F"])

    def test_max_depth(self):
        """Глубина ограничивает раскрытие вершин."""
        graph = make("A", "repo_basic.txt", 2)
        self.assertNotIn("F", names(graph.depth))
        self.assertNotIn(("D", ""), graph.edges)

    def test_filter(self):
        """Вершины с подстрокой исключаются вместе с поддеревом."""
        graph = make("A", "repo_basic.txt", 10, "D")
        self.assertNotIn("D", names(graph.depth))

    def test_cycle(self):
        """Цикл не приводит к зацикливанию и обнаруживается."""
        graph = make("A", "repo_cycle.txt", 10)
        self.assertEqual(gr.find_cycles(graph), [(("D", ""), ("A", ""))])

    def test_shortest_depth_wins(self):
        """Глубина вершины — по кратчайшему пути."""
        graph = make("A", "repo_basic.txt", 10)
        self.assertEqual(graph.depth[("D", "")], 2)


class SemverTest(unittest.TestCase):
    """Проверка требований версий Cargo."""

    def test_requirements(self):
        """Типичные требования."""
        cases = [
            ("1.2.3", "^1.2.3", True), ("2.0.0", "^1.2.3", False),
            ("0.2.9", "^0.2.3", True), ("0.3.0", "^0.2.3", False),
            ("0.0.4", "^0.0.3", False), ("1.9.0", "1", True),
            ("1.3.0", "~1.2", False), ("1.2.9", "1.2.*", True),
            ("1.4.9", ">=1.2, <1.5", True), ("1.5.0", ">=1.2, <1.5", False),
            ("9.0.0", "*", True), ("1.2.4", "=1.2.3", False),
        ]
        for version, req, expected in cases:
            with self.subTest(version=version, req=req):
                self.assertEqual(semver.satisfies(version, req), expected)

    def test_pick_version(self):
        """Берётся наибольшая релизная версия."""
        versions = ["1.0.0", "1.5.0", "2.0.0", "1.9.0-rc.1"]
        self.assertEqual(semver.pick_version(versions, "^1"), "1.5.0")
        self.assertIsNone(semver.pick_version(versions, "^3"))


if __name__ == "__main__":
    unittest.main()
