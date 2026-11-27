"""Транслятор конфигурационного языка варианта №4 в JSON."""

import json
import sys

from lark import Lark, Token, UnexpectedInput


GRAMMAR = r"""
    start: declaration* value
    declaration: VAR NAME value
    VAR: /var(?![a-z])/
    ?value: NUMBER | array | reference
    array: "list" "(" [value ("," value)*] ")"
    reference: "!{" NAME "}"
    NAME: /[a-z]+/
    NUMBER: /[+-]?(?:[1-9][0-9]*|0)/
    %import common.WS
    %ignore WS
"""

PARSER = Lark(GRAMMAR, parser="lalr", maybe_placeholders=False)


class ConfigError(ValueError):
    """Ошибка входного языка с позицией в исходном тексте."""


def name_error(name, message):
    """Добавляет к сообщению координаты имени."""
    return ConfigError(
        f"Строка {name.line}, столбец {name.column}: {message} «{name}»"
    )


def evaluate(node, constants):
    """Вычисляет число, ссылку на константу или вложенный массив."""
    if isinstance(node, Token):
        return int(node)
    if node.data == "reference":
        (name,) = node.children
        if name not in constants:
            raise name_error(name, "неизвестная константа")
        return constants[name]
    return [evaluate(item, constants) for item in node.children]


def translate(source):
    """Разбирает программу и возвращает её итоговое значение."""
    try:
        program = PARSER.parse(source)
    except UnexpectedInput as error:
        offset = error.pos_in_stream
        if getattr(error, "token", None) == "":
            offset = len(source)
        line = source.count("\n", 0, offset) + 1
        column = offset - source.rfind("\n", 0, offset)
        raise ConfigError(
            f"Строка {line}, столбец {column}: синтаксическая ошибка"
        ) from error

    *declarations, result = program.children
    constants = {}
    for declaration in declarations:
        _, name, value = declaration.children
        if name in constants:
            raise name_error(name, "повторное объявление")
        constants[name] = evaluate(value, constants)
    return evaluate(result, constants)


def main():
    """Читает stdin и пишет результат в stdout или ошибку в stderr."""
    try:
        result = translate(sys.stdin.read())
        output = json.dumps(result)
    except (ValueError, RecursionError) as error:
        print(error, file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
