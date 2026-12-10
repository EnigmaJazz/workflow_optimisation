"""Orphaned AFT download temp files are pruned by prune-opencode-plugin-cache.py.

The AFT plugin downloads its binary to ``~/.cache/aft/bin/v<version>/`` through a
temp file named ``aft.<pid>.<epoch-ms>.<hex>.tmp``. Interrupted downloads leave
those behind (about 31 GiB were found on 2026-10-28). The prune pass must delete
only provably orphaned ones: exact name shape, regular file, writer pid dead,
older than the minimum age. It is independent of the health approval; the
approval-bound package pass is retained but unreachable while V2 package-cache
pruning is disabled.
"""

import contextlib
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "prune-opencode-plugin-cache.py"
TWO_HOURS_AGO = time.time() - 2 * 3600
PACKAGE = "v2-test-pkg"


def dead_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class AftTempPrune(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.config = self.tmp / "config"
        self.config.mkdir()
        (self.config / "opencode.json").write_text(json.dumps({"plugins": [f"{PACKAGE}@1.0.0"]}))
        self.cache = self.tmp / "cache"
        self.npm = self.cache / "npm"
        self.packages_root = self.npm / "packages"
        self.approval = self.tmp / "approval.json"  # deliberately missing
        self.bin = self.tmp / "aft" / "bin"
        self.version_dir = self.bin / "v0.60.0"
        self.version_dir.mkdir(parents=True)

    def temp_file(self, pid, directory=None, age=TWO_HOURS_AGO, name=None):
        directory = directory or self.version_dir
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / (name or f"aft.{pid}.1792276122914.fe27d886224ad8.tmp")
        path.write_bytes(b"x" * 4096)
        os.utime(path, (age, age))
        return path

    def run_prune(self, *extra, apply=True, cache_dir=None):
        args = [
            sys.executable,
            str(SCRIPT),
            "--config-dir", str(self.config),
            "--cache-dir", str(cache_dir or self.cache),
            "--approval-file", str(self.approval),
            "--aft-bin-dir", str(self.bin),
            "--aft-temp-min-age-hours", "1",
            *extra,
        ]
        if apply:
            args.append("--apply")
        return subprocess.run(args, capture_output=True, text=True)

    def make_cache_entry(self, version):
        root = self.packages_root / f"{PACKAGE}@{version}"
        manifest = root / "node_modules" / PACKAGE / "package.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps({"name": PACKAGE, "version": version}))
        os.utime(root, (TWO_HOURS_AGO, TWO_HOURS_AGO))
        return root

    def make_c4_shaped_entry(self):
        # Realistic V2 npm cache shape: <cache>/npm/<spec>@<range>/<epoch>/node_modules/<pkg>/package.json
        root = self.npm / f"{PACKAGE}@~1.0.0" / "1" / "node_modules" / PACKAGE
        root.mkdir(parents=True)
        (root / "package.json").write_text(json.dumps({"name": PACKAGE, "version": "1.0.0"}))
        return root

    def write_valid_approval(self):
        approval = {
            "schema": "workflow.cache-prune-approval/v1",
            "approved_at_epoch": int(time.time()),
            "config_sha256": {"opencode.json": sha256(self.config / "opencode.json")},
            "plugin_references": [f"{PACKAGE}@1.0.0"],
            "verifier_path": str(REPO / "verify-workflow.sh"),
            "verifier_sha256": sha256(REPO / "verify-workflow.sh"),
        }
        self.approval.write_text(json.dumps(approval))
        return self.approval

    def test_dry_run_reports_orphan_and_deletes_nothing(self):
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune(apply=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn(f"would delete: {orphan}", proc.stdout)
        self.assertIn("aft temp: 1 file(s)", proc.stdout)
        self.assertTrue(orphan.exists())

    def test_apply_deletes_old_orphan(self):
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(orphan.exists())
        self.assertIn("pruned aft temp: 1 file(s)", proc.stdout)

    def test_keeps_file_younger_than_minimum_age(self):
        young = self.temp_file(dead_pid(), age=time.time())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(young.exists())

    def test_keeps_file_whose_writer_is_still_running(self):
        live = self.temp_file(os.getpid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(live.exists())

    def test_keeps_files_that_do_not_match_the_exact_shape(self):
        pid = dead_pid()
        keep = [
            self.temp_file(pid, name="aft"),  # the real binary
            self.temp_file(pid, name=f"aft.{pid}.tmp"),
            self.temp_file(pid, name=f"other.{pid}.1792276122914.fe27d886224ad8.tmp"),
            self.temp_file(pid, directory=self.version_dir / "nested"),
            self.temp_file(pid, directory=self.bin / "not-a-version"),
            self.temp_file(pid, directory=self.bin),  # directly in bin/, not a version dir
        ]
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for path in keep:
            self.assertTrue(path.exists(), path)

    def test_keeps_symlink_and_its_target(self):
        target = self.tmp / "outside.bin"
        target.write_bytes(b"precious")
        link = self.version_dir / f"aft.{dead_pid()}.1792276122914.fe27d886224ad8.tmp"
        link.symlink_to(target)
        os.utime(link, (TWO_HOURS_AGO, TWO_HOURS_AGO), follow_symlinks=False)
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(link.is_symlink())
        self.assertEqual(target.read_bytes(), b"precious")

    def test_runs_without_approval_and_package_prune_is_disabled(self):
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(orphan.exists())
        self.assertIn("V2_PACKAGE_PRUNING_DISABLED", proc.stdout)
        self.assertNotIn("health approval is missing", proc.stdout + proc.stderr)

    def test_real_v2_cache_entry_survives_with_valid_approval(self):
        old = self.make_cache_entry("0.8.0")
        roll_back = self.make_cache_entry("0.9.0")
        shaped = self.make_c4_shaped_entry()
        self.write_valid_approval()
        proc = self.run_prune("--minimum-age-days", "0", cache_dir=self.npm)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("V2_PACKAGE_PRUNING_DISABLED", proc.stdout)
        # Positive control: the fixture is a real, discoverable cache tree with a valid approval.
        for path in (old / "node_modules" / PACKAGE / "package.json",
                     roll_back / "node_modules" / PACKAGE / "package.json", shaped / "package.json"):
            self.assertTrue(path.is_file(), f"package cache entry was deleted despite disabled pruning: {path}")
            self.assertEqual(json.loads(path.read_text())["name"], PACKAGE)

    def test_flipped_flag_on_same_fixture_reaches_the_delete_path(self):
        source = SCRIPT.read_text()
        flipped = source.replace("V2_PACKAGE_PRUNING_ENABLED = False", "V2_PACKAGE_PRUNING_ENABLED = True")
        self.assertNotEqual(flipped, source)  # the in-test flip really changed the flag
        flipped_script = self.tmp / "prune-flipped.py"
        flipped_script.write_text(flipped)
        spec = importlib.util.spec_from_file_location("prune_flipped", flipped_script)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["prune_flipped"] = mod
        spec.loader.exec_module(mod)
        self.assertTrue(mod.V2_PACKAGE_PRUNING_ENABLED)
        self.assertFalse(mod.V2_PACKAGE_PRUNING_DISABLED)
        # Isolate process discovery: no live /proc scan makes this control deterministic.
        mod.validate_running_opencode_processes = lambda config_dir, cache_dir: ([], {}, set(), [])
        old = self.make_cache_entry("0.8.0")
        roll_back = self.make_cache_entry("0.9.0")
        self.write_valid_approval()
        saved_argv = sys.argv
        sys.argv = ["prune", "--config-dir", str(self.config), "--cache-dir", str(self.npm),
                    "--approval-file", str(self.approval), "--aft-bin-dir", str(self.bin),
                    "--aft-temp-min-age-hours", "1", "--minimum-age-days", "0",
                    "--keep-rollback", "1", "--apply"]
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                rc = mod.main()
        finally:
            sys.argv = saved_argv
        self.assertEqual(rc, 0)
        self.assertIn("pruned: 1 version(s)", out.getvalue())
        self.assertFalse(old.exists(), "the flip must reach the real delete path")
        self.assertTrue(roll_back.exists(), "the newest non-active version stays as rollback")

    def test_runs_while_auto_update_lock_exists(self):
        (self.config / ".auto-update.lock").write_text("")
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(orphan.exists())
        self.assertIn("V2_PACKAGE_PRUNING_DISABLED", proc.stdout)

    def test_missing_aft_directory_is_not_an_error(self):
        proc = subprocess.run(
            [
                sys.executable, str(SCRIPT),
                "--config-dir", str(self.config),
                "--cache-dir", str(self.cache),
                "--approval-file", str(self.approval),
                "--aft-bin-dir", str(self.tmp / "absent"),
                "--apply",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("ok: no aft temp files", proc.stdout)

    def test_unreadable_version_dir_does_not_abort_the_run(self):
        locked = self.bin / "v0.61.0"
        locked.mkdir()
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o755)
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(orphan.exists())
        self.assertIn("V2_PACKAGE_PRUNING_DISABLED", proc.stdout)

    def test_out_of_range_pid_is_kept_and_does_not_abort_the_run(self):
        huge = self.temp_file(0, name="aft.99999999999999999999.1792276122914.ab.tmp")
        orphan = self.temp_file(dead_pid())
        proc = self.run_prune()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(huge.exists())
        self.assertFalse(orphan.exists())

    def test_rejects_negative_minimum_age(self):
        proc = self.run_prune("--aft-temp-min-age-hours", "-1")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("--aft-temp-min-age-hours", proc.stderr)


if __name__ == "__main__":
    unittest.main()
