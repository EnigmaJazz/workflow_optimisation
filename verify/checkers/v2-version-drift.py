#!/usr/bin/env python3
"""Report source-to-live npm version drift and core binary drift (queue Q179 U2).

usage: v2-version-drift.py [--source F] [--live F] [--expected F] [--opencode P] [--gentle-ai P]

Read-only by construction: it reads two config files and an expected record, runs each core binary
with --version, and prints one plain line per comparison plus a final result line. It writes nothing,
never runs derive, and makes no network or credential access. Exit 2 if any input is unavailable or
unreadable, else 1 if any comparison drifts, else 0.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

NAME = r"(?:@[A-Za-z0-9][\w.-]*/)?[A-Za-z0-9][\w.-]*"
PIN = re.compile(rf"^(?P<name>{NAME})@(?P<version>.+)$")
EXACT = re.compile(r"^\d+\.\d+\.\d+$")
RANGE = re.compile(r"^~?\d+\.\d+\.\d+$")
SEMVER = re.compile(r"\d+\.\d+\.\d+")
DROP_SUBSTRING = "opencode-plugin-auto-update"
DROP_PREFIX = "opencode-usage-total@"
LOCAL_PREFIXES = ("file:", "/", "./", "../", "~")
TIMEOUT = 15
ROOT = Path(__file__).resolve().parents[2]


def omitted(entry):
    """Local references and the V2 drops from derive-v2-config.py are not compared."""
    return (entry.startswith(LOCAL_PREFIXES) or DROP_SUBSTRING in entry
            or entry.startswith(DROP_PREFIX))


def load_entries(path, keys):
    """-> (plugin strings, reason). reason is None on success."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        return None, f"cannot read {path}: {exc}"
    if not isinstance(data, dict):
        return None, f"{path} is not a JSON object"
    key = next((k for k in keys if k in data), None)
    if key is None:
        return None, f"{path} has no {'/'.join(keys)} key"
    raw = data[key]
    if not isinstance(raw, list):
        return None, f"{path}[{key}] is not a list"
    entries = []
    for item in raw:
        value = item.get("package") if isinstance(item, dict) else item
        if not isinstance(value, str):
            return None, f"{path}[{key}] has a non-string entry"
        if not omitted(value):
            entries.append(value)
    return entries, None


def parse_side(entries, live):
    """-> (name -> base version, unreadable (name, reason) pairs, duplicate name)."""
    versions, problems, duplicate, seen = {}, [], None, set()
    pattern = RANGE if live else EXACT
    for entry in entries:
        match = PIN.match(entry)
        if not match:
            problems.append((entry, f"cannot parse entry {entry!r}"))
            continue
        name, version = match.group("name"), match.group("version")
        if name in seen:
            duplicate = name
            continue
        seen.add(name)
        if not pattern.match(version):
            problems.append((name, f"unsupported version {version!r}"))
            continue
        versions[name] = version[1:] if version.startswith("~") else version
    return versions, problems, duplicate


def load_expected(path):
    """-> (expected record, reason). reason is None on success."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as exc:
        return None, f"cannot read {path}: {exc}"
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) for k in ("opencode2", "gentle-ai")):
        return None, f"{path} has no string opencode2 and gentle-ai keys"
    return data, None


def observed_version(binary):
    """-> (first x.y.z, reason). reason is None on success."""
    try:
        result = subprocess.run([binary, "--version"], capture_output=True, text=True,
                                timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return None, f"{binary} did not answer within {TIMEOUT}s"
    except OSError as exc:
        return None, f"cannot run {binary}: {exc}"
    match = SEMVER.search((result.stdout or "") + "\n" + (result.stderr or ""))
    if not match:
        return None, f"{binary} printed no x.y.z version (exit {result.returncode})"
    return match.group(0), None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", default=str(ROOT / "global-config" / "opencode.json"))
    ap.add_argument("--live", default=str(Path.home() / ".local/share/opencode-v2/config/opencode/opencode.json"))
    ap.add_argument("--expected", default=str(ROOT / "verify" / "checkers" / "v2-expected-versions.json"))
    ap.add_argument("--opencode", default="/home/james/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2")
    ap.add_argument("--gentle-ai", default="/home/linuxbrew/.linuxbrew/bin/gentle-ai")
    args = ap.parse_args(argv)

    lines, drift, unavailable = [], 0, 0
    source, source_reason = load_entries(args.source, ("plugin",))
    live, live_reason = load_entries(args.live, ("plugins", "plugin"))
    for side, reason in (("source", source_reason), ("live", live_reason)):
        if reason:
            lines.append(f"config {side}: unavailable ({reason})")
            unavailable += 1

    if source is not None and live is not None:
        source_versions, source_problems, source_duplicate = parse_side(source, False)
        live_versions, live_problems, live_duplicate = parse_side(live, True)
        for side, name in (("source", source_duplicate), ("live", live_duplicate)):
            if name:
                lines.append(f"config {side}: unavailable (duplicate package name: {name})")
                unavailable += 1
        if not source_duplicate and not live_duplicate:
            bad = {name for name, _ in source_problems + live_problems}
            for name in sorted((set(source_versions) | set(live_versions)) - bad):
                if name in source_versions and name in live_versions:
                    verdict = "clean" if source_versions[name] == live_versions[name] else "drift"
                    lines.append(f"npm {name}: source {source_versions[name]}, live {live_versions[name]}: {verdict}")
                    drift += verdict == "drift"
                elif name in source_versions:
                    lines.append(f"npm {name}: source {source_versions[name]}, live missing: drift")
                    drift += 1
                else:
                    lines.append(f"npm {name}: source missing, live {live_versions[name]}: drift")
                    drift += 1
            for name, reason in sorted(source_problems + live_problems):
                lines.append(f"npm {name}: unreadable ({reason})")
                unavailable += 1

    expected, expected_reason = load_expected(args.expected)
    for label, binary in (("opencode2", args.opencode), ("gentle-ai", args.gentle_ai)):
        if expected is None:
            lines.append(f"{label}: expected unavailable ({expected_reason})")
            unavailable += 1
            continue
        want = expected[label]
        got, reason = observed_version(binary)
        if got is None:
            lines.append(f"{label}: expected {want}, observed unavailable ({reason})")
            unavailable += 1
        else:
            verdict = "clean" if got == want else "drift"
            lines.append(f"{label}: expected {want}, observed {got}: {verdict}")
            drift += verdict == "drift"

    for line in lines:
        print(line)
    verdict = "unavailable" if unavailable else ("drift" if drift else "clean")
    print(f"result: {verdict} ({drift} drift, {unavailable} unavailable)")
    return 2 if unavailable else (1 if drift else 0)


if __name__ == "__main__":
    raise SystemExit(main())
