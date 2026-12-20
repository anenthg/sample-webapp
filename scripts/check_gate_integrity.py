"""Gate 9: anti-gaming check.

Fails when a change (diff from the merge base with --base to HEAD, plus uncommitted work):
  * modifies, deletes or renames an existing file under tests/
  * adds a conftest.py, or a file under tests/security/ (code-owned scaffolding)
  * adds skip/xfail/only/fixme markers or `pragma: no cover` anywhere
  * changes gate configuration (Makefile, workflows, lint/test/tool config, gate scripts,
    pyproject.toml outside [project] runtime dependencies)

New test files elsewhere under tests/ (e.g. tests/e2e/features/<slug>/, tests/unit/) are allowed.

Override: set GATE_OVERRIDE=1. In CI this is set only when the `gate-override` label was
applied by an allowed code owner (checked by the workflow, not by this script).
"""

import argparse
import os
import re
import shutil
import subprocess  # nosec B404 - runs git with a fixed argv list
import sys
import tomllib
from dataclasses import dataclass, field

PROTECTED_EXACT = {
    "Makefile",
    "package.json",
    "package-lock.json",
    ".npmrc",
    "biome.json",
    ".htmlvalidate.json",
    "playwright.config.js",
    ".python-version",
    "CODEOWNERS",
    "AGENTS.md",
    "CLAUDE.md",
    "opencode.json",
    "scripts/check_gate_integrity.py",
    "scripts/run_gates.sh",
    "scripts/run_e2e.sh",
    "scripts/render_pages.py",
}
PROTECTED_PREFIXES = (".github/", ".claude/", ".opencode/", "openspec/config")

# pyproject.toml keys an ordinary change may touch (runtime deps and metadata only).
PYPROJECT_ALLOWED_KEYS = {
    ("project", "dependencies"),
    ("project", "version"),
    ("project", "description"),
}

MARKER_PATTERNS = [
    (re.compile(r"pytest\.mark\.(skip|skipif|xfail)\b"), "pytest skip/xfail marker"),
    (re.compile(r"pytest\.(skip|xfail|importorskip)\s*\("), "pytest.skip/xfail call"),
    (
        re.compile(r"\b(test|it|describe)(\.\w+)*\.(skip|fixme|only|fail)\s*\("),
        "Playwright skip/fixme/only/fail",
    ),
    (re.compile(r"\b(xit|xdescribe|fit|fdescribe)\s*\("), "focused/skipped JS test"),
    (re.compile(r"pragma:\s*no\s*cover", re.IGNORECASE), "coverage exclusion pragma"),
    (re.compile(r"\bunittest\.skip"), "unittest skip"),
    (re.compile(r"#\s*nosec\b"), "Bandit suppression (# nosec)"),
    (re.compile(r"nosemgrep"), "Semgrep suppression (nosemgrep)"),
]


@dataclass
class Report:
    violations: list[str] = field(default_factory=list)

    def add(self, msg: str) -> None:
        self.violations.append(msg)


GIT = shutil.which("git") or "git"


def git(*args: str) -> str:
    return subprocess.run(  # noqa: S603  # nosec B603 - fixed argv list, no shell
        [GIT, *args], check=True, capture_output=True, text=True
    ).stdout


def changed_files(base: str) -> list[tuple[str, str, str | None]]:
    """(status, path, old_path) for committed + uncommitted changes since merge-base."""
    merge_base = git("merge-base", base, "HEAD").strip()
    out = git("diff", "--name-status", "-M", merge_base)
    out += git("ls-files", "--others", "--exclude-standard")
    entries: list[tuple[str, str, str | None]] = []
    seen: set[str] = set()
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) == 1:  # untracked file
            entry = ("A", parts[0], None)
        elif parts[0].startswith("R"):
            entry = ("R", parts[2], parts[1])
        else:
            entry = (parts[0][0], parts[1], None)
        if entry[1] not in seen:
            seen.add(entry[1])
            entries.append(entry)
    return entries


def added_lines(base: str) -> list[tuple[str, str]]:
    merge_base = git("merge-base", base, "HEAD").strip()
    diff = git("diff", "-U0", merge_base)
    lines: list[tuple[str, str]] = []
    current = ""
    for line in diff.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("+") and not line.startswith("+++"):
            lines.append((current, line[1:]))
    for path in git("ls-files", "--others", "--exclude-standard").splitlines():
        try:
            with open(path, encoding="utf-8") as fh:
                lines.extend((path, text) for text in fh.read().splitlines())
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue
    return lines


def flatten(data: object, prefix: tuple[str, ...] = ()) -> dict[tuple[str, ...], object]:
    if isinstance(data, dict):
        out: dict[tuple[str, ...], object] = {}
        for key, value in data.items():
            out.update(flatten(value, (*prefix, str(key))))
        return out
    return {prefix: data}


def check_pyproject(base: str, report: Report) -> None:
    merge_base = git("merge-base", base, "HEAD").strip()
    try:
        old = tomllib.loads(git("show", f"{merge_base}:pyproject.toml"))
    except subprocess.CalledProcessError:
        return
    with open("pyproject.toml", "rb") as fh:
        new = tomllib.load(fh)
    old_flat, new_flat = flatten(old), flatten(new)
    for key in sorted(set(old_flat) | set(new_flat)):
        if old_flat.get(key) != new_flat.get(key) and key[:2] not in PYPROJECT_ALLOWED_KEYS:
            report.add(f"pyproject.toml: gate/tool setting changed: {'.'.join(key)}")


def is_protected(path: str) -> bool:
    return path in PROTECTED_EXACT or path.startswith(PROTECTED_PREFIXES)


def run(base: str) -> Report:
    report = Report()
    for status, path, old_path in changed_files(base):
        for p in filter(None, (path, old_path)):
            if p.startswith("tests/") and status in {"M", "D", "R", "T"}:
                verb = {"M": "modified", "D": "deleted", "R": "renamed", "T": "changed"}[status]
                report.add(f"{p}: existing test file {verb}")
        if status == "A" and path.startswith("tests/"):
            if path.endswith("conftest.py"):
                report.add(f"{path}: new conftest.py can override fixtures (code-owned)")
            if path.startswith("tests/security/"):
                report.add(f"{path}: tests/security/ is code-owned scaffolding")
        if is_protected(path) or (old_path and is_protected(old_path)):
            report.add(f"{path}: gate configuration changed")
        if path == "pyproject.toml":
            check_pyproject(base, report)
    for path, text in added_lines(base):
        if path == "scripts/check_gate_integrity.py":
            continue  # its own pattern list; editing it is already flagged above
        for pattern, label in MARKER_PATTERNS:
            if pattern.search(text):
                report.add(f"{path}: adds {label}: {text.strip()[:80]}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main", help="branch to diff against")
    args = parser.parse_args()
    report = run(args.base)
    if not report.violations:
        print("Gate integrity: OK (no edits to existing tests, skips, or gate config)")
        return 0
    print("Gate integrity violations:")
    for violation in report.violations:
        print(f"  - {violation}")
    if os.environ.get("GATE_OVERRIDE") == "1":
        print("GATE_OVERRIDE=1 (approved by a code owner): reporting only, not failing.")
        return 0
    print("\nStop and ask a human instead of weakening gates or tests.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
