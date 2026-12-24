"""Instructor check for the whole repository.

For every exercise folder NN-name/ with a Makefile:

  1. solution   make SOLUTION=1 passes every test (and compiles without warnings)
  2. starter    the untouched starter compiles, and every README step has a failing test
  3. steps      after each step (scripts/steps/NN-name/steps.txt) the tests of that step
                and of all steps before pass, and a test of the next step still fails
  4. mutations  every typical mistake in scripts/mutations.py fails at least one test
  5. readme     "Solution" code equals the reference file; step solutions match the
                state after that step; relative links resolve

and for the book: mdbook build without warnings, the code excerpts equal their
sources (scripts/sync_book.py), internal links resolve, and the examples in
book/examples pass their tests.

Usage: python3 scripts/check_all.py [exercise ...] [--quick] [--no-book] [--book]
  --quick   skip steps and mutations
  --book    check only the book
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
from mutations import MUTATIONS  # noqa: E402

FAILURES = []


def report(ok, what):
    print(f"  [{'ok' if ok else 'FAIL'}] {what}")
    if not ok:
        FAILURES.append(what)
    return ok


_CHECK_ARGS = {}


def check_args(ex):
    """CHECK_ARGS of the exercise Makefile: added to every make call for it."""
    if ex not in _CHECK_ARGS:
        proc = subprocess.run(["make", "--no-print-directory", "print-check-args"], cwd=ex,
                              capture_output=True, text=True)
        _CHECK_ARGS[ex] = proc.stdout.split() if proc.returncode == 0 else []
    return _CHECK_ARGS[ex]


def make(ex, *args):
    return subprocess.run(["make", "--no-print-directory", *check_args(ex), *args], cwd=ex,
                          capture_output=True, text=True)


def make_lines(ex, target, *args):
    out = make(ex, target, *args).stdout
    return [line for line in out.splitlines() if line.strip()]


def results(ex, *args):
    """{top: {test: passed}} for the last run with these args; None if a top did not run."""
    res = {}
    for line in make_lines(ex, "print-results", *args):
        top, path = line.split("=", 1)
        try:
            root = ET.parse(path).getroot()
        except (OSError, ET.ParseError):
            res[top] = None
            continue
        res[top] = {}
        for case in root.iter("testcase"):
            failed = case.find("failure") is not None or case.find("error") is not None
            res[top][case.get("name")] = not failed
    return res


def steps_of(ex):
    """[(step, [(top, test-or-*)])] in README order."""
    steps = []
    for line in make_lines(ex, "print-steps"):
        step, tests = line.split(":", 1)
        steps.append((step.strip(), [tuple(t.split(".", 1)) for t in tests.split()]))
    return steps


def own_files(ex):
    return dict(line.split("=", 1) for line in make_lines(ex, "print-own"))


def outcomes(res, entries):
    """Pass/fail of the listed tests; missing results count as failed."""
    out = []
    for top, test in entries:
        tests = res.get(top) or {}
        if test == "*":
            out.extend(tests.values() or [False])
        else:
            # a parametrized test is reported as test/param=value, once per value
            found = [ok for name, ok in tests.items()
                     if name == test or name.startswith(test + "/")]
            out.extend(found or [False])
    return out


def run_variant(ex, tag, files):
    """Run all tests with the own files replaced by `files` (name -> path)."""
    args = ["USE_REF=all", f"BUILD_TAG={tag}"] + [f"REF_{n}={p}" for n, p in files.items()]
    make(ex, *args)
    return results(ex, *args)


def check_solution(ex):
    proc = make(ex, "SOLUTION=1")
    res = results(ex, "SOLUTION=1")
    ok = proc.returncode == 0 and all(r and all(r.values()) for r in res.values())
    if not ok:
        print(proc.stdout[-3000:], proc.stderr[-2000:])
    n = sum(len(r or {}) for r in res.values())
    report(ok, f"{ex.name}: make SOLUTION=1 passes ({n} tests)")


def check_starter(ex, steps):
    # files of earlier exercises (../NN-name/file.sv) come from the reference: in a fresh
    # clone they are unfinished starters, and this check is about this exercise's files
    args = ["USE_REF=earlier"] if any("/" in n for n in own_files(ex)) else []
    make(ex, *args)
    res = results(ex, *args)
    report(all(r is not None for r in res.values()),
           f"{ex.name}: starter compiles ({', '.join(res)})")
    for step, entries in steps:
        report(not all(outcomes(res, entries)), f"{ex.name}: starter fails a test of step {step}")


def read_steps_txt(ex):
    path = REPO / "scripts" / "steps" / ex.name / "steps.txt"
    if not path.exists():
        return None
    order = []
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        step, rest = line.split(":", 1)
        changes = dict(item.split("=", 1) for item in rest.split())
        order.append((step.strip(), changes))
    return order


def step_states(ex):
    """{step: {own file: path}} after each step, cumulative from the starter."""
    order = read_steps_txt(ex)
    if order is None:
        return None
    refs = own_files(ex)
    base = REPO / "scripts" / "steps" / ex.name
    state = {name: refs[name] if "/" in name else str(ex / name) for name in refs}
    states = {}
    for step, changes in order:
        for name, src in changes.items():
            state[name] = refs[name] if src == "REF" else str(base / src)
        states[step] = dict(state)
    return states


def check_steps(ex, steps, states):
    names = [s for s, _ in steps]
    entries = dict(steps)
    for i, step in enumerate(names):
        if step not in states:
            report(False, f"{ex.name}: step {step} has no state in steps.txt")
            continue
        res = run_variant(ex, f"step{step}", states[step])
        done = [e for s in names[: i + 1] for e in entries[s]]
        report(all(outcomes(res, done)), f"{ex.name}: after step {step}, its tests and "
               "all earlier ones pass")
        if i + 1 < len(names):
            nxt = names[i + 1]
            report(not all(outcomes(res, entries[nxt])),
                   f"{ex.name}: after step {step}, a test of step {nxt} still fails")


def check_mutations(ex):
    muts = MUTATIONS.get(ex.name, [])
    report(len(muts) >= 3, f"{ex.name}: at least three typical mistakes defined ({len(muts)})")
    refs = own_files(ex)
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, fname, old, new) in enumerate(muts):
            src = Path(refs[fname]).read_text()
            olds, news = (old, new) if isinstance(old, tuple) else ((old,), (new,))
            if any(src.count(o) != 1 for o in olds):
                report(False, f"{ex.name}: mistake '{name}': text not found once in {fname}")
                continue
            for o, n in zip(olds, news):
                src = src.replace(o, n)
            path = Path(tmp) / f"m{i}" / fname
            path.parent.mkdir()
            path.write_text(src)
            files = {n: p for n, p in refs.items()}
            files[fname] = str(path)
            res = run_variant(ex, f"mut{i}", files)
            ran = all(r is not None for r in res.values())
            failed = [f"{top}.{t}" for top, r in res.items() for t, ok in (r or {}).items()
                      if not ok]
            report(ran and bool(failed),
                   f"{ex.name}: mistake '{name}' is caught"
                   + (f" by {failed[0]}" if failed else
                      "" if ran else " (did not compile, tests never ran)"))


MARK = re.compile(r"<!--\s*check:\s*(solution|step\s+(\S+))\s+(\S+)\s*-->\s*\n```[a-z]*\n(.*?)```",
                  re.S)


def code_lines(text):
    return [line.strip() for line in text.splitlines()
            if line.strip() and line.strip() not in ("...", "// ...")]


def is_subsequence(part, whole):
    it = iter(whole)
    return all(any(line == w for w in it) for line in part)


def check_readme(ex, states):
    readme = ex / "README.md"
    if not report(readme.exists(), f"{ex.name}: README.md exists"):
        return
    text = readme.read_text()
    refs = own_files(ex)
    blocks = MARK.findall(text)
    sol = [b for b in blocks if b[0] == "solution"]
    local = [name for name in refs if "/" not in name]   # not files of earlier exercises
    report(sorted(b[2] for b in sol) == sorted(local),
           f"{ex.name}: README has a checked Solution block for every own file")
    for kind, step, fname, code in blocks:
        if kind == "solution":
            ref = Path(refs[fname]).read_text()
            report(code == ref, f"{ex.name}: README Solution of {fname} equals the reference")
        else:
            target = (states or {}).get(step, {}).get(fname)
            if target is None:
                report(False, f"{ex.name}: README step {step} {fname}: no state to compare")
                continue
            ok = is_subsequence(code_lines(code), code_lines(Path(target).read_text()))
            report(ok, f"{ex.name}: README step {step} solution matches {fname} after step {step}")
    check_links(readme)


LINK = re.compile(r"\]\(([^)\s]+)\)")


def slug(heading):
    s = re.sub(r"<[^>]+>", "", heading).strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def anchors(md):
    return {slug(m.group(1)) for m in re.finditer(r"^#+\s+(.*)$", md.read_text(), re.M)}


def check_links(md, label=None):
    text = re.sub(r"```.*?```", "", md.read_text(), flags=re.S)
    bad = []
    for target in LINK.findall(text):
        if re.match(r"[a-z]+:", target) or target.startswith("#"):
            continue
        path, _, anchor = target.partition("#")
        dest = (md.parent / path).resolve()
        if not dest.exists():
            bad.append(target)
        elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
            bad.append(target)
    report(not bad, f"{label or md.relative_to(REPO)}: relative links resolve"
           + (f" (broken: {', '.join(bad)})" if bad else ""))


def check_book():
    book = REPO / "book"
    mdbook = shutil.which("mdbook") or str(REPO / ".tools" / "bin" / "mdbook")
    if not report(Path(mdbook).exists() or shutil.which("mdbook"), "book: mdbook found"):
        return
    # mdbook-mermaid may live next to a local mdbook in .tools/bin
    env = dict(os.environ, PATH=f"{REPO / '.tools' / 'bin'}{os.pathsep}{os.environ['PATH']}")
    proc = subprocess.run([mdbook, "build"], cwd=book, capture_output=True, text=True,
                          env=env)
    out = proc.stdout + proc.stderr
    warnings = [line for line in out.splitlines()
                if "warn" in line.lower() or "error" in line.lower()]
    report(proc.returncode == 0 and not warnings,
           "book: mdbook build without errors or warnings"
           + ("".join(f"\n      {w}" for w in warnings)))
    proc = subprocess.run([sys.executable, str(REPO / "scripts" / "sync_book.py"), "--check"],
                          capture_output=True, text=True)
    report(proc.returncode == 0, "book: code excerpts equal their source files"
           + "".join(f"\n      {l}" for l in proc.stdout.splitlines()))
    for md in sorted((book / "src").rglob("*.md")):
        check_links(md)
    for ex in sorted(p for p in (book / "examples").iterdir() if (p / "Makefile").exists()):
        proc = make(ex)
        report(proc.returncode == 0, f"book example {ex.name}: its tests pass")


def main(argv):
    quick = "--quick" in argv
    names = [a.rstrip("/") for a in argv if not a.startswith("--")]
    exercises = sorted(p for p in REPO.glob("[0-9][0-9]-*") if (p / "Makefile").exists())
    if names:
        exercises = [p for p in exercises if p.name in names]
    if "--book" in argv:                      # only the book
        exercises, names = [], []
    for ex in exercises:
        print(f"== {ex.name}")
        steps = steps_of(ex)
        states = step_states(ex)
        check_solution(ex)
        check_starter(ex, steps)
        if not quick:
            if report(states is not None, f"{ex.name}: scripts/steps/{ex.name}/steps.txt exists"):
                check_steps(ex, steps, states)
            check_mutations(ex)
        check_readme(ex, states)
        for d in (ex / "sim_build").glob("*-step*"):
            shutil.rmtree(d)
        for d in (ex / "sim_build").glob("*-mut*"):
            shutil.rmtree(d)
    if "--no-book" not in argv and not names:
        print("== book")
        check_book()
        check_links(REPO / "README.md")
    print()
    if FAILURES:
        print(f"{len(FAILURES)} check(s) failed:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
