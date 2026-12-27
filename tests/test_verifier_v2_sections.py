import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ADAPTER = REPO / "verify/checkers/v2-runtime-config.py"
GOOD = {"plugins": ["@cortexkit/opencode-magic-context@0.49.34", "file:///plugins/opencode-rate-limit-fallback-mapped/index.ts"], "permission": {"grep": "deny"}, "agent": {"gentle-orchestrator": {"permission": {"grep": "allow"}}}, "mcp": {"github_ro": {}}, "tools": {"github_ro_*": False}}

class RuntimeConfigValidation(unittest.TestCase):
    def run_adapter(self, config):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "opencode.json"
            path.write_text(json.dumps(config))
            return subprocess.run([sys.executable, str(ADAPTER), str(path)], capture_output=True, text=True)

    def test_success_has_empty_stdout_and_stderr_note(self):
        result = self.run_adapter(GOOD)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn("V2 runtime invariants passed", result.stderr)

    def test_magic_plugin_requires_scoped_exact_pin(self):
        for ref in ("opencode-magic-context@1.2.3", "@foreign/opencode-magic-context@1.2.3", "@cortexkit/opencode-magic-context@~1.2.3"):
            config = json.loads(json.dumps(GOOD)); config["plugins"][0] = ref
            result = self.run_adapter(config)
            self.assertEqual(result.returncode, 1); self.assertIn("V2_RUNTIME_CONFIG_INVALID:", result.stderr)
        self.assertEqual(self.run_adapter(GOOD).returncode, 0)

    def test_fallback_reference_forms(self):
        for ref in ("file:///plugins/opencode-rate-limit-fallback-mapped", "file:///plugins/opencode-rate-limit-fallback-mapped/index.ts"):
            config = json.loads(json.dumps(GOOD)); config["plugins"][1] = ref
            self.assertEqual(self.run_adapter(config).returncode, 0)
        config = json.loads(json.dumps(GOOD)); config["plugins"][1] += "/other"
        result = self.run_adapter(config)
        self.assertEqual(result.returncode, 1); self.assertIn("V2_RUNTIME_CONFIG_INVALID:", result.stderr)

    def test_each_config_invariant_rejects_a_mutation(self):
        mutations = (lambda c: c["plugins"].pop(), lambda c: c["plugins"].append(c["plugins"][0]), lambda c: c["plugins"].__setitem__(1, "file:///bad"), lambda c: c["permission"].update(grep="allow"), lambda c: c["agent"]["gentle-orchestrator"]["permission"].update(grep="deny"), lambda c: c["mcp"].update(github_ro=[]), lambda c: c["tools"].update({"github_ro_*": True}))
        for mutate in mutations:
            config = json.loads(json.dumps(GOOD)); mutate(config); result = self.run_adapter(config)
            self.assertEqual(result.returncode, 1); self.assertEqual(result.stdout, ""); self.assertIn("V2_RUNTIME_CONFIG_INVALID:", result.stderr)

