"""Проверки грамматики, вычислений и командной строки."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from src.translator import ConfigError, translate


ROOT = Path(__file__).resolve().parents[1]


def run_cli(source):
    """Запускает транслятор с текстом на стандартном вводе."""
    return subprocess.run(
        [sys.executable, str(ROOT / "src" / "translator.py")],
        input=source,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


class TranslatorTests(unittest.TestCase):
    """Проверки языка и внешнего интерфейса."""

    def test_numbers(self):
        for source in ("0", "-0", "+0", "+42", "-57", "12345678901234567890"):
            with self.subTest(source=source):
                self.assertEqual(translate(source), int(source))

    def test_constants_and_nesting(self):
        source = "var x -2\nvar y !{x}\nlist(list(), list(!{y}), !{x})"
        self.assertEqual(translate(source), [[], [-2], -2])

    def test_syntax_errors(self):
        for source in (
            "", "01", "-00", "1.5", "+", "1 2", "list(1 2)", "list(1,)",
            "list(,2)", "list(list(1)", "var abc 5", "var a1 1 2",
            "var A 1 2", "var a_b 1 2", "varx 1 2", "!{}", "!{a",
            "var x = 1 !{x}", "list(var x 1, 2)", "list(1);",
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "синтаксическая"):
                    translate(source)

    def test_invalid_references(self):
        for source in ("!{x}", "var x !{x} 0", "var a !{b} var b 1 !{a}"):
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "неизвестная"):
                    translate(source)

    def test_redefinition(self):
        with self.assertRaisesRegex(ConfigError, "повторное объявление"):
            translate("var a 1 var a 2 !{a}")

    def test_examples_through_cli(self):
        examples = {
            "greenhouse": [[16, 23], [16, 23], [18, 25]],
            "music": [[1, 0], [1, 1], [1, 0]],
        }
        for name, expected in examples.items():
            with self.subTest(name=name):
                path = ROOT / "examples" / f"{name}.cfg"
                result = run_cli(path.read_text(encoding="utf-8"))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)
                self.assertEqual(result.stderr, "")

    def test_cli_error_location(self):
        result = run_cli("var x 1\nlist(!{x}, @)")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn("Строка 2, столбец 12", result.stderr)
