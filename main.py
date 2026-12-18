#!/usr/bin/env python3
"""Write one one-line excuse for eating the last Christmas cookie.

The program holds a single excuse line (70 characters), checks it against
the entry gate (UTF-8 text of 1-120 characters, not only whitespace) and
the judge brief (an explicit excuse for eating the last cookie, plain
family-friendly English, no brand names and no links), writes it to
entry.txt in the output directory, then reads the bytes back to prove
the file contains exactly the line -- no trailing newline, nothing extra.
"""

import os
import sys
from pathlib import Path

LINE = "You left the last cookie alone with me; that's entrapment, Your Honor."


def check_gate(text):
    """Return a list of gate/judge-brief violations for the line."""
    problems = []
    if not 1 <= len(text) <= 120:
        problems.append(f"length {len(text)} is outside 1-120 characters")
    if not text.strip():
        problems.append("line is only whitespace")
    # Strictly single-line plain text: reject every C0/C1 control
    # character (newline, carriage return, tab, NUL, DEL, ...) and the
    # Unicode line/paragraph separators, not just "\n" and "\r" -- a
    # stray control byte would still break the one-line contract even
    # though it contains no newline.
    for index, char in enumerate(text):
        code = ord(char)
        if code < 0x20 or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029):
            problems.append(
                f"line contains control character U+{code:04X} "
                f"at position {index}; it must be one plain line"
            )
            break
    if text != text.strip():
        problems.append("line has leading or trailing whitespace")
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        problems.append(f"line is not encodable as UTF-8: {exc}")
    lowered = text.lower()
    # Judge criterion 1: it must read as an excuse for eating the last
    # Christmas cookie, so the last cookie is named outright.
    if "last cookie" not in lowered:
        problems.append('line does not name the "last cookie"')
    # Judge criterion 5: plain English, no links.
    for marker in ("http://", "https://", "www."):
        if marker in lowered:
            problems.append(f"line contains a link marker {marker!r}")
    return problems


def pick_output_dir():
    """Choose where entry.txt goes, preferring the harness location."""
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        return Path(env_dir)
    root_output = Path("/output")
    if root_output.is_dir() and os.access(root_output, os.W_OK):
        return root_output
    # Local fallback: an output/ folder beside this script.
    return Path(__file__).resolve().parent / "output"


def main():
    problems = check_gate(LINE)
    if problems:
        for problem in problems:
            print(f"gate check failed: {problem}", file=sys.stderr)
        return 1

    payload = LINE.encode("utf-8")
    out_dir = pick_output_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.txt"
    target.write_bytes(payload)

    # Round-trip: the bytes on disk must match the payload exactly --
    # same length, same bytes, no trailing newline or BOM sneaking in.
    written = target.read_bytes()
    if written != payload:
        first_diff = next(
            (i for i, (got, want) in enumerate(zip(written, payload))
             if got != want),
            min(len(written), len(payload)),
        )
        print(
            "round-trip check failed: "
            f"{target} holds {len(written)} bytes, expected "
            f"{len(payload)} bytes for the {len(LINE)}-character line; "
            f"first difference at byte offset {first_diff} "
            f"(got {written[first_diff:first_diff + 1]!r}, "
            f"expected {payload[first_diff:first_diff + 1]!r})",
            file=sys.stderr,
        )
        return 1
    try:
        decoded = written.decode("utf-8")
    except UnicodeDecodeError as exc:
        print(f"round-trip check failed: {target} is not valid UTF-8: {exc}",
              file=sys.stderr)
        return 1
    if decoded != LINE:
        print(
            "round-trip check failed: decoded text "
            f"{decoded!r} differs from the line {LINE!r}",
            file=sys.stderr,
        )
        return 1

    print(f"wrote {len(LINE)} characters to {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
