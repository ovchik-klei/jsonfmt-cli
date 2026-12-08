"""Indent boundary tests for the formatter."""
import json
import tempfile
import unittest
from pathlib import Path

from src.jsonfmt import FormatOptions, format_file


class IndentBoundsTests(unittest.TestCase):
    def test_zero_indent_keeps_newlines(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text('{"b":1,"a":2}', encoding="utf-8")
            format_file(
                path,
                FormatOptions(sort_keys=True, indent=0, in_place=True, backup=False),
            )
            self.assertEqual(path.read_text(encoding="utf-8"), '{\n"a": 2,\n"b": 1\n}\n')

    def test_max_indent_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            path.write_text('{"a":{"b":1}}', encoding="utf-8")
            format_file(
                path,
                FormatOptions(indent=8, in_place=True, backup=False),
            )
            text = path.read_text(encoding="utf-8")
            self.assertEqual(json.loads(text), {"a": {"b": 1}})
            self.assertIn('\n        "a": {', text)


if __name__ == "__main__":
    unittest.main()