class VerifierSkipBehavior(unittest.TestCase):
    def test_env_initializes_skipped_messages_for_set_u_summary(self):
        source = (REPO / "verify/10-env.sh").read_text()
        self.assertIn("SKIPPED_MESSAGES=()", source,
                      "the summary expands SKIPPED_MESSAGES under set -u")

    def test_skip_helper_records_and_prints(self):
        source = (REPO / "verify/20-helpers.sh").read_text(); start = source.index("skip() {"); function = source[start:source.index("\n}", start)+3]
        script = function + '\nSKIPPED_MESSAGES=(); skip "sample"; printf "COUNT=%s MESSAGE=%s\\n" "${#SKIPPED_MESSAGES[@]}" "${SKIPPED_MESSAGES[0]}"\n'
        result = subprocess.run(["bash", "-c", script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0); self.assertIn("SKIPPED (V2: sample)", result.stdout); self.assertIn("COUNT=1 MESSAGE=sample", result.stdout)

    def test_extracted_section_9_v2_and_v1_controls(self):
        source = (REPO / "verify/59-section-8-9-config-runtime.sh").read_text(); start = source.index('      RUNTIME_CHECK_CONFIG="$RUNTIME_CONFIG_FILE"'); end = source.index("\n    fi", start); branch = source[start:end]
        v2 = 'OC_MAJOR=2; RUNTIME_CONFIG_FILE=config; TMP_DIR=/tmp; VERIFY_MODULE_DIR=verify; SYSTEMATIC_NODE_MODULES=; JS_RUNTIME=node; RUNTIME_AGENT_CHECKER=checker; SYSTEMATIC_CONFIG=x; ACTIVE_AGENTS=x; AGENT_LIST_OUT=x; DEBUG_AGENT_DIR=x; FALLBACK_POLICY_SOURCE=x; WORKSPACE=x; FAIL=0; FAIL_MESSAGES=(); SKIPPED_MESSAGES=(); python3() { return 0; }; node() { case "$1" in */check-q182-v2.cjs) echo "Q182_V2_INVOKED $2 $3 $4"; return "${Q182_STATUS:-0}";; */check-stage-review-v2.cjs) echo "STAGE_REVIEW_V2_INVOKED $2 $3 $4 $5"; return "${STAGE_REVIEW_STATUS:-0}";; */check-engram-v2.cjs) echo "ENGRAM_V2_INVOKED $2 $3 $4 $5"; return "${ENGRAM_STATUS:-0}";; *) echo CHECKER_INVOKED;; esac; }; sed() { :; }; fail() { FAIL=1; }; skip() { printf "   SKIPPED (V2: %s)\\n" "$*"; }; ' + branch.replace('if ! python3 "$VERIFY_MODULE_DIR/checkers/v2-runtime-config.py" "$RUNTIME_CONFIG_FILE" >"$RUNTIME_CHECK_CONFIG" 2>"$TMP_DIR/v2-runtime-config-notes"; then', 'if ! true; then').replace('sed \'s/^/   info: /\' "$TMP_DIR/v2-runtime-config-notes"', ':')
        result = subprocess.run(["bash", "-c", v2], capture_output=True, text=True, cwd=REPO)
        self.assertEqual(result.returncode, 0); self.assertEqual(result.stdout.count("SKIPPED (V2: SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN"), 1); self.assertNotIn("ok: runtime agent registration", result.stdout)
        self.assertNotIn("CHECKER_INVOKED", result.stdout)
        # Q182 U1b r1: the V2-safe entry runs on V2 with the runtime config and the fallback policy.
        self.assertIn("Q182_V2_INVOKED config x verify/checkers/check-runtime-agents.cjs", result.stdout)
        self.assertIn("STAGE_REVIEW_V2_INVOKED config x verify/checkers/check-runtime-agents.cjs x", result.stdout)
        self.assertIn("ENGRAM_V2_INVOKED config x verify/checkers/check-runtime-agents.cjs x", result.stdout)
        failing = subprocess.run(["bash", "-c", "Q182_STATUS=1; " + v2 + '; echo "FAIL=$FAIL"'], capture_output=True, text=True, cwd=REPO)
        self.assertIn("FAIL=1", failing.stdout, "positive control: a failing Q182 entry must call fail")
        failing_stage = subprocess.run(["bash", "-c", "STAGE_REVIEW_STATUS=1; " + v2 + '; echo "FAIL=$FAIL"'], capture_output=True, text=True, cwd=REPO)
        self.assertIn("FAIL=1", failing_stage.stdout, "positive control: a failing stage-review entry must call fail")
        failing_engram = subprocess.run(["bash", "-c", "ENGRAM_STATUS=1; " + v2 + '; echo "FAIL=$FAIL"'], capture_output=True, text=True, cwd=REPO)
        self.assertIn("FAIL=1", failing_engram.stdout, "positive control: a failing engram entry must call fail")
        self.assertIn("FAIL=0", subprocess.run(["bash", "-c", v2 + '; echo "FAIL=$FAIL"'], capture_output=True, text=True, cwd=REPO).stdout)
        v1 = 'OC_MAJOR=1; RUNTIME_CONFIG_FILE=config; TMP_DIR=/tmp; VERIFY_MODULE_DIR=verify; SYSTEMATIC_NODE_MODULES=; JS_RUNTIME=echo; RUNTIME_AGENT_CHECKER=CHECKER_INVOKED; SYSTEMATIC_CONFIG=x; ACTIVE_AGENTS=x; AGENT_LIST_OUT=x; DEBUG_AGENT_DIR=x; FALLBACK_POLICY_SOURCE=x; WORKSPACE=x; FAIL=0; FAIL_MESSAGES=(); SKIPPED_MESSAGES=(); fail() { FAIL=1; }; skip() { echo "SKIPPED (V2: $*)"; }; ' + branch
        result = subprocess.run(["bash", "-c", v1], capture_output=True, text=True, cwd=REPO)
        self.assertIn("CHECKER_INVOKED", result.stdout); self.assertNotIn("SKIPPED (V2:", result.stdout)

    def test_summary_failure_only_preserves_exact_v1_prune_message(self):
        result = self.run_summary('1', '()')
        self.assertEqual(result.returncode, 1)
        self.assertIn("   skipped: workflow health has failures; no cleanup approval issued", result.stdout)
        self.assertNotIn("required checks were skipped; no cleanup approval issued", result.stdout)
        self.assertNotIn("CACHE_PRUNE_APPROVED", result.stdout)

    def test_summary_failures_and_skips_report_failure_as_dominant_without_approval(self):
        result = self.run_summary('1', '("sample skip")')
        self.assertEqual(result.returncode, 1)
        self.assertIn("Failed checks (1):", result.stdout)
        self.assertIn("sample failure", result.stdout)
        self.assertIn("VERIFICATION_INCOMPLETE", result.stdout)
        self.assertIn("   skipped: workflow health has failures; no cleanup approval issued", result.stdout)
        self.assertNotIn("required checks were skipped; no cleanup approval issued", result.stdout)
        self.assertNotIn("All checks passed", result.stdout)
        self.assertNotIn("CACHE_PRUNE_APPROVED", result.stdout)

    def test_summary_skips_only_are_incomplete_without_approval(self):
        result = self.run_summary('0', '("sample skip")')
        self.assertEqual(result.returncode, 3)
        self.assertIn("   skipped: required checks were skipped; no cleanup approval issued", result.stdout)
        self.assertNotIn("workflow health has failures; no cleanup approval issued", result.stdout)
        self.assertIn("VERIFICATION_INCOMPLETE", result.stdout)
        self.assertNotIn("All checks passed", result.stdout)
        self.assertNotIn("CACHE_PRUNE_APPROVED", result.stdout)

    def test_summary_empty_run_keeps_exact_v1_success_banner(self):
        result = self.run_summary('0', '()')
        self.assertEqual(result.returncode, 0)
        self.assertIn("== All checks passed — workflow setup intact ==", result.stdout)

    def test_health_plugin_classifies_exit_three_as_incomplete(self):
        source = (REPO / "global-config/plugins/workflow-health-check.ts").read_text()
        start = source.index("  } catch (err) {")
        end = source.index("\n  }\n}", start) + 5
        catch_block = source[start:end]
        self.assertIn("if (e.code === 3)", catch_block)
        self.assertIn('state: "incomplete"', catch_block)
        self.assertIn("VERIFICATION_INCOMPLETE", catch_block)
        self.assertNotIn('state: "failed"', catch_block[:catch_block.index("const fallback")])
        self.assertIn("state: \"failed\"", catch_block[catch_block.index("const fallback"):])

    def run_summary(self, fail, skips):
        source = (REPO / "verify/62-section-11-summary.sh").read_text()
        script = (f'FAIL={fail}; FAIL_MESSAGES=(); [ "$FAIL" -eq 0 ] || FAIL_MESSAGES+=("sample failure"); '
                  f'AUTO_REPAIRED=0; SKIPPED_MESSAGES={skips}; C_BOLD_RED=; C_RESET=; '
                  'write_cache_prune_approval() { echo CACHE_PRUNE_APPROVED; return 0; }; ' + source)
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True)

