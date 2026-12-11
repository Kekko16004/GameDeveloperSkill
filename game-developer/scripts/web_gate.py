#!/usr/bin/env python3
"""web_gate: the deterministic check of a web game project (standard library only). Produces the number behind the `lint:` line of a gate.

  python web_gate.py PROJECT [--root DIR] [--out .gds/lint/scene-lint-web.json] [--timeout 600] [--strict] [--lint-line]

Runs, for each one that is present under PROJECT (or --root, the folder that holds design/, rules/ and page/):
  design   python -m unittest discover -s design -t .          (the designs and what follows from them)
  rules    cargo test --manifest-path rules/Cargo.toml         (the rules crate)
  types    bunx tsc --noEmit            in page/               (needs page/node_modules: bun install)
  page     bun test                     in page/               (only when the page has *.test.ts files)

Prints one JSON object (and writes it to --out):
  {"issues": N, "checks": [{"name", "ok", "seconds", "tail"}], "skipped": [{"name", "reason"}]}
`issues` is the number of failed checks (a timeout is a failure). A check whose tool is missing (cargo, bun) is skipped with the reason;
with --strict it counts as an issue instead, so that a gate on a machine without the tool cannot pass by silence. Exit 1 when issues > 0.
--lint-line prints `lint: {"issues":N}` (the line a gate carries) instead of the whole object.
Commands are argument lists, never a shell; executables are resolved with shutil.which (so bunx.cmd works on Windows).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

TAIL_CHARS = 1500


def _tail(text):
    text = (text or "").strip()
    return text[-TAIL_CHARS:]


def _has_page_tests(page):
    for root, dirs, files in os.walk(page):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", "target")]
        if any(f.endswith((".test.ts", ".test.tsx", ".spec.ts")) for f in files):
            return True
    return False


def plan(base, which=shutil.which):
    """The checks to run and the ones skipped, as (checks, skipped); a check is (name, argv, cwd)."""
    checks, skipped = [], []

    def tool(name, argv, cwd, tool_name):
        exe = which(tool_name)
        if exe is None:
            skipped.append({"name": name, "reason": f"{tool_name} not found on PATH", "missing_tool": True})
        else:
            checks.append((name, [exe] + argv, cwd))

    if os.path.isdir(os.path.join(base, "design")):
        checks.append(("design", [sys.executable, "-m", "unittest", "discover", "-s", "design", "-t", "."], base))
    else:
        skipped.append({"name": "design", "reason": "no design/ folder"})

    if os.path.isfile(os.path.join(base, "rules", "Cargo.toml")):
        tool("rules", ["test", "--manifest-path", os.path.join("rules", "Cargo.toml")], base, "cargo")
    else:
        skipped.append({"name": "rules", "reason": "no rules/Cargo.toml"})

    page = os.path.join(base, "page")
    if os.path.isfile(os.path.join(page, "tsconfig.json")):
        if os.path.isdir(os.path.join(page, "node_modules")):
            tool("types", ["tsc", "--noEmit"], page, "bunx")
        else:
            skipped.append({"name": "types", "reason": "page/node_modules missing: run bun install in page/", "missing_tool": True})
    else:
        skipped.append({"name": "types", "reason": "no page/tsconfig.json"})

    if os.path.isdir(page) and _has_page_tests(page):
        tool("page", ["test"], page, "bun")
    else:
        skipped.append({"name": "page", "reason": "no page tests (*.test.ts)"})
    return checks, skipped


def run_gate(base, timeout=600, strict=False, which=shutil.which, run=subprocess.run):
    checks, skipped = plan(base, which)
    results = []
    for name, argv, cwd in checks:
        started = time.time()
        try:
            p = run(argv, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
            ok = p.returncode == 0
            tail = _tail((p.stdout or "") + "\n" + (p.stderr or ""))
        except subprocess.TimeoutExpired as e:
            ok, tail = False, f"timeout after {timeout} s\n" + _tail(((e.stdout or b"") if isinstance(e.stdout, str) else "") or "")
        except OSError as e:
            ok, tail = False, f"could not start: {e}"
        results.append({"name": name, "ok": ok, "seconds": round(time.time() - started, 2), "tail": tail})
    issues = sum(1 for r in results if not r["ok"])
    if strict:
        issues += sum(1 for s in skipped if s.get("missing_tool"))
    return {"issues": issues, "checks": results, "skipped": skipped}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Deterministic checks of a web game project")
    ap.add_argument("project")
    ap.add_argument("--root", help="the folder that holds design/, rules/ and page/ (default: PROJECT)")
    ap.add_argument("--out", help="write the JSON here (folders are made)")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per check")
    ap.add_argument("--strict", action="store_true", help="a missing tool counts as an issue")
    ap.add_argument("--lint-line", action="store_true", help='print `lint: {"issues":N}` instead of the object')
    a = ap.parse_args(argv)
    base = os.path.abspath(a.root or a.project)
    if not os.path.isdir(base):
        print(json.dumps({"issues": 1, "checks": [], "skipped": [], "error": f"not a folder: {base}"}))
        return 1
    result = run_gate(base, a.timeout, a.strict)
    text = json.dumps(result, ensure_ascii=False)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(f'lint: {{"issues":{result["issues"]}}}' if a.lint_line else text)
    return 1 if result["issues"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
