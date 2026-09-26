"""Tests for JSON formatting, file replacement, and CLI exit codes."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from src.jsonfmt import FormatOptions, JsonFormatError, format_file, format_text, run


class FormatTextTests(unittest.TestCase):
    def test_sorts_nested_keys(self):
        text = '{"b": 1, "a": {"d": 2, "c": 3}}'
        output = format_text(text, FormatOptions(sort_keys=True, indent=2))
        self.assertEqual(json.loads(output), {"a": {"c": 3, "d": 2}, "b": 1})
        self.assertTrue(output.endswith("\n"))
        self.assertLess(output.index('"a"'), output.index('"b"'))
        self.assertLess(output.index('"c"'), output.index('"d"'))

    def test_rejects_invalid_json(self):
        with self.assertRaises(JsonFormatError):
            format_text("{", FormatOptions())


class FormatFileTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)

    def test_in_place_creates_backup(self):
        path = self.root / "archive-index.json"
        original = '{"z": 1, "a": 2}'
        path.write_text(original, encoding="utf-8")
        result = format_file(
            path,
            FormatOptions(sort_keys=True, in_place=True, backup=True),
        )
        self.assertTrue(result.changed)
        self.assertEqual(result.backup_path, path.with_name("archive-index.json.bak"))
        backup = path.with_name("archive-index.json.bak")
        self.assertEqual(backup.read_text(encoding="utf-8"), original)
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"a": 2, "z": 1})

    def test_check_does_not_write(self):
        path = self.root / "manifest.json"
        original = '{"b":1,"a":2}'
        path.write_text(original, encoding="utf-8")
        result = format_file(
            path,
            FormatOptions(sort_keys=True, in_place=True),
            check=True,
        )
        self.assertTrue(result.changed)
        self.assertEqual(path.read_text(encoding="utf-8"), original)
        self.assertIsNone(result.backup_path)

    def test_no_backup_when_unchanged(self):
        path = self.root / "stable.json"
        path.write_text('{\n  "a": 1\n}\n', encoding="utf-8")
        result = format_file(path, FormatOptions(in_place=True, backup=True))
        self.assertFalse(result.changed)
        self.assertFalse(path.with_name("stable.json.bak").exists())


class RunTests(unittest.TestCase):
    def test_check_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "manifest.json"
            original = '{"b":1,"a":2}'
            path.write_text(original, encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = run([str(path), "--sort", "--in-place", "--check"])
            self.assertEqual(code, 1)
            self.assertIn("would reformat", stderr.getvalue())
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_invalid_json_exit_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.json"
            path.write_text("{", encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = run([str(path), "--in-place"])
            self.assertEqual(code, 2)
            self.assertIn("invalid JSON", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
