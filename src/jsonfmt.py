"""Format JSON archive manifests without external dependencies."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class FormatOptions:
    """Controls serialization and write behavior."""

    sort_keys: bool = False
    indent: int = 2
    in_place: bool = False
    backup: bool = True


@dataclass(frozen=True)
class FormatResult:
    """Outcome for one input file."""

    path: Path
    changed: bool
    backup_path: Path | None
    output_bytes: int


class JsonFormatError(Exception):
    """Raised when a file cannot be parsed or formatted."""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsonfmt",
        description="Pretty-print JSON files, optionally sorting keys in place.",
    )
    parser.add_argument("files", nargs="+", type=Path, help="JSON file(s) to format")
    parser.add_argument("--sort", action="store_true", help="sort object keys recursively")
    parser.add_argument(
        "--indent",
        type=int,
        choices=range(0, 9),
        default=2,
        metavar="N",
        help="indent width from 0 to 8 (default: 2)",
    )
    parser.add_argument("--in-place", action="store_true", help="replace each input file")
    parser.add_argument(
        "--no-backup",
        dest="backup",
        action="store_false",
        help="skip the .bak copy with --in-place",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit 1 when formatting would change a file",
    )
    return parser


def options_from_args(args: argparse.Namespace) -> FormatOptions:
    return FormatOptions(
        sort_keys=args.sort,
        indent=args.indent,
        in_place=args.in_place,
        backup=args.backup,
    )


def load_json(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        message = f"invalid JSON at line {exc.lineno} column {exc.colno}: {exc.msg}"
        raise JsonFormatError(message) from exc


def format_text(text: str, options: FormatOptions) -> str:
    data = load_json(text)
    rendered = json.dumps(
        data,
        indent=options.indent,
        sort_keys=options.sort_keys,
        ensure_ascii=False,
    )
    return rendered + "\n"


def atomic_write(path: Path, text: str) -> int:
    directory = path.parent
    fd, temp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=directory,
    )
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except Exception:
        try:
            temp_path.unlink()
        except FileNotFoundError:
            pass
        raise
    return len(text.encode("utf-8"))


def make_backup(path: Path) -> Path:
    backup_path = path.with_name(path.name + ".bak")
    shutil.copy2(path, backup_path)
    return backup_path


def format_file(
    path: Path,
    options: FormatOptions,
    check: bool = False,
) -> FormatResult:
    try:
        original = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise JsonFormatError(f"cannot read {path}: {exc}") from exc
    formatted = format_text(original, options)
    changed = formatted != original
    output_bytes = len(formatted.encode("utf-8"))
    if check or not changed:
        return FormatResult(
            path=path,
            changed=changed,
            backup_path=None,
            output_bytes=output_bytes,
        )
    if not options.in_place:
        sys.stdout.write(formatted)
        return FormatResult(
            path=path,
            changed=True,
            backup_path=None,
            output_bytes=output_bytes,
        )
    backup_path = make_backup(path) if options.backup else None
    atomic_write(path, formatted)
    return FormatResult(
        path=path,
        changed=True,
        backup_path=backup_path,
        output_bytes=output_bytes,
    )


def run(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    options = options_from_args(args)
    if not options.in_place and len(args.files) > 1:
        parser.error("multiple files require --in-place")
    exit_code = 0
    for path in args.files:
        try:
            result = format_file(path, options, check=args.check)
        except JsonFormatError as exc:
            print(f"jsonfmt: {exc}", file=sys.stderr)
            exit_code = 2
            continue
        if args.check and result.changed:
            print(f"{path}: would reformat", file=sys.stderr)
            exit_code = max(exit_code, 1)
        elif options.in_place and result.changed:
            backup_note = (
                f" backup={result.backup_path.name}"
                if result.backup_path
                else ""
            )
            print(f"{path}: formatted{backup_note}")
    return exit_code


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())
