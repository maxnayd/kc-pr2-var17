"""Инструмент визуализации графа зависимостей (формат пакетов Cargo)."""

import argparse
import sys

import config as cfg
import sources


def build_parser():
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description="Граф зависимостей пакетов Cargo (вар. 17)"
    )
    parser.add_argument("config", help="путь к YAML-конфигурации")
    return parser


def print_direct(config, deps):
    """Вывести прямые зависимости пакета."""
    title = f"{config.package} {config.version}".strip()
    print(f"Прямые зависимости {title}:")
    for dep in deps:
        print(f"  {dep.name} {dep.req}")
    if not deps:
        print("  (нет)")


def main(argv=None):
    """Точка входа."""
    args = build_parser().parse_args(argv)
    try:
        config = cfg.load(args.config)
    except cfg.ConfigError as err:
        print(f"Ошибка конфигурации: {err}", file=sys.stderr)
        return 1
    try:
        source = sources.make_source(config)
        deps = source.direct_deps(config.package, config.version)
    except sources.SourceError as err:
        print(f"Ошибка данных: {err}", file=sys.stderr)
        return 1
    print_direct(config, deps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
