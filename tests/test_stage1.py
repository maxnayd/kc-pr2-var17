"""Тесты этапа 1: YAML и проверка параметров."""

import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))

import config  # noqa: E402
import miniyaml  # noqa: E402

REPO = os.path.join(ROOT, "examples", "repo_basic.txt")
GOOD_REMOTE = {
    "package": "serde", "repo": "https://index.crates.io",
    "repo_mode": "remote", "version": "1.0.0",
}


class YamlTest(unittest.TestCase):
    """Проверка мини-разборщика YAML."""

    def test_types(self):
        """Строки, числа, булевы значения и комментарии."""
        text = "a: 5  # c\nb: true\nc: 'x y'\nd: abc\n"
        self.assertEqual(
            miniyaml.parse(text), {"a": 5, "b": True, "c": "x y", "d": "abc"}
        )

    def test_errors(self):
        """Некорректный YAML вызывает YamlError."""
        for bad in ("novalue", "a: 1\na: 2", "a: 'x"):
            with self.subTest(bad=bad):
                with self.assertRaises(miniyaml.YamlError):
                    miniyaml.parse(bad)


class ConfigTest(unittest.TestCase):
    """Проверка валидации конфигурации."""

    def test_defaults(self):
        """Необязательные параметры получают значения по умолчанию."""
        result = config.validate(dict(GOOD_REMOTE))
        self.assertEqual(result.max_depth, 3)
        self.assertFalse(result.ascii_tree)

    def test_test_mode(self):
        """Режим test: версия необязательна, файл должен существовать."""
        raw = {"package": "A", "repo": REPO, "repo_mode": "test"}
        self.assertEqual(config.validate(raw).package, "A")

    def test_errors(self):
        """Ошибки для каждого параметра."""
        cases = [
            {"package": "bad name!"},
            {"repo": "ftp://x"},
            {"repo_mode": "other"},
            {"version": "1.0"},
            {"version": ""},
            {"output": "graph.png"},
            {"ascii_tree": "yes please"},
            {"max_depth": 0},
            {"max_depth": "3"},
            {"filter": 5},
            {"unknown": 1},
        ]
        for patch in cases:
            raw = dict(GOOD_REMOTE)
            raw.update(patch)
            with self.subTest(patch=patch):
                with self.assertRaises(config.ConfigError):
                    config.validate(raw)

    def test_missing_required(self):
        """Отсутствие обязательного параметра."""
        with self.assertRaises(config.ConfigError):
            config.validate({"package": "a"})

    def test_missing_file(self):
        """Несуществующий файл конфигурации."""
        with self.assertRaises(config.ConfigError):
            config.load("no_such_file.yaml")


if __name__ == "__main__":
    unittest.main()