class GithubResultClassification(unittest.TestCase):
    def test_github_probe_classification_stays_wired(self):
        source = (REPO / "verify/60-section-9a-9b-secure-service.sh").read_text()
        self.assertIn('2>"$TMP_DIR/github-ro-checker.stderr"', source)
        self.assertNotIn("2>&1", source[source.index("# --- 9b."):])

class ManifestHasNoBytecode(unittest.TestCase):
    def test_manifest_has_no_python_bytecode_row(self):
        source = (REPO / "verify-workflow.sh").read_text(); block = source[source.index("# BEGIN VERIFY_MODULES"):source.index("# END VERIFY_MODULES")]
        self.assertIn('"checkers/v2-runtime-config.py ', block); self.assertNotIn("__pycache__", block); self.assertNotIn(".pyc", block)

TEST_SHA = "a" * 64
WRONG_SHA = "b" * 64
ASTRA_MARKERS = ("SOL_MODEL = \"openai/gpt-6.2-sol\"", "ASTRA_MODEL = \"openai/gpt-6.2-astra\"", "ASTRA_SUFFIX = \"-astra\"",
                 "isImplementationRoute", "systematic-implementer", "bug-reproduction-validator")


def plugin_text(pin, probe):
    guard = "const GUARD = 'WORKFLOW_HEALTH_CHECK_PROBE'" if probe else "const GUARD = 'none'"
    return f'const VERIFY_SCRIPT_SHA256 = "{pin}";\n{guard}\n'


