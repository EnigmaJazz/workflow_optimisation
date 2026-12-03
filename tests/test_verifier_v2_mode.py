"""Verifier V2 mode (queue Q44): version detection and the probe wrapper.

Facts from the B1 probe on OpenCode V2 2.2.0: `opencode run` hangs unless stdin is closed, a plain call
joins a shared background service on a fixed port (use --standalone), `agent list` / `debug agent`
do not exist. V1 behaviour must stay exactly as it was."""
import atexit
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MODULES = REPO / "verify"
VERSION_MODULE = MODULES / "21-opencode-major.sh"
PROBE = MODULES / "checkers" / "oc-probe.sh"

def hermetic_home():
    """HOME plus the four XDG roots under one fresh fixture tree, removed at exit."""
    root = Path(tempfile.mkdtemp(prefix="verifier-v2-home-"))
    atexit.register(shutil.rmtree, root, ignore_errors=True)
    for sub in ("config", "data", "state", "cache"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return {"HOME": str(root), "XDG_CONFIG_HOME": str(root / "config"),
            "XDG_DATA_HOME": str(root / "data"), "XDG_STATE_HOME": str(root / "state"),
            "XDG_CACHE_HOME": str(root / "cache")}


class Stub:
    """A fake `opencode` on PATH that records argv and stdin and prints a chosen version."""

    def __init__(self, version_output):
        self.dir = Path(tempfile.mkdtemp())
        self.log = self.dir / "calls.log"
        # Every execution appends its own name here, so "did this binary ever run?" is observed, not inferred.
        self.marker = self.dir / "executed.log"
        script = self.dir / "opencode"
        script.write_text(
            "#!/usr/bin/env bash\n"
            f'echo opencode >> "{self.marker}"\n'
            f'if [ "${{1:-}}" = "--version" ]; then printf %s\\\\n {version_output!r}; exit 0; fi\n'
            f'printf "ARGS:%s\\n" "$*" >> "{self.log}"\n'
            f'if [ -t 0 ]; then echo "STDIN:tty" >> "{self.log}"; else printf "STDIN:%s\\n" "$(timeout 2 cat | head -c 40)" >> "{self.log}"; fi\n'
        )
        script.chmod(script.stat().st_mode | stat.S_IEXEC)

    def env(self, **extra):
        return {**os.environ, "PATH": f"{self.dir}:{os.environ['PATH']}", **extra}

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def executions(self):
        """Every execution of this stub, --version probes included: proof it ran or never ran."""
        return self.marker.read_text().splitlines() if self.marker.exists() else []

    def close(self):
        shutil.rmtree(self.dir, ignore_errors=True)


def detect(version_output=None, env_major=None):
    """Source the module standalone and report (rc, stdout line, stderr); a fatal path exits during `source`."""
    stub = Stub(version_output) if version_output is not None else None
    try:
        env = stub.env(**hermetic_home()) if stub else {**os.environ, **hermetic_home(), "PATH": "/nonexistent-dir"}
        env.pop("WORKFLOW_VERIFY_V2_BASE_DIR", None)  # a real V2 install must never decide a fixture
        if env_major is not None:
            env["WORKFLOW_VERIFY_OPENCODE_MAJOR"] = env_major
        script = f'VERIFY_MODULE_DIR="{MODULES}"\nsource "{VERSION_MODULE}"\necho "MAJOR=$OC_MAJOR"\n'
        r = subprocess.run([shutil.which("bash"), "-c", script], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
        lines = r.stdout.strip().splitlines()
        return r.returncode, lines[-1] if lines else "", r.stderr
    finally:
        if stub:
            stub.close()

def detect_with_env(path_dirs=(), env_extra=None):
    """Source the module as the loader does (10-env.sh first) so V2_BASE_DIR and PATH order are exercised."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("WORKFLOW_VERIFY_")}
    env.pop("OC_MAJOR", None)
    # Hermetic: HOME and every XDG root come from a fixture, so 10-env.sh cannot reach the live V1/V2 install.
    env.update(hermetic_home())
    env["PATH"] = ":".join([str(d) for d in path_dirs] + [env.get("PATH", "")])
    # Hermetic: 10-env.sh would otherwise default V2_BASE_DIR to the real install, deciding the major.
    env["WORKFLOW_VERIFY_V2_BASE_DIR"] = str(Path(tempfile.mkdtemp()) / "absent")
    env.update(env_extra or {})
    script = (f'VERIFY_MODULE_DIR="{MODULES}"\nsource "{MODULES / "10-env.sh"}"\nRECOVERY_ONLY=1\n'
              f'source "{VERSION_MODULE}"\nprintf "MAJOR=%s\\nRESOLVED=%s\\n" "$OC_MAJOR" '
              '"$(command -v opencode || true)"\n')
    return subprocess.run([shutil.which("bash"), "-c", script], capture_output=True, text=True,
                          env=env, stdin=subprocess.DEVNULL)


class VersionDetection(unittest.TestCase):
    def test_v2_prefixed_version(self):
        self.assertEqual(detect("opencode v2.2.0")[:2], (0, "MAJOR=2"))

    def test_detected_major_1_is_refused_with_stable_marker(self):
        # V1 is retired (Q184 S1a). A detected V1 binary must be parsed successfully (so it is a determinable major, not
        # the unknown path) and then refused with the stable marker, never run. This also proves the plain-version parse:
        # a refusal can only happen after detect_opencode_major produced 1 from `1.19.5`.
        rc, _, stderr = detect("1.19.5")
        self.assertEqual(rc, 2, stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", stderr)
        self.assertNotIn("OPENCODE_MAJOR_UNKNOWN", stderr)
        self.assertIn("docs/upgrades/opencode-v2-operations.md#rollback", stderr)
        self.assertNotIn("WORKFLOW_VERIFY_OPENCODE_MAJOR=2", stderr)

    def test_forced_major_1_is_refused_with_stable_marker(self):
        # A forced 1 is refused too: it never becomes a runnable mode, and the message must not tell the reader to force
        # major 2, which would fail on a V1-only host that has no V2 binary to run.
        rc, stdout, stderr = detect("1.19.5", env_major="1")
        self.assertEqual(rc, 2, stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", stderr)
        self.assertNotIn("MAJOR=", stdout)
        self.assertNotIn("WORKFLOW_VERIFY_OPENCODE_MAJOR=2", stderr)

    def test_unparseable_output_is_unknown_not_a_guess(self):
        # An undeterminable major is no longer silently V1: the module exits 2 and names the fix.
        rc, _, stderr = detect("garbage")
        self.assertEqual(rc, 2)
        self.assertIn("OPENCODE_MAJOR_UNKNOWN", stderr)
        self.assertNotIn("OPENCODE_V1_RETIRED", stderr)

    def test_a_missing_opencode_is_unknown(self):
        rc, _, stderr = detect(None)
        self.assertEqual(rc, 2)
        self.assertIn("OPENCODE_MAJOR_UNKNOWN", stderr)
        self.assertNotIn("OPENCODE_V1_RETIRED", stderr)

    def test_a_non_numeric_override_is_ignored(self):
        # An invalid override is not a major, so detection runs normally: the V2 stub decides and MAJOR=2 holds.
        self.assertEqual(detect("opencode v2.2.0", env_major="two")[:2], (0, "MAJOR=2"))

    def test_the_override_wins_for_fixtures(self):
        # F3 + B2: a forced 2 is only usable with a real V2 prefix, so the fixture supplies one and the override holds.
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        bin_dir = v2_prefix_binary(base)
        r = detect_with_env(env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base),
                                       "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual((r.returncode, "MAJOR=2" in r.stdout, resolved_opencode(r.stdout)),
                         (0, True, bin_dir), r.stderr)


def v2_prefix_binary(base, version="opencode v2.2.0"):
    """The V2 install the detector must reach by absolute path: <base>/prefix/node_modules/.bin/opencode."""
    bin_dir = Path(base) / "prefix" / "node_modules" / ".bin"
    fake_binary(bin_dir, "opencode", version)
    return bin_dir


def fake_binary(directory, name, version_output):
    """A fake binary that appends its own name to <directory>/executed.log on every run, --version included.

    The marker is what makes "was this binary executed?" an observation instead of an inference.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    path.write_text(
        "#!/usr/bin/env bash\n"
        f'echo {name} >> "{directory / "executed.log"}"\n'
        f'printf "%s\\n" {version_output!r}\n'
    )
    path.chmod(0o755)
    return path


def executions(directory):
    """Names in execution order that ran out of `directory`, read from its marker log."""
    marker = Path(directory) / "executed.log"
    return marker.read_text().splitlines() if marker.exists() else []


def resolved_opencode(stdout):
    """The directory `opencode` resolves to after the module ran, so PATH order is observable."""
    line = next(l for l in stdout.splitlines() if l.startswith("RESOLVED="))
    return Path(line[len("RESOLVED="):]).parent


class DetectionPrecedence(unittest.TestCase):
    """A2: override, V2 prefix by absolute path, PATH, unknown. Rule (2) must not use `command -v`."""

    def base(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        return base, v2_prefix_binary(base)

    def test_t1_the_v2_prefix_wins_over_a_v1_opencode_on_path(self):
        v1 = Stub("1.19.5")
        self.addCleanup(v1.close)
        base, bin_dir = self.base()
        r = detect_with_env(path_dirs=[v1.dir], env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base)})
        self.assertEqual((r.returncode, "MAJOR=2" in r.stdout, resolved_opencode(r.stdout)),
                         (0, True, bin_dir), r.stderr)

    def test_t2d_a_forced_two_still_puts_the_prefix_first(self):
        base, bin_dir = self.base()
        r = detect_with_env(env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base),
                                       "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual((r.returncode, resolved_opencode(r.stdout)), (0, bin_dir), r.stderr)

    def test_t2e_forcing_one_against_a_v2_opencode_on_path_is_a_retired_refusal(self):
        stub = Stub("opencode v2.2.0")
        self.addCleanup(stub.close)
        r = detect_with_env(path_dirs=[stub.dir], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "1"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", r.stderr)
        self.assertNotIn("OPENCODE_MAJOR_MISMATCH", r.stderr)
        # The refusal runs before any probe, so the V2 binary was never executed to compare majors.
        self.assertEqual(executions(stub.dir), [], "the refusal must not probe the PATH binary")

    def test_t2f_the_v2_attach_wrapper_is_named_and_never_used_for_detection(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        (d / "opencode2").write_text('#!/usr/bin/env bash\nprintf "opencode v2.2.0\\n"\n')
        (d / "opencode2").chmod(0o755)
        (d / "opencode").symlink_to(d / "opencode2")
        r = detect_with_env(path_dirs=[d])
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        for needle in ("OPENCODE_MAJOR_UNKNOWN", "attach wrapper", "opencode2", "never used for detection"):
            self.assertIn(needle, r.stderr)

    def test_t2h_controls_v1_on_path_refuses_while_the_explicit_two_is_two(self):
        v1 = Stub("1.19.5")
        self.addCleanup(v1.close)
        # V1 is retired: a detected 1 on PATH is refused before any check runs.
        r = detect_with_env(path_dirs=[v1.dir])
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", r.stderr)
        self.assertNotIn("MAJOR=", r.stdout)
        # A forced 2 needs a real V2 prefix (B2): the prefix is supplied and becomes the binary that runs.
        base, bin_dir = self.base()
        r = detect_with_env(path_dirs=[v1.dir], env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base),
                                                          "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual((r.returncode, "MAJOR=2" in r.stdout, resolved_opencode(r.stdout)), (0, True, bin_dir), r.stderr)
        # A forced 1 is refused like a detected 1; MAJOR=0 cannot strand a rollback because no V1 run exists any more.
        r = detect_with_env(path_dirs=[v1.dir], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "1"})
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", r.stderr)
        self.assertNotIn("MAJOR=", r.stdout)

    def test_t_f2_a_wrapper_under_either_name_is_rejected_before_it_runs(self):
        """The host has ~/.local/bin/opencode2 -> opencode2-attach, so the RESOLVED basename is not `opencode2`:
        matching only that name executed the wrapper. Reject by name (entry or resolved) without probing."""
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        marker = d / "executed"
        wrapper = d / "opencode2-attach"
        wrapper.write_text(f'#!/usr/bin/env bash\ntouch "{marker}"\nprintf "opencode v2.2.0\\n"\n')
        wrapper.chmod(0o755)
        (d / "opencode2").symlink_to(wrapper)
        (d / "opencode").symlink_to(d / "opencode2")
        r = detect_with_env(path_dirs=[d])
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_MAJOR_UNKNOWN", r.stderr)
        self.assertIn("attach wrapper", r.stderr)
        self.assertFalse(marker.exists(), "the attach wrapper was executed instead of rejected by name")

    def test_t_f3a_a_forced_two_with_no_v2_binary_is_a_named_mismatch(self):
        # B2 case 3: a forced 2 with no usable prefix refuses, and the V1 binary on PATH is never executed.
        v1 = Stub("1.19.5")
        self.addCleanup(v1.close)
        r = detect_with_env(path_dirs=[v1.dir], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_MAJOR_MISMATCH", r.stderr)
        self.assertIn("major 2 forced but the V2 prefix binary is absent or not V2", r.stderr)
        self.assertEqual(v1.executions(), [], "the V1 binary must never run under a forced major 2")

    def test_t_f3b_a_forced_two_with_a_prefix_reporting_one_does_not_prepend_it(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        bin_dir = v2_prefix_binary(base, version="1.19.5")  # executable, but it is the V1 binary
        v1 = Stub("1.19.5")
        self.addCleanup(v1.close)
        # A pinned PATH: no ambient V2 binary may satisfy the fallback and hide the defect.
        r = detect_with_env(env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base),
                                       "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2",
                                       "PATH": f"{v1.dir}:/usr/bin:/bin"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("major 2 forced but the V2 prefix binary is absent or not V2", r.stderr)
        # Executable is not the test: the prefix reporting 1 must not be prepended, so the run stops here.
        self.assertNotIn("MAJOR=", r.stdout)
        self.assertNotIn(f"RESOLVED={bin_dir}", r.stdout)
        self.assertEqual(v1.executions(), [], "the V1 binary must never run under a forced major 2")


class ForcedMajorNameChecks(unittest.TestCase):
    """B1/B2: a forced major is settled by name before any probe, and V1 is retired so a forced 1 always refuses."""

    def test_t_b1_a_forced_one_against_the_attach_wrapper_on_path_refuses_without_executing_it(self):
        """`opencode` on PATH is a symlink to opencode2-attach. The V1 refusal fires before the wrapper name check, so the
        wrapper is refused (as retired) and never executed, instead of the old code falling through to a later oc-probe run."""
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        wrapper = fake_binary(d, "opencode2-attach", "opencode v2.2.0")
        (d / "opencode2").symlink_to(wrapper)
        (d / "opencode").symlink_to(d / "opencode2")
        r = detect_with_env(path_dirs=[d], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "1"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", r.stderr)
        self.assertNotIn("MAJOR=", r.stdout)
        self.assertEqual(executions(d), [], "the attach wrapper was executed instead of refused before probing")

    def test_t_b1b_a_forced_one_against_a_real_v2_binary_on_path_is_refused_before_the_probe(self):
        """The reports-2 mismatch is gone with V1: the refusal is decided from the major alone, so no probe is needed."""
        v2 = Stub("opencode v2.2.0")
        self.addCleanup(v2.close)
        r = detect_with_env(path_dirs=[v2.dir], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "1"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", r.stderr)
        self.assertNotIn("OPENCODE_MAJOR_MISMATCH", r.stderr)
        self.assertEqual(v2.executions(), [], "the refusal must not probe the PATH binary")

    def test_t_b2a_a_forced_two_with_no_prefix_refuses_without_executing_the_path_binary(self):
        """B2 case 3: no prefix, so the run exits before running anything on PATH — no `command -v`, no second probe."""
        v1 = Stub("1.19.5")
        self.addCleanup(v1.close)
        r = detect_with_env(path_dirs=[v1.dir], env_extra={"WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_MAJOR_MISMATCH: major 2 forced but the V2 prefix binary is absent or not V2", r.stderr)
        self.assertNotIn("MAJOR=", r.stdout)
        self.assertEqual(v1.executions(), [], "the PATH binary was executed under a forced major 2 with no prefix")

    def test_t_b2a2_a_forced_two_with_a_stale_prefix_refuses_without_executing_the_path_v2_binary(self):
        """B2 case 3 with a prefix that reports 1: the prefix is not prepended and PATH is never consulted, so a
        genuine V2 binary sitting on PATH cannot rescue the run."""
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        v2_prefix_binary(base, version="1.19.5")  # executable, but it reports V1
        path_v2 = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, path_v2, ignore_errors=True)
        path_v2_bin = fake_binary(path_v2, "opencode", "opencode v2.2.0")
        r = detect_with_env(path_dirs=[path_v2], env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base),
                                                            "WORKFLOW_VERIFY_OPENCODE_MAJOR": "2"})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("major 2 forced but the V2 prefix binary is absent or not V2", r.stderr)
        self.assertEqual(executions(path_v2), [], f"{path_v2_bin} was executed although the prefix is not V2")

    def test_t_b2b_an_auto_detected_two_keeps_path_untouched_and_does_not_probe_it_twice(self):
        """B2 case 2: with no override, detection already name-checked and probed the PATH binary, so it runs once
        and the stale prefix is not prepended."""
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, ignore_errors=True)
        stale = v2_prefix_binary(base, version="1.19.5")  # a prefix that is present but reports V1
        path_v2 = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, path_v2, ignore_errors=True)
        fake_binary(path_v2, "opencode", "opencode v2.2.0")
        r = detect_with_env(path_dirs=[path_v2], env_extra={"WORKFLOW_VERIFY_V2_BASE_DIR": str(base)})
        self.assertEqual((r.returncode, "MAJOR=2" in r.stdout), (0, True), r.stdout + r.stderr)
        self.assertEqual(resolved_opencode(r.stdout), path_v2, "PATH must keep the detected V2 binary")
        self.assertNotEqual(resolved_opencode(r.stdout), stale, "the stale prefix must not be prepended")
        # One probe from detection, never a second one from the major-2 block.
        self.assertEqual(executions(path_v2), ["opencode"],
                         "the PATH binary must be probed exactly once (detection), not again by the major-2 block")


class RetiredModelReferenceIsolation(unittest.TestCase):
    """Section 0's retired-model loop must read the config the run uses: the V1 file is a vacuous pass on V2."""

    def run_loop(self, v2_model):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, ignore_errors=True)
        v1, v2 = root / "v1-opencode.json", root / "v2-opencode.json"
        v1.write_text('{"agent": {}}\n')
        v2.write_text(json.dumps({"agent": {"a": {"model": v2_model}}}))
        source = (MODULES / "50-section-0-recover.sh").read_text()
        start = source.index("# Muse and pre-V4.1 DeepSeek models are retired")
        block = source[start:source.index("\ndone", start) + len("\ndone")]
        script = ('FAIL=0; FAIL_MESSAGES=(); C_RED=""; C_RESET=""\n'
                  'fail() { FAIL=1; FAIL_MESSAGES+=("$*"); printf "FAIL:%s\\n" "$*"; }\n'
                  f'OPENCODE_CONFIG_FILE="{v1}"\nOPENCODE_CONFIG_SOURCE="{v1}"\n'
                  f'SYSTEMATIC_CONFIG="{v1}"\nSYSTEMATIC_CONFIG_SOURCE="{v1}"\n'
                  f'RUNTIME_CONFIG_FILE="{v2}"\n{block}\nprintf "RESULT FAIL=%s\\n" "$FAIL"\n')
        r = subprocess.run([shutil.which("bash"), "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout, v2

    def test_t4_a_retired_model_in_the_v2_runtime_config_is_named_not_ignored(self):
        stdout, v2 = self.run_loop("deepseek-v4-pro")
        self.assertIn(f"RETIRED_MUSE_OR_DEEPSEEK_MODEL_REFERENCE: {v2}", stdout)
        self.assertIn("RESULT FAIL=1", stdout)
        # Positive control: the same loop over a clean file passes.
        clean, _ = self.run_loop("deepseek-v4.1-flash")
        self.assertIn("RESULT FAIL=0", clean)
        self.assertNotIn("RETIRED_MUSE", clean)


def probe(major, version="1.19.5", stdin_data=b"piped-input", args=("run", "--format", "json", "hello")):
    stub = Stub(version)
    try:
        env = stub.env(OC_MAJOR=major)
        r = subprocess.run(["bash", str(PROBE), *args], input=stdin_data, capture_output=True, env=env)
        return r.returncode, stub.calls()
    finally:
        stub.close()


class WorkspaceDerivation(unittest.TestCase):
    def run_derivation(self, major, script_dir, **extra):
        env = {**os.environ, **hermetic_home(), "WORKFLOW_VERIFY_OPENCODE_MAJOR": major, "VERIFY_ENTRY_PATH": str(Path(script_dir) / "verify-workflow.sh"),
               "VERIFY_MODULE_DIR": str(MODULES), **extra}
        if "WORKFLOW_VERIFY_WORKSPACE" not in extra:
            env.pop("WORKFLOW_VERIFY_WORKSPACE", None)
        if major == "2" and "WORKFLOW_VERIFY_V2_BASE_DIR" not in extra:
            # F3: major 2 is only usable with a real V2 binary behind it, so the fixture supplies the prefix.
            base = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, base, ignore_errors=True)
            v2_prefix_binary(base)
            env["WORKFLOW_VERIFY_V2_BASE_DIR"] = str(base)
        script = f'source "{MODULES / "10-env.sh"}"; source "{VERSION_MODULE}"; printf "RESULT=%s|%s|%s|%s|%s\\n" "$WORKSPACE" "$AGENTS_FILE" "$RUNTIME_CONFIG_FILE" "$SKILLS_DIR" "$ROUTER_SKILLS_SOURCE|$OPENCODE_CONFIG_SOURCE|$TUI_CONFIG_SOURCE|$CLI_CONFIG_SOURCE|$AGENTS_SOURCE|$RECOVERY_BACKUP_ROOT|$SYSTEMATIC_CONFIG_SOURCE|$FALLBACK_POLICY_SOURCE|$HEALTH_PLUGIN_SOURCE|$ROUTING_GUARD_SOURCE|$ASTRA_PLUGIN_SOURCE|$PLUGIN_CACHE_INTEGRITY_HELPER|$PLUGIN_QUARANTINE_DIR|$SECURE_RUNTIME_WITNESS|$CACHE_PRUNE_APPROVAL|$WORKFLOW|$REQS"'
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    def test_v2_uses_script_checkout_for_workspace_and_v2_runtime_paths(self):
        with tempfile.TemporaryDirectory() as checkout:
            result = self.run_derivation("2", checkout, WORKFLOW_VERIFY_V2_CONFIG_ROOT="/v2/config/opencode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"RESULT={checkout}|/v2/config/opencode/AGENTS.md|/v2/config/opencode/opencode.json|/v2/config/opencode/skills", result.stdout)
        self.assertIn("info: V2 workspace=", result.stdout)

    def test_v2_fails_with_named_error_when_workspace_cannot_be_derived(self):
        result = self.run_derivation("2", "/path/that/does/not/exist")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("V2_WORKSPACE_DERIVATION_FAILED", result.stderr)

    def test_v2_explicit_skills_override_wins_while_a_v1_run_is_refused(self):
        with tempfile.TemporaryDirectory() as checkout:
            result = self.run_derivation("2", checkout, WORKFLOW_VERIFY_V2_CONFIG_ROOT="/v2/config/opencode",
                                         WORKFLOW_VERIFY_SKILLS_DIR="/custom/skills")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RESULT=" + checkout + "|/v2/config/opencode/AGENTS.md|/v2/config/opencode/opencode.json|/custom/skills", result.stdout)
        v1 = self.run_derivation("1", "/unused")
        self.assertEqual(v1.returncode, 2, v1.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", v1.stderr)
        self.assertNotIn("RESULT=", v1.stdout)

    # test_v1_keeps_legacy_workspace_and_config_paths is deleted with Q184 S1a: a `major=1` run now refuses in module 21,
    # so no legacy workspace, AGENTS.md, opencode.json or skills path is derived. The refusal is asserted by
    # test_a_v1_run_refuses_before_honouring_untrusted_runtime_source_and_helper_overrides and the V2 halves below.

    def test_a_v1_run_refuses_before_honouring_untrusted_runtime_source_and_helper_overrides(self):
        source_overrides = {name: f"/evil/{name.lower()}" for name in (
            "ROUTER_SKILLS_SOURCE", "OPENCODE_CONFIG_SOURCE", "TUI_CONFIG_SOURCE", "CLI_CONFIG_SOURCE",
            "AGENTS_SOURCE", "RECOVERY_BACKUP_ROOT", "SYSTEMATIC_CONFIG_SOURCE", "FALLBACK_POLICY_SOURCE",
            "HEALTH_PLUGIN_SOURCE", "ROUTING_GUARD_SOURCE", "ASTRA_PLUGIN_SOURCE",
            "PLUGIN_CACHE_INTEGRITY_HELPER", "PLUGIN_QUARANTINE_DIR", "WORKFLOW", "REQS",
        )}
        result = self.run_derivation("1", "/unused", WORKFLOW_VERIFY_AGENTS_FILE="/evil/AGENTS.md",
                                     WORKFLOW_VERIFY_RUNTIME_CONFIG_FILE="/evil/opencode.json", **{
                                         f"WORKFLOW_VERIFY_{name}": value for name, value in source_overrides.items()
                                     })
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("OPENCODE_V1_RETIRED:", result.stderr)
        # No path at all is printed, so an override cannot reach a derived variable on the retired tree.
        self.assertNotIn("RESULT=", result.stdout)
        self.assertNotIn("/evil/", result.stdout)
        self.assertNotIn("/home/james/.config/opencode", result.stdout)

    def test_v2_honours_runtime_overrides_but_rederives_sources_from_workspace(self):
        source_overrides = {name: f"/evil/{name.lower()}" for name in (
            "ROUTER_SKILLS_SOURCE", "OPENCODE_CONFIG_SOURCE", "TUI_CONFIG_SOURCE", "CLI_CONFIG_SOURCE",
            "AGENTS_SOURCE", "RECOVERY_BACKUP_ROOT", "SYSTEMATIC_CONFIG_SOURCE", "FALLBACK_POLICY_SOURCE",
            "HEALTH_PLUGIN_SOURCE", "ROUTING_GUARD_SOURCE", "ASTRA_PLUGIN_SOURCE",
            "PLUGIN_CACHE_INTEGRITY_HELPER", "PLUGIN_QUARANTINE_DIR", "WORKFLOW", "REQS",
        )}
        with tempfile.TemporaryDirectory() as checkout:
            result = self.run_derivation("2", checkout, WORKFLOW_VERIFY_V2_CONFIG_ROOT="/v2/config/opencode",
                                         WORKFLOW_VERIFY_AGENTS_FILE="/custom/AGENTS.md",
                                         WORKFLOW_VERIFY_RUNTIME_CONFIG_FILE="/custom/opencode.json", **{
                                             f"WORKFLOW_VERIFY_{name}": value for name, value in source_overrides.items()
                                         })
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("RESULT=" + checkout + "|/custom/AGENTS.md|/custom/opencode.json", result.stdout)
        for relative in (
            "global-config/skills", "global-config/opencode.json", "global-config/tui.json", "global-config/cli.json",
            "global-config/AGENTS.md", "backups/workflow-recovery", "global-config/systematic.jsonc",
            "global-config/rate-limit-fallback.json", "global-config/plugins/workflow-health-check.ts",
            "global-config/plugins/systematic-routing-guard.ts", "global-config/plugins/astra-sol-upgrade.ts",
            "scripts/plugin-cache-integrity.py", "backups/plugin-quarantine", "WORKFLOW.md",
            "docs/brainstorms/2026-08-10-workflow-routing-requirements.md",
        ):
            self.assertIn(checkout + "/" + relative, result.stdout)
        self.assertNotIn("/evil/", result.stdout)


class ProbeWrapper(unittest.TestCase):
    def test_v1_call_is_unchanged_and_stdin_is_inherited(self):
        rc, calls = probe("1")
        self.assertEqual(rc, 0)
        self.assertEqual(calls[0], "ARGS:run --format json hello")
        self.assertEqual(calls[1], "STDIN:piped-input")

    def test_v2_call_is_standalone_with_closed_stdin(self):
        rc, calls = probe("2")
        self.assertEqual(rc, 0)
        self.assertEqual(calls[0], "ARGS:--standalone run --format json hello")
        self.assertEqual(calls[1], "STDIN:")

    def run_env_stub(self, major, base=None):
        d = Path(tempfile.mkdtemp())
        stub = d / "opencode"
        stub.write_text('#!/usr/bin/env bash\nprintf "%s|%s|%s|%s|%s|%s\\n" "$HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" "$XDG_CACHE_HOME" "$*"\n')
        stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
        env = {**os.environ, "PATH": f"{d}:{os.environ['PATH']}", "OC_MAJOR": major, "HOME": "/home/v1", "XDG_CONFIG_HOME": "/v1/config"}
        env.pop("V2_BASE_DIR", None)
        if base:
            env["V2_BASE_DIR"] = base
        r = subprocess.run(["bash", str(PROBE), "debug", "agents"], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
        return r.stdout.strip()

    def test_a_v2_probe_runs_with_the_v2_roots_and_overlay_home_when_the_base_is_known(self):
        out = self.run_env_stub("2", "/v2")
        self.assertEqual(out, "/v2/config/home|/v2/config|/v2/data|/v2/state|/v2/cache|--standalone debug agents")

    def test_without_the_base_a_v2_probe_keeps_the_caller_environment(self):
        self.assertEqual(self.run_env_stub("2"), "/home/v1|/v1/config||||--standalone debug agents".replace("||||", "|" + os.environ.get("XDG_DATA_HOME", "") + "|" + os.environ.get("XDG_STATE_HOME", "") + "|" + os.environ.get("XDG_CACHE_HOME", "") + "|"))

    def test_v1_never_gets_the_v2_environment_even_if_the_base_is_set(self):
        out = self.run_env_stub("1", "/v2")
        self.assertTrue(out.startswith("/home/v1|/v1/config|"), out)
        self.assertTrue(out.endswith("|debug agents"), out)

    def test_unknown_major_behaves_as_v1(self):
        self.assertEqual(probe("0")[1][0], "ARGS:run --format json hello")

    def test_the_exit_status_of_opencode_is_preserved(self):
        stub = Stub("1.19.5")
        try:
            (stub.dir / "opencode").write_text('#!/usr/bin/env bash\nexit 7\n')
            r = subprocess.run(["bash", str(PROBE), "run"], capture_output=True, env=stub.env(OC_MAJOR="1"), stdin=subprocess.DEVNULL)
            self.assertEqual(r.returncode, 7)
        finally:
            stub.close()


class Wiring(unittest.TestCase):
    def test_no_module_calls_opencode_directly_for_probes(self):
        import re
        for module in sorted(MODULES.glob("*.sh")):
            for number, line in enumerate(module.read_text().splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("#") or "command_exists" in stripped or "echo " in stripped or "fail " in stripped:
                    continue
                self.assertIsNone(re.search(r"\bopencode (agent|debug|run)\b", stripped), f"{module.name}:{number}: {stripped}")

    def test_probes_go_through_the_wrapper(self):
        text = (MODULES / "61-section-10-behavioural.sh").read_text()
        self.assertGreaterEqual(text.count('bash "$OC_PROBE" run'), 3)

    def test_the_version_module_runs_before_the_sections(self):
        names = sorted(p.name for p in MODULES.glob("*.sh"))
        self.assertLess(names.index("21-opencode-major.sh") if "21-opencode-major.sh" in names else 99, names.index("50-section-0-recover.sh"))


SHIM = MODULES / "checkers" / "v2-agents-shim.cjs"
V2_AGENTS = [
    {"id": "zed", "name": "zed", "model": {"id": "claude-x", "providerID": "anthropic"},
     "request": {"settings": {}, "headers": {}, "body": {"foo": 1, "temperature": 0.3}},
     "system": "hello", "description": "d", "mode": "subagent", "hidden": False, "steps": 7,
     "permissions": [{"action": "shell", "resource": "git *", "effect": "allow"},
                     {"action": "edit", "resource": "*", "effect": "deny"}]},
    {"id": "build", "name": "Build", "mode": "primary", "hidden": False,
     "request": {"settings": {}, "headers": {}, "body": {}}, "permissions": []},
]


def run_shim(payload, stdin_text=None):
    import json
    out = Path(tempfile.mkdtemp())
    listing, debug_dir = out / "list.txt", out / "debug"
    try:
        r = subprocess.run(["node", str(SHIM), str(listing), str(debug_dir)],
                           input=stdin_text if stdin_text is not None else json.dumps(payload),
                           capture_output=True, text=True)
    except PermissionError as exc:
        if exc.errno == 13:
            raise unittest.SkipTest(f"node could not be spawned: {exc}") from exc
        raise
    return r, listing, debug_dir


class EmptyVariantComparison(unittest.TestCase):
    """V1 reports an empty variant literally as "" and V2 drops it; the direct-agent check must treat both as none.
    Regression: normalising only the configured side broke V1 (DIRECT_RUNTIME_VARIANT_MISMATCH: gentle-ai-worker-local)."""

    def test_both_sides_of_the_direct_variant_comparison_treat_an_empty_string_as_none(self):
        text = (MODULES / "checkers" / "check-runtime-agents.cjs").read_text()
        block = text[text.index("An empty string has always meant"):]
        block = block[:block.index("DIRECT_RUNTIME_VARIANT_MISMATCH")]
        self.assertIn('configured.variant==null||configured.variant===""?undefined', block)
        self.assertIn('typeof actual.variant==="string"&&actual.variant!==""?actual.variant:undefined', block)


class AgentsShimDerived(unittest.TestCase):
    """The V1-shaped `tools` map and the variant, both derived from what V2 does report."""

    def debug(self, agent):
        import json
        r, _, debug_dir = run_shim([agent])
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads((debug_dir / f"{agent['id']}.json").read_text())

    def agent(self, rules, model=None):
        base = {"id": "a", "name": "a", "mode": "subagent", "hidden": False, "request": {"settings": {}, "headers": {}, "body": {}}, "permissions": rules}
        if model:
            base["model"] = model
        return base

    def rule(self, action, effect, resource="*"):
        return {"action": action, "resource": resource, "effect": effect}

    def test_a_tool_is_true_when_its_last_star_rule_allows_or_asks_and_false_when_it_denies(self):
        tools = self.debug(self.agent([self.rule("grep", "deny"), self.rule("sandbox_read", "allow"), self.rule("sandbox_apply", "ask")]))["tools"]
        self.assertEqual(tools, {"grep": False, "sandbox_read": True, "sandbox_apply": True})

    def test_the_last_rule_wins_so_a_later_ask_overrides_an_earlier_deny(self):
        # This is V2's own semantics, and the reason a global `grep: ask` listed after an agent's deny exposes native grep.
        self.assertEqual(self.debug(self.agent([self.rule("grep", "deny"), self.rule("grep", "ask")]))["tools"], {"grep": True})
        self.assertEqual(self.debug(self.agent([self.rule("ctx_memory", "allow"), self.rule("ctx_memory", "deny")]))["tools"], {"ctx_memory": False})

    def test_unnamed_narrow_and_wildcard_rules_never_become_entries(self):
        tools = self.debug(self.agent([self.rule("*", "allow"), self.rule("read", "ask", "*.env"), self.rule("edit", "bogus")]))["tools"]
        self.assertEqual(tools, {})  # not configured is never read as enabled

    def test_the_shell_rule_is_named_bash_in_the_tools_map_as_in_the_permission_list(self):
        self.assertEqual(self.debug(self.agent([self.rule("shell", "allow")]))["tools"], {"bash": True})

    def test_the_subagent_permission_is_named_task_as_in_v1(self):
        debug = self.debug(self.agent([self.rule("subagent", "ask"), self.rule("subagent", "allow", "explore")]))
        self.assertEqual(debug["tools"], {"task": True})
        self.assertEqual([r["permission"] for r in debug["permission"]], ["task", "task"])

    def test_the_model_variant_is_emitted_at_the_top_level_where_the_checker_reads_it(self):
        debug = self.debug(self.agent([], {"id": "gpt-6.2-sol", "providerID": "openai", "variant": "high"}))
        self.assertEqual(debug["variant"], "high")
        self.assertEqual(debug["model"], {"providerID": "openai", "modelID": "gpt-6.2-sol"})
        self.assertNotIn("variant", self.debug(self.agent([], {"id": "m", "providerID": "p"})))


class AgentsShim(unittest.TestCase):
    """V2 has `debug agents` (one JSON array) instead of `agent list` + `debug agent <name>`; the shim
    rewrites it into the V1 shapes the runtime checker reads."""

    def test_listing_uses_the_v1_line_format_keyed_by_id(self):
        r, listing, _ = run_shim(V2_AGENTS)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(listing.read_text().splitlines(), ["zed (subagent)", "build (primary)"])

    def test_per_agent_file_has_v1_field_names(self):
        import json
        _, _, debug_dir = run_shim(V2_AGENTS)
        zed = json.loads((debug_dir / "zed.json").read_text())
        self.assertEqual(zed["name"], "zed")
        self.assertEqual(zed["mode"], "subagent")
        self.assertEqual(zed["model"], {"providerID": "anthropic", "modelID": "claude-x"})
        self.assertEqual(zed["prompt"], "hello")
        self.assertEqual(zed["steps"], 7)
        self.assertEqual(zed["options"], {"foo": 1})
        self.assertEqual(zed["temperature"], 0.3)
        self.assertEqual(zed["permission"], [
            {"permission": "bash", "pattern": "git *", "action": "allow"},
            {"permission": "edit", "pattern": "*", "action": "deny"}])
        self.assertEqual(zed["tools"], {"edit": False})  # derived from the edit deny rule; the narrower shell rule adds nothing

    def test_status_file_marks_each_agent_probed_ok(self):
        _, _, debug_dir = run_shim(V2_AGENTS)
        self.assertEqual((debug_dir / "zed.status").read_text().strip(), "0")
        self.assertEqual((debug_dir / "build.status").read_text().strip(), "0")
        self.assertTrue((debug_dir / "build.stderr").exists())

    def test_plugin_chatter_before_the_array_is_tolerated(self):
        import json
        r, listing, _ = run_shim(None, "plugin loaded\n" + json.dumps(V2_AGENTS))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("zed (subagent)", listing.read_text())

    def test_garbage_input_fails_closed(self):
        r, listing, _ = run_shim(None, "not json")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(listing.exists())

    def test_unsafe_agent_ids_are_rejected_before_anything_is_written(self):
        for bad in ("../escape", "a/b", "", ".hidden", "x y"):
            with self.subTest(bad=bad):
                agents = [V2_AGENTS[0], {**V2_AGENTS[1], "id": bad}]
                r, listing, debug_dir = run_shim(agents)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("unsafe agent id", r.stderr)
                self.assertNotIn("Error:", r.stderr.split("unsafe agent id")[0])  # clear message, not a stack trace
                self.assertFalse(listing.exists())
                self.assertFalse(debug_dir.exists())

    def test_duplicate_ids_are_rejected(self):
        r, listing, _ = run_shim([V2_AGENTS[0], V2_AGENTS[0]])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("duplicate agent id", r.stderr)
        self.assertFalse(listing.exists())

    def test_a_write_failure_is_a_clear_message_not_a_stack_trace(self):
        import json
        out = Path(tempfile.mkdtemp())
        blocker = out / "debug"
        blocker.write_text("a file where the directory should go")
        try:
            r = subprocess.run(["node", str(SHIM), str(out / "list.txt"), str(blocker)],
                               input=json.dumps(V2_AGENTS), capture_output=True, text=True)
        except PermissionError as exc:
            if exc.errno == 13:
                self.skipTest(f"node could not be spawned: {exc}")
            raise
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("v2-agents-shim: cannot write", r.stderr)
        self.assertNotIn("    at ", r.stderr)


class AgentsShimWiring(unittest.TestCase):
    text = (MODULES / "59-section-8-9-config-runtime.sh").read_text()

    def test_v2_branch_uses_debug_agents_and_the_shim(self):
        self.assertIn('debug agents', self.text)
        self.assertIn("v2-agents-shim.cjs", self.text)

    def test_a_probe_name_v2_does_not_register_gets_a_clear_message(self):
        self.assertIn("is not registered by OpenCode V2", self.text)

    def test_the_two_shim_steps_report_which_one_failed(self):
        self.assertIn("exited non-zero", self.text)

    def test_v1_branch_still_calls_agent_list(self):
        self.assertIn('"$OC_PROBE" agent list', self.text)


CHECKER = MODULES / "checkers" / "check-parallel-dispatch.py"


def parallel(tool, key, agents=("explore", "general")):
    import json
    lines = []
    for i, name in enumerate(agents):
        lines.append(json.dumps({"part": {"tool": tool, "callID": f"c{i}", "messageID": "m1",
                                           "state": {"input": {key: name}, "status": "completed",
                                                     "time": {"start": 1, "end": 5}}}}))
    path = Path(tempfile.mkdtemp()) / "events.ndjson"
    path.write_text("\n".join(lines))
    return subprocess.run(["python3", str(CHECKER), str(path)], capture_output=True, text=True)


class BehaviouralParsers(unittest.TestCase):
    """V2 renamed the task tool to `subagent` (input key `agent`) and bash to `shell`."""

    def test_v1_task_events_still_pass(self):
        self.assertEqual(parallel("task", "subagent_type").returncode, 0)

    def test_v2_subagent_events_pass(self):
        r = parallel("subagent", "agent")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_positive_control_a_missing_agent_still_fails(self):
        self.assertEqual(parallel("subagent", "agent", agents=("explore",)).returncode, 1)

    def test_the_read_only_probe_treats_shell_and_non_explore_subagents_as_mutation(self):
        text = (MODULES / "61-section-10-behavioural.sh").read_text()
        self.assertIn('"shell"', text)
        self.assertIn('tool in {"task", "subagent"}', text)
        self.assertIn('launch.get("agent")', text)


class SecureServiceProbes(unittest.TestCase):
    text = (MODULES / "60-section-9a-9b-secure-service.sh").read_text()

    def test_the_v1_agent_catalog_probe_is_skipped_on_v2_and_the_github_mcp_probe_is_replaced(self):
        self.assertIn('"${OC_MAJOR:-0}" = "2"', self.text)
        self.assertEqual(self.text.count("skipped: OpenCode V2"), 1)  # 9a: section 9 covers agent registration on V2
        self.assertIn("v2-github-mcp-check.py", self.text)         # 9b: checked against the V2 config and server


class LoaderAndProbeWrapper(unittest.TestCase):
    """Regression: the loader sourced checkers/oc-probe.sh as if it were a section, and its `exec opencode "$@"` replaced
    the finished verifier with a bare `opencode` (the TUI)."""

    def run_loader(self, entries, files):
        entry = (REPO / "verify-workflow.sh").read_text()
        block = entry[entry.index("# BEGIN VERIFY_LOADER"):entry.index("# END VERIFY_LOADER")]
        # drop the digest and unlisted-file checks (the fixture has no manifest); keep the sourcing loop
        loop = block[block.index("for verify_module_entry in \"${VERIFY_MODULES[@]}\"; do\n  case"):]
        root = Path(tempfile.mkdtemp())
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        names = " ".join(f'"{e} x"' for e in entries)
        script = f'VERIFY_MODULE_DIR="{root}"\nVERIFY_MODULES=({names})\n{loop}\n'
        subprocess.run([shutil.which("bash"), "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL)
        return root

    def test_sections_are_sourced(self):
        root = self.run_loader(["10-a.sh"], {"10-a.sh": f'touch "{{VERIFY_MODULE_DIR}}/ran-a"\n'.replace("{VERIFY_MODULE_DIR}", "$VERIFY_MODULE_DIR")})
        self.assertTrue((root / "ran-a").exists())

    def test_checker_scripts_are_never_sourced(self):
        root = self.run_loader(
            ["10-a.sh", "checkers/probe.sh"],
            {"10-a.sh": "true\n", "checkers/probe.sh": 'touch "$VERIFY_MODULE_DIR/ran-checker"\n'},
        )
        self.assertFalse((root / "ran-checker").exists())

    def test_the_wrapper_refuses_to_run_without_arguments(self):
        stub = Stub("1.19.5")
        try:
            r = subprocess.run([shutil.which("bash"), str(PROBE)], capture_output=True, text=True, env=stub.env(OC_MAJOR="1"), stdin=subprocess.DEVNULL)
            self.assertNotEqual(r.returncode, 0)
            self.assertEqual([c for c in stub.calls() if c.startswith("ARGS:")], [])  # opencode was not started
        finally:
            stub.close()

    def test_sourcing_the_wrapper_cannot_replace_the_calling_shell(self):
        stub = Stub("1.19.5")
        try:
            script = f'source "{PROBE}"; echo STILL_HERE'
            r = subprocess.run([shutil.which("bash"), "-c", script], capture_output=True, text=True, env=stub.env(OC_MAJOR="1"), stdin=subprocess.DEVNULL)
            self.assertEqual([c for c in stub.calls() if c.startswith("ARGS:")], [])
        finally:
            stub.close()


HEALTH_PLUGIN = REPO / "global-config" / "plugins" / "workflow-health-check.ts"

HEALTH_RUNNER = """
const plugin = (await import(%s)).default
await plugin.setup({ session: { hook: async () => ({ dispose: async () => {} }) } })
await new Promise((resolve) => setTimeout(resolve, 1200))
""" % json.dumps(str(HEALTH_PLUGIN))


class HealthPluginMajorInjection(unittest.TestCase):
    """A3 makes an undeterminable major fatal, so the plugin states the major it knows. The plugin is V2-only
    (Q184 S2), so its single setup entry targets the V2 tree."""

    def launched_with(self, extra_env=None):
        pin = re.search(r'^const VERIFY_SCRIPT_SHA256 = "([0-9a-f]{64})";',
                        HEALTH_PLUGIN.read_text(encoding="utf-8"), re.M).group(1)
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        shim, record = work / "bin", work / "record"
        shim.mkdir()
        # A fake bash records the env the plugin handed the verifier; a fake sha256sum passes integrity.
        (shim / "sha256sum").write_text(f'#!/bin/sh\necho "{pin}  $2"\n')
        (shim / "bash").write_text('#!/bin/sh\nprintf "MAJOR=%s\\nSENTINEL=%s\\n" '
                                   f'"$WORKFLOW_VERIFY_OPENCODE_MAJOR" "$AGENT_SENTINEL" > "{record}"\n')
        for tool in (shim / "sha256sum", shim / "bash"):
            tool.chmod(tool.stat().st_mode | stat.S_IEXEC)
        env = {**os.environ, **hermetic_home(), "PATH": f"{shim}:{os.environ['PATH']}",
               "AGENT_SENTINEL": "kept", **(extra_env or {})}
        env.pop("WORKFLOW_HEALTH_CHECK_PROBE", None)
        env.pop("WORKFLOW_VERIFY_OPENCODE_MAJOR", None)
        r = subprocess.run(["bun", "-e", HEALTH_RUNNER], env=env, cwd=str(REPO), capture_output=True,
                           text=True, stdin=subprocess.DEVNULL, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return record.read_text() if record.exists() else ""

    def test_the_v2_entry_runs_the_verifier_under_major_two(self):
        # Spreading process.env is what keeps PATH and the probe guards intact for the child run.
        launched = self.launched_with({"WORKFLOW_HEALTH_CHECK_V2": "1"})
        self.assertIn("MAJOR=2", launched)
        self.assertIn("SENTINEL=kept", launched)
        self.assertNotIn("MAJOR=1", launched)
        self.assertEqual(self.launched_with(), "", "the opt-in gate still suppresses the run by default")


class PluginLoadsOnlyExemption(unittest.TestCase):
    """T2g: loader regression check only — the load-only exit at 20-helpers.sh:155-165 runs before module 21 is
    sourced, so the OC_MAJOR=0 exemption there is not exercised on the real entry flow (recorded as a limitation,
    not fixed: it needs item E's block move). This asserts no opencode is required for the load-only path.

    Q184 S2 U2: the tracked load rule requires a callable `setup` and rejects `server` (V2-only positive
    fixture). The factory probe is requested explicitly; tracked V1-only and server-bearing fixtures are negative."""

    V2_ONLY = ('export default { id: "workflow-health-check",\n'
               '  async setup(ctx) { const reg = await ctx.session.hook("context", () => {}); return async () => { await reg.dispose() } } }\n')

    def run_load_only(self, source, name="workflow-health-check.ts"):
        work = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, work, ignore_errors=True)
        (work / name).write_text(source)
        (work / "bin").mkdir()
        env = {**os.environ, **hermetic_home(), "WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY": "1",
               "WORKFLOW_VERIFY_PLUGIN_LOAD_MODE": "factory",
               "WORKFLOW_VERIFY_PLUGIN_LOAD_DIR": str(work),
               "PATH": f"{work / 'bin'}:/usr/local/bin:/usr/bin:/bin"}
        self.assertIsNone(shutil.which("opencode", path=env["PATH"]), "no opencode may be reachable")
        r = subprocess.run(["bash", str(REPO / "verify-workflow.sh")], env=env, cwd=str(REPO),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180)
        return r, r.stdout + r.stderr

    def test_load_only_with_no_opencode_anywhere_still_checks_the_plugin_shape(self):
        r, out = self.run_load_only(self.V2_ONLY)
        self.assertEqual(r.returncode, 0, out)
        self.assertIn("OK plugin", out)
        self.assertIn("recognized hooks: session.hook:context", out)
        self.assertIn("dispose completed", out)
        self.assertNotIn("OPENCODE_MAJOR_UNKNOWN", out)

    def test_a_tracked_v1_only_plugin_is_the_negative_status_in_the_same_harness(self):
        r, out = self.run_load_only('export default async () => ({ "experimental.chat.system.transform": async () => {} })\n')
        self.assertNotIn("OK plugin", out)
        self.assertIn("needs a callable setup", out)

    def test_a_tracked_server_bearing_plugin_is_negative_in_the_same_harness(self):
        r, out = self.run_load_only(self.V2_ONLY.replace(" } }\n", " }, async server() { return {} } }\n"))
        self.assertNotIn("OK plugin", out)
        self.assertIn("own property server", out)

if __name__ == "__main__":
    unittest.main()
