"""Представления графа: ASCII-дерево и текст на языке D2."""

from graph import label

BRANCH = "├── "
LAST = "└── "
PIPE = "│   "
BLANK = "    "


def ascii_tree(graph):
    """Построить ASCII-дерево итеративно (без рекурсии).

    '(*)' — пакет уже показан выше (поддерево не повторяется),
    '(цикл)' — пакет является собственным предком.
    """
    lines = []
    shown = set()
    stack = [(graph.root, "", "", "", ())]
    while stack:
        node, prefix, connector, child_prefix, path = stack.pop()
        kids = graph.edges.get(node, [])
        mark = ""
        if node in path:
            mark, kids = " (цикл)", []
        elif node in shown and kids:
            mark, kids = " (*)", []
        shown.add(node)
        lines.append(f"{prefix}{connector}{label(node)}{mark}")
        for index in reversed(range(len(kids))):
            last = index == len(kids) - 1
            stack.append((
                kids[index], child_prefix, LAST if last else BRANCH,
                child_prefix + (BLANK if last else PIPE), path + (node,),
            ))
    return "\n".join(lines)


def d2_id(node):
    """Идентификатор вершины в кавычках для D2."""
    text = label(node).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def to_d2(graph):
    """Сформировать описание графа на языке диаграмм D2."""
    lines = ["direction: down", ""]
    lines.append(f"{d2_id(graph.root)}.style.fill: \"#ffe9a8\"")
    for node in graph.depth:
        if node not in graph.edges and node != graph.root:
            lines.append(f"{d2_id(node)}.style.stroke-dash: 3")
    lines.append("")
    for node in graph.depth:
        for kid in graph.edges.get(node, []):
            lines.append(f"{d2_id(node)} -> {d2_id(kid)}")
    return "\n".join(lines) + "\n"
