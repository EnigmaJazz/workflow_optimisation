#!/usr/bin/env python3
"""Prune stale OpenCode V2 plugin copies and orphaned AFT download temp files.

V2 stores each plugin install as npm/<package>@<reference>/<epoch-ms>/ and loads the newest numeric
directory that has no <epoch-ms>.rejected marker. V2 cleans old copies only below a reference that it
updates, so a reference that leaves the configuration stays on disk.

For each package in the V2 configuration this script keeps the active copy, each copy that a running
OpenCode process can use, and the newest copies of a different version for rollback. Packages that are
not configured are not touched. A deleted copy can be installed again from npm. Project configuration
files are not read.

Dry-run is the default. Use --apply to delete. This is for a timer or path unit, not for an OpenCode
service start or stop hook.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
import time
from dataclasses import dataclass
from pathlib import Path


DAY_SECONDS = 86400


class SafetyRefusal(RuntimeError):
    """Expected fail-closed condition; scheduled cleanup should skip cleanly."""


@dataclass(frozen=True)
class Copy:
    package: str
    reference: str
    version: str
    stamp: int  # epoch milliseconds, the directory name
    root: Path
    modified: float
    rejected: bool


def parse_args() -> argparse.Namespace:
    home = Path.home()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config-dir",
        type=Path,
        default=home / ".local" / "share" / "opencode-v2" / "config" / "opencode",
        help="OpenCode V2 configuration directory",
    )
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=home / ".local" / "share" / "opencode-v2" / "cache" / "opencode" / "npm",
        help="OpenCode V2 plugin cache directory",
    )
    parser.add_argument(
        "--keep-rollback",
        type=int,
        default=1,
        help="additional copies of a different version to keep per plugin",
    )
    parser.add_argument(
        "--minimum-age-days",
        type=float,
        default=14,
        help="never delete a copy installed or modified more recently than this",
    )
    parser.add_argument(
        "--aft-bin-dir",
        type=Path,
        default=home / ".cache" / "aft" / "bin",
        help="AFT binary cache whose orphaned download temp files are pruned",
    )
    parser.add_argument(
        "--aft-temp-min-age-hours",
        type=float,
        default=24,
        help="never delete an AFT download temp file modified more recently than this",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="delete validated candidates; otherwise perform a dry-run",
    )
    args = parser.parse_args()
    for option in ("keep_rollback", "minimum_age_days", "aft_temp_min_age_hours"):
        if getattr(args, option) < 0:
            parser.error(f"--{option.replace('_', '-')} must be zero or greater")
    return args


def split_reference(reference: str) -> tuple[str, str] | None:
    """Return (package, reference below npm/), or None for a file, URL or git plugin."""
    package, separator, wanted = reference.rpartition("@")
    if not separator or not package:
        package, wanted = reference, "latest"
    if ":" in reference or package.count("/") != package.startswith("@") or "/" in wanted:
        return None
    return package, wanted


def configured_references(config_dir: Path) -> tuple[dict[str, set[str]], float]:
    """Return the configured references of each package and the newest configuration mtime."""
    references: dict[str, set[str]] = {}
    modified = []
    for name in ("opencode.json", "cli.json"):
        path = config_dir / name
        try:
            modified.append(path.stat().st_mtime)
            plugins = json.loads(path.read_text(encoding="utf-8")).get("plugins") or []
        except FileNotFoundError:
            continue
        except (OSError, ValueError, AttributeError) as exc:
            raise RuntimeError(f"cannot safely read {path}: {exc}") from exc
        if not isinstance(plugins, list) or not all(isinstance(item, str) for item in plugins):
            raise RuntimeError(f"expected {path}: plugins to be an array of strings")
        for parsed in filter(None, map(split_reference, plugins)):
            references.setdefault(parsed[0], set()).add(parsed[1])
    if not modified:
        raise RuntimeError(f"neither opencode.json nor cli.json exists below {config_dir}")
    return references, max(modified)


def process_start_epoch(process: Path) -> float:
    stat_text = (process / "stat").read_text(encoding="utf-8")
    close = stat_text.rfind(")")
    if close < 0:
        raise RuntimeError(f"cannot parse process metadata for pid {process.name}")
    fields_after_comm = stat_text[close + 2 :].split()
    start_ticks = int(fields_after_comm[19])
    boot_time = None
    for line in (process.parent / "stat").read_text(encoding="utf-8").splitlines():
        if line.startswith("btime "):
            boot_time = int(line.split()[1])
            break
    if boot_time is None:
        raise RuntimeError("cannot read system boot time")
    return boot_time + start_ticks / os.sysconf("SC_CLK_TCK")


def process_environment(process: Path) -> dict[str, str]:
    try:
        raw = (process / "environ").read_bytes()
    except (FileNotFoundError, PermissionError, OSError) as exc:
        raise SafetyRefusal(f"cannot inspect the environment of OpenCode pid {process.name}") from exc
    result: dict[str, str] = {}
    for item in raw.split(b"\0"):
        if b"=" not in item:
            continue
        key, value = item.split(b"=", 1)
        result[key.decode(errors="replace")] = value.decode(errors="replace")
    return result


def opencode_start_times(config_dir: Path, cache_dir: Path, proc: Path = Path("/proc")) -> list[float]:
    """Return the start time of each running OpenCode process that uses this cache."""
    starts = []
    for process in proc.iterdir():
        if not process.name.isdigit():
            continue
        try:
            raw = (process / "cmdline").read_bytes()
        except OSError:
            continue
        command = [part.decode(errors="replace") for part in raw.split(b"\0") if part]
        if not any(Path(part).name in {"opencode", "opencode2", "opencode.exe"} for part in command[:2]):
            continue
        environment = process_environment(process)

        def opencode_dir(variable: str, fallback: str) -> Path:
            base = environment.get(variable) or os.path.join(environment.get("HOME", ""), fallback)
            return (Path(base) / "opencode").resolve()

        if opencode_dir("XDG_CACHE_HOME", ".cache") != cache_dir.parent:
            continue
        overrides = {
            "OPENCODE_CONFIG": config_dir / "opencode.json",
            "OPENCODE_CONFIG_DIR": config_dir,
            "OPENCODE_CONFIG_CONTENT": None,
        }
        if opencode_dir("XDG_CONFIG_HOME", ".config") != config_dir or any(
            environment.get(name) and (wanted is None or Path(environment[name]).resolve() != wanted.resolve())
            for name, wanted in overrides.items()
        ):
            raise SafetyRefusal(f"OpenCode pid {process.name} uses this cache with a different configuration")
        try:
            starts.append(process_start_epoch(process))
        except OSError as exc:
            raise SafetyRefusal(f"cannot inspect OpenCode pid {process.name}") from exc
    return starts


def directory_size(root: Path) -> int:
    total = 0
    for directory, _, files in os.walk(root, followlinks=False):
        for name in files:
            try:
                total += (Path(directory) / name).lstat().st_size
            except FileNotFoundError:
                pass
    return total


def read_copy(root: Path, package: str, reference: str) -> Copy | None:
    """Return a copy only for a real directory with the exact V2 shape and the expected package."""
    if not re.fullmatch(r"[0-9]+", root.name) or root.is_symlink() or not root.is_dir():
        return None
    try:
        manifest = json.loads((root / "node_modules" / package / "package.json").read_text(encoding="utf-8"))
        name, version = manifest["name"], manifest["version"]
        modified = root.stat().st_mtime
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if name != package or not isinstance(version, str):
        return None
    rejected = os.path.lexists(f"{root}.rejected")
    return Copy(package, reference, version, int(root.name), root, modified, rejected)


def discover_copies(cache_dir: Path, package: str) -> list[Copy]:
    """Return the copies of one package below each of its references, oldest first."""
    prefix = f"{Path(package).name}@"
    parent = (cache_dir / package).parent
    copies = []
    if parent.is_symlink() or not parent.is_dir():
        return copies
    for directory in parent.iterdir():
        if not directory.name.startswith(prefix) or directory.is_symlink() or not directory.is_dir():
            continue
        found = (read_copy(root, package, directory.name[len(prefix):]) for root in directory.iterdir())
        copies.extend(filter(None, found))
    return sorted(copies, key=lambda copy: (copy.stamp, copy.reference))


def select_stale(
    copies: list[Copy], references: set[str], starts: list[float], keep_rollback: int, cutoff: float
) -> list[Copy] | None:
    """Return the copies to delete, or None when an active copy cannot be established."""
    active: set[Copy] = set()
    in_use: set[Copy] = set()
    for reference in references:
        below = [copy for copy in copies if copy.reference == reference]
        loadable = [copy for copy in below if not copy.rejected]
        if not loadable:
            return None
        active.add(loadable[-1])
        for start in starts:
            # A copy without a marker now had none at the process start, so the process did not load an
            # older copy. Each newer copy can be the loaded one: its marker can be newer than the load.
            oldest = max((copy.stamp for copy in loadable if copy.stamp < start * 1000), default=0)
            in_use.update(copy for copy in below if copy.stamp >= oldest)
    active_versions = {copy.version for copy in active}
    rollback = [
        copy for copy in reversed(copies) if not copy.rejected and copy.version not in active_versions
    ][:keep_rollback]
    keep = active | in_use | set(rollback)
    return [
        copy for copy in copies
        if copy not in keep and max(copy.stamp / 1000, copy.modified) <= cutoff
    ]


def find_stale(config_dir: Path, cache_dir: Path, keep_rollback: int, cutoff: float) -> tuple[list[Copy], list[str]]:
    configuration = configured_references(config_dir)
    references, config_modified = configuration
    starts = opencode_start_times(config_dir, cache_dir)
    if any(start + 2 < config_modified for start in starts):
        raise SafetyRefusal("a running OpenCode process predates its configuration; restart it first")
    stale: list[Copy] = []
    notes = []
    for package in sorted(references):
        selected = select_stale(
            discover_copies(cache_dir, package), references[package], starts, keep_rollback, cutoff
        )
        if selected is None:
            notes.append(f"keep all: {package}: a configured reference has no installed copy")
        else:
            stale.extend(selected)
    if configured_references(config_dir) != configuration:
        raise SafetyRefusal("the configuration changed during the selection")
    return stale, notes


def prune_plugin_copies(args: argparse.Namespace) -> None:
    config_dir = args.config_dir.expanduser().resolve()
    cache_dir = Path(os.path.abspath(args.cache_dir.expanduser()))
    if cache_dir != cache_dir.resolve():
        raise RuntimeError(f"the cache path contains a symbolic link: {cache_dir}")
    cutoff = time.time() - args.minimum_age_days * DAY_SECONDS
    stale, notes = find_stale(config_dir, cache_dir, args.keep_rollback, cutoff)
    for note in notes:
        print(note)
    if not stale:
        print(f"ok: no stale plugin copies below {cache_dir}")
        return
    deleted = reclaimed = 0
    for copy in stale:
        size = directory_size(copy.root)
        action = "delete" if args.apply else "would delete"
        print(f"{action}: {copy.root} ({copy.package} {copy.version}, {format_bytes(size)})", flush=True)
        if args.apply:
            # Select again immediately before each irreversible operation.
            if copy not in find_stale(config_dir, cache_dir, args.keep_rollback, cutoff)[0]:
                raise SafetyRefusal(f"the configuration, a process or the cache changed: {copy.root}")
            shutil.rmtree(copy.root)
            Path(f"{copy.root}.rejected").unlink(missing_ok=True)
            try:
                copy.root.parent.rmdir()  # only succeeds when the reference has no copies left
            except OSError:
                pass
        deleted += 1
        reclaimed += size
    summary = f"{deleted} copies, approximately {format_bytes(reclaimed)}"
    print(f"pruned: {summary}" if args.apply else f"dry-run: {summary} reclaimable; rerun with --apply")


# Interrupted AFT binary downloads leave "aft.<pid>.<epoch-ms>.<hex>.tmp" next to
# the binary in "<aft-bin-dir>/v<version>/". Only that exact shape is eligible.
AFT_VERSION_DIR = re.compile(r"^v\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
AFT_TEMP_FILE = re.compile(r"^aft\.(?P<pid>[1-9]\d*)\.\d+\.[0-9a-f]+\.tmp$")


def pid_is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OverflowError, OSError):
        # Exists but not ours, out of range, or unknowable: keep the file.
        return True
    return True


def aft_temp_identity(path: Path) -> tuple[int, int, int, float] | None:
    """Return (device, inode, size, mtime) when path is an orphaned AFT temp file."""
    match = AFT_TEMP_FILE.fullmatch(path.name)
    if not match:
        return None
    try:
        info = path.lstat()
    except OSError:
        return None
    # Regular file only (never a symlink or directory), owned by this user.
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid():
        return None
    if pid_is_running(int(match.group("pid"))):
        return None
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime


def discover_aft_temp_files(
    bin_dir: Path, minimum_age_hours: float
) -> list[tuple[Path, tuple[int, int, int, float]]]:
    candidates = []
    cutoff = time.time() - minimum_age_hours * 3600
    try:
        version_dirs = [entry for entry in bin_dir.iterdir() if AFT_VERSION_DIR.fullmatch(entry.name)]
    except OSError:
        return []
    for version_dir in sorted(version_dirs):
        if version_dir.is_symlink() or not version_dir.is_dir():
            continue
        try:
            children = sorted(version_dir.iterdir())  # direct children only
        except OSError as exc:
            # Unreadable or removed mid-scan: skip it, never abort the plugin prune.
            print(f"refuse: cannot scan {version_dir}: {exc}", file=sys.stderr)
            continue
        for path in children:
            identity = aft_temp_identity(path)
            if identity and identity[3] <= cutoff:
                candidates.append((path, identity))
    return candidates


def prune_aft_temp_files(bin_dir: Path, minimum_age_hours: float, apply: bool) -> None:
    """Independent of the plugin copies: these files are provably orphaned."""
    candidates = discover_aft_temp_files(bin_dir, minimum_age_hours)
    if not candidates:
        print(f"ok: no aft temp files eligible below {bin_dir}")
        return
    action = "delete" if apply else "would delete"
    for path, identity in candidates:
        age_hours = (time.time() - identity[3]) / 3600
        print(f"{action}: {path} (aft temp, {format_bytes(identity[2])}, {age_hours:.1f} hours old)")
    total = sum(identity[2] for _, identity in candidates)
    if not apply:
        print(f"aft temp: {len(candidates)} file(s), {format_bytes(total)} reclaimable; rerun with --apply")
        return
    deleted = 0
    reclaimed = 0
    for path, identity in candidates:
        # Revalidate immediately before each irreversible operation.
        if aft_temp_identity(path) != identity:
            print(f"refuse: aft temp file changed during scan: {path}", file=sys.stderr)
            continue
        try:
            path.unlink()
        except OSError as exc:
            print(f"refuse: cannot delete {path}: {exc}", file=sys.stderr)
            continue
        deleted += 1
        reclaimed += identity[2]
    print(f"pruned aft temp: {deleted} file(s), approximately {format_bytes(reclaimed)} reclaimed")


def format_bytes(value: int) -> str:
    amount = float(value)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if amount < 1024 or unit == "TiB":
            return f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{value} B"


def main() -> int:
    args = parse_args()
    # Runs first, so a refusal in the plugin pass does not stop it.
    prune_aft_temp_files(
        args.aft_bin_dir.expanduser(), args.aft_temp_min_age_hours, args.apply
    )
    prune_plugin_copies(args)
    return 0


def run() -> int:
    try:
        return main()
    except SafetyRefusal as exc:
        print(f"skip: {exc}")
        return 0
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(run())
