#!/usr/bin/env python3
"""NOGEAR Brand OS zero-PII, secret, hygiene, syntax, and Anti-Slop safety gate."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import brand_lint  # noqa: E402

ALLOWED_EMAIL_DOMAINS = {
    "users.noreply.github.com",
    "nogear.kr",
    "nogear.org",
    "example.com",
}

EMAIL_RE = re.compile(r"(?<![\w.+-])([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
PHONE_RE = re.compile(r"(?<!\d)01[016789]-?\d{3,4}-?\d{4}(?!\d)")
RRN_RE = re.compile(r"\b\d{6}-?[1-4]\d{6}\b")
SECRET_PATTERNS = (
    ("GOOGLE_API_KEY", re.compile(r"AIza[0-9A-Za-z_-]{20,}")),
    ("GITHUB_TOKEN", re.compile(r"ghp_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}")),
    ("OPENAI_STYLE_KEY", re.compile(r"sk-[0-9A-Za-z]{20,}")),
    ("SLACK_TOKEN", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("GOOGLE_OAUTH_TOKEN", re.compile(r"ya29\.[0-9A-Za-z._-]{15,}")),
    ("PRIVATE_KEY_BLOCK", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

# Constructed dynamically so this file never triggers its own path guard.
LOCAL_PATH_PREFIXES = (
    ("LOCAL_MAC_PATH", "/" + "Users/"),
    ("LOCAL_LINUX_PATH", "/" + "home/"),
    ("LOCAL_VOLUME_PATH", "/" + "Volumes/"),
    ("LOCAL_WIN_PATH", "C:\\" + "Users\\"),
)

FORBIDDEN_EXACT_NAMES = {
    ".env",
    "id_rsa",
    "credentials.json",
}
FORBIDDEN_SUFFIXES = (".pyc", ".tar.gz", ".pem", ".key")
FORBIDDEN_PARTS = {"__pycache__", "node_modules"}
LINT_TARGETS = ("dist", ".github", "scripts", "SECURITY.md")


def scan_text(text: str) -> list[str]:
    """Return rule violations found in UTF-8 text content."""
    issues: list[str] = []
    for line_no, line in enumerate(text.splitlines(), 1):
        for match in EMAIL_RE.finditer(line):
            domain = match.group(2).lower()
            if domain not in ALLOWED_EMAIL_DOMAINS:
                issues.append(f"line {line_no}: EMAIL disallowed domain '{domain}'")
        if PHONE_RE.search(line):
            issues.append(f"line {line_no}: PHONE Korean mobile number pattern detected")
        if RRN_RE.search(line):
            issues.append(f"line {line_no}: RRN national ID pattern detected")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                issues.append(f"line {line_no}: {label} secret pattern detected")
        for label, prefix in LOCAL_PATH_PREFIXES:
            if prefix in line:
                issues.append(f"line {line_no}: {label} hardcoded local path detected")
    return issues


def tracked_files(root: Path) -> list[Path]:
    """List git-tracked files relative to root."""
    out = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z"],
        stderr=subprocess.PIPE,
    )
    return [root / raw.decode("utf-8") for raw in out.split(b"\x00") if raw]


def hygiene_issues(rel_path: Path) -> list[str]:
    """Check a single relative path against tracked-file hygiene rules."""
    issues: list[str] = []
    name = rel_path.name
    rel_posix = rel_path.as_posix()
    if name in FORBIDDEN_EXACT_NAMES or name.startswith(".env."):
        issues.append(f"{rel_posix}: HYGIENE forbidden file name")
    if any(part in FORBIDDEN_PARTS for part in rel_path.parts):
        issues.append(f"{rel_posix}: HYGIENE forbidden directory segment")
    if any(name.endswith(suffix) for suffix in FORBIDDEN_SUFFIXES):
        issues.append(f"{rel_posix}: HYGIENE forbidden file suffix")
    return issues


def collect_lint_files(root: Path) -> list[Path]:
    """Collect UTF-8 target files under LINT_TARGETS without skipping .github."""
    files: list[Path] = []
    for target_name in LINT_TARGETS:
        target = root / target_name
        if target.is_file():
            files.append(target)
        elif target.is_dir():
            for dirpath, dirnames, filenames in os.walk(target):
                dirnames[:] = sorted(
                    d for d in dirnames if not d.startswith(".") and d != "__pycache__"
                )
                for fname in sorted(filenames):
                    files.append(Path(dirpath) / fname)
    return files


def check_repo(root: Path) -> list[str]:
    """Run all Safety-12 checks against tracked files in root."""
    root = root.resolve()
    violations: list[str] = []

    for abs_path in tracked_files(root):
        rel_path = abs_path.relative_to(root)
        violations.extend(hygiene_issues(rel_path))
        if not abs_path.is_file() or abs_path.is_symlink():
            continue
        raw = abs_path.read_bytes()
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            continue

        if rel_path.suffix == ".py":
            try:
                ast.parse(text, filename=rel_path.as_posix())
            except SyntaxError as exc:
                violations.append(f"{rel_path.as_posix()}:{exc.lineno}: SYNTAX {exc.msg}")

        for issue in scan_text(text):
            violations.append(f"{rel_path.as_posix()}: {issue}")

    for lint_path in collect_lint_files(root):
        if lint_path.is_symlink() or not lint_path.is_file():
            continue
        raw = lint_path.read_bytes()
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        rel_posix = lint_path.relative_to(root).as_posix()
        for issue in brand_lint.scan(text):
            violations.append(f"{rel_posix}:{issue.line}:{issue.column}: {issue.rule} {issue.message}")

    return violations


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    target = Path(args[0]) if args else ROOT
    if not target.is_dir():
        print(f"safety-gate: expected an existing directory: {target}", file=sys.stderr)
        return 2
    try:
        violations = check_repo(target)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"safety-gate: failed to inspect repository: {exc}", file=sys.stderr)
        return 2
    if violations:
        for item in violations:
            print(item)
        print(f"Safety gate FAILED with {len(violations)} violation(s).")
        return 1
    print("Safety gate PASSED (hygiene, syntax, zero-PII/secret, local-path, Anti-Slop).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
