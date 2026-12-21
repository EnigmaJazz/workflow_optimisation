"""Q198: prune-opencode-plugin-cache.py removes stale plugin copies from the V2 cache.

V2 stores each install as ``npm/<package>@<reference>/<epoch-ms>/node_modules/<package>`` and loads
the newest numeric directory that has no ``<epoch-ms>.rejected`` marker. V2 cleans old copies only
below a reference that it updates, so a reference that leaves the configuration stays for ever.
"""

import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "prune-opencode-plugin-cache.py"
DAY = 86400
PKG = "@scope/plugin"


def load():
    spec = importlib.util.spec_from_file_location("prune_v2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["prune_v2"] = module
    spec.loader.exec_module(module)
    return module


class V2CachePrune(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name).resolve()
        self.npm = self.tmp / "cache" / "opencode" / "npm"
        self.npm.mkdir(parents=True)
        self.config = self.tmp / "config" / "opencode"
        self.config.mkdir(parents=True)
        self.mod = load()
        self.now = time.time()
        self.processes = []  # start times of OpenCode processes that use this cache
        self.configure(f"{PKG}@2.0.0")

    def configure(self, *references, age=60 * DAY):
        path = self.config / "opencode.json"
        path.write_text(json.dumps({"plugins": list(references)}))
        os.utime(path, (self.now - age,) * 2)

    def copy(self, reference, days, version, package=PKG, name=None):
        stamp = int((self.now - days * DAY) * 1000)
        root = self.npm / f"{package}@{reference}" / (name or str(stamp))
        manifest = root / "node_modules" / package / "package.json"
        manifest.parent.mkdir(parents=True)
        manifest.write_text(json.dumps({"name": package, "version": version}))
        os.utime(root, (stamp / 1000,) * 2)
        return root

    def run_prune(self, *extra, apply=True):
        argv = ["prune", "--config-dir", str(self.config), "--cache-dir", str(self.npm),
                "--aft-bin-dir", str(self.tmp / "no-aft"), *extra]
        if apply:
            argv.append("--apply")
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), redirect_stdout(out), redirect_stderr(out), \
                mock.patch.object(self.mod, "opencode_start_times", lambda config, cache: list(self.processes)):
            code = self.mod.run()
        return code, out.getvalue()

    def assertKept(self, *roots):
        for root in roots:
            self.assertTrue(root.is_dir(), f"deleted: {root}")

    def assertGone(self, *roots):
        for root in roots:
            self.assertFalse(root.exists(), f"kept: {root}")

    def test_keeps_the_active_copy_and_one_rollback_version(self):
        active = self.copy("2.0.0", 20, "2.0.0")
        rollback = self.copy("~1.9.0", 30, "1.9.1")
        old = self.copy("~1.9.0", 40, "1.9.0")
        older = self.copy("~1.8.0", 50, "1.8.0")
        code, out = self.run_prune()
        self.assertEqual(code, 0, out)
        self.assertKept(active, rollback)
        self.assertGone(old, older, older.parent)
        self.assertIn("pruned: 2 copies", out)

    def test_removes_old_timestamps_below_the_active_reference(self):
        self.configure(f"{PKG}@~2.0.0")
        copies = [self.copy("~2.0.0", days, "2.0.0") for days in (15, 20, 25, 30)]
        self.run_prune()
        self.assertKept(copies[0])
        self.assertGone(*copies[1:])

    def test_a_copy_of_the_active_version_is_not_a_rollback(self):
        active = self.copy("2.0.0", 20, "2.0.0")
        duplicate = self.copy("~2.0.0", 21, "2.0.0")
        rollback = self.copy("~1.9.0", 30, "1.9.0")
        self.run_prune()
        self.assertKept(active, rollback)
        self.assertGone(duplicate)

    def test_dry_run_is_the_default(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        _, out = self.run_prune(apply=False)
        self.assertKept(old)
        self.assertIn(f"would delete: {old}", out)

    def test_keeps_a_copy_younger_than_the_minimum_age(self):
        self.copy("2.0.0", 1, "2.0.0")
        self.copy("~1.9.0", 2, "1.9.0")
        young = self.copy("~1.8.0", 13, "1.8.0")
        self.run_prune()
        self.assertKept(young)

    def test_keeps_the_copy_that_a_running_process_loaded(self):
        self.configure(f"{PKG}@~2.0.0")
        self.copy("~2.0.0", 15, "2.0.3")
        self.copy("~2.0.0", 18, "2.0.2")
        self.copy("~2.0.0", 20, "2.0.1")
        loaded = self.copy("~2.0.0", 30, "2.0.0")
        unused = self.copy("~2.0.0", 40, "1.9.9")
        self.processes = [self.now - 25 * DAY]
        self.run_prune("--keep-rollback", "0")
        self.assertKept(loaded)
        self.assertGone(unused)

    def test_keeps_each_copy_installed_while_a_process_runs(self):
        self.configure(f"{PKG}@~2.0.0")
        copies = [self.copy("~2.0.0", days, "2.0.0") for days in (15, 18, 20)]
        self.processes = [self.now - 25 * DAY]
        self.run_prune("--keep-rollback", "0")
        self.assertKept(*copies)

    def test_a_rejected_copy_is_not_active_and_not_a_rollback(self):
        rejected = self.copy("2.0.0", 15, "2.0.0")
        marker = rejected.with_name(rejected.name + ".rejected")
        marker.write_text("")
        active = self.copy("2.0.0", 20, "2.0.0")
        self.run_prune()
        self.assertKept(active)
        self.assertGone(rejected, marker)

    def test_skips_when_a_process_started_before_the_configuration_changed(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        self.configure(f"{PKG}@2.0.0", age=DAY)
        self.processes = [self.now - 2 * DAY]
        code, out = self.run_prune()
        self.assertEqual(code, 0)
        self.assertIn("skip:", out)
        self.assertKept(old)

    def test_skips_when_a_process_started_just_before_the_configuration_changed(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        loaded = self.copy("~1.8.0", 30, "1.8.0")
        self.configure(f"{PKG}@2.0.0", age=DAY)
        self.processes = [self.now - DAY - 1]
        _, out = self.run_prune()
        self.assertIn("skip:", out)
        self.assertKept(loaded)

    def test_stops_when_the_cache_moves_behind_a_link_during_the_run(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        backup = self.tmp / "backup"
        real = self.mod.directory_size

        def move(root):
            size = real(root)
            self.npm.rename(backup)
            self.npm.symlink_to(backup)
            return size

        with mock.patch.object(self.mod, "directory_size", move):
            code, out = self.run_prune()
        self.assertEqual(code, 2)
        self.assertIn("symbolic link", out)
        self.assertKept(backup / old.relative_to(self.npm))

    def test_skips_a_package_whose_active_copy_is_absent(self):
        old = [self.copy("~1.9.0", days, f"1.9.{days}") for days in (20, 30, 40)]
        _, out = self.run_prune()
        self.assertKept(*old)
        self.assertIn(f"keep all: {PKG}", out)

    def test_does_not_touch_a_package_that_is_not_configured(self):
        self.copy("2.0.0", 20, "2.0.0")
        other = [self.copy("1.0.0", days, "1.0.0", package="other") for days in (20, 30, 40)]
        self.run_prune()
        self.assertKept(*other)

    def test_an_unscoped_package_without_a_version_uses_latest(self):
        self.configure("plain")
        active = self.copy("latest", 20, "3.0.0", package="plain")
        rollback = self.copy("latest", 25, "2.9.0", package="plain")
        old = self.copy("latest", 30, "2.8.0", package="plain")
        self.run_prune()
        self.assertKept(active, rollback)
        self.assertGone(old)

    def test_does_not_touch_links_or_unknown_shapes(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        staging = self.copy("~1.8.0", 30, "1.8.0", name=".staging-1-2")
        foreign = self.copy("~1.8.0", 30, "1.8.0")
        (foreign / "node_modules" / PKG / "package.json").write_text(json.dumps({"name": "x", "version": "1.8.0"}))
        outside = self.tmp / "outside"
        shutil.copytree(self.copy("~1.7.0", 40, "1.7.0"), outside)
        link = self.npm / f"{PKG}@~1.6.0" / "1700000000000"
        link.parent.mkdir()
        link.symlink_to(outside)
        self.run_prune()
        self.assertKept(staging, foreign, outside)
        self.assertTrue(link.is_symlink())

    def test_stops_when_the_configuration_changes_during_the_run(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        real = self.mod.directory_size

        def change(root):
            self.configure(f"{PKG}@~1.8.0")
            return real(root)

        with mock.patch.object(self.mod, "directory_size", change):
            _, out = self.run_prune()
        self.assertIn("skip:", out)
        self.assertKept(old)

    def test_stops_when_the_configuration_changes_during_the_process_scan(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        scans = []

        def scan(config, cache):
            scans.append(1)
            if len(scans) == 2:  # the last selection before the delete
                self.configure(f"{PKG}@~1.8.0")
            return []

        out = io.StringIO()
        argv = ["prune", "--config-dir", str(self.config), "--cache-dir", str(self.npm),
                "--aft-bin-dir", str(self.tmp / "no-aft"), "--apply"]
        with mock.patch.object(sys, "argv", argv), redirect_stdout(out), \
                mock.patch.object(self.mod, "opencode_start_times", scan):
            self.mod.run()
        self.assertEqual(len(scans), 2)
        self.assertIn("skip:", out.getvalue())
        self.assertKept(old)

    def test_keeps_a_loaded_copy_that_was_rejected_later(self):
        self.configure(f"{PKG}@~2.0.0")
        self.copy("~2.0.0", 15, "2.0.4")
        newest = self.copy("~2.0.0", 28, "2.0.3")  # rejected before the process started
        loaded = self.copy("~2.0.0", 30, "2.0.2")  # rejected after the process loaded it
        fallback = self.copy("~2.0.0", 35, "2.0.1")
        unused = self.copy("~2.0.0", 40, "2.0.0")
        for root in (newest, loaded):
            root.with_name(root.name + ".rejected").write_text("")
        self.processes = [self.now - 25 * DAY]
        self.run_prune("--keep-rollback", "0")
        self.assertKept(newest, loaded, fallback)
        self.assertGone(unused)

    def test_refuses_a_cache_path_that_contains_a_link(self):
        self.copy("2.0.0", 20, "2.0.0")
        self.copy("~1.9.0", 25, "1.9.0")
        old = self.copy("~1.8.0", 30, "1.8.0")
        real = self.npm.rename(self.tmp / "backup")
        self.npm.symlink_to(real)
        code, out = self.run_prune()
        self.assertEqual(code, 2)
        self.assertIn("symbolic link", out)
        self.assertKept(real / old.relative_to(self.npm))

    def test_skips_without_a_configuration(self):
        old = self.copy("~1.8.0", 30, "1.8.0")
        (self.config / "opencode.json").unlink()
        code, _ = self.run_prune()
        self.assertEqual(code, 2)
        self.assertKept(old)


class RunningProcesses(unittest.TestCase):
    """opencode_start_times against a fake /proc."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.proc = Path(temporary.name)
        (self.proc / "stat").write_text("cpu 0\nbtime 1000\n")
        self.mod = load()
        self.data = Path("/data/opencode-v2")
        self.v2 = {"XDG_CONFIG_HOME": str(self.data / "config"), "XDG_CACHE_HOME": str(self.data / "cache")}

    def process(self, pid, command, environment, seconds=50):
        root = self.proc / str(pid)
        root.mkdir()
        (root / "cmdline").write_bytes(b"\0".join(part.encode() for part in command) + b"\0")
        if environment is not None:
            (root / "environ").write_bytes(b"\0".join(f"{k}={v}".encode() for k, v in environment.items()))
        ticks = seconds * os.sysconf("SC_CLK_TCK")
        (root / "stat").write_text(f"{pid} (open code) S " + " ".join(["0"] * 18) + f" {ticks} 0")

    def starts(self):
        return self.mod.opencode_start_times(
            self.data / "config" / "opencode", self.data / "cache" / "opencode" / "npm", self.proc)

    def test_returns_the_start_time_of_a_v2_server(self):
        self.process(10, ["/p/node_modules/.bin/opencode2", "serve"], self.v2)
        self.assertEqual(self.starts(), [1050])

    def test_finds_a_server_behind_an_interpreter(self):
        self.process(10, ["node", "/p/node_modules/.bin/opencode2", "serve"], self.v2)
        self.assertEqual(self.starts(), [1050])

    def test_ignores_a_client_with_a_different_cache(self):
        self.process(10, ["/p/.bin/opencode2", "--server", "http://127.0.0.1:4097"], {"HOME": "/home/x"})
        self.process(11, ["python3", "/bin/opencode-perm", "watch"], self.v2)
        self.assertEqual(self.starts(), [])

    def test_refuses_a_process_that_it_cannot_inspect(self):
        self.process(10, ["opencode2", "serve"], None)
        with self.assertRaises(self.mod.SafetyRefusal):
            self.starts()

    def test_refuses_a_process_with_this_cache_and_a_different_configuration(self):
        self.process(10, ["opencode2", "serve"], {**self.v2, "XDG_CONFIG_HOME": "/other"})
        with self.assertRaises(self.mod.SafetyRefusal):
            self.starts()

    def test_refuses_a_process_with_a_configuration_override(self):
        for pid, name in enumerate(("OPENCODE_CONFIG", "OPENCODE_CONFIG_DIR", "OPENCODE_CONFIG_CONTENT"), 10):
            with self.subTest(name):
                self.process(pid, ["opencode2", "serve"], {**self.v2, name: "/other"})
                with self.assertRaises(self.mod.SafetyRefusal):
                    self.starts()
                shutil.rmtree(self.proc / str(pid))

    def test_accepts_an_override_that_names_this_configuration(self):
        config = self.data / "config" / "opencode"
        self.process(10, ["opencode2", "serve"], {
            **self.v2, "OPENCODE_CONFIG_DIR": str(config), "OPENCODE_CONFIG": str(config / "opencode.json")})
        self.assertEqual(self.starts(), [1050])


class ServiceUnit(unittest.TestCase):
    def test_the_service_runs_the_main_copy_with_accepted_options(self):
        unit = (REPO / "systemd" / "opencode-cache-prune.service").read_text()
        command = next(line for line in unit.splitlines() if line.startswith("ExecStart=")).split()
        self.assertEqual(command[1], "/home/james/ai-workspace/workflow_optimisation-main/prune-opencode-plugin-cache.py")
        with mock.patch.object(sys, "argv", command[1:]):
            args = load().parse_args()
        self.assertTrue(args.apply)
        self.assertEqual((args.minimum_age_days, args.keep_rollback), (14, 1))


if __name__ == "__main__":
    unittest.main()
