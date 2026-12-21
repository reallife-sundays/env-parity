#!/usr/bin/env python3
"""Compare dotenv example-file keys without showing, expanding or executing values."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

LIMIT = 1024 * 1024
KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
ASSIGNMENT = re.compile(r"[ \t]*(?:export[ \t]+)?([A-Za-z_][A-Za-z0-9_]*)[ \t]*=[ \t]*(.*)")
LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}")
TAIL = re.compile(r"[ \t]*(?:#.*)?\Z")


class EnvError(ValueError):
    pass


def read_template(path: Path) -> str:
    if not path.is_file():
        raise EnvError(f"{path}: expected a regular file")
    with path.open("rb") as f:
        blob = f.read(LIMIT + 1)
    if len(blob) > LIMIT:
        raise EnvError(f"{path}: file exceeds 1 MiB")
    try:
        return blob.decode("utf-8-sig")
    except UnicodeError as err:
        raise EnvError(f"{path}: expected UTF-8") from err


def scan(text: str, label: str) -> dict[str, int]:
    """Collect assignment names and line numbers. Skip every value."""
    found: dict[str, int] = {}
    quote = None
    opened = 0
    for line_no, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        if "\x00" in line:
            raise EnvError(f"{label}:{line_no}: NUL is unsupported")
        if quote is None:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            match = ASSIGNMENT.fullmatch(line)
            if not match:
                raise EnvError(f"{label}:{line_no}: expected NAME=value")
            key, value = match.groups()
            if key in found:
                raise EnvError(f"{label}:{line_no}: duplicate key {key} (first at {found[key]})")
            found[key] = line_no
            if value[:1] not in {"'", '"'}:
                continue
            quote = value[0]
            opened = line_no
            value = value[1:]
        else:
            value = line
        idx = 0
        while idx < len(value):
            if value[idx] == "\\":
                idx += 2
                continue
            if value[idx] == quote:
                if not TAIL.fullmatch(value[idx+1:]):
                    raise EnvError(f"{label}:{line_no}: unexpected characters after a quoted value")
                quote = None
                break
            idx += 1
    if quote:
        raise EnvError(f"{label}:{opened}: unterminated quoted value")
    return found


def diff(baseline: dict[str, int], sample: dict[str, int], allow_extra: set[str]) -> dict:
    absent = sorted(baseline.keys() - sample.keys())
    extra = sample.keys() - baseline.keys()
    return {
        "missing": [{"key": k, "line": baseline[k]} for k in absent],
        "extra": [{"key": k, "line": sample[k]} for k in sorted(extra - allow_extra)],
        "allowed_extra": [{"key": k, "line": sample[k]} for k in sorted(extra & allow_extra)],
        "matching": len(baseline.keys() & sample.keys()),
    }


def label_path(value: str) -> tuple[str, Path]:
    name, sep, path = value.partition("=")
    if not sep or not LABEL.fullmatch(name) or not path:
        raise argparse.ArgumentTypeError("expected LABEL=FILE")
    return name, Path(path)


def key_name(value: str) -> str:
    if not KEY.fullmatch(value):
        raise argparse.ArgumentTypeError("expected a dotenv variable name")
    return value


def main(args: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="authoritative template file")
    parser.add_argument("--against", type=label_path, metavar="LABEL=FILE", action="append", required=True)
    parser.add_argument("--allow-extra", type=key_name, metavar="NAME", action="append", default=[])
    parser.add_argument("--format", choices=("text", "json"), default="text")
    ns = parser.parse_args(args)
    try:
        before = scan(read_template(ns.baseline), "baseline")
        reports = {}
        for label, file in ns.against:
            if label in reports:
                raise EnvError(f"duplicate sample label {label}")
            observed = scan(read_template(file), label)
            reports[label] = diff(before, observed, set(ns.allow_extra))
    except (EnvError, OSError) as exc:
        print(f"env-parity: {ascii(str(exc))}", file=sys.stderr)
        return 2
    if ns.format == "json":
        print(json.dumps({"schema": 1, "baseline_keys": len(before), "samples": reports},
                         indent=2, sort_keys=True))
    else:
        for label, row in sorted(reports.items()):
            print(f"{label}: {row['matching']} matching")
            for kind in ("missing", "extra", "allowed_extra"):
                for item in row[kind]:
                    origin = "baseline" if kind == "missing" else label
                    print(f"  {kind.replace('_', ' ')}: {item['key']} ({origin}:{item['line']})")
    return 1 if any(r["missing"] or r["extra"] for r in reports.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
