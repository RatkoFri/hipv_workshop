#!/usr/bin/env python3
"""Keep the code excerpts in the book identical to the source files.

The book's Markdown must read well on GitHub and in an editor, which do not know
mdBook's {{#include}}. So every excerpt is written out in the .md file, between two
HTML comments. The first comment holds the recipe; the text between the comments is
generated from it:

    <!-- code: begin
    fence ```systemverilog
    inc ../../examples/pipe3/pipestage.sv:skeleton
    txt ...
    inc ../../../hipv/rtl/core/idu/idu.sv:45:53
    fence ```
    -->
    ```systemverilog
    (the lines of the anchor or line range)
    ```
    <!-- code: end -->

Recipe lines: "inc PATH:SPEC" (path relative to the .md file; SPEC is an anchor name,
N, N:M, N: or :M, as in mdBook), "txt TEXT" and "fence TEXT" (copied as they are).

    scripts/sync_book.py            rewrite the excerpts from the sources
    scripts/sync_book.py --check    only report excerpts that differ (exit 1)
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "book" / "src"
BEGIN = "<!-- code: begin"
END = "<!-- code: end -->"
ANCHOR = re.compile(r"ANCHOR(_END)?:\s*(\w+)")


def excerpt(md, ref):
    path, _, spec = ref.partition(":")
    lines = (md.parent / path).read_text().splitlines()
    if spec == "":
        return lines
    if re.fullmatch(r"\d*(:\d*)?", spec):
        a, sep, b = spec.partition(":")
        start = int(a) - 1 if a else 0
        stop = (int(b) if b else len(lines)) if sep else start + 1
        return lines[start:stop]
    out, inside = [], False
    for line in lines:
        m = ANCHOR.search(line)
        if m and m.group(2) == spec:
            if m.group(1):
                return out
            inside = True
            continue
        if inside and not m:
            out.append(line)
    raise ValueError(f"{md}: anchor '{spec}' not closed in {path}")


def render(md, recipe):
    out = []
    for line in recipe:
        kind, _, rest = line.partition(" ")
        if kind == "inc":
            out += excerpt(md, rest)
        elif kind in ("txt", "fence"):
            out.append(rest)
        else:
            raise ValueError(f"{md}: bad recipe line '{line}'")
    return out


def sync(md):
    lines = md.read_text().splitlines()
    out, i, changed = [], 0, []
    while i < len(lines):
        if lines[i] != BEGIN:
            out.append(lines[i])
            i += 1
            continue
        j = lines.index("-->", i)
        recipe = lines[i + 1:j]
        k = lines.index(END, j)
        new = render(md, recipe)
        if lines[j + 1:k] != new:
            changed.append(i + 1)
        out += lines[i:j + 1] + new + [END]
        i = k + 1
    return "\n".join(out) + "\n", changed


def main():
    check = "--check" in sys.argv[1:]
    bad = 0
    for md in sorted(SRC.rglob("*.md")):
        text, changed = sync(md)
        if "{{#include" in md.read_text():
            print(f"{md.relative_to(ROOT)}: uses {{{{#include}}}}, write the excerpt out")
            bad += 1
        for line in changed:
            print(f"{md.relative_to(ROOT)}:{line}: excerpt differs from its source")
            bad += 1
        if changed and not check:
            md.write_text(text)
    if check and bad:
        print("Run scripts/sync_book.py to update the excerpts.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