class SectionSixPluginMirrors(unittest.TestCase):
    """Section 57 on major 2 must leave the V1 tree untouched and read the V2 deployed health plugin."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.ws, self.v1, self.v2 = self.root / "workspace", self.root / "v1", self.root / "v2"
        self.home, self.shim, self.tmp = self.root / "home", self.root / "bin", self.root / "tmp"
        for path in (self.ws / "global-config/plugins/lib", self.v1 / "plugins/lib",
                     self.v2 / "plugins", self.home, self.shim, self.tmp):
            path.mkdir(parents=True, exist_ok=True)
        (self.ws / "global-config/plugins/astra-sol-upgrade.ts").write_text("\n".join(ASTRA_MARKERS) + "\n")
        (self.ws / "global-config/plugins/lib/helper.ts").write_text("helper\n")
        for name in ("sandbox-tools.ts", "routing-guard.ts", "reviewer-relay-transport.ts", "lib/broker-client.ts",
                     "lib/host-tool-approval.ts"):
            (self.v1 / "plugins" / name).write_text("plugin\n")
        for name in ("bun", "systemctl"):
            (self.shim / name).write_text("#!/bin/sh\nexit 0\n")
            (self.shim / name).chmod(0o755)

    def v1_files(self):
        """Path and bytes of every entry, so a V2 run that overwrites an existing V1 file is caught, not only one that adds a file."""
        return {str(p.relative_to(self.v1)): (p.read_bytes() if p.is_file() else None) for p in sorted(self.v1.rglob("*"))}

    def build(self, *, major, source_pin=TEST_SHA, source_probe=True, v1_pin=TEST_SHA, v1_probe=True,
              v2_pin=TEST_SHA, v2_probe=True):
        if source_pin is not None:
            (self.ws / "global-config/plugins/workflow-health-check.ts").write_text(plugin_text(source_pin, source_probe))
        (self.v1 / "plugins/workflow-health-check.ts").write_text(plugin_text(v1_pin, v1_probe))
        (self.v2 / "plugins/workflow-health-check.ts").write_text(plugin_text(v2_pin, v2_probe))
        self.before = self.v1_files()
        # V2 only: a nonexistent repo keeps the sandbox check off the real checkout. V1 gets an explicit empty value, which
        # 10-env.sh keeps empty for SANDBOX_INTEGRATION_REPO, so V1's source comparison stays off as on the baseline.
        sandbox_repo = shlex.quote(str(self.root / "no-sandbox-repo")) if major == 2 else "''"
        script = f"""set -u
