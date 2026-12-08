"""Инструмент визуализации графа зависимостей (формат пакетов Cargo)."""

import argparse
import os
import sys

import config as cfg
import graph as gr
import render
import sources
import svg


def build_parser():
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description="Граф зависимостей пакетов Cargo (вар. 17)"
    )
    parser.add_argument("config", help="путь к YAML-конфигурации")
    parser.add_argument(
        "--load-order", action="store_true",
        help="вывести порядок загрузки зависимостей",
    )
    parser.add_argument(
        "--list", action="store_true",
        help="вывести граф списком смежности",
    )
    return parser


def analyze(config):
    """Построить граф зависимостей по конфигурации."""
    source = sources.make_source(config)
    remote = config.repo_mode == cfg.MODE_REMOTE
    resolver = gr.Resolver(source, remote)
    root = (config.package, config.version if remote else "")
    source.direct_deps(*root)
    text = config.filter

    def excluded(node):
        """Вершина отбрасывается, если её имя содержит подстроку."""
        return bool(text) and text in node[0]

    return gr.build_graph(root, resolver.children, config.max_depth, excluded)


def print_graph(graph):
    """Вывести граф списком смежности и найденные циклы."""
    for node in graph.depth:
        kids = graph.edges.get(node)
        if kids is None:
            line = f"{gr.label(node)} -> (не раскрыто: предел глубины)"
        else:
            names = ", ".join(gr.label(k) for k in kids) or "(нет)"
            line = f"{gr.label(node)} -> {names}"
        print(line)
    for src, dst in gr.find_cycles(graph):
        print(f"Цикл: {gr.label(src)} -> {gr.label(dst)}")


def print_load_order(graph):
    """Вывести порядок загрузки: сначала зависимости, в конце пакет."""
    print("Порядок загрузки:")
    for number, node in enumerate(gr.load_order(graph), start=1):
        print(f"{number}. {gr.label(node)}")


def save_outputs(config, graph):
    """Сохранить D2-текст и SVG рядом, вернуть пути и отрисовщик."""
    base = os.path.splitext(config.output)[0]
    d2_path = base + ".d2"
    folder = os.path.dirname(config.output)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(d2_path, "w", encoding="utf-8") as handle:
        handle.write(render.to_d2(graph))
    engine = svg.save_svg(graph, d2_path, config.output)
    return d2_path, engine


def main(argv=None):
    """Точка входа."""
    args = build_parser().parse_args(argv)
    try:
        config = cfg.load(args.config)
    except cfg.ConfigError as err:
        print(f"Ошибка конфигурации: {err}", file=sys.stderr)
        return 1
    try:
        graph = analyze(config)
    except sources.SourceError as err:
        print(f"Ошибка данных: {err}", file=sys.stderr)
        return 1
    if args.load_order:
        print_load_order(graph)
    elif args.list:
        print_graph(graph)
    else:
        d2_path, engine = save_outputs(config, graph)
        print(f"D2: {d2_path}\nSVG: {config.output} (отрисовка: {engine})")
        if config.ascii_tree:
            print(render.ascii_tree(graph))
    return 0


if __name__ == "__main__":
    sys.exit(main())
