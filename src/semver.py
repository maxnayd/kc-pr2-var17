"""Минимальная реализация семантических версий и требований Cargo."""

import re

VERSION_RE = re.compile(r"^(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?"
                        r"(?:\+.*)?$")
COMPARATOR_RE = re.compile(r"^(\^|~|=|>=|<=|>|<)?\s*(.+)$")
WILDCARDS = ("*", "x", "X")
ONE_PART = 1
TWO_PARTS = 2
PARTS = 3


class VersionError(Exception):
    """Некорректная версия или требование."""


def parse_partial(text):
    """Разобрать версию вида 1, 1.2, 1.2.3, 1.*; вернуть список чисел."""
    numbers = []
    for piece in text.strip().split("."):
        if piece in WILDCARDS:
            break
        if not piece.isdigit():
            raise VersionError(f"некорректная версия '{text}'")
        numbers.append(int(piece))
    if len(numbers) > PARTS:
        raise VersionError(f"некорректная версия '{text}'")
    return numbers


def version_key(text):
    """Ключ сортировки версии; пререлизы меньше релиза."""
    match = VERSION_RE.match(text)
    if not match:
        raise VersionError(f"некорректная версия '{text}'")
    major, minor, patch = (int(g or 0) for g in match.group(1, 2, 3))
    pre = match.group(4)
    return (major, minor, patch, 0 if pre else 1, pre or "")


def is_prerelease(text):
    """Есть ли у версии суффикс -pre."""
    match = VERSION_RE.match(text)
    return bool(match and match.group(4))


def padded(parts):
    """Дополнить список до трёх чисел нулями."""
    return tuple(parts) + (0,) * (PARTS - len(parts))


def bump(parts):
    """Увеличить последнюю указанную часть, остальные обнулить."""
    if not parts:
        return None
    grown = list(parts)
    grown[-1] += 1
    return padded(grown)


def caret_upper(parts):
    """Верхняя (исключая) граница для ^parts."""
    major = parts[0]
    minor = parts[1] if len(parts) > ONE_PART else None
    if major or len(parts) == ONE_PART:
        return (major + 1, 0, 0)
    if minor or len(parts) == TWO_PARTS:
        return (0, minor + 1, 0)
    return (0, 0, parts[2] + 1)


def tilde_upper(parts):
    """Верхняя (исключая) граница для ~parts."""
    if len(parts) == ONE_PART:
        return (parts[0] + 1, 0, 0)
    return (parts[0], parts[1] + 1, 0)


def comparator_bounds(op, parts):
    """Вернуть (нижняя включая, верхняя исключая); None — без границы."""
    low = padded(parts)
    if not parts:
        return None, None
    if op in (None, "^"):
        return low, caret_upper(parts)
    if op == "~":
        return low, tilde_upper(parts)
    if op == "=":
        return low, bump(parts)
    if op == ">":
        return bump(parts), None
    if op == ">=":
        return low, None
    if op == "<":
        return None, low
    return None, bump(parts)


def split_comparator(text):
    """Разбить '>=1.2' на оператор и числа версии."""
    match = COMPARATOR_RE.match(text.strip())
    if not match:
        raise VersionError(f"некорректное требование '{text}'")
    op = match.group(1)
    rest = match.group(2)
    if op is None and any(w in rest for w in WILDCARDS):
        op = "="
    return op, parse_partial(rest)


def satisfies(version, req):
    """Проверить, что версия удовлетворяет требованию Cargo."""
    key = version_key(version)[:PARTS]
    for text in req.split(","):
        low, high = comparator_bounds(*split_comparator(text))
        if low is not None and key < low:
            return False
        if high is not None and key >= high:
            return False
    return True


def pick_version(versions, req):
    """Выбрать наибольшую релизную версию, подходящую под req."""
    suitable = [
        v for v in versions
        if not is_prerelease(v) and satisfies(v, req)
    ]
    if not suitable:
        return None
    return max(suitable, key=version_key)
