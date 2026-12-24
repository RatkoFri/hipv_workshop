"""Fill the "Solution" blocks of exercise READMEs from the reference files.

A block is marked in the README with

    <!-- check: solution ifuctrl.sv -->
    ```systemverilog
    ...
    ```

and its content is replaced by the reference of ifuctrl.sv (REF_ifuctrl.sv in the
exercise Makefile). check_all.py checks that the two stay identical.

Usage: python3 scripts/sync_readme.py 01-fetch [02-decode ...]
"""

import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BLOCK = re.compile(r"(<!--\s*check:\s*solution\s+(\S+)\s*-->\s*\n```[a-z]*\n)(.*?)(```)", re.S)


def refs(ex):
    out = subprocess.run(["make", "--no-print-directory", "print-own"], cwd=ex,
                         capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def main(names):
    for name in names:
        ex = REPO / name.rstrip("/")
        readme = ex / "README.md"
        ref = refs(ex)
        text = readme.read_text()
        new = BLOCK.sub(lambda m: m.group(1) + Path(ref[m.group(2)]).read_text() + m.group(4),
                        text)
        if new != text:
            readme.write_text(new)
            print(f"{readme.relative_to(REPO)}: updated")


if __name__ == "__main__":
    main(sys.argv[1:])
