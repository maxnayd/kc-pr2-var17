"""Минимальный разборщик плоского YAML (ключ: значение).

Сторонние библиотеки по условию использовать нельзя, поэтому
поддерживается только то подмножество YAML, которое нужно конфигу.
"""

import re

INT_RE = re.compile(r"^-?\d+$")
TRUE_WORDS = ("true", "yes")
FALSE_WORDS = ("false", "no")
QUOTES = ("'", '"')
MIN_QUOTED = 2


class YamlError(Exception):
    """Ошибка синтаксиса YAML-файла."""


def strip_comment(text):
    """Убрать комментарий '# ...' вне кавычек."""
    quote = None
    for index, char in enumerate(text):
        if quote:
            quote = None if char == quote else quote
        elif char in QUOTES:
            quote = char
        elif char == "#" and (not index or text[index - 1].isspace()):
            return text[:index]
    return text


def convert_scalar(raw):
    """Преобразовать текст значения в bool, int или строку."""
    if raw and raw[0] in QUOTES:
        if len(raw) < MIN_QUOTED or raw[-1] != raw[0]:
            raise YamlError(f"незакрытая кавычка: {raw}")
        return raw[1:-1]
    if raw.lower() in TRUE_WORDS:
        return True
    if raw.lower() in FALSE_WORDS:
        return False
    if INT_RE.match(raw):
        return int(raw)
    return raw


def parse_line(line, line_no):
    """Разобрать строку 'ключ: значение' в пару."""
    key, sep, raw = line.partition(":")
    key = key.strip()
    if not sep or not key:
        raise YamlError(f"строка {line_no}: ожидалось 'ключ: значение'")
    return key, convert_scalar(raw.strip())


def parse(text):
    """Разобрать текст YAML в словарь."""
    result = {}
    for line_no, raw_line in enumerate(text.splitlines(), start=1):
        line = strip_comment(raw_line).strip()
        if not line:
            continue
        key, value = parse_line(line, line_no)
        if key in result:
            raise YamlError(f"строка {line_no}: повтор ключа '{key}'")
        result[key] = value
    return result
