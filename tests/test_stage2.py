"""Тесты этапа 2: получение прямых зависимостей."""

import json
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

import sources  # noqa: E402

INDEX_TEXT = "\n".join(json.dumps(item) for item in [
    {"name": "demo", "vers": "1.0.0", "deps": [
        {"name": "a", "req": "^1", "kind": "normal", "optional": False},
        {"name": "b", "req": "^2", "kind": "dev", "optional": False},
        {"name": "c", "req": "^3", "kind": "normal", "optional": True},
        {"name": "d", "req": "1", "kind": "build", "optional": False},
        {"name": "x", "req": "1", "kind": "normal", "optional": False,
         "package": "real-x"},
    ]},
    {"name": "demo", "vers": "2.0.0", "deps": []},
])


class IndexTest(unittest.TestCase):
    """Проверка работы с индексом crates.io."""

    def test_index_path(self):
        """Правила раскладки sparse-индекса."""
        self.assertEqual(sources.index_path("a"), "1/a")
        self.assertEqual(sources.index_path("ab"), "2/ab")
        self.assertEqual(sources.index_path("abc"), "3/a/abc")
        self.assertEqual(sources.index_path("Serde"), "se/rd/serde")

    def test_direct_deps(self):
        """dev и optional отбрасываются, переименование учитывается."""
        source = sources.RemoteSource("http://x/", lambda url: INDEX_TEXT)
        deps = source.direct_deps("demo", "1.0.0")
        self.assertEqual(
            [(d.name, d.req) for d in deps],
            [("a", "^1"), ("d", "1"), ("real-x", "1")],
        )

    def test_unknown_version(self):
        """Несуществующая версия — SourceError."""
        source = sources.RemoteSource("http://x", lambda url: INDEX_TEXT)
        with self.assertRaises(sources.SourceError):
            source.direct_deps("demo", "9.9.9")


class TestRepoTest(unittest.TestCase):
    """Проверка тестового файла."""

    def test_direct(self):
        """Прямые зависимости из examples/repo_basic.txt."""
        source = sources.TestSource(
            os.path.join(ROOT, "examples", "repo_basic.txt"))
        self.assertEqual([d.name for d in source.direct_deps("C")], ["D", "E"])
        self.assertEqual(source.direct_deps("F"), [])

    def test_unknown_package(self):
        """Пакета нет в файле."""
        source = sources.TestSource(
            os.path.join(ROOT, "examples", "repo_basic.txt"))
        with self.assertRaises(sources.SourceError):
            source.direct_deps("Z")


if __name__ == "__main__":
    unittest.main()
