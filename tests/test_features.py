"""Тесты учёта features при выборе зависимостей."""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import sources  # noqa: E402

ENTRY = {
    "name": "demo", "vers": "1.0.0",
    "features": {"default": ["std"], "std": ["opt/std", "dep:extra"],
                 "weak": ["maybe?/x"]},
    "deps": [
        {"name": "opt", "req": "1", "kind": "normal", "optional": True},
        {"name": "extra", "req": "1", "kind": "normal", "optional": True},
        {"name": "maybe", "req": "1", "kind": "normal", "optional": True},
        {"name": "always", "req": "1", "kind": "normal", "optional": False},
        {"name": "never", "req": "1", "kind": "normal", "optional": False,
         "target": "cfg(any())"},
    ],
}


def names(deps):
    """Имена зависимостей списком."""
    return [dep.name for dep in deps]


class FeatureTest(unittest.TestCase):
    """Проверка включения optional-зависимостей."""

    def test_default_features(self):
        """default -> std -> opt, extra."""
        deps = sources.entry_deps(ENTRY)
        self.assertEqual(names(deps), ["opt", "extra", "always"])

    def test_forwarded_feature(self):
        """'opt/std' передаёт feature std зависимости opt."""
        deps = sources.entry_deps(ENTRY)
        self.assertEqual(deps[0].features, ("std",))

    def test_no_default(self):
        """Без default остаются только обязательные."""
        deps = sources.entry_deps(ENTRY, (), False)
        self.assertEqual(names(deps), ["always"])

    def test_weak_dependency_feature(self):
        """'maybe?/x' не включает optional-зависимость сам по себе."""
        deps = sources.entry_deps(ENTRY, ("weak",), False)
        self.assertEqual(names(deps), ["always"])


if __name__ == "__main__":
    unittest.main()
