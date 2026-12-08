"""Сохранение изображения графа в SVG.

Если в системе установлен CLI `d2`, он используется для отрисовки
D2-текста. Иначе применяется встроенный простой отрисовщик слоями.
"""

import shutil
import subprocess
from xml.sax.saxutils import escape

from graph import find_cycles, label

CHAR_WIDTH = 8
BOX_PAD = 24
BOX_HEIGHT = 34
GAP_X = 30
GAP_Y = 70
MARGIN = 30
FONT_SIZE = 13
ARROW_ID = "arrow"
D2_TIMEOUT = 60


def layout(graph):
    """Вычислить прямоугольники вершин: {node: (x, y, w, h)}."""
    layers = {}
    for node, level in graph.depth.items():
        layers.setdefault(level, []).append(node)
    widths = {
        node: len(label(node)) * CHAR_WIDTH + BOX_PAD for node in graph.depth
    }
    row_widths = {
        level: sum(widths[n] + GAP_X for n in nodes) - GAP_X
        for level, nodes in layers.items()
    }
    total = max(row_widths.values())
    boxes = {}
    for level, nodes in layers.items():
        x = MARGIN + (total - row_widths[level]) / 2
        y = MARGIN + level * (BOX_HEIGHT + GAP_Y)
        for node in nodes:
            boxes[node] = (x, y, widths[node], BOX_HEIGHT)
            x += widths[node] + GAP_X
    return boxes, total + 2 * MARGIN


def edge_path(src, dst):
    """Кривая Безье от низа src к верху dst."""
    x1, y1 = src[0] + src[2] / 2, src[1] + src[3]
    x2, y2 = dst[0] + dst[2] / 2, dst[1]
    mid = (y1 + y2) / 2
    return (f"M{x1:.0f},{y1:.0f} C{x1:.0f},{mid:.0f} "
            f"{x2:.0f},{mid:.0f} {x2:.0f},{y2:.0f}")


def draw_node(graph, node, box):
    """SVG-фрагмент одной вершины."""
    x, y, width, height = box
    fill = "#ffe9a8" if node == graph.root else "#e8f0fe"
    dash = ' stroke-dasharray="4 3"' if node not in graph.edges else ""
    return (
        f'<rect x="{x:.0f}" y="{y}" width="{width}" height="{height}" '
        f'rx="6" fill="{fill}" stroke="#335"{dash}/>'
        f'<text x="{x + width / 2:.0f}" y="{y + height / 2 + 4:.0f}" '
        f'text-anchor="middle">{escape(label(node))}</text>'
    )


def to_svg(graph):
    """Нарисовать граф и вернуть текст SVG."""
    boxes, width = layout(graph)
    height = max(b[1] for b in boxes.values()) + BOX_HEIGHT + MARGIN
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" '
        f'height="{height}" font-family="sans-serif" font-size="{FONT_SIZE}">',
        f'<defs><marker id="{ARROW_ID}" markerWidth="10" markerHeight="8" '
        'refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" '
        'fill="#555"/></marker></defs>',
    ]
    cycles = set(find_cycles(graph))
    for node, kids in graph.edges.items():
        for kid in kids:
            color = "#c33" if (node, kid) in cycles else "#555"
            parts.append(
                f'<path d="{edge_path(boxes[node], boxes[kid])}" fill="none" '
                f'stroke="{color}" marker-end="url(#{ARROW_ID})"/>'
            )
    parts += [draw_node(graph, n, b) for n, b in boxes.items()]
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def render_with_d2(d2_path, svg_path):
    """Отрисовать D2 внешним CLI; вернуть True при успехе."""
    if not shutil.which("d2"):
        return False
    try:
        subprocess.run(["d2", d2_path, svg_path], check=True,
                       capture_output=True, timeout=D2_TIMEOUT)
    except (subprocess.SubprocessError, OSError):
        return False
    return True


def save_svg(graph, d2_path, svg_path):
    """Сохранить SVG; вернуть название использованного отрисовщика."""
    if render_with_d2(d2_path, svg_path):
        return "d2"
    with open(svg_path, "w", encoding="utf-8") as handle:
        handle.write(to_svg(graph))
    return "встроенный"
