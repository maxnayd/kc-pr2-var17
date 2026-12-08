"""Граф зависимостей: построение DFS без рекурсии, циклы, порядок загрузки.

Вершина графа — пара (имя, версия); в тестовом режиме версия пустая.
"""

from collections import namedtuple

import semver
from sources import SourceError

Graph = namedtuple("Graph", "root depth edges")

WHITE, GRAY, BLACK = 0, 1, 2


def label(node):
    """Текстовое представление вершины."""
    name, version = node
    return f"{name} {version}" if version else name


class Resolver:
    """Превращает вершину в список вершин-зависимостей."""

    def __init__(self, source, remote):
        """Запомнить источник данных и режим (remote/test)."""
        self.source = source
        self.remote = remote
        self.requests = {}

    def resolve(self, dep):
        """Выбрать версию зависимости и вернуть вершину."""
        if not self.remote:
            return (dep.name, "")
        request = (dep.features, dep.default_features)
        versions = [
            entry["vers"] for entry in self.source.entries(dep.name)
            if not entry.get("yanked")
        ]
        chosen = semver.pick_version(versions, dep.req)
        if chosen is None:
            raise SourceError(f"{dep.name}: нет версии под '{dep.req}'")
        node = (dep.name, chosen)
        self.requests.setdefault(node, request)
        return node

    def children(self, node):
        """Прямые зависимости вершины (без повторов).

        Features берутся из первого ребра, которым найдена вершина.
        """
        result = []
        features, use_default = self.requests.get(node, ((), True))
        for dep in self.source.direct_deps(*node, features, use_default):
            child = self.resolve(dep)
            if child not in result:
                result.append(child)
        return result


def build_graph(root, children_of, max_depth, excluded):
    """Построить граф обходом в глубину (стек, без рекурсии).

    Вершины на глубине max_depth попадают в граф, но не раскрываются.
    Вершина раскрывается повторно, если найден более короткий путь:
    так глубина не искажается порядком обхода.
    """
    depth = {root: 0}
    edges = {}
    stack = [(root, 0)]
    while stack:
        node, level = stack.pop()
        if level > depth[node] or level >= max_depth:
            continue
        kids = [c for c in children_of(node) if not excluded(c)]
        edges[node] = kids
        for kid in reversed(kids):
            if kid not in depth or level + 1 < depth[kid]:
                depth[kid] = level + 1
                stack.append((kid, level + 1))
    return Graph(root, depth, edges)


def find_cycles(graph):
    """Найти обратные рёбра (циклы) итеративным DFS."""
    color = {}
    cycles = []
    stack = [(graph.root, iter(graph.edges.get(graph.root, [])))]
    color[graph.root] = GRAY
    while stack:
        node, kids = stack[-1]
        kid = next(kids, None)
        if kid is None:
            color[node] = BLACK
            stack.pop()
        elif color.get(kid, WHITE) == GRAY:
            cycles.append((node, kid))
        elif color.get(kid, WHITE) == WHITE:
            color[kid] = GRAY
            stack.append((kid, iter(graph.edges.get(kid, []))))
    return cycles


def load_order(graph):
    """Порядок загрузки: зависимости раньше зависящих (пост-порядок DFS)."""
    order = []
    seen = {graph.root}
    stack = [(graph.root, iter(graph.edges.get(graph.root, [])))]
    while stack:
        node, kids = stack[-1]
        kid = next(kids, None)
        if kid is None:
            order.append(node)
            stack.pop()
        elif kid not in seen:
            seen.add(kid)
            stack.append((kid, iter(graph.edges.get(kid, []))))
    return order