export WORKFLOW_VERIFY_WORKSPACE={shlex.quote(str(self.ws))}
export WORKFLOW_VERIFY_OPENCODE_CONFIG_DIR={shlex.quote(str(self.v1))}
export WORKFLOW_VERIFY_V2_BASE_DIR={shlex.quote(str(self.root))}
export WORKFLOW_VERIFY_V2_CONFIG_ROOT={shlex.quote(str(self.v2))}
export WORKFLOW_VERIFY_SANDBOX_REPO={sandbox_repo}
export WORKFLOW_VERIFY_SECURE_RUNTIME_WITNESS={shlex.quote(str(self.root / "witness.json"))}
export HOME={shlex.quote(str(self.home))}
export TMPDIR={shlex.quote(str(self.tmp))}
source {shlex.quote(str(REPO / "verify/10-env.sh"))}
OC_MAJOR={major}
VERIFY_MODULE_DIR={shlex.quote(str(REPO / "verify"))}
CAN_RUNTIME_PROBE=1
TEST_SELF_SHA={TEST_SHA}
sha256_file() {{ printf '%s\\n' "$TEST_SELF_SHA"; }}
command_exists() {{ command -v "$1" >/dev/null 2>&1; }}
read_verify_script_pin() {{ sed -nE 's/.*VERIFY_SCRIPT_SHA256[^0-9a-f]*([0-9a-f]{{64}}).*/\\1/p' "$1" | head -1; }}
check_plugin_loads() {{ printf 'PLUGIN_LOADS_CALLED %s %s\\n' "$1" "${{2:-}}"; }}
fail() {{ FAIL=1; FAIL_MESSAGES+=("$*"); printf 'FAIL:%s\\n' "$*"; }}
repair_note() {{ AUTO_REPAIRED=1; printf 'REPAIR:%s\\n' "$*"; }}
skip() {{ SKIPPED_MESSAGES+=("$*"); printf '   SKIPPED (V2: %s)\\n' "$*"; }}
source {shlex.quote(str(REPO / "verify/57-section-6-plugin-mirrors.sh"))}
printf 'RESULT FAIL=%s SKIPS=%s\\n' "$FAIL" "${{#SKIPPED_MESSAGES[@]}}"
"""
        env = {k: v for k, v in os.environ.items() if not k.startswith("WORKFLOW_VERIFY_")}
        env.update(PATH=f"{self.shim}:{env.get('PATH', '')}")
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    def test_t3_v2_writes_nothing_into_the_v1_tree_and_does_not_fail_on_v1_state(self):
        # A stale V1 health copy: the V1 repair path would overwrite it with the source, so a leaked repair changes its bytes.
        result = self.build(major=2, v1_pin=WRONG_SHA)
        self.assertIn("RESULT FAIL=0 SKIPS=0", result.stdout)
        self.assertEqual(self.v1_files(), self.before, "a V2 run must not write into the V1 tree")
        self.assertNotIn("SKIPPED (V2:", result.stdout)
        for message in ("mirror repair skipped on V2", "V1 plugin-library and Astra mirrors are not written on V2",
                        "obsolete-tiering and auto-update-lock checks skipped on V2", "secure-runtime-generation check skipped on V2"):
            self.assertIn(message, result.stdout)

    def test_t3b_every_retained_guard_reads_the_v2_deployed_copy(self):
        result = self.build(major=2, v2_pin=WRONG_SHA, v1_pin=WRONG_SHA, v1_probe=False)
        self.assertIn("RESULT FAIL=1", result.stdout)
        self.assertIn("pins a different verifier digest", result.stdout)
        self.assertNotIn("lacks recursion guard", result.stdout)
        result = self.build(major=2, v2_probe=False, v1_pin=WRONG_SHA, v1_probe=True)
        self.assertIn("RESULT FAIL=1", result.stdout)
        self.assertIn("lacks recursion guard", result.stdout)
        self.assertNotIn("pins a different verifier digest", result.stdout)

    # test_t5_v1_missing_health_source is deleted with Q184 S1a: V1 is retired, so a `major=1` run now refuses before
    # module 57, and the V1 routing-library/Astra surface it exercised no longer runs. The V1 halves of the remaining
    # derivation cases assert that refusal in tests/test_verifier_v2_mode.py.


class SectionThreeRetiredCommandsOnV2(unittest.TestCase):
    """Section 55 must never call skip() for the retired SDD command scan: one skip makes the summary exit 3."""

    COMMENT = "gentle-ai v4 also retired"

    def run_block(self, major, with_retired_command):
        source = (REPO / "verify/55-section-3-skills.sh").read_text()
        head, sep, tail = source.partition(self.COMMENT)
        self.assertEqual(sep, self.COMMENT)
        block = "# " + sep + tail  # keep the comment marker: it must never run as a command
        scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        skills, commands, home, tmp = scratch / "skills", scratch / "commands", scratch / "home", scratch / "tmp"
        for path in (skills, commands, home, tmp):
            path.mkdir()
        if with_retired_command:
            (commands / "sdd-apply.md").write_text("retired\n")
        script = (f"set -u\nOC_MAJOR={major}\nSKILLS_DIR={shlex.quote(str(skills))}\n"
                  f"COMMANDS_DIR={shlex.quote(str(commands))}\n"
                  "ACTIVE_SKILLS=\nREQUIRED_SKILLS=()\nFAIL=0\nFAIL_MESSAGES=()\nSKIPPED_MESSAGES=()\n"
                  "AUTO_REPAIRED=0\nC_RED=\nC_RESET=\n"
                  'fail() { FAIL=1; FAIL_MESSAGES+=("$*"); printf "FAIL:%s\\n" "$*"; }\n'
                  'skip() { SKIPPED_MESSAGES+=("$*"); printf "   SKIPPED (V2: %s)\\n" "$*"; }\n'
                  'repair_note() { AUTO_REPAIRED=1; printf "   !! %s\\n" "$*"; }\n'
                  + block +
                  '\nprintf "RESULT FAIL=%s SKIPS=%s\\n" "$FAIL" "${#SKIPPED_MESSAGES[@]}"\n')
        env = {k: v for k, v in os.environ.items() if not k.startswith("WORKFLOW_VERIFY_")}
        env.update(HOME=str(home), TMPDIR=str(tmp))
        return subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)

    def test_the_skills_section_never_removes_a_link(self):
        section = (REPO / "verify/55-section-3-skills.sh").read_text()
        with tempfile.TemporaryDirectory() as tmp:
            skills, target = Path(tmp) / "skills", Path(tmp) / "node_modules/@fro.bot/systematic/skills/mine"
            skills.mkdir()
            target.mkdir(parents=True)
            (skills / "mine").symlink_to(target)
            script = ("set -u\nOC_MAJOR=2\nREQUIRED_SKILLS=()\nACTIVE_SKILLS=/nonexistent\n"
                      f"SKILLS_DIR={shlex.quote(str(skills))}\nfail() {{ :; }}\nskip() {{ :; }}\n" + section)
            result = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=60)
            self.assertTrue((skills / "mine").is_symlink(), result.stdout + result.stderr)
            self.assertIn("advisory: redundant Systematic skill symlink", result.stdout)

    def test_t3c_v2_retired_command_scan_is_a_single_info_line_never_a_skip(self):
        result = self.run_block(2, with_retired_command=True)
        self.assertNotIn("command not found", result.stderr)
        self.assertIn("RESULT FAIL=0 SKIPS=0", result.stdout)
        self.assertNotIn("SKIPPED (V2:", result.stdout)
        self.assertNotIn("RETIRED_SDD_COMMAND_PRESENT", result.stdout)
        self.assertNotIn("ok: no retired SDD commands present", result.stdout)
        self.assertEqual(result.stdout.count("info:"), 1)
        result = self.run_block(1, with_retired_command=True)
        self.assertNotIn("command not found", result.stderr)
        self.assertIn("RESULT FAIL=1 SKIPS=0", result.stdout)
        self.assertIn("RETIRED_SDD_COMMAND_PRESENT", result.stdout)


if __name__ == "__main__": unittest.main()
