"""Print one summary for all simulations of an exercise.

Usage: summary.py top=path/to/results.xml [top=...]
Exits with 1 if a simulation did not run (for example a compile error) or a test failed.
"""

import sys
import xml.etree.ElementTree as ET


def read(path):
    """Return a list of (test name, failure message or None), or None if missing."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None
    tests = []
    for case in root.iter("testcase"):
        fail = case.find("failure")
        if fail is None:
            fail = case.find("error")
        msg = None
        if fail is not None:
            msg = (fail.get("message") or fail.text or "failed").strip()
            msg = msg.splitlines()[0] if msg else "failed"
        tests.append((case.get("name"), msg))
    return tests


def main(args):
    ok = True
    lines = []
    for arg in args:
        top, path = arg.split("=", 1)
        tests = read(path)
        if tests is None:
            ok = False
            lines.append(f"  {top:<14} DID NOT RUN (look for the compile error above)")
            continue
        failed = [(n, m) for n, m in tests if m is not None]
        passed = len(tests) - len(failed)
        state = "PASS" if not failed else "FAIL"
        ok = ok and not failed
        lines.append(f"  {top:<14} {state}  {passed}/{len(tests)} tests pass")
        for name, msg in failed:
            lines.append(f"      x {name}: {msg}")
    print()
    print("=" * 72)
    print("Summary")
    print("=" * 72)
    print("\n".join(lines))
    print("=" * 72)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
