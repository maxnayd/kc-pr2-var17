"""Самопроверка правил оформления: длина строк и функций, аргументы,
магические числа в сравнениях, цикломатическая сложность."""

import ast
import glob
import sys

MAX_LINE = 80
MAX_FUNC_LINES = 40
MAX_ARGS = 7
MAX_COMPLEXITY = 10
BRANCH_NODES = (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.IfExp,
                ast.comprehension, ast.Assert)


def complexity(func):
    """Приблизительная цикломатическая сложность функции."""
    total = 1
    for node in ast.walk(func):
        if isinstance(node, BRANCH_NODES):
            total += 1
        elif isinstance(node, ast.BoolOp):
            total += len(node.values) - 1
    return total


def is_magic(node):
    """Числовой литерал в сравнении."""
    return isinstance(node, ast.Constant) and isinstance(
        node.value, (int, float)) and not isinstance(node.value, bool)


def check_function(path, func):
    """Проверки одной функции; вернуть список замечаний."""
    issues = []
    length = func.end_lineno - func.lineno + 1
    if length > MAX_FUNC_LINES:
        issues.append(f"{path}:{func.lineno} {func.name}: {length} строк")
    if len(func.args.args) > MAX_ARGS:
        issues.append(f"{path}:{func.lineno} {func.name}: много аргументов")
    if complexity(func) > MAX_COMPLEXITY:
        issues.append(f"{path}:{func.lineno} {func.name}: сложность")
    if not ast.get_docstring(func):
        issues.append(f"{path}:{func.lineno} {func.name}: нет docstring")
    return issues


def check_file(path):
    """Проверить один файл."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    issues = []
    for number, line in enumerate(text.splitlines(), start=1):
        if len(line) > MAX_LINE:
            issues.append(f"{path}:{number} строка длиннее {MAX_LINE}")
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            issues += check_function(path, node)
        if isinstance(node, ast.Compare) and any(
            is_magic(n) for n in [node.left] + node.comparators
        ):
            issues.append(f"{path}:{node.lineno} магическое число")
    return issues


def main():
    """Проверить src, tests, tools."""
    files = glob.glob("src/*.py") + glob.glob("tests/*.py")
    files += glob.glob("tools/*.py")
    issues = [item for path in files for item in check_file(path)]
    print("\n".join(issues) or "OK")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
