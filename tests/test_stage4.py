"""Тесты этапа 4: порядок загрузки зависимостей."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

import graph as gr  # noqa: E402
from sources import TestSource  # noqa: E402


def order_of(repo, root="A", depth=10):
    """Порядок загрузки (имена) для тестового файла."""
    source = TestSource(os.path.join(ROOT, "examples", repo))
    resolver = gr.Resolver(source, False)
    built = gr.build_graph((root, ""), resolver.children, depth,
                           lambda node: False)
    return [node[0] for node in gr.load_order(built)], built


class LoadOrderTest(unittest.TestCase):
    """Проверка порядка загрузки."""

    def test_basic_order(self):
        """Точный порядок для examples/repo_basic.txt."""
        order, _ = order_of("repo_basic.txt")
        self.assertEqual(order, ["D", "B", "F", "E", "C", "A"])

    def test_dependencies_first(self):
        """Каждая зависимость идёт раньше зависящего пакета."""
        order, built = order_of("repo_basic.txt")
        for node, kids in built.edges.items():
            for kid in kids:
                self.assertLess(order.index(kid[0]), order.index(node[0]))

    def test_cycle_terminates(self):
        """При цикле порядок строится, каждый пакет — один раз."""
        order, _ = order_of("repo_cycle.txt")
        self.assertEqual(sorted(order), ["A", "B", "C", "D", "E"])
        self.assertEqual(order[-1], "A")


if __name__ == "__main__":
    unittest.main()
