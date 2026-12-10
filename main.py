#!/usr/bin/env python3
"""Write the one-line expired-session notice to $MAKEFUN_OUTPUT_DIR/entry.txt.

Pure stdlib, Python 3.13. The line is a constant; it is validated
(non-empty, not only whitespace, at most 199 characters, no newline or
carriage return) and then written via a temp file + atomic replace, with
mode 0644 on the file only. The file is read back and compared byte for
byte, failing loudly on any mismatch. No trailing newline is written.
"""

import os
import stat
import sys
import tempfile
import unicodedata

LINE = (
    "Your session has expired. Please log in again \u2014 your "
    "twenty-minute reply, the one you rewrote three times to sound "
    "casual, has been eaten. It was perfect. It is gone."
)

MAX_CHARS = 199


def validate() -> str | None:
    """Validate LINE; return an error message, or None if it is valid."""
    if not LINE or not LINE.strip():
        return "error: line is empty or only whitespace"
    if len(LINE) > MAX_CHARS:
        return (
            f"error: line is {len(LINE)} characters, over the {MAX_CHARS} limit"
        )
    if "\n" in LINE or "\r" in LINE:
        return "error: line must be a single line"
    bad = [ch for ch in LINE if unicodedata.category(ch) == "Cc"]
    if bad:
        return (
            "error: line contains control character(s): "
            + ", ".join(f"U+{ord(ch):04X}" for ch in bad)
        )
    return None


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    check_only = args == ["--check"]
    if args and not check_only:
        print(f"error: unexpected arguments: {' '.join(args)}", file=sys.stderr)
        return 2

    error = validate()
    if error is not None:
        print(error, file=sys.stderr)
        return 1

    if check_only:
        print(LINE)
        print(f"{len(LINE)} characters")
        return 0

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")

    data = LINE.encode("utf-8")
    fd, tmp_path = tempfile.mkstemp(dir=out_dir, prefix=".entry.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, out_path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise
    os.chmod(out_path, 0o644)

    with open(out_path, "rb") as fh:
        back = fh.read()
    if back != data:
        print("error: entry.txt read-back differs from the line", file=sys.stderr)
        return 1

    print(f"wrote {len(data)} bytes ({len(LINE)} characters) to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
