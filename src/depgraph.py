"""Инструмент визуализации графа зависимостей (формат пакетов Cargo)."""

import argparse
import sys

import config as cfg
import graph as gr
import sources


def build_parser():
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description="Граф зависимостей пакетов Cargo (вар. 17)"
    )
    parser.add_argument("config", help="путь к YAML-конфигурации")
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
    print_graph(graph)
    return 0


if __name__ == "__main__":
    sys.exit(main())
