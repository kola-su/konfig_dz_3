"""Exercise the language, its diagnostics and the complete CLI."""

import json
from pathlib import Path
import subprocess
import sys
import unittest

from src.translator import ConfigError, translate

ROOT = Path(__file__).resolve().parents[1]


def run_cli(data):
    """Run the same module as the launch script."""
    return subprocess.run(
        [sys.executable, "-m", "src.main"], input=data,
        capture_output=True, cwd=ROOT, check=False,
    )


class LanguageTests(unittest.TestCase):
    """Cover values, nesting, declaration order and errors."""

    def test_literal_values(self):
        for source, expected in [
            ("0o0", 0), ("0O77", 63), ("''", ""),
            ("'(* текст *)'", "(* текст *)"), ("table()", {}),
        ]:
            with self.subTest(source=source):
                self.assertEqual(translate(source), expected)

    def test_nested_values_and_comments(self):
        source = (
            "(* before\n declarations *) var n := 0o12;"
            "var k := #[+ n 1]; table(a => table("
            "b => #[max (* inline *) k #[abs -15] 0O20]))"
        )
        self.assertEqual(translate(source), {"a": {"b": 16}})

    def test_declaration_values(self):
        self.assertEqual(translate("var table := 0o2; #[+ table 1]"), 3)
        source = "var s := 'ok'; var t := table(a => 'stored');"
        self.assertEqual(translate(source + " 'result'"), "result")
        for name in ("s", "t"):
            with self.subTest(name=name), self.assertRaises(ConfigError):
                translate(source + f" #[abs {name}]")

    def test_invalid_documents(self):
        invalid = [
            "", "var a := 0o1;", "var a := 0o1 0o2", "0o8", "17",
            "'unfinished", "(* unfinished", "table(Upper => 0o1)",
            "table(a: 0o1)", "table(a => 0o1,)", "table(a => table(",
            "table(a => 0o1, a => 0o2)", "var n := 0o1; var n := 0o2; 0o0",
            "#[+ missing 1]", "var n := #[+ k 1]; var k := 0o1; 0o0",
            "#[+ 1]", "#[+ 1 2 3]", "#[abs 1 2]", "#[max]", "#[min 1 2]",
            "#[max 1 'x']", "#[max 0o18]", "table() trailing",
        ]
        for source in invalid:
            with self.subTest(source=source), self.assertRaises(ConfigError):
                translate(source)

    def test_error_position(self):
        with self.assertRaisesRegex(ConfigError, "2:3"):
            translate("table(\n  !)")


class CommandTests(unittest.TestCase):
    """Verify JSON, byte streams and process exit codes."""

    def test_examples(self):
        examples = {
            "library": {"name": "Библиотека", "room": {"shelves": 11}},
            "observatory": {"site": "Север", "exposure": 16},
            "bakery": {"product": "Хлеб", "oven": {"capacity": 8}},
        }
        for name, expected in examples.items():
            with self.subTest(name=name):
                data = (ROOT / "examples" / f"{name}.cfg").read_bytes()
                result = run_cli(data)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, b"")
                self.assertEqual(json.loads(result.stdout), expected)

    def test_rejected_input(self):
        for data in (b"0o9", b"#[+ unknown 1]", b"\xff"):
            with self.subTest(data=data):
                result = run_cli(data)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr)
