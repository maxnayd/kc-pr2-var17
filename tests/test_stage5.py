"""Тесты этапа 5: ASCII-дерево, D2 и SVG."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

import graph as gr  # noqa: E402
import render  # noqa: E402
import svg  # noqa: E402
from sources import TestSource  # noqa: E402


def make(repo):
    """Граф для тестового файла из examples."""
    source = TestSource(os.path.join(ROOT, "examples", repo))
    resolver = gr.Resolver(source, False)
    return gr.build_graph(("A", ""), resolver.children, 10, lambda n: False)


class RenderTest(unittest.TestCase):
    """Проверка текстовых представлений."""

    def test_ascii_tree(self):
        """Дерево с пометками (*) и (цикл)."""
        expected = "\n".join([
            "A", "├── B", "│   └── D", "│       ├── A (цикл)",
            "│       └── E", "└── C", "    └── D (*)",
        ])
        self.assertEqual(render.ascii_tree(make("repo_cycle.txt")), expected)

    def test_d2(self):
        """D2-описание содержит все рёбра."""
        text = render.to_d2(make("repo_basic.txt"))
        for edge in ('"A" -> "B"', '"C" -> "E"', '"E" -> "F"'):
            self.assertIn(edge, text)

    def test_svg(self):
        """SVG содержит все вершины и корректный корневой элемент."""
        text = svg.to_svg(make("repo_cycle.txt"))
        self.assertTrue(text.startswith("<svg"))
        self.assertEqual(text.count("<rect"), 5)
        self.assertTrue(text.rstrip().endswith("</svg>"))


if __name__ == "__main__":
    unittest.main()
