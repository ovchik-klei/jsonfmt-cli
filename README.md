# jsonfmt-cli

`jsonfmt-cli` pretty-prints JSON archive manifests in place. It can sort object keys recursively and write a `.bak` copy before replacing a file.

## Quick start

```sh
python -m src.jsonfmt logs/archive-index.json --sort --in-place
```

Preview the result without touching the file:

```sh
python -m src.jsonfmt logs/archive-index.json --sort
```

## Options

| Flag | Default | Description |
| --- | --- | --- |
| `--sort` | off | Sort object keys recursively before writing. |
| `--indent N` | `2` | Indent width from `0` to `8`. |
| `--in-place` | off | Replace the input file. Without it, output goes to stdout. |
| `--no-backup` | off | Skip the `.bak` copy when using `--in-place`. |
| `--check` | off | Exit `1` if formatting would change a file; write nothing. |

Exit codes: `0` success, `1` check found changes, `2` invalid JSON or an I/O error.

## Sample input

`logs/archive-index.json`:

```json
{"archive":{"day":"2024-06-01","files":2},"size_mb":41}
```

After `--sort --in-place`:

```json
{
  "archive": {
    "day": "2024-06-01",
    "files": 2
  },
  "size_mb": 41
}
```

The original is saved as `logs/archive-index.json.bak`. If the formatted text matches the original, no backup is created and the file is left untouched.

## Tests

```sh
python -m unittest discover -s tests
```
