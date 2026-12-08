"""Инструмент визуализации графа зависимостей (формат пакетов Cargo)."""

import argparse
import sys

import config as cfg


def build_parser():
    """Создать разборщик аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description="Граф зависимостей пакетов Cargo (вар. 17)"
    )
    parser.add_argument("config", help="путь к YAML-конфигурации")
    return parser


def main(argv=None):
    """Точка входа."""
    args = build_parser().parse_args(argv)
    try:
        config = cfg.load(args.config)
    except cfg.ConfigError as err:
        print(f"Ошибка конфигурации: {err}", file=sys.stderr)
        return 1
    print(cfg.format_config(config))
    return 0


if __name__ == "__main__":
    sys.exit(main())
