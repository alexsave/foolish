#!/usr/bin/env python3
"""Generate Godot GDScript i18n data from foolish/c/i18n/*.c.

Reads:
    - foolish/c/i18n/keys.h (canonical key names from FS_KEY_NAME)
    - shared/c/i18n/languages.h (canonical language order and metadata)
    - foolish/c/i18n/strings_<code>.c (25 C designated-initializer string tables)

Writes:
    - foolish/godot/scripts/gen/i18n_data.gd (pure GDScript Dictionary, no JSON)
"""

from __future__ import annotations

import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
I18N_DIR = REPO_ROOT / "foolish" / "c" / "i18n"
KEYS_H = I18N_DIR / "keys.h"
LANGUAGES_H = REPO_ROOT / "shared" / "c" / "i18n" / "languages.h"
OUT_GD = REPO_ROOT / "foolish" / "godot" / "scripts" / "gen" / "i18n_data.gd"

SIMPLE_ESCAPES = {
    "a": "\a",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "v": "\v",
    "\\": "\\",
    "'": "'",
    '"': '"',
    "?": "?",
}


def strip_c_comments(source: str) -> str:
    """Remove // and /* */ comments while preserving string literals."""
    out: list[str] = []
    i = 0
    n = len(source)
    in_string = False
    while i < n:
        ch = source[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(source[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue
        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "/":
            i += 2
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and source[i + 1] == "*":
            i += 2
            while i + 1 < n and not (source[i] == "*" and source[i + 1] == "/"):
                i += 1
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def unescape_c_string(raw: str) -> str:
    """Decode C string literal escape sequences."""
    out: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch != "\\" or i + 1 >= n:
            out.append(ch)
            i += 1
            continue
        nxt = raw[i + 1]
        if nxt in SIMPLE_ESCAPES:
            out.append(SIMPLE_ESCAPES[nxt])
            i += 2
        elif nxt == "x":
            m = re.match(r"[0-9a-fA-F]+", raw[i + 2 :])
            if not m:
                raise ValueError(f"Invalid hex escape in C string: {raw[i:i+6]!r}")
            out.append(chr(int(m.group(0), 16)))
            i += 2 + len(m.group(0))
        elif nxt == "u":
            hex_digits = raw[i + 2 : i + 6]
            out.append(chr(int(hex_digits, 16)))
            i += 6
        elif nxt == "U":
            hex_digits = raw[i + 2 : i + 10]
            out.append(chr(int(hex_digits, 16)))
            i += 10
        elif nxt in "01234567":
            m = re.match(r"[0-7]{1,3}", raw[i + 1 :])
            assert m is not None
            out.append(chr(int(m.group(0), 8)))
            i += 1 + len(m.group(0))
        else:
            out.append(nxt)
            i += 2
    return "".join(out)


def parse_designated_string_table(source: str) -> dict[str, str]:
    """Parse `[IDENT] = "..."` entries, including adjacent string concatenation."""
    clean = strip_c_comments(source)
    entries: dict[str, str] = {}
    i = 0
    n = len(clean)
    designator_re = re.compile(r"\[\s*([A-Za-z_][A-Za-z0-9_]*)\s*\]\s*=")
    while i < n:
        m = designator_re.search(clean, i)
        if not m:
            break
        ident = m.group(1)
        pos = m.end()
        parts: list[str] = []
        while pos < n:
            while pos < n and clean[pos].isspace():
                pos += 1
            if pos >= n or clean[pos] != '"':
                break
            pos += 1
            start = pos
            while pos < n:
                if clean[pos] == "\\":
                    pos += 2
                    continue
                if clean[pos] == '"':
                    break
                pos += 1
            if pos >= n or clean[pos] != '"':
                raise ValueError(f"Unterminated string literal for {ident}")
            parts.append(unescape_c_string(clean[start:pos]))
            pos += 1
        if parts:
            entries[ident] = "".join(parts)
        i = pos
    return entries


def parse_languages_header(path: pathlib.Path) -> list[dict[str, object]]:
    """Parse FS_LANGUAGES from shared/c/i18n/languages.h."""
    clean = strip_c_comments(path.read_text(encoding="utf-8"))
    row_re = re.compile(
        r'\[\s*FS_L_[A-Z0-9_]+\s*\]\s*=\s*\{\s*'
        r'"([^"]+)"\s*,\s*'
        r'"([^"]+)"\s*,\s*'
        r'"([^"]*)"\s*,\s*'
        r'"([^"]+)"\s*,\s*'
        r'([01])\s*\}'
    )
    rows: list[dict[str, object]] = []
    for m in row_re.finditer(clean):
        rows.append(
            {
                "code": unescape_c_string(m.group(1)),
                "display": unescape_c_string(m.group(2)),
                "label": unescape_c_string(m.group(4)),
                "rtl": m.group(5) == "1",
            }
        )
    return rows


def gd_escape(value: str) -> str:
    """Escape a Python string as a GDScript double-quoted string literal."""
    return (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def main() -> int:
    if not KEYS_H.is_file():
        print(f"ERROR: Missing keys header: {KEYS_H}", file=sys.stderr)
        return 1

    key_map = parse_designated_string_table(KEYS_H.read_text(encoding="utf-8"))
    if not key_map:
        print(f"ERROR: No keys parsed from {KEYS_H}", file=sys.stderr)
        return 1

    lang_rows: list[dict[str, object]] = []
    if LANGUAGES_H.is_file():
        lang_rows = parse_languages_header(LANGUAGES_H)

    c_files = sorted(I18N_DIR.glob("strings_*.c"))
    file_by_code = {
        p.stem.removeprefix("strings_"): p for p in c_files
    }

    if lang_rows:
        ordered_codes = [str(r["code"]) for r in lang_rows if str(r["code"]) in file_by_code]
        for code in sorted(file_by_code):
            if code not in ordered_codes:
                ordered_codes.append(code)
    else:
        ordered_codes = sorted(file_by_code)

    meta_by_code = {str(r["code"]): r for r in lang_rows}

    all_strings: dict[str, dict[str, str]] = {}
    for code in ordered_codes:
        c_path = file_by_code[code]
        raw_table = parse_designated_string_table(c_path.read_text(encoding="utf-8"))
        missing = [k for k in key_map if k not in raw_table]
        if missing:
            print(
                f"ERROR: {c_path.name} is missing {len(missing)} key(s): "
                + ", ".join(missing[:10]),
                file=sys.stderr,
            )
            return 1
        lang_dict: dict[str, str] = {}
        for enum_key, canonical_key in key_map.items():
            lang_dict[canonical_key] = raw_table[enum_key]
        all_strings[code] = lang_dict

    OUT_GD.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = [
        "# Generated by tools/gen_i18n_gd.py from foolish/c/i18n/*.c - do not edit by hand.",
        "extends RefCounted",
        "",
        "const LANGUAGE_ORDER: Array = [",
    ]
    for code in ordered_codes:
        lines.append(f'    "{gd_escape(code)}",')
    lines.append("]")
    lines.append("")
    lines.append("const LANGUAGE_META: Dictionary = {")
    for code in ordered_codes:
        meta = meta_by_code.get(
            code,
            {"display": code.upper(), "label": code.upper(), "rtl": False},
        )
        rtl_str = "true" if meta["rtl"] else "false"
        lines.append(
            f'    "{gd_escape(code)}": {{'
            f'"display": "{gd_escape(str(meta["display"]))}", '
            f'"label": "{gd_escape(str(meta["label"]))}", '
            f'"rtl": {rtl_str}'
            f"}},"
        )
    lines.append("}")
    lines.append("")
    lines.append("const STRINGS: Dictionary = {")
    for code in ordered_codes:
        lines.append(f'    "{gd_escape(code)}": {{')
        lang_dict = all_strings[code]
        for canonical_key, text in lang_dict.items():
            lines.append(
                f'        "{gd_escape(canonical_key)}": "{gd_escape(text)}",'
            )
        lines.append("    },")
    lines.append("}")
    lines.append("")

    OUT_GD.write_text("\n".join(lines), encoding="utf-8")
    print(
        f"Generated {OUT_GD} with {len(ordered_codes)} languages "
        f"and {len(key_map)} keys per language."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
