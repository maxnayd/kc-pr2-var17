"""Загрузка и проверка конфигурации инструмента."""

import os
import re
from collections import namedtuple

import miniyaml

Config = namedtuple(
    "Config",
    "package repo repo_mode version output ascii_tree max_depth filter",
)

MODE_REMOTE = "remote"
MODE_TEST = "test"
MODES = (MODE_REMOTE, MODE_TEST)
MIN_DEPTH = 1
NAME_RE = re.compile(r"^[A-Za-z0-9_-]+$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$")
URL_PREFIXES = ("http://", "https://")
REQUIRED = ("package", "repo", "repo_mode")
DEFAULTS = {
    "version": "",
    "output": "graph.svg",
    "ascii_tree": False,
    "max_depth": 3,
    "filter": "",
}


class ConfigError(Exception):
    """Ошибка значения параметра конфигурации."""


def require_type(key, value, expected):
    """Проверить тип значения параметра."""
    if not isinstance(value, expected) or (
        expected is int and isinstance(value, bool)
    ):
        raise ConfigError(f"параметр '{key}': неверный тип значения")


def check_package(values):
    """Проверить имя пакета."""
    require_type("package", values["package"], str)
    if not NAME_RE.match(values["package"]):
        raise ConfigError("параметр 'package': допустимы буквы, цифры, _ и -")


def check_repo(values):
    """Проверить URL репозитория или путь к тестовому файлу."""
    require_type("repo", values["repo"], str)
    if values["repo_mode"] == MODE_REMOTE:
        if not values["repo"].startswith(URL_PREFIXES):
            raise ConfigError("параметр 'repo': нужен URL http(s)://...")
    elif not os.path.isfile(values["repo"]):
        raise ConfigError(f"параметр 'repo': нет файла {values['repo']}")


def check_version(values):
    """Проверить версию пакета (обязательна для remote)."""
    require_type("version", values["version"], str)
    version = values["version"]
    if values["repo_mode"] == MODE_REMOTE and not version:
        raise ConfigError("параметр 'version' обязателен в режиме remote")
    if version and not VERSION_RE.match(version):
        raise ConfigError("параметр 'version': формат MAJOR.MINOR.PATCH")


def check_output(values):
    """Проверить имя файла изображения."""
    require_type("output", values["output"], str)
    if not values["output"].lower().endswith(".svg"):
        raise ConfigError("параметр 'output': имя должно оканчиваться .svg")


def check_numbers_and_flags(values):
    """Проверить ascii_tree, max_depth и filter."""
    require_type("ascii_tree", values["ascii_tree"], bool)
    require_type("max_depth", values["max_depth"], int)
    require_type("filter", values["filter"], str)
    if values["max_depth"] < MIN_DEPTH:
        raise ConfigError(f"параметр 'max_depth': минимум {MIN_DEPTH}")


def validate(raw):
    """Проверить словарь параметров и вернуть Config."""
    unknown = set(raw) - set(REQUIRED) - set(DEFAULTS)
    if unknown:
        raise ConfigError(f"неизвестные параметры: {sorted(unknown)}")
    for key in REQUIRED:
        if key not in raw:
            raise ConfigError(f"отсутствует обязательный параметр '{key}'")
    values = dict(DEFAULTS)
    values.update(raw)
    if values["repo_mode"] not in MODES:
        raise ConfigError(f"параметр 'repo_mode': одно из {MODES}")
    for check in (check_package, check_repo, check_version, check_output,
                  check_numbers_and_flags):
        check(values)
    return Config(**values)


def load(path):
    """Прочитать YAML-файл и вернуть проверенный Config."""
    try:
        with open(path, encoding="utf-8") as handle:
            raw = miniyaml.parse(handle.read())
    except OSError as err:
        raise ConfigError(f"не удалось открыть {path}: {err}") from None
    except miniyaml.YamlError as err:
        raise ConfigError(f"YAML: {err}") from None
    return validate(raw)


def format_config(config):
    """Вернуть параметры в виде строк 'ключ: значение'."""
    items = config._asdict().items()
    return "\n".join(f"{key}: {value}" for key, value in items)
