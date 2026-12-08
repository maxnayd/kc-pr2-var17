"""Источники данных о зависимостях: индекс crates.io и тестовый файл.

Для реального репозитория используется sparse-индекс crates.io
(https://index.crates.io): по одному файлу на пакет, каждая строка —
JSON с описанием одной версии и её зависимостей.
"""

import json
import urllib.error
import urllib.request
from collections import namedtuple

Dependency = namedtuple(
    "Dependency", "name req features default_features",
    defaults=((), True),
)

TIMEOUT_SECONDS = 20
USER_AGENT = "kc-depgraph-student/1.0"
SHORT_PATHS = {1: "1/{name}", 2: "2/{name}", 3: "3/{first}/{name}"}
USED_KINDS = ("normal", "build")
ANY_VERSION = "*"
HTTP_NOT_FOUND = 404
NEVER_ACTIVE_TARGET = "cfg(any())"


class SourceError(Exception):
    """Ошибка получения данных о пакетах."""


def index_path(name):
    """Путь файла пакета в sparse-индексе crates.io."""
    low = name.lower()
    short = SHORT_PATHS.get(len(low))
    if short:
        return short.format(name=low, first=low[:1])
    return f"{low[:2]}/{low[2:4]}/{low}"


def http_fetch(url):
    """Скачать текст по URL (стандартная библиотека)."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:
            return resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        if err.code == HTTP_NOT_FOUND:
            raise SourceError(f"пакет не найден: {url}") from None
        raise SourceError(f"HTTP {err.code} при запросе {url}") from None
    except (urllib.error.URLError, OSError) as err:
        raise SourceError(f"сеть недоступна ({url}): {err}") from None


def parse_index(text):
    """Разобрать содержимое файла индекса в список описаний версий."""
    entries = []
    for line in text.splitlines():
        if line.strip():
            entries.append(json.loads(line))
    return entries


def active_optional(entry, features, use_default):
    """Вернуть (включённые optional-зависимости, проброшенные features).

    Запись 'x/feat' включает зависимость x и передаёт ей feature feat.
    """
    table = dict(entry.get("features2") or {})
    table.update(entry.get("features") or {})
    pending = list(features) + (["default"] if use_default else [])
    seen, active, forwarded = set(), set(), {}
    while pending:
        item = pending.pop()
        if item in seen:
            continue
        seen.add(item)
        head = item.split("/")[0]
        if item.startswith("dep:"):
            active.add(item[len("dep:"):])
        elif "/" in item:
            target = head.rstrip("?")
            forwarded.setdefault(target, []).append(item.split("/")[1])
            if target == head:
                active.add(head)
        elif item in table:
            pending.extend(table[item])
        else:
            active.add(item)
    return active, forwarded


def entry_deps(entry, features=(), use_default=True):
    """Прямые зависимости версии с учётом features.

    Пропускаются dev, cfg(any()) и optional, не включённые features.
    """
    active, forwarded = active_optional(entry, features, use_default)
    result = []
    for dep in entry.get("deps", []):
        if dep.get("kind") not in USED_KINDS:
            continue
        if dep.get("target") == NEVER_ACTIVE_TARGET:
            continue
        if dep.get("optional") and dep["name"] not in active:
            continue
        item = Dependency(
            dep.get("package") or dep["name"], dep["req"],
            tuple(dep.get("features") or ())
            + tuple(forwarded.get(dep["name"], ())),
            dep.get("default_features", True),
        )
        if item not in result:
            result.append(item)
    return result


class RemoteSource:
    """Данные из sparse-индекса crates.io."""

    def __init__(self, base_url, fetch=http_fetch):
        """Запомнить адрес индекса и функцию загрузки."""
        self.base_url = base_url.rstrip("/")
        self.fetch = fetch
        self.cache = {}

    def entries(self, name):
        """Все версии пакета (с кэшированием)."""
        if name not in self.cache:
            text = self.fetch(f"{self.base_url}/{index_path(name)}")
            self.cache[name] = parse_index(text)
        return self.cache[name]

    def direct_deps(self, name, version, features=(), use_default=True):
        """Прямые зависимости пакета заданной версии."""
        for entry in self.entries(name):
            if entry["vers"] == version:
                return entry_deps(entry, features, use_default)
        raise SourceError(f"версия {version} пакета {name} не найдена")


class TestSource:
    """Тестовый репозиторий: строки вида 'A: B C'."""

    __test__ = False

    def __init__(self, path):
        """Загрузить граф из файла."""
        self.graph = self.read(path)

    @staticmethod
    def read(path):
        """Прочитать файл описания графа."""
        graph = {}
        try:
            with open(path, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
        except OSError as err:
            raise SourceError(f"не удалось прочитать {path}: {err}") from None
        for number, raw in enumerate(lines, start=1):
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            name, sep, rest = line.partition(":")
            if not sep or not name.strip():
                raise SourceError(f"{path}:{number}: ожидалось 'A: B C'")
            graph[name.strip()] = rest.split()
        for deps in list(graph.values()):
            for dep in deps:
                graph.setdefault(dep, [])
        return graph

    def direct_deps(self, name, version="", features=(), use_default=True):
        """Прямые зависимости пакета (упомянутые, но не описанные — листы)."""
        if name not in self.graph:
            raise SourceError(f"пакет {name} не найден в тестовом файле")
        return [Dependency(dep, ANY_VERSION) for dep in self.graph[name]]


def make_source(config):
    """Создать источник данных по конфигурации."""
    if config.repo_mode == "test":
        return TestSource(config.repo)
    return RemoteSource(config.repo)
