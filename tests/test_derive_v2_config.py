"""scripts/derive-v2-config.py: derive the V2 config root from global-config/ (queue Q46, item "V2 config source").

The V1 config stays the single source of truth. The V2 root differs only where V2 requires it: the plugin list (V2 key
`plugins`; `~x.y.z` patch ranges for registry packages; the rate-limit fork as a DIRECTORY entry because V2 does not load
a single-file path; the auto-update fork and V1-only packages dropped) and the files V2 does not use are left out.
Permissions are NOT rewritten (the V1 policy denies the sandbox and host tools globally and grants them per agent; the
V2 fragment would weaken that), but the V2 rule "a tool with no rule is silently allowed" is enforced as a check.
"""
import contextlib
import fnmatch
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "derive-v2-config.py"
SANDBOX = Path.home() / "agent-sandbox-integration"
CHECKER = REPO / "verify" / "checkers" / "v2-config-check.py"


def empty_tool_table(lib):
    """A sandbox tool table with no tools: derive refuses a checkout without a table."""
    lib.mkdir(parents=True)
    (lib / "tool-specs-x.ts").write_text("")


def load() -> Any:
    """Import the script under test from its path. A missing spec or loader is an environment failure, not a result."""
    spec = importlib.util.spec_from_file_location("derive_v2", SCRIPT)
    assert spec is not None, f"no import spec for {SCRIPT}"
    mod = importlib.util.module_from_spec(spec)
    sys.modules["derive_v2"] = mod
    assert spec.loader is not None, f"no loader for {SCRIPT}"
    spec.loader.exec_module(mod)
    return mod


def match(pattern: str, text: str, flags: int = 0) -> "re.Match[str]":
    """`re.search` that raises instead of returning None, so a pinned source anchor in a test cannot silently pass."""
    found = re.search(pattern, text, flags)
    if found is None:
        raise AssertionError(f"pattern {pattern!r} not found in the pinned source")
    return found


class TypedHelpers(unittest.TestCase):
    """The load/match helpers keep a moved source anchor from failing as an unrelated AttributeError."""

    def test_load_returns_the_script_module(self):
        module = load()
        self.assertTrue(callable(module.main))
        self.assertTrue(hasattr(module, "DeriveError"))

    def test_match_returns_a_match_and_raises_on_a_missing_anchor(self):
        self.assertEqual(match(r"const A = \"(x)\"", 'const A = "x"').group(1), "x")
        with self.assertRaises(AssertionError) as caught:
            match(r"const MISSING = \"(x)\"", 'const A = "x"')
        self.assertIn("MISSING", str(caught.exception))


# Q116: derive deliberately copies the gentle-ai-owned skills the repo does not carry.
# These two skill-copy notes are the only lines allowed to mention the live V1 root
# (docs/TODO.md:2576 DEPLOYED, :2584); any prompt or {file:...} copy is still a regression.
Q116_COPIED_SKILLS = ("work-unit-commits", "chained-pr")
COPIED_FROM_LIVE_ROOT = "copied from the live V1 root"
Q116_COPIED_NOTE_RE = re.compile(
    r"note: skill (?:%s): %s" % ("|".join(Q116_COPIED_SKILLS), COPIED_FROM_LIVE_ROOT)
)


def run_cli(m, src, sandbox, *argv):
    """Drive the script through main() with both streams captured; the caller patches the module globals first."""
    buff = io.StringIO()
    try:
        with contextlib.redirect_stdout(buff), contextlib.redirect_stderr(buff):
            return m.main(["--source", str(src), "--sandbox-repo", str(sandbox), *argv]), buff.getvalue()
    except SystemExit as exit:  # argparse rejects an unknown flag this way; keep it a return code, not an exception
        return (exit.code if isinstance(exit.code, int) else 2), buff.getvalue()


def copied_note_offences(stdout):
    """Every stdout line that copies from the live V1 root without being a Q116 skill-copy note."""
    return [
        line for line in stdout.splitlines()
        if COPIED_FROM_LIVE_ROOT in line and not Q116_COPIED_NOTE_RE.search(line)
    ]


FORK_FILE = "file:///home/james/.config/opencode/plugins/opencode-rate-limit-fallback-mapped/index.ts"
AUTO = "file:///home/james/.local/share/opencode-plugin-auto-update-local/dist/index.js"


class PluginList(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.fork = Path(tempfile.mkdtemp()) / "opencode-rate-limit-fallback-mapped"
        self.fork.mkdir()
        (self.fork / "package.json").write_text(json.dumps({"name": "x", "exports": "./index.ts"}))

    def derive(self, plugins):
        return self.m.derive_plugins(plugins, fork_dir=self.fork)

    def test_registry_pins_stay_exact(self):
        out, _ = self.derive(["@fro.bot/systematic@3.27.2", "@cortexkit/opencode-magic-context@0.49.29", "plain-pkg@1.2.3"])
        self.assertEqual(out, ["@fro.bot/systematic@3.27.2", "@cortexkit/opencode-magic-context@0.49.29", "plain-pkg@1.2.3"])

    def test_the_fork_becomes_a_directory_entry(self):
        out, _ = self.derive([FORK_FILE])
        self.assertEqual(out, [f"file://{self.fork}"])

    def test_the_fork_directory_must_declare_exports(self):
        (self.fork / "package.json").write_text(json.dumps({"name": "x", "main": "index.ts"}))
        with self.assertRaisesRegex(self.m.DeriveError, "exports"):
            self.derive([FORK_FILE])

    def test_auto_update_and_v1_only_packages_are_dropped_and_reported(self):
        out, notes = self.derive([AUTO, "opencode-usage-total@0.3.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(out, ["@fro.bot/systematic@3.27.2"])
        self.assertEqual(len(notes), 2)

    def test_an_unknown_local_path_or_unversioned_spec_needs_a_decision(self):
        for spec in ("file:///somewhere/else.js", "unpinned-package", "pkg@^1.0.0", "pkg@latest"):
            with self.assertRaises(self.m.DeriveError, msg=spec):
                self.derive([spec])

    def test_order_is_preserved(self):
        out, _ = self.derive(["b@1.0.0", "a@2.0.0"])
        self.assertEqual(out, ["b@1.0.0", "a@2.0.0"])


class Checks(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.sandbox = Path(tempfile.mkdtemp())
        lib = self.sandbox / "opencode/plugins/lib"
        lib.mkdir(parents=True)
        (lib / "tool-specs-x.ts").write_text(
            "export const x = {\n  tool_plain: defineTool({\n    execute: async () => 'x',\n  }),\n"
            "  tool_asks: defineTool({\n    execute: async (a, ctx) => { await ctx.ask({}); },\n  }),\n};\n"
        )

    def test_scan_finds_tools_and_which_ask(self):
        self.assertEqual(self.m.scan_tools(self.sandbox), {"tool_plain": False, "tool_asks": True})

    def test_every_tool_needs_an_explicit_rule(self):
        with self.assertRaisesRegex(self.m.DeriveError, "tool_asks"):
            self.m.check_rules({"permission": {"tool_plain": "deny"}, "agent": {}}, {"tool_plain": False, "tool_asks": True})

    def test_an_agent_override_that_allows_an_approval_tool_is_reported_not_fatal(self):
        config = {"permission": {"tool_plain": "deny", "tool_asks": "deny"}, "agent": {"worker": {"permission": {"tool_asks": "allow"}}}}
        warnings = self.m.check_rules(config, {"tool_plain": False, "tool_asks": True})
        self.assertEqual(len(warnings), 1)
        self.assertIn("worker", warnings[0])
        self.assertIn("tool_asks", warnings[0])

    def test_an_intended_allow_is_not_reported_but_any_other_still_is(self):
        config = {"permission": {"tool_plain": "deny", "tool_asks": "deny"},
                  "agent": {"orch": {"permission": {"tool_asks": "allow"}}, "worker": {"permission": {"tool_asks": "allow"}}}}
        warnings = self.m.check_rules(config, {"tool_plain": False, "tool_asks": True}, intended={("orch", "tool_asks")})
        self.assertEqual(len(warnings), 1)
        self.assertIn("worker", warnings[0])

    def test_only_the_owner_decided_approval_allows_are_intended(self):
        # Q135 (2026-11-10) and the five captures (2026-11-17). Owner 2026-11-22 (Q173 S3): host_review_start is "ask".
        self.assertEqual({agent for agent, _ in self.m.INTENDED_APPROVAL_ALLOWS}, {"gentle-orchestrator"})
        self.assertEqual({tool for _, tool in self.m.INTENDED_APPROVAL_ALLOWS}, {
            "host_review_acknowledge_approved", "host_review_capture_result", "host_review_capture_refuter",
            "host_review_capture_validation", "host_review_capture_correction_plan", "host_review_capture_unachievable"})

    def test_an_orchestrator_review_start_allow_now_warns(self):
        config = {"permission": {"host_review_start": "deny"},
                  "agent": {"gentle-orchestrator": {"permission": {"host_review_start": "allow"}}}}
        warnings = self.m.check_rules(config, {"host_review_start": True})
        self.assertEqual(len(warnings), 1)
        self.assertIn("gentle-orchestrator", warnings[0])

    def test_ask_or_deny_for_approval_tools_gives_no_warning(self):
        config = {"permission": {"tool_plain": "deny", "tool_asks": "deny"}, "agent": {"a": {"permission": {"tool_asks": "ask"}}}}
        self.assertEqual(self.m.check_rules(config, {"tool_plain": False, "tool_asks": True}), [])

    def test_a_later_wildcard_allow_over_an_ask_is_reported(self):
        # V2 takes the last matching rule, so the exact key alone does not decide.
        config = {"permission": {"tool_asks": "deny"}, "agent": {"worker": {"permission": {"tool_asks": "ask", "tool_*": "allow"}}}}
        self.assertEqual(len(self.m.check_rules(config, {"tool_asks": True})), 1)
        config["agent"]["worker"]["permission"] = {"tool_*": "allow", "tool_asks": "ask"}
        self.assertEqual(self.m.check_rules(config, {"tool_asks": True}), [])

    def test_a_global_wildcard_after_the_exact_rule_is_reported(self):
        config = {"permission": {"tool_asks": "ask", "*": "allow"}, "agent": {"worker": {}}}
        self.assertEqual(len(self.m.check_rules(config, {"tool_asks": True})), 1)

    def test_v1_root_paths_in_mcp_commands_are_reported(self):
        config = {"mcp": {"vision": {"type": "local", "command": ["python3", str(Path.home() / ".config/opencode/mcp/v/server.py")]}}}
        self.assertEqual(len(self.m.check_v1_paths(config)), 1)
        self.assertEqual(self.m.check_v1_paths({"mcp": {"ok": {"type": "remote", "url": "https://x"}}}), [])


@unittest.skipUnless(SANDBOX.exists(), "needs the agent-sandbox-integration checkout for the tool table")
class RealConfig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = Path(tempfile.mkdtemp()) / "root"
        cls.run1 = subprocess.run([sys.executable, str(SCRIPT), "--source", str(REPO / "global-config"), "--sandbox-repo", str(SANDBOX), "--out", str(cls.out)],
                                  capture_output=True, text=True)
        cls.src = json.loads((REPO / "global-config/opencode.json").read_text())

    def test_it_succeeds_on_the_real_config(self):
        self.assertEqual(self.run1.returncode, 0, self.run1.stdout + self.run1.stderr)

    def test_everything_except_the_plugin_list_is_carried_over_unchanged(self):
        derive = load()
        mirrored = derive.ACCESS_MIRRORS
        got = json.loads((self.out / "opencode.json").read_text())
        expected = json.loads(json.dumps(self.src))
        derive.apply_v2_grep_policy(expected)  # intended difference: V2's grep policy (global deny, orchestrator allow)
        derive.apply_v2_reviewer_read_denies(expected)  # reviewer-root denies appended last on read and path keys
        derive.apply_v2_secret_read_policy(expected)  # secret-file denies re-applied after agent-level read allows
        derive.add_v2_astra_aliases(expected)  # the Astra aliases of config-defined agents
        derive.drop_v2_unsupported(expected)  # and keys V2 reports as unsupported and ignores
        for key, value in expected.items():
            if key == "plugin":
                continue
            if key == "mcp":  # only the vision bridge moves; the rest are carried over, plus V2's codemode=false on every server
                for name, server in value.items():
                    if name != "vision-bridge":
                        self.assertEqual(got["mcp"][name], {**server, "codemode": False}, name)
                    self.assertIs(got["mcp"][name]["codemode"], False, name)
                self.assertEqual(set(got["mcp"]), set(value))
                continue
            if key == "agent":  # carried over, plus the one plugin-owned agent whose sandbox access is mirrored in (V2 only)
                self.assertEqual({k: v for k, v in got["agent"].items() if k not in mirrored}, value)
                self.assertEqual(set(got["agent"]) - set(value), set(mirrored))
                continue
            self.assertEqual(got[key], value, key)
        self.assertNotIn("plugin", got)
        # What the run must have removed, asserted on the derived file itself and not through the function under test.
        self.assertEqual(got["permission"]["grep"], "deny")  # asserted on the derived file, not through the function under test
        self.assertEqual(got["agent"]["gentle-orchestrator"]["permission"]["grep"], "allow")
        self.assertEqual(got["agent"]["stage-review"]["permission"]["grep"], "allow")
        self.assertTrue(all(a.get("permission", {}).get("grep") in (None, "deny") for n, a in got["agent"].items() if n not in ("gentle-orchestrator", "stage-review")))
        self.assertNotIn("subagent_depth", got)
        self.assertEqual(got["experimental"]["subagent_depth"], self.src.get("experimental", {}).get("subagent_depth", self.src.get("subagent_depth")))
        self.assertNotIn("prune", got.get("compaction", {}))
        for provider in got.get("provider", {}).values():
            for model in (provider.get("models") or {}).values():
                for flag in ("temperature", "reasoning", "attachment"):
                    self.assertNotIn(flag, model)
        self.assertTrue(all(agent.get("variant") != "" for agent in got["agent"].values()))
        aliases = [n for n in got["agent"] if n.endswith("-astra")]
        self.assertEqual(aliases, ["frontend-dev-premium-astra"])  # Q182 U6: only frontend-dev-premium remains on Sol as a non-implementation subagent
        # The literal 48 double-counted the Astra aliases; the source agent count is the baseline.
        self.assertEqual(len(got["agent"]), len(self.src["agent"]) + len(mirrored) + len(aliases))
        # Secret files and the reviewer root are unreadable for every agent, asserted on the derived file.
        denies = {p for p, e in self.src["permission"]["read"].items() if e == "deny"} | set(derive.REVIEWER_DENY_PATTERNS)
        self.assertTrue(any(p.startswith("~/") for p in derive.REVIEWER_DENY_PATTERNS))
        self.assertTrue(any(p.startswith("/") for p in derive.REVIEWER_DENY_PATTERNS))
        for name, agent in got["agent"].items():
            read = (agent.get("permission") or {}).get("read")
            self.assertNotEqual(read, "allow", name)
            if isinstance(read, dict):
                self.assertTrue(all(read.get(p) == "deny" for p in denies), name)
                self.assertEqual(set(list(read)[-len(denies):]), denies, name)  # and they come last
        mirrored = got["agent"]["systematic-implementer"]
        reference = got["agent"]["gentle-ai-worker"]
        self.assertEqual(mirrored["permission"]["sandbox_bash"], "allow")
        self.assertEqual({k: v for k, v in mirrored["permission"].items() if k != "task"}, {k: v for k, v in reference["permission"].items() if k.startswith(("sandbox_", "host_"))})
        # Q182: the mirror also carries explicit denies for the guarded writers.
        self.assertEqual(mirrored["permission"]["task"], {**{w: "deny" for w in derive.GUARDED_WRITERS}, "stage-review": "deny"})

    def test_the_plugin_list_is_v2_shaped(self):
        plugins = json.loads((self.out / "opencode.json").read_text())["plugins"]
        self.assertTrue(all("auto-update" not in p and "usage-total" not in p for p in plugins))
        self.assertTrue(any(p.startswith("@fro.bot/systematic@") for p in plugins))
        self.assertTrue(any(p.endswith("opencode-rate-limit-fallback-mapped") for p in plugins))
        self.assertFalse([p for p in plugins if "@~" in p], "no derived plugin may carry a range")

    def test_the_root_has_the_files_v2_reads_and_not_the_ones_it_ignores(self):
        names = {p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()}
        for needed in ("opencode.json", "cli.json", "AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json",
                       "plugins/workflow-health-check.ts", "plugins/astra-sol-upgrade.ts"):
            self.assertIn(needed, names)
        self.assertNotIn("tui.json", names)

    def test_every_file_reference_in_the_config_resolves_inside_the_root(self):
        text = (self.out / "opencode.json").read_text()
        refs = re.findall(r"\{file:(\./[^}]+)\}", text)
        self.assertGreater(len(refs), 0)
        for ref in refs:
            self.assertTrue((self.out / ref).is_file(), ref)

    def test_it_is_deterministic(self):
        again = Path(tempfile.mkdtemp()) / "root"
        subprocess.run([sys.executable, str(SCRIPT), "--source", str(REPO / "global-config"), "--sandbox-repo", str(SANDBOX), "--out", str(again)], check=True, capture_output=True)
        for p in self.out.rglob("*"):
            if p.is_file():
                self.assertEqual(p.read_bytes(), (again / p.relative_to(self.out)).read_bytes(), p.name)

    def test_the_report_lists_what_was_dropped_and_what_needs_attention(self):
        self.assertIn("usage-total", self.run1.stdout)
        self.assertIn("auto-update", self.run1.stdout)

    def test_no_prompt_is_taken_from_the_live_root_any_more(self):
        # Q116 allows exactly the two gentle-ai skill-copy notes (docs/TODO.md:2576 DEPLOYED,
        # :2584); everything else that copies from the live V1 root - any prompt or
        # {file:...} reference in particular - is still a regression.
        self.assertEqual(copied_note_offences(self.run1.stdout), [])

    def test_the_vision_bridge_runs_from_the_v2_root_with_its_own_credential_and_log_paths(self):
        bridge = json.loads((self.out / "opencode.json").read_text())["mcp"]["vision-bridge"]
        root = "/home/james/.local/share/opencode-v2/config/opencode"
        self.assertEqual(bridge["command"], ["python3", f"{root}/mcp/vision-bridge/server.py"])
        env = bridge["environment"]
        self.assertNotIn("VISION_BRIDGE_AUTH_FILE", env)  # the bridge has no direct OpenAI leg and so no login file
        self.assertNotIn("VISION_BRIDGE_AUTH_DB", env)
        self.assertTrue(env["VISION_BRIDGE_LEG_LOG"].startswith("/home/james/.local/share/opencode-v2/data/"))
        self.assertTrue((self.out / "mcp/vision-bridge/server.py").is_file())
        self.assertNotIn("under /home/james/.config/opencode", self.run1.stdout)
        # the V1 credential store is not referenced anywhere in the derived config
        self.assertNotIn(".local/share/opencode/auth.json", json.dumps(bridge))


class CopiedNoteAllowlist(unittest.TestCase):
    """Q116: the copied-note allowlist is proven non-vacuous by planted rejections."""

    def test_the_two_gentle_ai_skill_notes_are_allowed(self):
        for name in Q116_COPIED_SKILLS:
            line = ("[derive-v2] note: skill %s: copied from the live V1 root (/v1); "
                    "gentle-ai owns it and the repo does not carry it") % name
            self.assertEqual(copied_note_offences(line), [], name)

    def test_a_third_skill_note_is_rejected(self):
        line = ("[derive-v2] note: skill third-skill: copied from the live V1 root (/v1); "
                "gentle-ai owns it")
        self.assertEqual(copied_note_offences(line), [line])

    def test_a_copied_file_reference_is_rejected(self):
        line = ("{file:./prompts/gentle-orchestrator/base.md} is not in global-config/; "
                "copied from the live V1 root (add it to global-config/ to keep it in the repo)")
        self.assertEqual(copied_note_offences(line), [line])

    def test_output_without_a_copied_note_is_ignored(self):
        self.assertEqual(copied_note_offences("[derive-v2] note: usage-total dropped"), [])


class EmptyFileReference(unittest.TestCase):
    """Q90-D1: V2 gives an empty prompt with no warning for an unusable include."""

    def test_an_empty_include_is_refused_and_a_non_empty_one_passes(self):
        derive = load()
        source = Path(tempfile.mkdtemp())
        (source / "prompts").mkdir()
        target = source / "prompts/p.md"
        config = '{"prompt": "{file:./prompts/p.md}"}'
        for content in ("", "\n \n"):
            target.write_text(content)
            with self.assertRaisesRegex(derive.DeriveError, "is empty"):
                derive.resolve_file_refs(config, source, source)
        target.write_text("text\n")
        self.assertEqual(derive.resolve_file_refs(config, source, source), [])


class McpPaths(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.src = Path(tempfile.mkdtemp())
        (self.src / "mcp/tool").mkdir(parents=True)
        (self.src / "mcp/tool/server.py").write_text("x")
        self.v1 = str(Path.home() / ".config/opencode")
        self.root = Path("/r/config/opencode")

    def test_a_command_under_the_v1_root_that_the_repo_holds_is_rewritten_into_the_v2_root(self):
        config = {"mcp": {"t": {"type": "local", "command": ["python3", f"{self.v1}/mcp/tool/server.py"]}}}
        notes = self.m.rewrite_mcp(config, self.src, self.root, {"t": {"A": "{data}/a"}})
        self.assertEqual(config["mcp"]["t"]["command"], ["python3", "/r/config/opencode/mcp/tool/server.py"])
        self.assertEqual(config["mcp"]["t"]["environment"], {"A": "/r/data/a"})
        self.assertEqual(len(notes), 1)

    def test_a_command_the_repo_does_not_hold_is_left_alone_and_reported(self):
        config = {"mcp": {"t": {"type": "local", "command": ["python3", f"{self.v1}/mcp/other/server.py"]}}}
        warnings = self.m.check_v1_paths(config)
        self.m.rewrite_mcp(config, self.src, self.root, {})
        self.assertEqual(config["mcp"]["t"]["command"][1], f"{self.v1}/mcp/other/server.py")
        self.assertEqual(len(warnings), 1)

    def test_remote_servers_and_existing_environment_are_untouched_or_merged(self):
        config = {"mcp": {"r": {"type": "remote", "url": "https://x"},
                          "t": {"type": "local", "command": ["python3", f"{self.v1}/mcp/tool/server.py"], "environment": {"KEEP": "1"}}}}
        self.m.rewrite_mcp(config, self.src, self.root, {"t": {"A": "{data}/a"}})
        self.assertEqual(config["mcp"]["r"], {"type": "remote", "url": "https://x"})
        self.assertEqual(config["mcp"]["t"]["environment"], {"KEEP": "1", "A": "/r/data/a"})


class McpCodeMode(unittest.TestCase):
    def setUp(self):
        self.m = load()

    def test_every_server_is_exposed_directly_and_reported(self):
        config = {"mcp": {"a": {"type": "remote", "url": "https://x"}, "b": {"type": "local", "command": ["c"]}}}
        notes = self.m.expose_mcp_directly(config)
        self.assertEqual([config["mcp"]["a"]["codemode"], config["mcp"]["b"]["codemode"]], [False, False])
        self.assertEqual(len(notes), 1)
        self.assertIn("a, b", notes[0])

    def test_an_explicit_choice_in_the_source_is_kept(self):
        config = {"mcp": {"a": {"type": "remote", "url": "https://x", "codemode": True}}}
        self.assertEqual(self.m.expose_mcp_directly(config), [])
        self.assertIs(config["mcp"]["a"]["codemode"], True)

    def test_no_servers_is_a_no_op(self):
        self.assertEqual(self.m.expose_mcp_directly({}), [])


class AccessMirror(unittest.TestCase):
    GUARD = {"gentle-ai-worker": "deny", "frontend-apply": "deny", "frontend-apply-local": "deny", "stage-review": "deny"}

    def setUp(self):
        self.m = load()
        self.config = {"agent": {"ref": {"permission": {"sandbox_bash": "allow", "sandbox_apply": "ask", "edit": "deny"}, "tools": {"sandbox_bash": True, "grep": False}}}}

    def test_only_sandbox_and_host_rules_are_copied(self):
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        self.assertEqual(self.config["agent"]["target"], {"permission": {"sandbox_bash": "allow", "sandbox_apply": "ask", "task": dict(self.GUARD)}, "tools": {"sandbox_bash": True}})
        self.assertEqual(len(notes), 1)

    def test_existing_target_settings_are_kept_and_mirrored_rules_win(self):
        self.config["agent"]["target"] = {"permission": {"sandbox_bash": "deny", "edit": "deny"}, "model": "m"}
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        self.assertEqual(self.config["agent"]["target"]["permission"], {"sandbox_bash": "allow", "edit": "deny", "sandbox_apply": "ask", "task": dict(self.GUARD)})
        self.assertEqual(self.config["agent"]["target"]["model"], "m")

    def test_every_guarded_writer_gets_an_explicit_task_deny(self):
        self.assertEqual(self.m.GUARDED_WRITERS, ("gentle-ai-worker", "frontend-apply", "frontend-apply-local"))
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        for writer in self.m.GUARDED_WRITERS:
            self.assertEqual(task[writer], "deny")
        self.assertNotIn("*", task)
        # Positive control: an existing wildcard would be visible to this probe.
        control = {"agent": {"ref": {}, "target": {"permission": {"task": {"*": "ask"}}}}}
        self.m.mirror_agent_access(control, {"target": "ref"})
        self.assertEqual(control["agent"]["target"]["permission"]["task"]["*"], "ask")

    def test_every_mirror_task_denies_stage_review_after_wildcards(self):
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(task.get("stage-review"), "deny")
        self.assertGreater(list(task).index("stage-review"), list(task).index("gentle-ai-worker"))
        if "*" in task:
            self.assertGreater(list(task).index("stage-review"), list(task).index("*"))
        # Positive control: a task map that grants stage-review is visible to this probe.
        control = {"agent": {"ref": {}, "target": {"permission": {"task": {"stage-review": "allow"}}}}}
        self.m.mirror_agent_access(control, {"target": "ref"})
        self.assertEqual(control["agent"]["target"]["permission"]["task"]["stage-review"], "deny")

    def test_an_existing_writer_allow_is_rewritten_after_wildcards(self):
        self.config["agent"]["target"] = {"permission": {"task": {"*": "ask", "frontend-apply": "allow"}}}
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(task["frontend-apply"], "deny")
        self.assertLess(list(task).index("*"), list(task).index("frontend-apply"))
        self.assertTrue(any("allow" in note and "frontend-apply" in note for note in notes))

    def test_a_scalar_deny_task_keeps_a_wildcard_deny_before_the_writer_denies(self):
        self.config["agent"]["target"] = {"permission": {"task": "deny"}}
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(list(task), ["*", *self.m.GUARDED_WRITERS, "stage-review"])
        self.assertEqual(task, {"*": "deny", **dict(self.GUARD)})

    def test_a_scalar_ask_task_keeps_a_wildcard_ask_before_the_writer_denies(self):
        self.config["agent"]["target"] = {"permission": {"task": "ask"}}
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(list(task), ["*", *self.m.GUARDED_WRITERS, "stage-review"])
        self.assertEqual(task, {"*": "ask", **dict(self.GUARD)})

    def test_a_non_string_scalar_task_is_noted_and_becomes_a_wildcard_deny(self):
        self.config["agent"]["target"] = {"permission": {"task": 7}}
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(list(task), ["*", *self.m.GUARDED_WRITERS, "stage-review"])
        self.assertEqual(task, {"*": "deny", **dict(self.GUARD)})
        self.assertTrue(any("scalar task" in n and "target" in n and "deny" in n for n in notes), notes)

    def test_an_explicit_null_task_becomes_a_wildcard_deny_with_a_note(self):
        self.config["agent"]["target"] = {"permission": {"task": None}}
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(list(task), ["*", *self.m.GUARDED_WRITERS, "stage-review"])
        self.assertEqual(task, {"*": "deny", **dict(self.GUARD)})
        self.assertTrue(any("scalar task" in n and "target" in n and "deny" in n for n in notes), notes)

    def test_a_missing_task_key_gets_the_writer_and_stage_review_denies_and_no_scalar_note(self):
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        task = self.config["agent"]["target"]["permission"]["task"]
        self.assertEqual(task, dict(self.GUARD))
        self.assertNotIn("*", task)
        self.assertFalse(any("scalar task" in n for n in notes), notes)

    def test_a_missing_reference_agent_is_skipped_and_reported(self):
        config = {"agent": {}}
        notes = self.m.mirror_agent_access(config, {"target": "ref"})
        self.assertEqual(config["agent"], {})
        self.assertIn("skipped", notes[0])

    def test_every_overlay_agent_that_allows_sandbox_mutation_is_mirrored(self):
        # An overlay allow alone loses to the category denies on V2, so each such agent needs the mirror. This catches a new one.
        text = re.sub(r"^\s*//.*$", "", (REPO / "global-config" / "systematic.jsonc").read_text(), flags=re.M)
        agents = json.loads(text)["agents"]
        mutating = {n for n, a in agents.items() if (a.get("permission") or {}).get("sandbox_bash") == "allow"}
        self.assertEqual(mutating, set(self.m.ACCESS_MIRRORS))

    def test_the_real_mapping_points_at_an_agent_in_the_real_config(self):
        real = json.loads((REPO / "global-config" / "opencode.json").read_text())
        for reference in self.m.ACCESS_MIRRORS.values():
            self.assertIn(reference, real["agent"])


class V2SecretReadPolicy(unittest.TestCase):
    """`.env`, keys and credentials stay unreadable for every agent: V2 uses the last matching rule, so an agent-level
    `read: allow` that comes after the global denies used to win."""

    GLOBAL = {"*": "allow", "**/.env": "deny", "*.env": "deny", "**/*.key": "deny", "**/.env.example": "allow"}

    def setUp(self):
        self.m = load()

    def config(self, **agents):
        return {"permission": {"read": dict(self.GLOBAL)}, "agent": agents}

    def test_an_agent_with_read_allow_gets_the_global_map_with_the_denies_last(self):
        config = self.config(a={"permission": {"read": "allow"}})
        notes = self.m.apply_v2_secret_read_policy(config)
        read = config["agent"]["a"]["permission"]["read"]
        self.assertEqual(read["**/.env"], "deny")
        self.assertEqual(read["*"], "allow")
        self.assertEqual(list(read)[-3:], ["**/.env", "*.env", "**/*.key"])
        self.assertIn("1 agent(s): 'a'", notes[0])

    def test_an_agent_read_map_keeps_its_entries_and_a_conflicting_allow_becomes_deny(self):
        config = self.config(a={"permission": {"read": {"docs/**": "allow", "**/.env": "allow", "*": "allow"}}})
        self.m.apply_v2_secret_read_policy(config)
        read = config["agent"]["a"]["permission"]["read"]
        self.assertEqual(read["docs/**"], "allow")
        self.assertEqual(read["**/.env"], "deny")
        self.assertEqual(list(read)[-3:], ["**/.env", "*.env", "**/*.key"])  # after the wildcard allow

    def test_agents_without_a_read_rule_or_with_read_deny_are_untouched_and_the_run_is_idempotent(self):
        config = self.config(a={"permission": {"edit": "deny"}}, b={"permission": {"read": "deny"}}, c={"mode": "subagent"}, d={"permission": {"read": "allow"}})
        self.m.apply_v2_secret_read_policy(config)
        self.assertEqual(config["agent"]["a"], {"permission": {"edit": "deny"}})
        self.assertEqual(config["agent"]["b"]["permission"]["read"], "deny")
        before = json.loads(json.dumps(config))
        self.assertEqual(self.m.apply_v2_secret_read_policy(config), [])
        self.assertEqual(config, before)

    def test_a_config_without_a_global_read_map_is_left_alone(self):
        config = {"permission": {"read": "allow"}, "agent": {"a": {"permission": {"read": "allow"}}}}
        self.assertEqual(self.m.apply_v2_secret_read_policy(config), [])
        self.assertEqual(config["agent"]["a"]["permission"]["read"], "allow")

    # --- S2w B2b: the other file-access tools carry the same secret denies as `read` (grep stays the R1 exception) ---
    OTHERS = ("glob", "list", "aft_zoom", "aft_outline", "ast_grep_search", "codegraph_codegraph_explore", "external_directory")
    SECRET = ["**/.env", "*.env", "**/*.key"]  # GLOBAL's deny entries, in order

    def tools_config(self):
        permission = {"read": dict(self.GLOBAL), "grep": "ask", "glob": "allow", "aft_zoom": {"src/**": "allow", "**/.env": "allow"},
                      "aft_outline": "ask", "ast_grep_search": "deny", "codegraph_codegraph_explore": "allow"}  # `list`, external_directory absent
        agents = {"a": {"permission": {"glob": "allow", "aft_zoom": "ask", "grep": "allow", "ast_grep_search": "deny"}}, "b": {"permission": {"bash": "deny"}}}
        return {"permission": permission, "agent": agents}

    def test_every_other_file_tool_gets_the_secret_denies_last_globally_and_per_agent(self):
        config = self.tools_config()
        notes = self.m.apply_v2_secret_read_policy(config)
        permission = config["permission"]
        for key in ("glob", "aft_outline", "codegraph_codegraph_explore"):
            self.assertEqual(list(permission[key])[-3:], self.SECRET, key)
        self.assertEqual(permission["glob"]["*"], "allow")  # a scalar keeps its stated effect, widened to a wildcard map
        self.assertEqual(permission["aft_outline"]["*"], "ask")
        self.assertEqual(permission["aft_zoom"], {"src/**": "allow", **{p: "deny" for p in self.SECRET}})  # a conflicting allow became deny
        for key in ("list", "external_directory"):  # absent: deny-only, never an invented wildcard allow
            self.assertEqual(permission[key], {p: "deny" for p in self.SECRET}, key)
        self.assertEqual(permission["ast_grep_search"], "deny")  # already denied outright
        self.assertEqual(list(config["agent"]["a"]["permission"]["glob"])[-3:], self.SECRET)
        self.assertEqual(config["agent"]["a"]["permission"]["aft_zoom"]["*"], "ask")
        self.assertEqual(config["agent"]["a"]["permission"]["ast_grep_search"], "deny")
        self.assertEqual(config["agent"]["b"], {"permission": {"bash": "deny"}})  # no rule of its own: inherits the global map
        self.assertTrue(any("glob" in note for note in notes), notes)

    def test_grep_stays_a_plain_allow_while_its_siblings_change_r1(self):
        # R1: the static checker mandates a plain global grep string and the orchestrator allow, so grep is NOT path-scoped.
        config = self.tools_config()
        self.m.apply_v2_secret_read_policy(config)
        self.assertEqual(config["permission"]["grep"], "ask")
        self.assertEqual(config["agent"]["a"]["permission"]["grep"], "allow")
        self.assertIsInstance(config["permission"]["glob"], dict)  # positive control: the pass did rewrite a sibling

    def test_an_order_only_difference_is_rewritten_so_the_deny_wins_and_the_bytes_are_idempotent(self):
        # Same keys as the target shape, but the allow comes AFTER the deny: dict equality says "unchanged", V2 says allow wins.
        config = {"permission": {"read": dict(self.GLOBAL), "glob": {"**/.env": "deny", "*.env": "deny", "**/*.key": "deny", "*": "allow"}},
                  "agent": {"a": {"permission": {"read": {"**/.env": "deny", "*.env": "deny", "**/*.key": "deny", "*": "allow"}}}}}
        self.assertEqual(self.m.apply_v2_secret_read_policy(config) != [], True)
        for rule in (config["permission"]["glob"], config["agent"]["a"]["permission"]["read"]):
            self.assertEqual(list(rule)[-3:], self.SECRET)
            self.assertEqual(rule["*"], "allow")
        first = json.dumps(config)
        self.assertEqual(self.m.apply_v2_secret_read_policy(config), [])
        self.assertEqual(json.dumps(config), first)

    def test_an_agent_named_global_is_not_the_top_level_scope(self):
        config = {"permission": {"read": dict(self.GLOBAL), "glob": "allow"}, "agent": {"global": {"permission": {"bash": "deny", "aft_zoom": "ask"}}}}
        notes = " ".join(self.m.apply_v2_secret_read_policy(config))
        agent = config["agent"]["global"]["permission"]
        for key in ("glob", "list", "aft_outline", "ast_grep_search", "codegraph_codegraph_explore", "external_directory"):
            self.assertNotIn(key, agent, key)  # no override stated: it inherits, nothing is invented for it
        self.assertEqual(list(agent["aft_zoom"])[-3:], self.SECRET)  # an override it DOES state is still denied
        self.assertEqual(list(config["permission"]["glob"])[-3:], self.SECRET)  # the real top-level map got the denies
        self.assertIn("<top-level>.glob", notes)
        self.assertIn("'global.aft_zoom'", notes)  # the agent label differs from any top-level label
        self.assertNotIn("'global.glob'", notes)

    def test_agent_names_in_the_notes_are_escaped(self):
        name = "evil\nagent\x1b[2J"
        config = self.tools_config()
        config["agent"][name] = {"permission": {"glob": "allow", "read": "allow"}}
        notes = " ".join(self.m.apply_v2_secret_read_policy(config))
        self.assertIn("evil\\nagent\\x1b[2J", notes)
        self.assertNotIn("\n", notes)
        self.assertNotIn("\x1b", notes)

    def test_the_other_tools_pass_is_idempotent(self):
        config = self.tools_config()
        self.m.apply_v2_secret_read_policy(config)
        before = json.loads(json.dumps(config))
        self.assertEqual(self.m.apply_v2_secret_read_policy(config), [])
        self.assertEqual(config, before)


class V2AstraAliases(unittest.TestCase):
    """Config-defined Astra aliases are written by derive, so V2 composes them like their bases."""

    def setUp(self):
        self.m = load()

    def agent(self, model="openai/gpt-6.2-sol", **extra):
        return {"model": model, "mode": "subagent", "description": "d", "permission": {"sandbox_write": "allow"}, **extra}

    def test_a_sol_subagent_gets_a_hidden_alias_on_the_astra_model_with_its_own_rules(self):
        config = {"agent": {"advisor": self.agent()}}
        notes = self.m.add_v2_astra_aliases(config)
        alias = config["agent"]["advisor-astra"]
        self.assertEqual((alias["model"], alias["variant"], alias["hidden"]), ("openai/gpt-6.2-astra", "xhigh", True))
        self.assertEqual(alias["permission"], {"sandbox_write": "allow"})  # the base's grant survives
        self.assertIsNot(alias["permission"], config["agent"]["advisor"]["permission"])  # a copy, not a shared object
        self.assertEqual(alias["description"], "d — selectable Astra upgrade")
        self.assertEqual(config["agent"]["advisor"]["model"], "openai/gpt-6.2-sol")
        self.assertIn("advisor-astra", notes[0])

    def test_the_same_agents_are_excluded_as_by_the_plugin(self):
        agents = {"adv": self.agent(), "orch": self.agent(mode="primary"), "other": self.agent(model="openai/gpt-6.1-luna"), "general": self.agent(),
                  "frontend-apply": self.agent(), "the-implementer": self.agent(), "review-risk": self.agent(), "asi-review-refuter": self.agent(),
                  "x-astra": self.agent(), "systematic-implementer": self.agent(), "bug-reproduction-validator": self.agent()}
        config = {"agent": agents}
        self.m.add_v2_astra_aliases(config)
        self.assertEqual(sorted(n for n in config["agent"] if n.endswith("-astra") and n != "x-astra"), ["adv-astra"])

    def test_an_existing_alias_is_never_overwritten_and_a_second_run_adds_nothing(self):
        config = {"agent": {"adv": self.agent(), "adv-astra": {"model": "x/y"}}}
        self.assertEqual(self.m.add_v2_astra_aliases(config), [])
        self.assertEqual(config["agent"]["adv-astra"], {"model": "x/y"})
        config = {"agent": {"adv": self.agent()}}
        self.m.add_v2_astra_aliases(config)
        before = json.loads(json.dumps(config))
        self.assertEqual(self.m.add_v2_astra_aliases(config), [])
        self.assertEqual(config, before)

    def test_the_v2_object_model_shape_is_understood(self):
        config = {"agent": {"adv": self.agent(model={"providerID": "openai", "id": "gpt-6.2-sol"})}}
        self.m.add_v2_astra_aliases(config)
        self.assertIn("adv-astra", config["agent"])

    def test_the_selection_rules_match_the_plugin_source(self):
        ts = (REPO / "global-config" / "plugins" / "astra-sol-upgrade.ts").read_text()
        for name, value in (("SOL_MODEL", self.m.ASTRA_SOL_MODEL), ("ASTRA_MODEL", self.m.ASTRA_MODEL), ("ASTRA_VARIANT", self.m.ASTRA_VARIANT), ("ASTRA_SUFFIX", self.m.ASTRA_SUFFIX)):
            self.assertEqual(match(rf'const {name} = "([^"]+)"', ts).group(1), value, name)
        block = match(r"function isImplementationRoute.*?\n}\n", ts, re.S).group(0)
        self.assertEqual(tuple(re.findall(r'name === "([^"]+)"', block)), self.m.ASTRA_IMPLEMENTATION_NAMES)
        self.assertEqual(tuple(re.findall(r"test\(name\)", block)).__len__(), len(self.m.ASTRA_IMPLEMENTATION_PATTERNS))
        for pattern in self.m.ASTRA_IMPLEMENTATION_PATTERNS:
            self.assertIn("/" + pattern + "/", block)
        self.assertIn("/" + self.m.ASTRA_REVIEW_ACTOR + "/", ts)


class ExactPins(unittest.TestCase):
    """V2 must never carry a range: OpenCode refreshes every range by itself, outside the guarded timer."""

    def setUp(self):
        self.m = load()

    def test_a_registry_pin_passes_through_exact(self):
        out, notes = self.m.derive_plugins(["@cortexkit/aft-opencode@0.66.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(out, ["@cortexkit/aft-opencode@0.66.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(notes, [])

    def test_the_source_pins_aft_0660_exactly(self):
        source = json.loads((REPO / "global-config" / "opencode.json").read_text())
        self.assertIn("@cortexkit/aft-opencode@0.66.0", source["plugin"])


class V2GrepPolicy(unittest.TestCase):
    """Native grep: orchestrator allow, everything else deny. V2 applies the last matching rule, so the global rule must not be allow."""

    def setUp(self):
        self.m = load()

    def config(self, **extra):
        return {"permission": {"grep": "ask", "ctx_memory": "deny"}, "agent": {"gentle-orchestrator": {"mode": "primary"}, "general": {"permission": {"grep": "deny"}}}, **extra}

    def test_global_becomes_deny_and_the_orchestrator_carries_the_allow(self):
        config = self.config()
        notes = self.m.apply_v2_grep_policy(config)
        self.assertEqual(config["permission"]["grep"], "deny")
        self.assertEqual(config["agent"]["gentle-orchestrator"]["permission"], {"grep": "allow"})
        self.assertEqual(config["agent"]["general"]["permission"], {"grep": "deny"})
        self.assertEqual(config["permission"]["ctx_memory"], "deny")  # nothing else is touched
        self.assertEqual(len(notes), 1)

    def test_an_existing_orchestrator_permission_map_keeps_its_other_rules(self):
        config = self.config()
        config["agent"]["gentle-orchestrator"]["permission"] = {"host_git_commit": "ask", "grep": "allow"}
        self.m.apply_v2_grep_policy(config)
        self.assertEqual(config["agent"]["gentle-orchestrator"]["permission"], {"host_git_commit": "ask", "grep": "allow"})

    def test_it_is_idempotent_and_ignores_a_config_whose_global_grep_is_not_ask(self):
        config = self.config()
        self.m.apply_v2_grep_policy(config)
        before = json.loads(json.dumps(config))
        self.assertEqual(self.m.apply_v2_grep_policy(config), [])
        self.assertEqual(config, before)

    def test_without_a_usable_orchestrator_derive_refuses_instead_of_leaving_the_global_ask(self):
        for config, fragment in (
            ({"permission": {"grep": "ask"}, "agent": {}}, "no gentle-orchestrator agent"),
            ({"permission": {"grep": "ask"}, "agent": {"gentle-orchestrator": {"permission": "ask"}}}, "is not an object"),
        ):
            with self.assertRaises(self.m.DeriveError) as raised:
                self.m.apply_v2_grep_policy(config)
            self.assertIn(fragment, str(raised.exception))
            self.assertEqual(config["permission"]["grep"], "ask")  # nothing half-applied

    def test_an_explicit_orchestrator_deny_is_refused_not_reversed(self):
        for grep in ("deny", {"*": "deny"}, {"*": "allow", "secret/**": "deny"}):
            with self.subTest(grep=grep):
                config = self.config()
                config["agent"]["gentle-orchestrator"]["permission"] = {"grep": grep}
                with self.assertRaisesRegex(self.m.DeriveError, "denies grep"):
                    self.m.apply_v2_grep_policy(config)
                self.assertEqual(config["permission"]["grep"], "ask")

    def test_a_global_that_is_not_ask_needs_no_orchestrator(self):
        self.assertEqual(self.m.apply_v2_grep_policy({"permission": {"grep": "deny"}, "agent": {}}), [])


class V2Unsupported(unittest.TestCase):
    """Keys OpenCode V2 reports as 'omitted unsupported legacy ...' on every config load (thousands of repeated warnings that
    drown real ones). Each is dead on V2, so the derived config simply does not carry it."""

    def setUp(self):
        self.m = load()

    def test_a_top_level_subagent_depth_is_dropped_when_the_experimental_one_exists(self):
        config = {"subagent_depth": 4, "experimental": {"subagent_depth": 4}}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config, {"experimental": {"subagent_depth": 4}})

    def test_a_top_level_subagent_depth_moves_to_experimental_when_it_is_the_only_one(self):
        # V2 reads experimental.subagent_depth ("Increase experimental.subagent_depth to allow nested subagents"), so the
        # limit must not be lost just because only the legacy spelling was set.
        config = {"subagent_depth": 3}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config, {"experimental": {"subagent_depth": 3}})

    def test_the_experimental_value_wins_when_the_two_disagree(self):
        config = {"subagent_depth": 9, "experimental": {"subagent_depth": 2}}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config["experimental"]["subagent_depth"], 2)
        self.assertNotIn("subagent_depth", config)

    def test_a_null_experimental_does_not_abort_the_run(self):
        config = {"subagent_depth": 3, "experimental": None}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config, {"experimental": {"subagent_depth": 3}})

    def test_a_non_object_experimental_keeps_the_legacy_key_and_says_so(self):
        config = {"subagent_depth": 3, "experimental": "x"}
        notes = self.m.drop_v2_unsupported(config)
        self.assertEqual(config, {"subagent_depth": 3, "experimental": "x"})
        self.assertIn("nowhere to move", notes[0])

    def test_the_notes_say_what_moved_and_what_was_dropped(self):
        moved = self.m.drop_v2_unsupported({"subagent_depth": 3})
        self.assertEqual(len(moved), 1)
        self.assertTrue(moved[0].startswith("moved subagent_depth to experimental.subagent_depth"))
        self.assertNotIn("ignores", moved[0])  # a moved setting still takes effect
        one = self.m.drop_v2_unsupported({"compaction": {"prune": False}})
        self.assertEqual(one, ["dropped 1 legacy setting that V2 reports as unsupported and ignores (1 compaction.prune)"])
        both = self.m.drop_v2_unsupported({"subagent_depth": 3, "compaction": {"prune": False}})
        self.assertEqual(len(both), 2)
        self.assertIn("dropped 1 legacy setting", both[0])
        self.assertTrue(both[1].startswith("moved subagent_depth"))

    def test_compaction_prune_goes_and_compaction_auto_stays(self):
        config = {"compaction": {"auto": False, "prune": False}}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config["compaction"], {"auto": False})

    def test_model_flags_are_dropped_and_real_model_settings_stay(self):
        config = {"provider": {"p": {"models": {"m": {"name": "M", "temperature": True, "reasoning": True, "attachment": False,
                                                      "limit": {"context": 1}, "variants": {"high": {}}}}}}}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config["provider"]["p"]["models"]["m"], {"name": "M", "limit": {"context": 1}, "variants": {"high": {}}})

    def test_an_empty_agent_variant_goes_and_a_real_one_stays(self):
        config = {"agent": {"a": {"variant": "", "model": "x/y"}, "b": {"variant": "max", "model": "x/y"}}}
        self.m.drop_v2_unsupported(config)
        self.assertEqual(config["agent"]["a"], {"model": "x/y"})
        self.assertEqual(config["agent"]["b"]["variant"], "max")

    def test_it_is_idempotent_and_reports_only_what_it_removed(self):
        config = {"subagent_depth": 4, "experimental": {"subagent_depth": 4}, "compaction": {"prune": False},
                  "provider": {"p": {"models": {"m": {"reasoning": True}}}}, "agent": {"a": {"variant": ""}}}
        first = self.m.drop_v2_unsupported(config)
        self.assertEqual(len(first), 1)
        self.assertRegex(first[0], r"\b4 legacy")  # subagent_depth, compaction.prune, reasoning and the empty variant
        self.assertEqual(self.m.drop_v2_unsupported(config), [])

    def test_a_config_with_none_of_them_is_untouched(self):
        config = {"agent": {"a": {"variant": "max"}}, "provider": {"p": {"models": {"m": {"name": "M"}}}}, "compaction": {"auto": True}}
        before = json.loads(json.dumps(config))
        self.assertEqual(self.m.drop_v2_unsupported(config), [])
        self.assertEqual(config, before)


class GentleAiSkills(unittest.TestCase):
    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.src, self.live, self.stage = self.tmp / "src", self.tmp / "live", self.tmp / "stage"
        (self.src / "skills").mkdir(parents=True)
        (self.live / "skills").mkdir(parents=True)
        self.stage.mkdir()
        (self.tmp / "WORKFLOW.md").write_text("recipe\n")

    def test_gentle_ai_skills_are_carried_from_the_live_v1_root(self):
        for name in self.m.GENTLE_AI_SKILLS:
            skill = self.live / "skills" / name
            skill.mkdir()
            (skill / "SKILL.md").write_text(name)
        notes = self.m.carry_gentle_ai_skills(self.src, self.live, self.stage)
        for name in self.m.GENTLE_AI_SKILLS:
            self.assertEqual((self.stage / "skills" / name / "SKILL.md").read_text(), name)
            self.assertTrue(any(name in note and str(self.live) in note for note in notes))

    def test_live_skill_symlinks_are_materialized_in_staging(self):
        name = self.m.GENTLE_AI_SKILLS[0]
        live_skill = self.live / "skills" / name
        live_skill.mkdir()
        (live_skill / "SKILL.md").write_text("skill")
        link_target = self.live / "outside.txt"
        link_target.write_text("linked content")
        (live_skill / "linked.txt").symlink_to(link_target)

        self.m.carry_gentle_ai_skills(self.src, self.live, self.stage, names=(name,))

        staged_link = self.stage / "skills" / name / "linked.txt"
        self.assertFalse(staged_link.is_symlink())
        self.assertEqual(staged_link.read_text(), "linked content")

    def test_missing_required_skill_raises_with_both_search_paths(self):
        (self.src / "opencode.json").write_text(json.dumps({}))
        name = self.m.GENTLE_AI_SKILLS[0]
        empty_tool_table(self.tmp / "sandbox/opencode/plugins/lib")
        with self.assertRaises(self.m.DeriveError) as raised:
            self.m.build(self.src, self.tmp / "sandbox", self.stage, self.tmp / "v2", self.live)
        message = str(raised.exception)
        self.assertIn(name, message)
        self.assertIn(str(self.src / "skills" / name / "SKILL.md"), message)
        self.assertIn(str(self.live / "skills" / name / "SKILL.md"), message)
        self.assertIn("install gentle-ai, or add the skill under global-config/skills", message)

    def test_repo_owned_skill_wins_over_the_live_v1_copy(self):
        # Positive control: both fallback roots DO carry a different copy below, so either a note or changed bytes would
        # prove the repo lost. Without them these assertions would also pass on a tree where nothing could have been copied.
        name = self.m.GENTLE_AI_SKILLS[0]
        repo_skill = self.src / "skills" / name
        repo_skill.mkdir()
        (repo_skill / "SKILL.md").write_text("repo-owned")
        staged_skill = self.stage / "skills" / name
        staged_skill.mkdir(parents=True)
        (staged_skill / "SKILL.md").write_text("repo-owned")
        for root in (self.live, self.tmp / "target"):
            other = root / "skills" / name
            other.mkdir(parents=True)
            (other / "SKILL.md").write_text("other")
        notes = self.m.carry_gentle_ai_skills(self.src, self.live, self.stage, names=(name,), target_root=self.tmp / "target")
        self.assertEqual((self.stage / "skills" / name / "SKILL.md").read_text(), "repo-owned")
        self.assertFalse(any(name in note for note in notes))

    def test_a_skill_absent_everywhere_raises_with_both_search_paths(self):
        name = "absent-skill"
        with self.assertRaises(self.m.DeriveError) as raised:
            self.m.carry_gentle_ai_skills(self.src, self.live, self.stage, names=(name,))
        message = str(raised.exception)
        self.assertIn(name, message)
        self.assertIn(str(self.src / "skills" / name / "SKILL.md"), message)
        self.assertIn(str(self.live / "skills" / name / "SKILL.md"), message)


class CliTree(unittest.TestCase):
    """Temp fixture trees only: after load() the module globals point at this test's tree, so nothing reads the real HOME.
    build() and main() read those globals at call time, which is also what lets a baseline run be observed against them."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "src"
        self.sandbox = self.tmp / "sandbox"
        self.gentle = self.tmp / "gentle"
        self.v1 = self.tmp / "v1"
        self.target = self.tmp / "target"
        self.out = self.tmp / "out"
        lib = self.sandbox / "opencode/plugins/lib"
        lib.mkdir(parents=True)
        (lib / "tool-specs-x.ts").write_text(
            "export const x = {\n  tool_plain: defineTool({\n    execute: async () => 'x',\n  }),\n};\n"
        )
        for directory in (self.src / "skills", self.v1 / "skills", self.gentle):
            directory.mkdir(parents=True)
        (self.tmp / "WORKFLOW.md").write_text("recipe\n")
        self.write_config({"plugin": [], "permission": {"tool_plain": "deny"}})
        self.m.HOME = self.tmp
        self.m.V1_ROOTS = (self.v1,)
        self.m.DEFAULT_ROOT = self.tmp / "live" / "default-root"
        self.m.GENTLE_AI_SKILLS_DIR = self.gentle
        self.m.RATE_LIMIT_FORK_SOURCE = self.tmp / "no-fork"

    def write_config(self, config):
        (self.src / "opencode.json").write_text(json.dumps(config))

    def stage_skills(self, root, body="body"):
        """A skill source is <root>/skills/<name>/SKILL.md, the shape every fallback source shares."""
        for name in self.m.GENTLE_AI_SKILLS:
            skill = Path(root) / "skills" / name
            skill.mkdir(parents=True, exist_ok=True)
            (skill / "SKILL.md").write_text(body)

    def run_cli(self, *argv):
        return run_cli(self.m, self.src, self.sandbox, *argv)

    def fork_at(self, root, body):
        fork = Path(root) / self.m.FORK_NAME
        fork.mkdir(parents=True)
        (fork / "package.json").write_text(json.dumps({"name": "x", "exports": "./index.ts"}))
        (fork / "index.ts").write_text(body)


class GentleAiSkillFallback(CliTree):
    def test_skills_come_from_the_gentle_ai_dir_when_no_v1_root_carries_them(self):
        # POSITIVE CONTROL: green on the baseline too. The old default (V1_ROOTS[0]) and the new GENTLE_AI_SKILLS_DIR both name
        # this one fixture dir, so this pins the unchanged copy and its unchanged note wording across the change.
        self.stage_skills(self.gentle)
        self.m.V1_ROOTS = (self.gentle,)
        rc, out = self.run_cli("--out", str(self.out))
        self.assertEqual(rc, 0, out)
        for name in self.m.GENTLE_AI_SKILLS:
            self.assertEqual((self.out / "skills" / name / "SKILL.md").read_text(), "body")
            self.assertIn(f"skill {name}: copied from the live V1 root ({self.gentle})", out)

    def test_a_skill_only_in_the_existing_v2_root_is_kept_from_it(self):
        self.stage_skills(self.target, "v2-body")
        notes, _warnings, _count = self.m.build(
            self.src, self.sandbox, self.out, self.m.DEFAULT_ROOT, target_root=self.target
        )
        for name in self.m.GENTLE_AI_SKILLS:
            self.assertEqual((self.out / "skills" / name / "SKILL.md").read_text(), "v2-body")
            self.assertIn(
                f"kept skill {name} from the existing V2 root {self.target}; not in the gentle-ai skills dir, not vendored",
                notes,
            )

    def test_existing_v2_skill_symlinks_into_v1_are_refused(self):
        for link_skill in (True, False):
            with self.subTest(link_skill=link_skill):
                self.stage_skills(self.v1, "v1-body")
                root = self.tmp / ("target-skill-link" if link_skill else "target-file-link")
                self.stage_skills(root, "v2-body")
                name = self.m.GENTLE_AI_SKILLS[0]
                target_skill = root / "skills" / name
                (target_skill / "SKILL.md").unlink()
                if link_skill:
                    target_skill.rmdir()
                    target_skill.symlink_to(self.v1 / "skills" / name, target_is_directory=True)
                else:
                    (target_skill / "SKILL.md").symlink_to(self.v1 / "skills" / name / "SKILL.md")
                rc, out = self.run_cli("--target", str(root))
                self.assertEqual(rc, 2, out)
                self.assertIn(name, out)
                self.assertIn("symlink", out)
                self.assertIn(str(self.v1 / "skills" / name), out)

    def test_staging_inside_a_copy_source_is_refused(self):
        self.stage_skills(self.gentle)
        rc, out = self.run_cli("--out", str(self.gentle / "staged"))
        self.assertEqual(rc, 2, out)
        self.assertIn("inside the copy source", out)

    def test_the_refusal_names_the_repo_the_gentle_ai_dir_and_the_v2_root(self):
        # RED on the baseline: its message names the repo and the V1 root only, never the V2 root.
        self.target.mkdir()
        rc, out = self.run_cli("--target", str(self.target))
        self.assertEqual(rc, 2, out)
        name = self.m.GENTLE_AI_SKILLS[0]
        for root in (self.src, self.gentle, self.target):
            self.assertIn(str(root / "skills" / name / "SKILL.md"), out, f"the refusal must name the candidate under {root}")
        self.assertIn("install gentle-ai, or add the skill under global-config/skills", out)

    def test_out_mode_has_no_v2_root_fallback(self):
        # RED on the baseline: with both skills sitting in its own V1 root (made the target here) it stages them and exits 0,
        # so only the refusal separates. --out has no existing V2 root, so there is nothing to keep a skill from.
        self.stage_skills(self.target)
        self.m.V1_ROOTS = (self.target,)
        self.m.DEFAULT_ROOT = self.target
        rc, out = self.run_cli("--out", str(self.out))
        self.assertEqual(rc, 2, out)
        self.assertIn(str(self.gentle / "skills" / self.m.GENTLE_AI_SKILLS[0] / "SKILL.md"), out)

    def test_a_fallback_source_inside_the_staging_tree_is_refused(self):
        # RED on the baseline: a real skill dir nested in the staging tree at a different path is copied from happily, so only
        # this refusal separates. Nothing may be staged from the tree being written.
        self.stage_skills(self.out / "nested")
        self.m.GENTLE_AI_SKILLS_DIR = self.out / "nested"
        self.m.V1_ROOTS = (self.out / "nested",)
        rc, out = self.run_cli("--out", str(self.out))
        self.assertEqual(rc, 2, out)
        self.assertIn("inside the staging tree", out)

    def test_the_flags_supply_the_gentle_ai_dir_and_the_fork_source(self):
        self.stage_skills(self.gentle)
        empty = self.tmp / "empty-default"
        self.m.GENTLE_AI_SKILLS_DIR = empty
        self.m.V1_ROOTS = (empty,)
        flag_fork = self.tmp / "flag-fork"
        self.fork_at(flag_fork, "flag")
        (flag_fork / self.m.FORK_NAME / "marker.txt").write_text("from-flag")
        self.write_config({"plugin": [f"file://{flag_fork}/{self.m.FORK_NAME}/index.ts"], "permission": {"tool_plain": "deny"}})
        rc, out = self.run_cli("--out", str(self.out), "--gentle-ai-skills-dir", str(self.gentle),
                               "--rate-limit-fork-source", str(flag_fork / self.m.FORK_NAME))
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.out / "skills" / self.m.GENTLE_AI_SKILLS[0] / "SKILL.md").read_text(), "body")
        self.assertEqual((self.out / "vendor" / self.m.FORK_NAME / "marker.txt").read_text(), "from-flag")

        default_fork = self.tmp / "default-fork"
        self.fork_at(default_fork, "default")
        (default_fork / self.m.FORK_NAME / "marker.txt").write_text("from-default")
        self.m.RATE_LIMIT_FORK_SOURCE = default_fork / self.m.FORK_NAME
        second_out = self.tmp / "second-out"
        rc, out = self.run_cli("--out", str(second_out), "--gentle-ai-skills-dir", str(self.gentle))
        self.assertEqual(rc, 0, out)
        self.assertEqual((second_out / "vendor" / self.m.FORK_NAME / "marker.txt").read_text(), "from-default")

    def test_the_repo_copy_wins_over_the_gentle_ai_dir_and_the_v2_root(self):
        # POSITIVE CONTROL, the no-vendoring rule: with repo bytes present neither fallback is consulted, so an older staged copy
        # or an installed skill can never shadow the source of truth.
        self.stage_skills(self.src, "repo")
        self.stage_skills(self.gentle, "gentle")
        self.stage_skills(self.target, "v2")
        rc, out = self.run_cli("--out", str(self.out))
        self.assertEqual(rc, 0, out)
        for name in self.m.GENTLE_AI_SKILLS:
            self.assertEqual((self.out / "skills" / name / "SKILL.md").read_text(), "repo")
        self.assertNotIn("copied from the live V1 root", out)
        self.assertNotIn("kept skill", out)


class FileRefSource(CliTree):
    """The {file:} rules, driven through main() so every refusal is a behaviour and not a signature."""

    def derive_with_reference(self, reference):
        (self.src / "prompts").mkdir(exist_ok=True)
        self.stage_skills(self.src, "repo")  # keep the skill stage from being what these tests trip over
        self.write_config({"plugin": [], "permission": {"tool_plain": "deny"}, "prompt": f"{{file:{reference}}}"})
        return self.run_cli("--out", str(self.out))

    def test_a_reference_only_in_the_v1_tree_is_refused(self):
        # RED on the baseline: V1_ROOTS is patched to a fixture root carrying the file, so the baseline copies it and reports;
        # the GREEN refusal is the point (the V1 tree is never a copy source for a {file:} reference any more).
        (self.v1 / "prompts").mkdir()
        (self.v1 / "prompts/b.md").write_text("B")
        rc, out = self.derive_with_reference("./prompts/b.md")
        self.assertEqual(rc, 2, out)
        self.assertIn("prompts/b.md", out)
        self.assertFalse((self.out / "prompts/b.md").exists())

    def test_a_reference_in_global_config_is_staged(self):
        # POSITIVE CONTROL, green before and after: the repo carries the file, so nothing needs a fallback.
        (self.src / "prompts").mkdir()
        (self.src / "prompts/a.md").write_text("A")
        rc, out = self.derive_with_reference("./prompts/a.md")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.out / "prompts/a.md").read_text(), "A")

    def test_a_reference_found_nowhere_is_an_error(self):
        rc, out = self.derive_with_reference("./prompts/missing.md")
        self.assertEqual(rc, 2, out)
        self.assertIn("prompts/missing.md", out)

    def test_a_reference_that_escapes_the_root_is_refused(self):
        rc, out = self.derive_with_reference("./../../etc/passwd")
        self.assertEqual(rc, 2, out)
        self.assertIn("escapes the config root", out)


class ForkSourceDefault(unittest.TestCase):
    def test_default_source_is_the_v2_plugin_sources_path(self):
        m = load()
        want = Path.home() / ".local/share/opencode-v2/plugin-sources" / m.FORK_NAME
        self.assertEqual(Path(m.RATE_LIMIT_FORK_SOURCE), want)

    def test_old_v1_plugins_path_is_not_the_default(self):
        m = load()
        old = Path.home() / ".config/opencode/plugins" / m.FORK_NAME
        self.assertNotEqual(Path(m.RATE_LIMIT_FORK_SOURCE), old)
        self.assertNotIn(".config/opencode", str(m.RATE_LIMIT_FORK_SOURCE))


class ForkCopySource(CliTree):
    """C4: the spec URI only recognises the fork and names the entry; the bytes come from the source."""

    def test_staging_inside_fork_copy_source_is_refused(self):
        fork_root = self.tmp / "fork-root"
        self.fork_at(fork_root, "fork")
        fork = fork_root / self.m.FORK_NAME
        self.m.RATE_LIMIT_FORK_SOURCE = fork
        self.stage_skills(self.src, "repo")
        self.write_config({"plugin": [f"file://{fork_root}/{self.m.FORK_NAME}/index.ts"], "permission": {"tool_plain": "deny"}})
        rc, out = self.run_cli("--out", str(fork / "staged"))
        self.assertEqual(rc, 2, out)
        self.assertIn("inside the copy source", out)

    def derive_with_fork(self, uri_root, uri_body, source_body):
        # Driven through the module global build() reads at call time, so the baseline runs its real path instead of failing on
        # an unknown option: its RED is the URI-derived refusal or the URI's bytes, which is the defect this change removes.
        self.stage_skills(self.src, "repo")
        self.m.RATE_LIMIT_FORK_SOURCE = self.tmp / "flag" / self.m.FORK_NAME
        self.fork_at(self.tmp / "flag", source_body)
        if uri_body is not None:
            self.fork_at(uri_root, uri_body)
        self.write_config({"plugin": [f"file://{uri_root}/{self.m.FORK_NAME}/index.ts"], "permission": {"tool_plain": "deny"}})
        return self.run_cli("--out", str(self.out))

    def test_the_fork_copy_source_is_used_when_the_spec_uri_is_unusable(self):
        # RED on the baseline: the URI names a path that does not exist, so it raises "the rate-limit fork is not at ...".
        rc, out = self.derive_with_fork(self.tmp / "gone", None, "from-flag")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.out / "vendor" / self.m.FORK_NAME / "index.ts").read_text(), "from-flag")

    def test_the_fork_copy_source_wins_over_a_disagreeing_uri_and_the_uri_still_names_the_entry(self):
        # RED on the baseline: the vendored bytes come from the URI. The URI keeps naming the entry; only the bytes move.
        rc, out = self.derive_with_fork(self.tmp / "uri", "from-uri", "from-flag")
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.out / "vendor" / self.m.FORK_NAME / "index.ts").read_text(), "from-flag")
        staged = json.loads((self.out / "opencode.json").read_text())["plugins"]
        self.assertEqual(staged, [f"file://{self.m.DEFAULT_ROOT}/vendor/{self.m.FORK_NAME}"])


class CheckerSurfacesKeptNote(unittest.TestCase):
    def test_the_checker_surfaces_the_kept_skill_note_on_a_clean_run(self):
        # POSITIVE CONTROL, observed: v2-config-check.py:53 already surfaces notes starting "kept ", so the baseline passes too.
        # This pins the new wording inside the surface the checker reads (the wording itself is asserted by the --target test),
        # which is why the note may not say "copied from the live V1 root".
        tmp = Path(tempfile.mkdtemp())
        (tmp / "scripts").mkdir()
        (tmp / "root").mkdir()
        (tmp / "scripts/derive-v2-config.py").write_text(
            'print("[derive-v2] note: kept skill chained-pr from the existing V2 root /x; '
            'not in the gentle-ai skills dir, not vendored")\n'
            'print("[derive-v2] dry-run - nothing was written. Re-run with --apply to write.")\n'
        )
        r = subprocess.run([sys.executable, str(CHECKER), str(tmp), str(tmp), str(tmp / "root")],
                           capture_output=True, text=True)
        self.assertIn("clean", r.stdout)
        self.assertIn("note: kept skill chained-pr from the existing V2 root /x", r.stdout)


class WorkflowCopy(CliTree):
    """Q199: the V2 root carries a copy of the WORKFLOW.md beside the source directory."""

    def setUp(self):
        super().setUp()
        self.stage_skills(self.src)
        self.recipe = self.tmp / "WORKFLOW.md"
        self.recipe.write_bytes(b"# recipe\n\x00 exact bytes\n")

    def test_the_copy_is_present_and_equal(self):
        rc, out = self.run_cli("--out", str(self.out))
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.out / "WORKFLOW.md").read_bytes(), self.recipe.read_bytes())

    def test_an_absent_or_non_regular_source_is_refused_and_nothing_is_written(self):
        elsewhere = self.tmp / "elsewhere.md"
        elsewhere.write_text("x")
        for kind in ("absent", "directory", "symlink"):
            with self.subTest(kind=kind):
                if kind == "directory":
                    self.recipe.mkdir()
                else:
                    self.recipe.unlink(missing_ok=True)
                if kind == "symlink":
                    self.recipe.symlink_to(elsewhere)
                out_dir = self.tmp / f"out-{kind}"
                rc, out = self.run_cli("--out", str(out_dir))
                self.assertEqual(rc, 2, out)
                self.assertIn("WORKFLOW.md", out)
                self.assertIn("regular file", out)
                self.assertFalse((out_dir / "opencode.json").exists())
                if kind == "directory":
                    self.recipe.rmdir()

    def test_the_copy_comes_from_the_real_parent_of_the_source_directory(self):
        # Codex review: `--source .` has no lexical parent, and a linked source directory sits beside a different recipe.
        (self.tmp / "links").mkdir()
        (self.tmp / "links" / "WORKFLOW.md").write_text("stale")
        linked = self.tmp / "links" / "source"
        linked.symlink_to(self.src, target_is_directory=True)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.src)
        for label, source in (("dot", "."), ("link", linked)):
            with self.subTest(label):
                out_dir = self.tmp / f"out-{label}"
                rc, out = run_cli(self.m, source, self.sandbox, "--out", str(out_dir))
                self.assertEqual(rc, 0, out)
                self.assertEqual((out_dir / "WORKFLOW.md").read_bytes(), self.recipe.read_bytes())

    def test_the_reviewer_projection_has_no_copy(self):
        src = reviewer_source(self.tmp / "reviewer-src")
        (src.parent / "WORKFLOW.md").write_text("recipe")
        out = self.tmp / "reviewer-out"
        self.m.build_reviewer(src, out)
        self.assertTrue((out / "opencode.json").is_file())
        self.assertFalse((out / "WORKFLOW.md").exists())


class WorkflowReadPath(unittest.TestCase):
    """Q199 S2: deployed text orders the read of the deployed copy, never of the checkout file."""

    OLD = "workflow_optimisation-main/WORKFLOW.md"
    NEW = "/home/james/.local/share/opencode-v2/config/opencode/WORKFLOW.md"
    NAMING = (
        "global-config/AGENTS.md",
        "global-config/prompts/gentle-orchestrator/overlay.md",
        "global-config/prompts/gentle-orchestrator/assembled.md",
        "global-config/skills/workflow-route/SKILL.md",
        "verify/checkers/routing-canonical.md",
    )

    def test_no_deployed_text_names_the_old_path(self):
        files = [p for p in (REPO / "global-config").rglob("*") if p.is_file() and "__pycache__" not in p.parts]
        files.append(REPO / "verify/checkers/routing-canonical.md")
        offenders = [str(p.relative_to(REPO)) for p in files if self.OLD.encode() in p.read_bytes()]
        self.assertEqual(offenders, [])

    def test_the_read_instructions_name_the_copy_and_its_source(self):
        for rel in self.NAMING:
            with self.subTest(file=rel):
                text = (REPO / rel).read_text(encoding="utf-8")
                self.assertIn(self.NEW, text)
                self.assertRegex(text[text.index(self.NEW):][:200], r"workflow repo")


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "repo" / "gc"
        (self.src / "plugins").mkdir(parents=True)
        (self.src / "opencode.json").write_text(json.dumps({"plugin": ["a@1.0.0"], "permission": {}, "agent": {}}))
        for name in ("work-unit-commits", "chained-pr"):
            skill = self.src / "skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(name)
        (self.src.parent / "WORKFLOW.md").write_text("recipe")
        (self.src / "cli.json").write_text('{"plugins": []}')
        for name in ("AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json"):
            (self.src / name).write_text(name)
        self.sandbox = self.tmp / "sb"
        empty_tool_table(self.sandbox / "opencode/plugins/lib")
        self.target = self.tmp / "target"

    def run_script(self, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--sandbox-repo", str(self.sandbox), *extra], capture_output=True, text=True)

    def test_apply_defaults_to_a_dry_run(self):
        r = self.run_script("--target", str(self.target))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(self.target.exists())
        self.assertIn("dry-run", r.stdout)

    def test_apply_writes_backs_up_differences_and_never_deletes(self):
        self.run_script("--target", str(self.target), "--apply")
        self.assertEqual(json.loads((self.target / "opencode.json").read_text())["plugins"], ["a@1.0.0"])
        (self.target / "opencode.json").write_text("edited")
        (self.target / "extra.txt").write_text("keep me")
        self.run_script("--target", str(self.target), "--apply")
        self.assertTrue(list(self.target.glob("opencode.json.bak-*")))
        self.assertEqual((self.target / "extra.txt").read_text(), "keep me")

    def test_apply_also_places_the_systematic_overlay_in_the_server_home(self):
        self.run_script("--target", str(self.target), "--apply")
        home_copy = self.tmp / "home/.config/opencode/systematic.jsonc"
        self.assertEqual(home_copy.read_text(), "systematic.jsonc")
        self.assertEqual((self.target / "systematic.jsonc").read_text(), "systematic.jsonc")

    def test_a_dry_run_does_not_create_the_server_home(self):
        self.run_script("--target", str(self.target))
        self.assertFalse((self.tmp / "home").exists())

    def test_a_cross_tree_overlay_refusal_leaves_nothing_published_anywhere(self):
        # Cross-tree ordering: the overlay tree is planned in the SAME preflight as the primary tree, so an unsafe
        # overlay destination refuses the whole run. Before that, the primary tree was published by an earlier `sync`
        # and the overlay refusal arrived afterwards, leaving the primary written by a run that reported failure.
        outside = self.tmp / "outside"
        outside.mkdir()
        home_root = self.tmp / "home"
        home_root.symlink_to(outside)  # the computed <target parent>/home redirect: an overlay refusal
        r = self.run_script("--target", str(self.target), "--apply")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("refused", r.stderr)
        self.assertEqual([p for p in outside.rglob("*") if p.is_file()], [])  # nothing written through the link
        self.assertFalse(self.target.exists())  # and the primary tree was never published either
        published = [p for p in self.tmp.rglob("*") if p.is_file() and self.src.parent not in p.parents and self.sandbox not in p.parents]
        self.assertEqual(published, [])  # no partial tree anywhere else in the run's roots

    def test_apply_refuses_a_v1_root(self):
        r = self.run_script("--target", str(Path.home() / ".config/opencode"), "--apply")
        self.assertNotEqual(r.returncode, 0)

    def test_a_legacy_out_subtree_link_refuses_before_anything_is_published(self):
        # The legacy --out branch is a real publication target, so its destinations get the same preflight as --target.
        # Before, `build` wrote straight into --out: the root and opencode.json were checked, but a link at any OTHER
        # destination (here cli.json) was followed and truncated by copy2, and the sibling files were already written.
        out = self.tmp / "linked-out"
        out.mkdir()
        outside = self.tmp / "outside-cli.json"
        outside.write_text("untouched-bytes")
        (out / "cli.json").symlink_to(outside)
        r = self.run_script("--out", str(out))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("refused", r.stderr)
        self.assertIn(str(out / "cli.json"), r.stderr)  # the refusal names the link destination
        self.assertEqual(outside.read_text(), "untouched-bytes")  # never written through
        # Nothing else was published either: the whole subtree is planned before the first write.
        self.assertFalse((out / "opencode.json").exists())
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["cli.json"])
        # Positive control: an ordinary --out still publishes the whole tree.
        ok = self.tmp / "plain-out"
        self.assertEqual(self.run_script("--out", str(ok)).returncode, 0)
        self.assertTrue((ok / "opencode.json").is_file())
        self.assertTrue((ok / "cli.json").is_file())

    def test_a_0700_source_directory_is_published_0700(self):
        # `files()` is file-only, so the --out tree's directories were created by `mkdir(parents=True)` alone: 0755 under
        # umask 022, where the base (copytree) kept the source mode. Each created directory now mirrors its staging
        # counterpart.
        prompts = self.src / "prompts"
        prompts.mkdir()
        (prompts / "p.md").write_text("p")
        os.chmod(prompts, 0o700)
        out = self.tmp / "out-modes"
        self.assertEqual(self.run_script("--out", str(out)).returncode, 0)
        self.assertEqual(stat.S_IMODE((out / "prompts").lstat().st_mode), 0o700)
        self.assertEqual((out / "prompts" / "p.md").read_text(), "p")  # and the tree is really published
        # Positive control: an ordinary source directory is still published with its own mode, not forced owner-only.
        self.assertEqual(stat.S_IMODE((out / "skills").lstat().st_mode),
                         stat.S_IMODE((self.src / "skills").lstat().st_mode))

    def test_a_pre_existing_out_directory_keeps_its_own_mode(self):
        # Codex round 7, item 2: `copytree`'s `copystat` applied the source mode to directories that already existed, so a
        # deliberately guarded 0700 output directory was LOOSENED to 0755 when the source directory was 0755. That
        # fidelity is superseded: a directory this run did not create keeps whatever mode the operator gave it, and only
        # one it creates takes its staged mode (test_a_0700_source_directory_is_published_0700).
        out = self.tmp / "out-existing"
        (out / "prompts").mkdir(parents=True)
        os.chmod(out / "prompts", 0o700)
        (self.src / "prompts").mkdir()
        (self.src / "prompts" / "p.md").write_text("p")
        os.chmod(self.src / "prompts", 0o755)  # the loosening direction: a copystat would widen 0700 to 0755
        self.assertEqual(self.run_script("--out", str(out)).returncode, 0)
        self.assertTrue((out / "prompts" / "p.md").is_file())  # positive control: the run published into it
        self.assertEqual(stat.S_IMODE((out / "prompts").lstat().st_mode), 0o700)  # the operator's mode, untouched

    def test_a_read_only_staged_directory_gets_its_files_then_its_mode(self):
        # Codex round 7, new regression: directory modes were applied BEFORE the file loop, so a staged 0555 directory was
        # made read-only before its children published and that write failed mid-run. Directories are now created
        # owner-writable and take their staged mode in a last, deepest-first pass, once every file is in place.
        (self.src / "prompts" / "locked").mkdir(parents=True)
        (self.src / "prompts" / "locked" / "p.md").write_text("p")
        os.chmod(self.src / "prompts" / "locked", 0o555)
        out = self.tmp / "out-locked"
        self.assertEqual(self.run_script("--out", str(out)).returncode, 0)
        self.assertEqual((out / "prompts" / "locked" / "p.md").read_text(), "p")  # written through the staged 0555
        self.assertEqual(stat.S_IMODE((out / "prompts" / "locked").lstat().st_mode), 0o555)  # then finalised to it
        # Positive control: an ordinary created directory still ends at its staged mode.
        self.assertEqual(stat.S_IMODE((out / "prompts").lstat().st_mode),
                         stat.S_IMODE((self.src / "prompts").lstat().st_mode))
        # The same rule for a file PARENT this run creates under --target, which has no directory mirror at all: the
        # staged 0555 mode is installed by the finalisation pass, never up front by _create_missing_parent_dirs.
        target = self.tmp / "target-locked"
        self.assertEqual(self.run_script("--target", str(target), "--apply").returncode, 0)
        self.assertEqual((target / "prompts" / "locked" / "p.md").read_text(), "p")
        self.assertEqual(stat.S_IMODE((target / "prompts" / "locked").lstat().st_mode), 0o555)

    def test_an_empty_source_directory_is_recreated_in_the_out_tree(self):
        # `files()` is file-only, so an empty directory never reached --out at all; copytree created it. The staged
        # directory plan creates every staged subdirectory, empty ones included, and deletes nothing.
        (self.src / "prompts" / "empty").mkdir(parents=True)
        out = self.tmp / "out-empty"
        self.assertEqual(self.run_script("--out", str(out)).returncode, 0)
        self.assertTrue((out / "prompts" / "empty").is_dir())
        self.assertEqual(list((out / "prompts" / "empty").iterdir()), [])  # really empty

    def test_a_linked_out_directory_refuses_instead_of_being_chmodd_or_written_through(self):
        # A directory destination that is a link must be refused before any write: installing the staged directory
        # would have to delete the link, and following it would write outside the tree. An EMPTY staged directory is
        # the case `files()` never sees, so only the directory plan can catch this one.
        out = self.tmp / "out-linked-dir"
        out.mkdir()
        outside = self.tmp / "outside-dir"
        outside.mkdir()
        (out / "prompts").mkdir()
        (out / "prompts" / "empty").symlink_to(outside)
        (self.src / "prompts" / "empty").mkdir(parents=True)
        r = self.run_script("--out", str(out))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(str(out / "prompts" / "empty"), r.stderr)  # the refusal names the link
        self.assertEqual(list(outside.iterdir()), [])  # never written through
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["prompts"])  # nothing else published
        self.assertEqual(sorted(p.name for p in (out / "prompts").iterdir()), ["empty"])  # and no file landed


class _FixedClock:
    """A `datetime` stand-in whose `strftime` always yields one stamp, so a test can name the backup path."""

    def __init__(self, stamp):
        self.stamp = stamp

    def now(self):
        return self

    def strftime(self, _fmt):
        return self.stamp


class SyncAtomicPublish(unittest.TestCase):
    """R-H1: `sync` stages inside the validated target parent and publishes with one `os.replace`, so a link that
    appears after validation is replaced instead of followed and an interrupted copy cannot leave a partial tree."""

    STAMP = "20260101T000000.000001"

    def setUp(self):
        self.fixture()

    def fixture(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.staging = self.tmp / "stage"
        self.staging.mkdir()
        (self.staging / "opencode.json").write_text('{"derived": true}')
        self.target = self.tmp / "target"
        self.target.mkdir()
        self.dest = self.target / "opencode.json"

    def sync(self):
        with mock.patch.object(self.m, "datetime", _FixedClock(self.STAMP)):
            return self.m.sync(self.staging, self.target, apply=True)

    def test_rh1_a_link_appearing_after_validation_is_refused_and_the_live_file_kept(self):
        # OBSOLETE EXPECTATION (B3d): "replaced, not followed" assumed the live name could be swapped for a link and the
        # publish would still land a complete file. Under the descriptor contract the live name must be a single-link
        # REGULAR file read through the pinned parent, so a link appearing after the path validation is a REFUSAL and the
        # live file is left exactly as it was.
        outside = self.tmp / "outside" / "opencode.json"
        outside.parent.mkdir()
        self.dest.write_text("old")
        seen = []

        def blind(path):  # the up-front pass reports clean, then the link appears before the write
            if not seen:
                seen.append(path)
                self.dest.unlink()
                self.dest.symlink_to(outside)
            return None

        with mock.patch.object(self.m, "_unsafe_destination_reason", blind):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertEqual(len(seen), 1)  # the injection fired: it is the link, not a missing parent, that refuses
        self.assertIn("opencode.json", str(caught.exception))
        self.assertFalse(outside.exists())  # nothing was written through the link
        self.assertTrue(self.dest.is_symlink())  # the live name is untouched, link included
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])

    def test_rh1_a_bak_destination_link_is_refused_and_its_target_unchanged(self):
        for shape in ("symlink", "hardlink"):
            with self.subTest(shape=shape):
                self.fixture()
                self.dest.write_text("old")
                outside = self.tmp / f"outside-{shape}.json"
                outside.write_text("keep")
                backup = self.dest.with_name(self.dest.name + ".bak-" + self.STAMP)
                (os.link if shape == "hardlink" else os.symlink)(outside, backup)
                with self.assertRaises(self.m.DeriveError) as caught:
                    self.sync()
                self.assertIn(str(backup), str(caught.exception))
                self.assertEqual(outside.read_text(), "keep")  # not written through
                self.assertEqual(backup.is_symlink(), shape == "symlink")

    def test_rh1_an_interrupted_stage_leaves_the_previous_file_complete(self):
        # OBSOLETE EXPECTATION (B3d): this hooked `shutil.copy2`, which is gone from the publish path. The property it
        # protected still holds and is asserted against the NEW contract: every leaf is mirrored into the work directory and
        # `fsync`ed BEFORE the first rename, so an interruption while the staged leaf is being written renames NOTHING and
        # the previous file stays byte-complete. The hook fires on the staged write itself.
        self.dest.write_text("old-complete")
        before = (os.lstat(self.dest).st_ino, self.dest.read_bytes())
        real_write, fired = os.write, []

        def interrupted(fd, data):
            if len(data) > 0 and not fired:
                fired.append(True)
                os.write(fd, data[: len(data) // 2])  # a truncated staged leaf, then the run fails
                raise OSError(5, "simulated interruption")
            return real_write(fd, data)

        with mock.patch.object(self.m.os, "write", interrupted):
            with self.assertRaises(self.m.DeriveError):
                self.sync()
        self.assertEqual(len(fired), 1)  # the injection fired inside the staging step
        self.assertEqual((os.lstat(self.dest).st_ino, self.dest.read_bytes()), before)  # old-complete, never partial
        self.assertFalse(self.dest.is_symlink())
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])  # no half-written tree

    def test_rm5_an_unsafe_backup_path_refuses_before_any_primary_write(self):
        # Two files, and only the SECOND one's backup path is unsafe. The up-front pass must catch it, so the FIRST file is
        # never written: hoisting the backup check means a refusal can no longer arrive after a primary write.
        second = self.staging / "z-second.json"
        second.write_text('{"second": true}')
        self.dest.write_text("old-first")
        (self.target / "z-second.json").write_text("old-second")
        outside = self.tmp / "outside-backup.json"
        outside.write_text("keep")
        unsafe_backup = self.target / ("z-second.json.bak-" + self.STAMP)
        os.symlink(outside, unsafe_backup)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn(str(unsafe_backup), str(caught.exception))
        self.assertEqual(self.dest.read_text(), "old-first")  # nothing written, incl. the first file
        self.assertEqual((self.target / "z-second.json").read_text(), "old-second")
        self.assertEqual(outside.read_text(), "keep")  # not written through
        self.assertEqual(sorted(p.name for p in self.target.iterdir()),
                         ["opencode.json", "z-second.json", unsafe_backup.name])  # and no first-file backup appeared

    def test_rh1_a_normal_apply_replaces_the_file_and_leaves_a_real_backup(self):
        self.dest.write_text("old-complete")
        self.sync()
        self.assertEqual(self.dest.read_text(), '{"derived": true}')
        self.assertFalse(self.dest.is_symlink())
        backup = self.dest.with_name(self.dest.name + ".bak-" + self.STAMP)
        self.assertTrue(backup.is_file() and not backup.is_symlink())
        self.assertEqual(backup.read_text(), "old-complete")
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json", backup.name])

    def test_mode_existing_0600_is_preserved_and_a_fresh_publish_is_0600(self):
        # `os.replace` installs the STAGED inode's mode (0644 under umask 022), so a destination the operator kept at
        # 0600 used to be silently loosened by the publish. The mode must follow the destination, not the temp file.
        self.dest.write_text("old-secret")
        os.chmod(self.dest, 0o600)
        self.sync()
        self.assertEqual(stat.S_IMODE(self.dest.lstat().st_mode), 0o600)
        self.assertEqual(self.dest.read_text(), '{"derived": true}')
        # Positive control: the same run still replaced the bytes and wrote the backup.
        self.assertTrue(list(self.target.glob("opencode.json.bak-*")))
        fresh = self.tmp / "fresh-root"
        self.m.publish([(self.staging, fresh)], True, fresh_mode=0o600)
        fresh_dest = fresh / "opencode.json"
        self.assertEqual(stat.S_IMODE(fresh_dest.lstat().st_mode), 0o600)  # not 0644 from the staging copy
        self.assertEqual(fresh_dest.read_text(), '{"derived": true}')

    def test_rm6_two_plans_naming_one_destination_refuse_before_any_write(self):
        # One path may be written by exactly one plan. Two plans naming it would let the second silently replace the
        # first (and, because it re-derived the destination kind at publish time, invent a backup after the first write).
        twin = self.tmp / "twin-stage"
        twin.mkdir()
        (twin / "opencode.json").write_text('{"other": true}')
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.publish([(self.staging, self.target), (twin, self.target)], True)
        self.assertIn(str(self.dest), str(caught.exception))
        self.assertIn(str(self.staging / "opencode.json"), str(caught.exception))  # both sources are named
        self.assertIn(str(twin / "opencode.json"), str(caught.exception))
        self.assertFalse(self.dest.exists())  # neither plan wrote
        self.assertEqual(list(self.target.iterdir()), [])

    def test_rm6_a_destination_that_is_another_plans_backup_refuses_before_any_write(self):
        # The second tree's destination IS the first tree's planned backup. Forming the plan per tree would publish the
        # first file and its backup, and only then land the second destination on that backup path.
        backup_name = "opencode.json.bak-" + self.STAMP
        self.dest.write_text("old")  # so the first plan plans a backup
        other = self.tmp / "other-stage"
        other.mkdir()
        (other / backup_name).write_text("second")
        with self.assertRaises(self.m.DeriveError) as caught:
            with mock.patch.object(self.m, "datetime", _FixedClock(self.STAMP)):
                self.m.publish([(self.staging, self.target), (other, self.target)], True)
        self.assertIn(backup_name, str(caught.exception))
        self.assertEqual(self.dest.read_text(), "old")  # nothing published, and no backup created either
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])

    def test_rm6_a_destination_absent_at_preflight_gets_no_backup(self):
        # The frozen plan is authoritative: a destination absent when the plan was made has NO backup (`None` means
        # never), so `_publish_file` cannot invent one after the fact.
        self.sync()
        self.assertEqual(self.dest.read_text(), '{"derived": true}')
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])
        # Positive control: a destination PRESENT in the plan does get its one planned backup.
        self.dest.write_text("old")
        self.sync()
        self.assertEqual(sorted(p.name for p in self.target.iterdir()),
                         ["opencode.json", "opencode.json.bak-" + self.STAMP])
        # And the publisher honours the frozen `None` directly: an existing destination is replaced with no backup.
        self.m._publish_file(self.staging / "opencode.json", self.dest, backup=None)
        self.assertEqual(sorted(p.name for p in self.target.iterdir()),
                         ["opencode.json", "opencode.json.bak-" + self.STAMP])
        self.assertEqual((self.target / ("opencode.json.bak-" + self.STAMP)).read_text(), "old")  # untouched


    def test_rm6_a_destination_inside_another_plans_destination_refuses_before_any_write(self):
        # Exact equality is not the only collision: another tree can plan a destination that LIES INSIDE this one's.
        # Whichever published first, the other would fail on a non-directory parent (or `os.replace` onto a directory)
        # - after the earlier tree had been written. `Path.parents` membership catches it, component-wise.
        nested = self.tmp / "nested-stage"
        (nested / "opencode.json").mkdir(parents=True)
        (nested / "opencode.json" / "child.json").write_text('{"nested": true}')
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.publish([(self.staging, self.target), (nested, self.target)], True)
        message = str(caught.exception)
        self.assertIn(str(self.dest), message)  # the ancestor path
        self.assertIn(str(self.dest / "child.json"), message)  # the descendant path
        self.assertIn(str(nested / "opencode.json" / "child.json"), message)  # and the nested source
        self.assertEqual(list(self.target.iterdir()), [])  # neither plan wrote anything

    def test_rm6_sibling_paths_that_share_a_prefix_are_not_an_overlap(self):
        # Positive control for the component-wise test: `<root>/foo` and `<root>/foobar` are siblings, and a
        # `startswith` check would refuse this legitimate pair.
        left, right = self.tmp / "left-stage", self.tmp / "right-stage"
        left.mkdir()
        right.mkdir()
        (left / "foo").write_text("left")
        (right / "foobar").write_text("right")
        self.m.publish([(left, self.target), (right, self.target)], True)
        self.assertEqual((self.target / "foo").read_text(), "left")
        self.assertEqual((self.target / "foobar").read_text(), "right")

    def test_r9_a_created_parent_directory_replaced_after_creation_is_refused_not_chmodd(self):
        # Round 8 finalised created directories by PATH: a directory renamed aside after its creation and a fresh one
        # put at the same path took the staged mode. The mode is now installed on the recorded inode only, so the swap
        # is refused and the substitute keeps the mode the operator gave it.
        (self.staging / "opencode.json").unlink()  # the only file is the nested one, so its parent is created here
        (self.staging / "prompts").mkdir()
        (self.staging / "prompts" / "p.md").write_text("p")
        os.chmod(self.staging / "prompts", 0o555)  # the staged mode a path-based chmod would have installed
        real, swapped = self.m._publish_file, []

        def wrapper(*args, **kwargs):  # interpose on the real publisher; no production hook or sentinel is involved
            created = real(*args, **kwargs)
            if not swapped and created:  # the FIRST call that creates a directory: swap it before finalisation
                swapped.append(True)
                for directory, _identity, _mode in created:
                    directory.rename(directory.with_name("moved-" + directory.name))
                    directory.mkdir(mode=0o700)
            return created

        with mock.patch.object(self.m, "_publish_file", wrapper):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertIn(str(self.target / "prompts"), str(caught.exception))
        self.assertIn("not the directory this run created", str(caught.exception))
        self.assertEqual(stat.S_IMODE((self.target / "prompts").lstat().st_mode), 0o700)  # substitute untouched
        self.assertFalse((self.target / "prompts" / "p.md").exists())  # nothing was written into it
        self.assertEqual((self.target / "moved-prompts" / "p.md").read_text(), "p")

    def test_r9_a_planned_directory_replaced_after_creation_is_refused_not_chmodd(self):
        # The legacy --out plan creates staged subdirectories in `publish`, not through `_publish_file`. That creation
        # records the inode too, so a directory swapped at the same path is refused there as well.
        (self.staging / "empty").mkdir()
        real, swapped = self.m._publish_file, []

        def wrapper(*args, **kwargs):
            created = real(*args, **kwargs)
            planned = self.target / "empty"
            if not swapped and planned.is_dir():
                swapped.append(True)
                planned.rename(self.target / "moved-empty")
                planned.mkdir(mode=0o700)
            return created

        with mock.patch.object(self.m, "_publish_file", wrapper):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.m.publish([(self.staging, self.target)], True, mirror_dirs=True)
        self.assertIn(str(self.target / "empty"), str(caught.exception))
        self.assertEqual(stat.S_IMODE((self.target / "empty").lstat().st_mode), 0o700)  # never chmod'd to the staged mode
        self.assertTrue((self.target / "moved-empty").is_dir())


REVIEWER_IDS = ("asi-review-risk", "asi-review-resilience", "asi-review-readability",
                "asi-review-reliability", "asi-review-refuter", "asi-review-validator")
# Pinned independently of the script's constant: a constant asserting itself would be tautological. OWNER-DECLARED (unit
# B2a brief, Q178 S2w), not machine-enumerated - no in-repo roster proves completeness, so an eighth built-in is unproven.
REVIEWER_BUILTINS = ("build", "general", "explore", "plan", "compaction", "title", "summary")
REVIEWER_MODEL = "opencode-go/glm-5.3"
REVIEWER_PROMPT = "Follow only the provider-materialized review prompt."
# The exact emitted agent set: the six reviewers and the seven neutralized built-ins (no wildcard row). Equality against this
# (never a filter) is what keeps a fifteenth entry from being hidden.
EXACT_AGENT_SET = set(REVIEWER_IDS) | set(REVIEWER_BUILTINS)  # mirrors the sandbox rule: exactly 13 rows
# Pinned independently of the script constant: the ownership record's name is a shipped contract, not an echo.
SIDECAR = ".reviewer-config.sha256"


# Frozen digests of the two B1 (a43fa99) reviewer shapes. The values were first taken from `_b1_reviewer_bytes`; they are
# now INDEPENDENTLY VERIFIED against the REAL script: a43fa99 was run on this exact fixture (prompts present, then the six
# reviewer prompts removed) and emitted these same sha256 digests, so a `dump`/emission-order drift still fails here.
# Regenerate both from the real script at the repo root with this one-line command:
# python3 -c "import hashlib,json,pathlib,subprocess,tempfile,types,tests.test_derive_v2_config as t; m=types.ModuleType('b1'); exec(subprocess.check_output(['git','show','a43fa99:scripts/derive-v2-config.py']),m.__dict__); s=t.reviewer_source(); a=pathlib.Path(tempfile.mkdtemp())/'a'; m.build_reviewer(s,a); print('prompts',hashlib.sha256((a/'opencode.json').read_bytes()).hexdigest()); c=json.loads((s/'opencode.json').read_text()); [c['agent'][n].pop('prompt',None) for n in t.REVIEWER_IDS]; (s/'opencode.json').write_text(json.dumps(c)); b=pathlib.Path(tempfile.mkdtemp())/'b'; m.build_reviewer(s,b); print('omitted',hashlib.sha256((b/'opencode.json').read_bytes()).hexdigest())"
FROZEN_B1_SHA256 = {"prompts": "c869cbca6b09ade99d9b391fb4d8fc14b2134dd26dba47bda20bcc553a82e766",
                    "omitted": "7a313b8c43927b7f0943fcbd9a5b6d78d1753de3ccfddd5786909ac74e185931"}


def tree_literal(base):
    """-> ({relpath: (mode, sha256)} for files, {relpath: mode} for directories) under `base`, lexically ordered."""
    files, dirs = {}, {}
    for path in sorted(Path(base).rglob("*")):
        info = os.lstat(path)
        rel = path.relative_to(base).as_posix()
        if stat.S_ISDIR(info.st_mode):
            dirs[rel] = stat.S_IMODE(info.st_mode)
        else:
            files[rel] = (stat.S_IMODE(info.st_mode), hashlib.sha256(path.read_bytes()).hexdigest())
    return files, dirs


class MainModeDescriptorPublish(unittest.TestCase):
    """B3d: main mode validates the pinned parent and the live name BEFORE any no-op, stages every leaf before the first
    rename, and renames with both operands held as descriptors. Each test that hooks a step asserts the hook fired."""

    STAMP = "20260101T000000.000001"

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.staging = self.tmp / "stage"
        self.staging.mkdir()
        (self.staging / "opencode.json").write_text('{"derived": true}')
        self.target = self.tmp / "target"
        self.target.mkdir()
        self.dest = self.target / "opencode.json"

    def sync(self, target=None):
        with mock.patch.object(self.m, "datetime", _FixedClock(self.STAMP)):
            return self.m.sync(self.staging, target or self.target, apply=True)

    def test_t1_a_parent_swapped_before_the_work_dir_mkdir_is_refused(self):
        # The pinned parent is renamed aside and a substitute takes its path BEFORE the run's work-dir `mkdir`. Every
        # operand is descriptor-bound, so nothing may land in the substitute and the run must refuse.
        self.dest.write_text("old")
        aside, fired, real = self.tmp / "aside", [], self.m.secrets.token_hex

        def swapping(size):
            if not fired:
                fired.append(True)
                self.target.rename(aside)
                self.target.mkdir()
            return real(size)

        with mock.patch.object(self.m.secrets, "token_hex", swapping):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertEqual(len(fired), 1)  # the injection fired before the destination work-dir mkdir
        self.assertIn("is no longer the directory this run pinned", str(caught.exception))
        self.assertEqual(list(self.target.iterdir()), [])  # the substitute received nothing
        self.assertEqual((aside / "opencode.json").read_text(), "old")  # and the pinned dir kept the live file

    def test_t2_a_pre_pin_inode_swap_is_refused_not_read_as_a_no_op(self):
        # Identical bytes under a NEW inode: a `dest.read_bytes()` comparison cannot see it and skips the file. The live
        # file is read through the pin and compared with the inode the plan recorded, so the swap is refused.
        self.sync()  # the derived bytes, with no backup
        before = self.dest.read_bytes()
        twin = self.tmp / "twin.json"
        twin.write_bytes(before)
        real, fired = self.m._create_missing_parent_dirs, []

        def swapping(*args, **kwargs):
            if not fired:
                fired.append(True)
                os.replace(twin, self.dest)  # same bytes, different inode
            return real(*args, **kwargs)

        with mock.patch.object(self.m, "_create_missing_parent_dirs", swapping):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertEqual(len(fired), 1)
        self.assertIn("changed after it was validated", str(caught.exception))
        self.assertEqual(self.dest.read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])  # no backup was invented

    def test_t3_every_rename_holds_both_operands_as_descriptors(self):
        self.dest.write_text("old")
        real, calls = self.m.os.replace, []

        def recording(src, dst, *args, **kwargs):
            calls.append((kwargs.get("src_dir_fd"), kwargs.get("dst_dir_fd")))
            return real(src, dst, *args, **kwargs)

        with mock.patch.object(self.m.os, "replace", recording):
            self.sync()
        self.assertEqual(len(calls), 2)  # the backup, then the live file
        self.assertTrue(all(src is not None and dst is not None for src, dst in calls), calls)

    def test_t4a_a_leftover_16_hex_work_dir_is_refused_before_the_no_op_decision(self):
        self.sync()  # identical bytes on the next run: without the preflight that run is a silent no-op
        scratch = self.target / (".derive-v2-" + "0123456789abcdef")
        scratch.mkdir()
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn(str(scratch), str(caught.exception))
        self.assertIn("scratch entry", str(caught.exception))
        self.assertTrue(scratch.is_dir())  # never deleted

    def test_t4b_a_leftover_legacy_mkdtemp_work_dir_is_refused_too(self):
        self.sync()
        legacy = Path(tempfile.mkdtemp(prefix=".derive-v2-", dir=str(self.target)))  # the previous spelling
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn(str(legacy), str(caught.exception))
        self.assertIn("scratch entry", str(caught.exception))

    def test_t5_a_live_file_carrying_a_user_xattr_is_refused(self):
        self.dest.write_text("old")
        try:
            os.setxattr(self.dest, "user.derive_canary", b"1")
        except OSError as err:
            self.skipTest(f"this filesystem has no user xattrs ({err.strerror or err})")
        self.assertEqual(os.listxattr(self.dest), ["user.derive_canary"])  # positive control: the probe sees it
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn("extended attribute", str(caught.exception))
        self.assertEqual(self.dest.read_text(), "old")  # untouched

    def test_t5b_an_inherited_default_acl_on_a_staged_leaf_is_refused(self):
        # The live file is xattr-free; the PARENT's default ACL is inherited at creation, so the staged leaves carry
        # `system.posix_acl_access` the live file never had. Only checking the live file would publish them.
        self.dest.write_text("old")
        entries = [0x01, 0x04, 0x10, 0x20]  # user::rwx, group::rwx, mask::rwx, other::r-x
        blob = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", tag, 0o7 if tag != 0x20 else 0o5, 0xFFFFFFFF)
                                               for tag in entries)
        try:
            os.setxattr(self.target, "system.posix_acl_default", blob)
        except OSError as err:
            self.skipTest(f"this filesystem has no POSIX default ACLs ({err.strerror or err})")
        probe = self.target / "probe.bin"
        probe.write_bytes(b"x")
        inherited = os.listxattr(probe)
        probe.unlink()
        self.assertIn("system.posix_acl_access", inherited)  # positive control: the ACL really propagates
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn("the staged", str(caught.exception))
        self.assertIn("system.posix_acl_access", str(caught.exception))
        self.assertEqual(self.dest.read_text(), "old")

    def test_t6_the_installed_file_keeps_the_source_ns_times(self):
        # Both ns values must survive the publish. They are set RECENT and with atime > mtime so relatime does not rewrite
        # atime on the run's own read: the assertion is about the exact values, and it held before this unit too.
        src = self.staging / "opencode.json"
        now = time.time_ns()
        os.utime(src, ns=(now, now - 5_000_000_000))
        self.sync()
        info = os.lstat(self.dest)
        self.assertEqual(info.st_mtime_ns, now - 5_000_000_000)
        self.assertEqual(info.st_atime_ns, now)

    def test_t7_a_parent_this_run_created_is_pinned_and_its_identity_matched(self):
        (self.staging / "opencode.json").unlink()
        (self.staging / "prompts").mkdir()
        (self.staging / "prompts" / "p.md").write_text("p")
        real, seen = self.m._pin_parent, []

        def recording(parent):
            pinned = real(parent)
            seen.append((Path(parent), pinned[1]))
            return pinned

        with mock.patch.object(self.m, "_pin_parent", recording):
            self.sync()
        created = self.target / "prompts"
        self.assertIn(created, [parent for parent, _ident in seen])
        info = os.lstat(created)
        self.assertEqual([ident for parent, ident in seen if parent == created], [(info.st_dev, info.st_ino)])
        self.assertEqual((created / "p.md").read_text(), "p")
        # Positive control for the same check: the created parent swapped BEFORE the pin is refused.
        second, aside = self.tmp / "second", self.tmp / "aside"
        second.mkdir()
        fired = []

        def swapping(parent):
            if Path(parent) == second / "prompts" and not fired:
                fired.append(True)
                (second / "prompts").rename(aside)
                (second / "prompts").mkdir()
            return real(parent)

        with mock.patch.object(self.m, "_pin_parent", swapping):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync(second)
        self.assertEqual(len(fired), 1)
        self.assertIn("not the directory this run created", str(caught.exception))
        self.assertEqual(list((second / "prompts").iterdir()), [])

    def test_t8_a_genuine_no_op_announces_no_replacement_and_a_link_is_never_skipped(self):
        self.sync()
        before = (os.lstat(self.dest).st_ino, self.dest.read_bytes())
        out = io.StringIO()
        with redirect_stdout(out):
            self.sync()
        self.assertIn(f"[derive-v2] unchanged {self.dest}", out.getvalue())
        self.assertNotIn("[derive-v2] replace", out.getvalue())  # a no-op is never announced as a replacement
        self.assertNotIn("[derive-v2] write", out.getvalue())
        self.assertEqual((os.lstat(self.dest).st_ino, self.dest.read_bytes()), before)
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])
        # And the no-op is only reached through a VALID name: the same bytes behind a link made after the plan refuse.
        outside = self.tmp / "outside.json"
        outside.write_bytes(before[1])
        real, fired = self.m._create_missing_parent_dirs, []

        def linking(*args, **kwargs):
            if not fired:
                fired.append(True)
                self.dest.unlink()
                self.dest.symlink_to(outside)
            return real(*args, **kwargs)

        with mock.patch.object(self.m, "_create_missing_parent_dirs", linking):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertEqual(len(fired), 1)
        self.assertIn(str(self.dest), str(caught.exception))  # refused by name, never read through as a no-op
        self.assertTrue(self.dest.is_symlink())
        self.assertEqual(outside.read_bytes(), before[1])  # nothing was written through it

    def main_args(self, root):
        src = main_source(root)
        sandbox = root / "sb"
        empty_tool_table(sandbox / "opencode/plugins/lib")
        target = root / "cfg" / "config" / "opencode"
        return src, sandbox, target

    def test_t9_an_unchanged_second_run_writes_nothing(self):
        root = self.tmp / "t9"
        src, sandbox, target = self.main_args(root)
        args = ["--source", str(src), "--sandbox-repo", str(sandbox), "--target", str(target), "--apply"]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(self.m.main(list(args)), 0)
        first = tree_literal(target)
        inodes = {path: os.lstat(path).st_ino for path in target.rglob("*")}
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(self.m.main(list(args)), 0)
        self.assertEqual(tree_literal(target), first)  # byte- and mode-identical
        self.assertEqual({path: os.lstat(path).st_ino for path in target.rglob("*")}, inodes)  # no inode replaced
        self.assertEqual(list(target.glob("**/*.bak-*")), [])  # and no backup
        self.assertEqual(list(target.glob("**/.derive-v2-*")), [])  # and no scratch left

    # Captured on `53089a0`; Q179 U4a re-captured `opencode.json` because the derived plugin entry became an exact
    # `a@1.0.0` pin instead of `a@~1.0.0`. Re-capture on any later change to the derived bytes.
    T10_FILES = {
        "AGENTS.md": (0o644, "a54ff182c7e8acf56acfd6e4b9c3ff41e2c41a31c9b211b2deb9df75d9a478f9"),
        "cli.json": (0o644, "e18b61096c71742bbc364689cb42b67e64d9b9c725980d3d8f794f178e39ff02"),
        "opencode.json": (0o644, "9f02df9f46d998bae174bdf7bf00a859dfcc03bdeee597d2401d47b476c76b24"),
        "rate-limit-fallback.json": (0o644, "00904b78376429d1814a30329f191fb1eb99e9644258bd749ba8fe14a5df7100"),
        "skills/chained-pr/SKILL.md": (0o644, "327ebb7eedb7eff4d29972da8c0eb93ca6a237002e7258530e26d46fc897da22"),
        "skills/work-unit-commits/SKILL.md": (0o644, "f666fd7c765a56f139fefd64efcaa94974c6a48c345b896029891d61d7a02e20"),
        "systematic.jsonc": (0o644, "032e6c097cd7333adbe1decd6928eb36ad540d94d9e7ce698c799dbaf27b6076"),
        "WORKFLOW.md": (0o644, "c0b39da76abd2446022a9e41fa89e8e2eb3ecfb37d962befea1fea988c7b8461"),
    }
    T10_DIRS = {"skills": 0o755, "skills/chained-pr": 0o755, "skills/work-unit-commits": 0o755}
    T10_HOME_FILES = {".config/opencode/systematic.jsonc":
                      (0o644, "032e6c097cd7333adbe1decd6928eb36ad540d94d9e7ce698c799dbaf27b6076")}
    T10_HOME_DIRS = {".config": 0o755, ".config/opencode": 0o755}

    def test_t10_the_whole_tree_and_directory_modes_match_the_pre_change_literal(self):
        # The literal asserts MODES, and modes are umask-dependent (the fixture's own files are created before the run, and
        # derive installs the staged source's mode), so this test pins its own umask instead of inheriting the host's.
        previous = os.umask(0o022)
        self.addCleanup(os.umask, previous)
        root = self.tmp / "t10"
        src, sandbox, target = self.main_args(root)
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--sandbox-repo", str(sandbox),
                            "--target", str(target), "--apply"],
                           capture_output=True, text=True, env={**os.environ, "HOME": "/home/pinned-t10"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(tree_literal(target), (self.T10_FILES, self.T10_DIRS))
        self.assertEqual(tree_literal(target.parent / "home"), (self.T10_HOME_FILES, self.T10_HOME_DIRS))


class B3dFingerprint(unittest.TestCase):
    """B3d-1: one whole-inode fingerprint at each bind point. Every injection asserts it fired, and the run refused."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.stage = self.tmp / "stage"
        self.stage.mkdir()
        (self.stage / "opencode.json").write_text('{"derived": true}')
        self.target = self.tmp / "target"
        self.target.mkdir()
        self.dest = self.target / "opencode.json"

    def sync(self):
        with mock.patch.object(self.m, "datetime", _FixedClock("20260101T000000.000001")):
            return self.m.sync(self.stage, self.target, apply=True)

    def refuse(self, mutate, hook="replace", owner=None, needle=None, after=False):
        """Run one sync with `mutate` injected ONCE at `hook` -> the refusal message."""
        fired, holder = [], owner or self.m.os
        real = getattr(holder, hook)

        def wrapper(*args, **kwargs):
            if not after:
                if not fired:
                    fired.append(True)
                    mutate()
                return real(*args, **kwargs)
            result = real(*args, **kwargs)
            if not fired:
                fired.append(True)
                mutate()
            return result

        with mock.patch.object(holder, hook, wrapper), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertEqual(len(fired), 1)
        if needle:
            self.assertIn(needle, str(caught.exception))
        return str(caught.exception)

    def test_1_a_live_chmod_before_the_rename_is_refused(self):
        self.dest.write_text("old")
        self.refuse(lambda: os.chmod(self.dest, 0o600), needle="changed after it was validated")
        self.assertEqual(self.dest.read_text(), "old")

    def test_2_a_same_size_rewrite_with_the_mtime_restored_is_refused(self):
        self.dest.write_bytes(b"old")
        info = os.lstat(self.dest)

        def rewrite():
            time.sleep(0.02)  # the FS reports an unchanged ctime inside one clock tick, so the write must cross one
            self.dest.write_bytes(b"OLd")
            os.utime(self.dest, ns=(info.st_atime_ns, info.st_mtime_ns))

        self.refuse(rewrite, needle="changed after it was validated")

    def test_3_a_hardlink_added_before_the_rename_is_refused(self):
        self.dest.write_text("old")
        self.refuse(lambda: os.link(self.dest, self.tmp / "hardlink"), needle="changed after it was validated")

    def test_4_a_live_xattr_before_the_rename_is_refused(self):
        self.dest.write_text("old")
        probe = self.tmp / "probe"
        probe.write_bytes(b"x")
        try:
            os.setxattr(probe, "user.derive_probe", b"1")
        except OSError as err:
            self.skipTest(f"this filesystem has no user xattrs ({err.strerror or err})")
        self.assertEqual(os.listxattr(probe), ["user.derive_probe"])  # positive control

        def tagging():
            time.sleep(0.02)  # same clock-tick guard as test 2: only ctime can carry an xattr write
            os.setxattr(self.dest, "user.derive_canary", b"1")

        self.refuse(tagging, needle="changed after it was validated")

    def test_5_an_equal_bytes_inode_swap_is_refused_on_both_paths(self):
        self.sync()  # the derived bytes are installed: the next run takes the no-op path
        twin = self.tmp / "twin"
        twin.write_bytes(self.dest.read_bytes())
        self.refuse(lambda: os.replace(twin, self.dest), hook="_read_pinned_live", owner=self.m, after=True,
                    needle="changed after it was validated")
        self.dest.write_bytes(b"old")
        other = self.tmp / "other"
        other.write_bytes(b"old")
        self.refuse(lambda: os.replace(other, self.dest), hook="_read_pinned_live", owner=self.m, after=True,
                    needle="changed after it was validated")

    def test_6_a_parent_swap_after_the_no_op_read_is_refused(self):
        self.sync()
        aside = self.tmp / "aside"

        def swapping():
            self.target.rename(aside)
            self.target.mkdir()

        self.refuse(swapping, hook="_read_pinned_live", owner=self.m, after=True,
                    needle="no longer the directory this run pinned")
        self.assertEqual(list(self.target.iterdir()), [])  # the substitute received nothing

    def test_7_a_plan_time_lstat_error_refuses_instead_of_being_swallowed(self):
        self.dest.write_text("old")
        fired, armed, real, reason = [], [], os.lstat, self.m._unsafe_destination_reason

        def arming(path):
            # Arm only AFTER the destination's own safety probe returned, so the fault cannot be consumed by the
            # ancestor scan inside it: `_linked_ancestor` swallows OSError, and on a Python whose Path.lstat goes
            # through os.lstat that scan would eat a fault aimed at the plan-time stat.
            outcome = reason(path)
            if Path(path) == self.dest:
                armed.append(True)
            return outcome

        def failing(path, *args, **kwargs):
            if armed and not fired and str(path) == str(self.dest):
                fired.append(True)
                raise PermissionError(13, "denied")
            return real(path, *args, **kwargs)

        with mock.patch.object(self.m, "_unsafe_destination_reason", arming), \
                mock.patch.object(self.m.os, "lstat", failing), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertEqual(len(fired), 1, "the plan-time lstat injection did not fire")
        self.assertIn("cannot stat the destination", str(caught.exception))
        self.assertEqual(self.dest.read_text(), "old")

    def test_7b_an_unreadable_ancestor_refuses_instead_of_reading_as_no_symlink(self):
        fired, real = [], Path.lstat

        # Patch Path.lstat, not os.lstat: Python 3.13 also calls os.lstat in other path functions.
        def failing(path, *args, **kwargs):
            if str(path) == str(self.target):
                fired.append(True)
                raise PermissionError(13, "denied")
            return real(path, *args, **kwargs)

        with mock.patch.object(self.m.Path, "lstat", failing), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertTrue(fired, "the ancestor lstat injection did not fire")
        self.assertIn("cannot check", str(caught.exception))
        self.assertFalse(self.dest.exists())

    def test_8_a_staged_xattr_is_refused_in_main_mode_but_the_reviewer_still_publishes(self):
        blob = struct.pack("<I", 2) + b"".join(struct.pack("<HHI", tag, 0o7 if tag != 0x20 else 0o5, 0xFFFFFFFF)
                                               for tag in (0x01, 0x04, 0x10, 0x20))
        self.dest.write_text("old")  # created BEFORE the ACL, so only the STAGED leaves inherit it
        try:
            os.setxattr(self.target, "system.posix_acl_default", blob)
        except OSError as err:
            self.skipTest(f"this filesystem has no POSIX default ACLs ({err.strerror or err})")
        with self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertIn("system.posix_acl_access", str(caught.exception))
        self.assertIn("the staged file", str(caught.exception))  # the STAGED leaf is the refused subject, not the live file
        reviewer = self.tmp / "reviewer"
        reviewer.mkdir()
        os.setxattr(reviewer, "system.posix_acl_default", blob)
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = self.m.main(["--source", str(reviewer_source(self.tmp / "rv")), "--reviewer",
                                "--target", str(reviewer), "--apply"])
        self.assertEqual(code, 0)  # the inherited ACL must not newly refuse the B3c reviewer publish
        self.assertTrue((reviewer / "opencode.json").is_file())

    def test_9_a_live_mutation_at_the_fsync_hook_is_refused(self):
        self.dest.write_text("old")
        self.refuse(lambda: os.chmod(self.dest, 0o640), hook="fsync", needle="changed after it was validated")

    def test_10_a_late_failure_names_the_file_already_published(self):
        (self.stage / "opencode.json").unlink()
        (self.stage / "a.json").write_text('{"a": true}')
        (self.stage / "b.json").write_text('{"b": true}')
        real, calls = os.replace, []

        def failing(src, dst, *args, **kwargs):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError(5, "I/O error")
            return real(src, dst, *args, **kwargs)

        with mock.patch.object(self.m.os, "replace", failing):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.sync()
        self.assertEqual(len(calls), 2)
        self.assertIn("already published", str(caught.exception))
        self.assertIn(str(self.target / "a.json"), str(caught.exception))  # the first file really landed

    def test_11_a_same_size_write_during_the_live_read_is_refused(self):
        self.dest.write_bytes(b"old")

        def rewriting():
            time.sleep(0.02)  # same clock-tick guard: the post-read fstat must see the write
            self.dest.write_bytes(b"OLd")

        self.refuse(rewriting, hook="pread", after=True, needle="changed while it was read")

    def test_12_a_clean_run_publishes_and_the_second_is_a_no_op(self):
        self.sync()
        self.assertEqual(self.dest.read_text(), '{"derived": true}')
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.json"])
        inode, out = os.lstat(self.dest).st_ino, io.StringIO()
        with redirect_stdout(out):
            self.sync()
        self.assertIn(f"[derive-v2] unchanged {self.dest}", out.getvalue())
        self.assertEqual(os.lstat(self.dest).st_ino, inode)

    def test_15_a_finalise_failure_names_the_file_already_published(self):
        (self.stage / "opencode.json").unlink()
        (self.stage / "prompts").mkdir()
        (self.stage / "prompts" / "p.md").write_text("p")

        def failing(record):
            raise self.m.DeriveError("refusing to set the mode of a directory")

        with mock.patch.object(self.m, "_finalise_dir", failing), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        message = str(caught.exception)
        self.assertIn("refusing to set the mode", message)
        self.assertIn("already published", message)  # the landed file is named, never a zero publish
        self.assertIn(str(self.target / "prompts" / "p.md"), message)
        self.assertEqual((self.target / "prompts" / "p.md").read_text(), "p")

    def test_16_the_reviewer_publish_is_unchanged_with_the_main_mode_checks_absent(self):
        # Reviewer mode keeps its previous shape: `_bind_staged` and the plan-time `_fingerprint` must never run there.
        def fatal(*args, **kwargs):
            raise AssertionError("a main-mode-only B3d-1 check ran in reviewer mode")

        reviewer = self.tmp / "reviewer"
        reviewer.mkdir()
        with mock.patch.object(self.m, "_bind_staged", fatal), mock.patch.object(self.m, "_fingerprint", fatal), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            code = self.m.main(["--source", str(reviewer_source(self.tmp / "rv")), "--reviewer",
                                "--target", str(reviewer), "--apply"])
        self.assertEqual(code, 0)
        self.assertTrue((reviewer / "opencode.json").is_file())

    def test_17_a_landed_file_never_leaves_the_inner_zero_publish_claim(self):
        (self.stage / "opencode.json").unlink()
        (self.stage / "a.json").write_text('{"a": true}')
        (self.stage / "b.json").write_text('{"b": true}')
        real, fired = self.m._publish_file, []

        def wrapper(src, dest, *args, **kwargs):
            result = real(src, dest, *args, **kwargs)
            if not fired:  # plant the OTHER planned file after the first one really landed
                fired.append(True)
                (self.target / ("b.json" if Path(dest).name == "a.json" else "a.json")).write_text("late")
            return result

        with mock.patch.object(self.m, "_publish_file", wrapper), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertEqual(len(fired), 1)
        message = str(caught.exception)
        self.assertNotIn("nothing was published", message)  # the refusal must not deny the file that landed
        self.assertIn("already published", message)
        self.assertIn("a.json", message)
        self.assertIn("b.json", message)

    def test_18_a_finalise_oserror_names_the_landed_file(self):
        (self.stage / "opencode.json").unlink()
        (self.stage / "prompts").mkdir()
        (self.stage / "prompts" / "p.md").write_text("p")
        real, fired = os.fchmod, []

        def failing(fd, mode):
            if stat.S_ISDIR(os.fstat(fd).st_mode):  # the directory finalisation, never a staged leaf
                if not fired:
                    fired.append(True)
                    raise OSError(5, "I/O error")
            return real(fd, mode)

        with mock.patch.object(self.m.os, "fchmod", failing), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertEqual(len(fired), 1)
        message = str(caught.exception)
        self.assertIn("already published", message)
        self.assertIn(str(self.target / "prompts" / "p.md"), message)
        self.assertEqual((self.target / "prompts" / "p.md").read_text(), "p")

    def test_19_a_failed_scratch_rmdir_is_reported_with_the_published_files(self):
        real, fired = os.rmdir, []

        def failing(path, *args, **kwargs):
            if ".derive-v2-" in str(path) and not fired:
                fired.append(True)
                raise OSError(16, "Device or resource busy")
            return real(path, *args, **kwargs)

        with mock.patch.object(self.m.os, "rmdir", failing), self.assertRaises(self.m.DeriveError) as caught:
            self.sync()
        self.assertEqual(len(fired), 1)
        message = str(caught.exception)
        self.assertIn(".derive-v2-", message)
        self.assertIn("files were published", message)
        self.assertIn(str(self.dest), message)
        self.assertEqual(self.dest.read_text(), '{"derived": true}')
        self.assertTrue(list(self.target.glob(".derive-v2-*")))  # the leftover stays and is named

    def test_20_the_scratch_scan_is_main_mode_only(self):
        scratch = self.target / (".derive-v2-" + "0123456789abcdef")
        scratch.mkdir(mode=0o700)
        info = os.lstat(self.target)
        approved = {"opencode.json": None, self.m.REVIEWER_SIDECAR_NAME: None, "root": (info.st_dev, info.st_ino)}
        self.m.publish([(self.stage, self.target)], True, fresh_mode=0o600, approved=approved)
        self.assertEqual(self.dest.read_text(), '{"derived": true}')  # the reviewer path publishes past the entry
        self.assertTrue(scratch.is_dir())  # and leaves it alone
        with self.assertRaises(self.m.DeriveError) as caught:  # main mode still refuses the same leftover
            self.sync()
        self.assertIn("derive scratch entry", str(caught.exception))


def walk_leaves(value, path=()):
    """Yield (escaped key path, leaf) for every non-dict leaf under `value`, used to prove no allow/ask survives."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from walk_leaves(item, (*path, key))
    else:
        yield ".".join(str(part) for part in path), value


def grants(value):
    """-> [(path, leaf)] for every leaf that is an effective allow/ask: exactly False and "deny" are safe."""
    return [(path, leaf) for path, leaf in walk_leaves(value) if not (leaf is False or leaf == "deny")]


def reviewer_source(root=None, mutate=None):
    """A tempfile canonical config with six IDENTICAL reviewer identities plus discovery canaries."""
    src = Path(root or tempfile.mkdtemp()) / "gc"
    src.mkdir(parents=True)
    agents = {}
    for name in REVIEWER_IDS:
        agents[name] = {"description": name, "hidden": True, "mode": "subagent", "model": REVIEWER_MODEL,
                        "variant": "high", "prompt": REVIEWER_PROMPT,
                        "tools": {"*": False, "bash": False, "task": False},
                        "permission": {"bash": "deny", "task": {"*": "deny"}}}
    # Canonical prompt bytes are REQUIRED evidence for every built-in too: the projection carries them verbatim or
    # refuses, so the shared fixture states them for all seven and a test that needs an omission removes one locally.
    for name in REVIEWER_BUILTINS:
        agents[name] = {"prompt": f"canonical {name} prompt bytes :: keep exactly\n", "disabled": True}
    config = {
        "$schema": "https://opencode.ai/config.json",
        # No extra agent by default: a canonical name outside the six and the seven is emitted neutralized (O1).
        "agent": {**agents},
        "permission": {"read": {"*": "allow", "**/.env": "deny"}, "bash": "deny", "grep": "ask", "task": {"*": "deny"}},
        "provider": {
            "opencode-go": {"options": {"apiKey": "{env:POOL_PROXY_KEY}", "baseURL": "http://127.0.0.1:8788/v1"},
                            "models": {"glm-5.3": {"name": "GLM-5.3"}, "unused-model": {"name": "Unused"}}},
            "kinver": {"options": {"apiKey": "local-proxy"}, "models": {"professional": {"name": "professional"}}},
        },
        "share": "enabled",
        "compaction": {"auto": True},
        "plugin": ["some-plugin@1.0.0"],
    }
    if mutate:
        mutate(config)
    (src / "opencode.json").write_text(json.dumps(config))
    for name in ("plugins", "prompts", "skills", "mcp"):
        (src / name).mkdir()
        (src / name / "canary.txt").write_text("COPY-CANARY")
    (src / "cli.json").write_text("{}")
    return src


class ReviewerBuilder(unittest.TestCase):
    """The reviewer builder is its own projection: six identities, referenced providers, denies only."""

    def setUp(self):
        self.m = load()
        self.src = reviewer_source()
        self.out = Path(tempfile.mkdtemp()) / "reviewer"

    def build(self):
        self.m.build_reviewer(self.src, self.out)
        return json.loads((self.out / "opencode.json").read_text())

    def refuse(self, mutate, *needles):
        src = reviewer_source(mutate=mutate)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(src, self.out)
        message = str(caught.exception)
        for needle in needles:
            self.assertIn(needle, message)
        self.assertFalse((self.out / "opencode.json").exists())  # refusals happen before any write
        return message

    def refuse_builtin(self, name, entry, *needles):
        """The canonical built-in `name` is set to `entry`; the projection must refuse, naming it and the defect."""
        return self.refuse(lambda c: c["agent"].__setitem__(name, entry), name, *needles)

    def accept_builtin(self, name, entry):
        """-> the emitted config when the canonical built-in `name` is `entry`, which must be accepted."""
        src = reviewer_source(mutate=lambda c: c["agent"].__setitem__(name, entry))
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        return json.loads((out / "opencode.json").read_text())

    def test_the_fixture_is_accepted_by_the_positive_path(self):  # positive control for every refusal below
        self.assertEqual(set(self.build()["agent"]), EXACT_AGENT_SET)

    # --- T1: the emitted neutralized shape, proven structurally ------------------------------------------------
    def test_every_builtin_is_emitted_neutralized_and_there_is_no_wildcard_row(self):
        # Launcher rule 1 (DISABLE+DENY): every built-in entry carries disable:true AND a deny, never `hidden` as a
        # substitute. Launcher rule 3 (prompt bytes; relayed prose with TWO readings - (A) a stripped built-in prompt may
        # fall back to a runtime default prompt, i.e. an auxiliary model call, (B) the reviewers keep theirs): the stricter
        # satisfiable reading is taken - canonical built-in prompt bytes are carried VERBATIM where supplied, never invented.
        canonical = json.loads((self.src / "opencode.json").read_text())["agent"]
        got = self.build()
        deny_keys = set(got["permission"])
        self.assertEqual(len(got["agent"]), 13)  # six reviewers + seven built-ins, exactly
        self.assertNotIn("*", got["agent"])
        for name in REVIEWER_BUILTINS:
            entry = got["agent"][name]
            expected = {"disable", "disabled", "tools", "permission"}
            canonical_prompt = canonical.get(name, {}).get("prompt")
            if isinstance(canonical_prompt, str) and canonical_prompt:
                expected.add("prompt")
            self.assertEqual(set(entry), expected, name)  # no extra key at all
            self.assertIs(entry["disable"], True, name)  # disable is present and true, on every entry
            self.assertIs(entry["disabled"], True, name)
            self.assertEqual(entry["tools"], {"*": False, "task": False}, name)  # a deny is present
            self.assertEqual(set(entry["permission"]), deny_keys, name)
            self.assertEqual(entry["permission"]["task"], {"*": "deny"}, name)
            for key, effect in entry["permission"].items():
                if key != "task":
                    self.assertEqual(effect, "deny", f"{name}.{key}")
            # Prompt bytes: carried verbatim where canonical has them, absent where it does not (nothing invented).
            if "prompt" in expected:
                self.assertEqual(entry["prompt"], canonical_prompt, name)  # byte-identical, never stripped/truncated
            else:
                self.assertNotIn("prompt", entry, name)
            # Shape only: no capability binding beyond the prompt. Runtime effect (no tool / no aux call) is unproven
            # here; it belongs to the S2a activation checklist, not to this emission test.
            for forbidden in ("model", "variant", "description", "mode", "hidden"):
                self.assertNotIn(forbidden, entry, f"{name}.{forbidden}")

    def test_the_reviewers_keep_their_provider_materialised_prompt_bytes(self):
        # Launcher rule 3, reading B by evidence: each reviewer identity carries the canonical prompt verbatim.
        got = self.build()
        for name in REVIEWER_IDS:
            self.assertIn("prompt", got["agent"][name], name)
            self.assertEqual(got["agent"][name]["prompt"], REVIEWER_PROMPT, name)

    def test_a_missing_or_empty_prompt_refuses_for_a_builtin_and_a_reviewer_alike(self):
        # Prompt bytes are REQUIRED evidence, not a preference: the projection carries canonical bytes verbatim or
        # refuses. A neutralized built-in with no prompt, an empty one, and a reviewer identity with no or empty prompt all refuse - none is invented, defaulted or copied.
        cases = ((lambda c: c["agent"]["build"].pop("prompt"), "build"),
                 (lambda c: c["agent"]["summary"].update(prompt=""), "summary"),
                 (lambda c: c["agent"]["asi-review-risk"].pop("prompt"), "asi-review-risk"),
                 (lambda c: c["agent"]["asi-review-validator"].update(prompt=""), "asi-review-validator"))
        for mutate, name in cases:
            with self.subTest(name=name):
                self.refuse(mutate, name, "prompt")

    def test_the_whole_emitted_config_keeps_no_allow_or_ask_leaf(self):
        got = self.build()
        offenders = []
        for name, entry in got["agent"].items():
            offenders.extend(f"{name}.{path}" for path, _ in grants(entry.get("tools")))
            offenders.extend(f"{name}.{path}" for path, _ in grants(entry.get("permission")))
        self.assertEqual(offenders, [])
        self.assertEqual(set(got["permission"].values()), {"deny"})
        self.assertNotIn('"allow"', json.dumps(got))  # no allow anywhere in the emitted bytes
        self.assertNotIn('"ask"', json.dumps(got))
        self.assertNotIn("*", got["agent"])  # no wildcard row: the sandbox refuses it

    def test_the_six_reviewers_keep_their_own_b1_binding(self):
        got = self.build()
        for name in REVIEWER_IDS:
            self.assertEqual(got["agent"][name]["model"], REVIEWER_MODEL, name)
            self.assertEqual(got["agent"][name]["variant"], "high", name)
            self.assertEqual(json.dumps(got["agent"][name]).count("glm-5.3"), 1, name)  # one emission per selection

    def test_the_neutralization_count_is_a_derivation_note_and_not_a_config_key(self):
        notes = self.m.build_reviewer(self.src, self.out)
        self.assertTrue(any("neutralized 7 built-in agent(s)" in note for note in notes), notes)
        self.assertFalse(any("wildcard" in note for note in notes), notes)
        got = json.loads((self.out / "opencode.json").read_text())
        self.assertEqual(set(got), {"$schema", "agent", "provider", "permission", "plugins", "mcp", "share",
                                    "compaction"})  # top-level shape unchanged: the count is never a config key

    # --- T2: unknown canonical inventory blocks activation -----------------------------------------------------
    def test_an_unknown_canonical_agent_is_dropped_with_a_note(self):
        # Replaces the O1 "emitted neutralized" test: the sandbox accepts exactly 13 rows, so the agent is dropped.
        def mutate(c):
            c["agent"]["gentle-orchestrator"] = {
                "mode": "primary", "prompt": "SECRET PROMPT", "model": "opencode-go/glm-5.3",
                "tools": {"*": True}, "permission": {"grep": "allow", "bash": "ask"}}
        src = reviewer_source(mutate=mutate)
        notes = self.m.build_reviewer(src, self.out)
        text = (self.out / "opencode.json").read_text()
        self.assertEqual(set(json.loads(text)["agent"]), EXACT_AGENT_SET)
        self.assertNotIn("gentle-orchestrator", text)
        self.assertNotIn("SECRET PROMPT", text)
        self.assertTrue(any("dropped 1 other canonical agent" in n and "gentle-orchestrator" in n for n in notes), notes)
        # control: with no extra agent there is no drop note
        notes = self.m.build_reviewer(self.src, Path(tempfile.mkdtemp()) / "r")
        self.assertFalse(any("dropped" in n and "other canonical" in n for n in notes), notes)

    def test_an_unknown_canonical_agent_that_is_not_an_object_refuses_and_escapes_the_name(self):
        name = "ghost\n\x1b[31mforged"
        message = self.refuse(lambda c: c["agent"].__setitem__(name, "allow"), "ghost", "not an object")
        self.assertNotIn("\x1b", message)
        self.assertNotIn("\n", message)

    def test_a_malformed_agents_map_still_refuses(self):
        self.refuse(lambda c: c.__setitem__("agent", ["gentle-orchestrator"]), "no agent map")

    def test_the_six_identities_are_unchanged_by_other_canonical_agents(self):
        # Positive control: with an extra agent whose permission keys are already in the union, the six identity
        # entries are byte-identical to the build without it.
        base = self.build()
        other = Path(tempfile.mkdtemp()) / "reviewer"
        src = reviewer_source(mutate=lambda c: c["agent"].__setitem__(
            "gentle-orchestrator", {"mode": "primary", "permission": {"grep": "allow", "bash": "ask"}}))
        self.m.build_reviewer(src, other)
        got = json.loads((other / "opencode.json").read_text())
        for name in REVIEWER_IDS:
            self.assertEqual(json.dumps(got["agent"][name], sort_keys=True),
                             json.dumps(base["agent"][name], sort_keys=True), name)
        self.assertNotIn("gentle-orchestrator", base["agent"])  # control: absent without the canonical entry

    def test_the_pinned_builtin_inventory_is_the_owner_declared_exact_set(self):
        # Pinned on the test side as its own exact set, so a drift in either direction fails rather than following the
        # script. The authority is the owner brief, not a machine enumeration: completeness is unproven here (see the
        # comment on the test-side constant), so this pins what was declared, not what a runtime contains.
        self.assertEqual(tuple(self.m.REVIEWER_BUILTINS),
                         ("build", "general", "explore", "plan", "compaction", "title", "summary"))
        self.assertEqual(set(self.m.REVIEWER_BUILTINS), set(REVIEWER_BUILTINS))
        self.assertEqual(len(self.m.REVIEWER_BUILTINS), 7)
        self.assertEqual(set(self.m.REVIEWER_IDENTITIES) & set(self.m.REVIEWER_BUILTINS), set())

    def test_top_level_canonical_allows_are_not_gate_triggers(self):
        # The gate scans canonical AGENT entries only: the fixture's global `read` allow-map and `grep: ask` must not
        # refuse, because the emitted top-level map is hardcoded all-deny, so the gate would over-refuse them.
        src = reviewer_source()
        canonical = json.loads((src / "opencode.json").read_text())
        self.assertEqual(canonical["permission"]["read"], {"*": "allow", "**/.env": "deny"})  # control: an allow leaf
        self.assertEqual(canonical["permission"]["grep"], "ask")  # control: an ask leaf
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["permission"].values()), {"deny"})  # hardcoded all-deny, no canonical effect survives

    # --- T3: a built-in that carries a grant is emitted neutralized with no canonical field (owner 10/12/26) -----
    def assert_neutral_without_canonical_fields(self, name, entry, *canaries):
        got = self.accept_builtin(name, entry)["agent"][name]
        self.assertEqual(got["disable"], True)
        self.assertEqual(got["disabled"], True)
        self.assertEqual(got["tools"], {"*": False, "task": False})
        self.assertNotIn("prompt", got)
        self.assertEqual(got["permission"].pop("task"), {"*": "deny"})
        self.assertEqual(set(got["permission"].values()), {"deny"})
        text = json.dumps(got)
        for canary in ('"allow"', '"ask"', "SECRET", *canaries):
            self.assertNotIn(canary, text)

    def test_a_builtin_with_an_allow_scalar_permission_is_emitted_neutralized(self):
        self.assert_neutral_without_canonical_fields(
            "build", {"permission": {"bash": "allow"}, "prompt": "SECRET prompt", "model": "SECRET/model"})

    def test_a_builtin_with_an_ask_scalar_permission_is_emitted_neutralized(self):
        self.assert_neutral_without_canonical_fields("title", {"permission": {"read": "ask"}, "prompt": "SECRET"})

    def test_a_builtin_with_a_nested_ask_under_a_deny_map_is_emitted_neutralized(self):
        self.assert_neutral_without_canonical_fields(
            "general", {"tools": {"*": False, "bash": {"*": "deny", "src/**": "ask"}}, "permission": {"bash": "deny"}})

    def test_a_builtin_with_a_truthy_tool_leaf_is_emitted_neutralized(self):
        self.assert_neutral_without_canonical_fields(
            "explore", {"tools": {"*": True}, "permission": {"bash": "deny"}, "prompt": "SECRET"})

    def test_an_absent_builtin_is_emitted_neutralized_with_no_prompt(self):
        for name in REVIEWER_BUILTINS:
            with self.subTest(name=name):
                src = reviewer_source(mutate=lambda c: c["agent"].pop(name))
                out = Path(tempfile.mkdtemp()) / "reviewer"
                self.m.build_reviewer(src, out)
                got = json.loads((out / "opencode.json").read_text())["agent"][name]
                self.assertEqual(set(got), {"disable", "disabled", "tools", "permission"})
                self.assertEqual(got["tools"], {"*": False, "task": False})
                self.assertEqual(set(v for k, v in got["permission"].items() if k != "task"), {"deny"})

    def test_a_builtin_with_a_list_valued_tools_entry_refuses(self):
        self.refuse_builtin("plan", {"tools": ["bash"], "permission": {"bash": "deny"}},
                            "tools is not an object", "<list>")

    def test_a_builtin_with_an_unknown_string_leaf_is_emitted_neutralized(self):
        # An unparsed leaf still counts as a grant, so the entry is replaced; its value is never copied.
        self.assert_neutral_without_canonical_fields("summary", {"permission": {"bash": "yes-CANARY"}}, "yes-CANARY")

    def test_a_hidden_only_builtin_refuses_because_hidden_is_not_disabled(self):
        # Its own test with its own needle: a subtest shared with another guard could pass on the wrong refusal.
        self.refuse_builtin("plan", {"hidden": True}, "hidden is not disabled")

    def test_an_empty_builtin_entry_refuses(self):
        self.refuse_builtin("build", {}, "cannot be shown neutralized")

    def test_a_mode_only_builtin_entry_refuses(self):
        self.refuse_builtin("summary", {"mode": "subagent"}, "cannot be shown neutralized")

    def test_a_non_object_builtin_entry_refuses(self):
        self.refuse_builtin("title", "disabled", "not an object", "<str>")

    def test_a_hostile_builtin_effect_is_never_copied_and_the_cli_stays_quiet(self):
        # The hostile effect belongs to a grant-carrying built-in, so it is replaced and never reaches output.
        src = reviewer_source(Path(tempfile.mkdtemp()), mutate=lambda c: c["agent"].__setitem__(
            "build", {"permission": {"bash": "allow\n\x1b[31mhostile-CANARY"}}))
        out = Path(tempfile.mkdtemp()) / "out"
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out", str(out)],
                           capture_output=True, text=True,
                           env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for text in (r.stdout, r.stderr, (out / "opencode.json").read_text()):
            self.assertNotIn("hostile-CANARY", text)
            self.assertNotIn("\x1b", text)

    def test_a_long_unknown_effect_is_never_copied(self):
        canary = "SECRET-EFFECT-" + "z" * 64
        self.assert_neutral_without_canonical_fields("build", {"permission": {"bash": canary}}, canary)

    def test_a_hidden_builtin_with_a_disable_flag_is_accepted(self):
        got = self.accept_builtin("compaction", {"hidden": True, "disabled": True, "prompt": "canonical"})
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)
        self.assertNotIn("hidden", got["agent"]["compaction"])  # the fresh entry carries no canonical field

    def test_a_builtin_with_enabled_false_is_accepted(self):
        got = self.accept_builtin("general", {"enabled": False, "prompt": "canonical"})
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)

    def test_a_builtin_with_deny_only_maps_is_accepted(self):
        def mutate(c):
            for name in REVIEWER_BUILTINS:
                c["agent"][name] = {"tools": {"*": False, "task": False},
                                    "permission": {"bash": "deny", "task": {"*": "deny"}},
                                    "prompt": f"canonical {name} prompt"}
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        self.assertEqual(set(json.loads((out / "opencode.json").read_text())["agent"]), EXACT_AGENT_SET)

    def test_a_builtin_prompt_canary_never_reaches_the_cli_diagnostics(self):
        # The gate detail reaches stderr, so a canonical built-in's prompt/description are never quoted back, and the
        # refusal stays exactly one line even though the canary is long.
        canary = "SECRET-BUILTIN-PROMPT-" + "x" * 32

        def mutate(c):
            c["agent"]["general"] = {"hidden": True, "prompt": canary, "description": canary}

        src = reviewer_source(Path(tempfile.mkdtemp()), mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "out"
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out", str(out)],
                           capture_output=True, text=True, env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertIn("general", r.stderr)  # the built-in is still named so the owner can reconcile
        for text in (r.stdout, r.stderr):
            self.assertNotIn("SECRET-BUILTIN-PROMPT", text)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)
        self.assertFalse((out / "opencode.json").exists())

    def test_only_the_six_identities_and_referenced_providers_are_emitted(self):
        got = self.build()
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)
        self.assertEqual(set(got["provider"]), {"opencode-go"})  # kinver is canonical but unreferenced
        self.assertEqual(set(got["provider"]["opencode-go"]["models"]), {"glm-5.3"})  # unused-model dropped
        self.assertEqual(got["provider"]["opencode-go"]["options"]["apiKey"], "{env:POOL_PROXY_KEY}")
        self.assertEqual(got["plugins"], [])
        self.assertEqual(got["mcp"], {})
        self.assertEqual(got["share"], "disabled")
        self.assertIs(got["compaction"]["auto"], False)
        self.assertNotIn("default_agent", got)

    def test_the_global_permission_map_denies_every_key_in_the_union(self):
        got = self.build()
        self.assertTrue({"read", "bash", "grep", "task"} <= set(got["permission"]))
        self.assertEqual(set(got["permission"].values()), {"deny"})
        for name, agent in got["agent"].items():
            self.assertIs(agent["tools"]["*"], False, name)
            self.assertIs(agent["tools"]["task"], False, name)
            self.assertEqual(agent["permission"]["task"], {"*": "deny"}, name)

    def test_an_allow_or_ask_bearing_canonical_agent_emits_denies_only(self):
        # Positive control: the fixture really does carry allows and asks (global and agent level), so a projection
        # that merely extended the canonical permission map would let them through.
        def mutate(c):
            c["permission"]["edit"] = "allow"
            c["permission"]["webfetch"] = "ask"
            for name in REVIEWER_IDS:
                c["agent"][name]["permission"] = {"bash": "allow", "edit": "allow", "webfetch": "ask",
                                                  "task": {"*": "allow"}}

        src = reviewer_source(mutate=mutate)
        canonical = json.loads((src / "opencode.json").read_text())
        self.assertEqual(canonical["permission"]["edit"], "allow")  # control: the fixture carries an allow
        self.assertEqual(canonical["permission"]["webfetch"], "ask")  # ... and an ask
        for name in REVIEWER_IDS:
            self.assertEqual(canonical["agent"][name]["permission"]["bash"], "allow")
            self.assertEqual(canonical["agent"][name]["permission"]["webfetch"], "ask")
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["permission"].values()), {"deny"})
        self.assertTrue({"edit", "webfetch", "task"} <= set(got["permission"]))
        for name, agent in got["agent"].items():
            rules = agent["permission"]
            self.assertEqual(set(rules), set(got["permission"]), name)
            for key, effect in rules.items():
                self.assertEqual(effect, {"*": "deny"} if key == "task" else "deny", f"{name}.{key}")
            self.assertEqual(agent["tools"], {"*": False, "task": False}, name)
        self.assertNotIn("allow", json.dumps(got["agent"]))
        self.assertNotIn('"ask"', json.dumps(got["agent"]))

    def test_a_previous_reviewer_output_in_place_is_not_an_offence(self):
        # Positive control for the symlink-first reorder: a real, reviewer-shaped opencode.json from an earlier run is
        # the one pre-existing entry the projection intends to replace, so it must stay accepted.
        self.build()
        self.assertFalse((self.out / "opencode.json").is_symlink())
        self.assertEqual(set(self.build()["agent"]), EXACT_AGENT_SET)

    def test_a_current_rerun_is_owned_by_its_recorded_sidecar_hash(self):
        self.build()
        config, sidecar = self.out / "opencode.json", self.out / SIDECAR
        first = config.read_bytes()
        self.assertEqual(sidecar.read_text().strip(), hashlib.sha256(first).hexdigest())
        (self.out / (SIDECAR + ".bak-20260101T000000.000000")).write_text("old\n")  # publish backs up every replaced file
        self.assertEqual(set(self.build()["agent"]), EXACT_AGENT_SET)
        self.assertEqual(config.read_bytes(), first)
        self.assertEqual(sidecar.read_text().strip(), hashlib.sha256(first).hexdigest())
        self.assertEqual(self.m.REVIEWER_SIDECAR_NAME, SIDECAR)  # the pinned name is the shipped contract

    def test_a_genuine_b1_output_migrates_and_gains_a_sidecar(self):
        fresh = Path(tempfile.mkdtemp()) / "fresh"
        self.m.build_reviewer(self.src, fresh)
        current = (fresh / "opencode.json").read_bytes()
        for omit, variant in ((True, "omitted"), (False, "prompts")):  # B1's pre-prompt shape, then prompts present
            out = Path(tempfile.mkdtemp()) / "legacy"
            out.mkdir()
            legacy = self.m._b1_reviewer_bytes(json.loads(current))[1 if omit else 0]
            # Frozen pin (see FROZEN_B1_SHA256): drift in the reconstruction fails here instead of redefining "legacy".
            self.assertEqual(hashlib.sha256(legacy).hexdigest(), FROZEN_B1_SHA256[variant], variant)
            self.assertEqual(set(json.loads(legacy)["agent"]), set(REVIEWER_IDS))
            (out / "opencode.json").write_bytes(legacy)
            self.m.build_reviewer(self.src, out)
            self.assertEqual((out / "opencode.json").read_bytes(), current, omit)
            self.assertEqual((out / SIDECAR).read_text().strip(), hashlib.sha256(current).hexdigest(), omit)

    def test_a_single_byte_mutation_of_an_owned_config_is_refused_unchanged(self):
        self.build()
        path = self.out / "opencode.json"
        path.write_bytes(path.read_bytes().replace(b'"subagent"', b'"subagenT"', 1))
        mutated = path.read_bytes()
        sidecar = (self.out / SIDECAR).read_bytes() if (self.out / SIDECAR).exists() else None
        with self.assertRaises(self.m.DeriveError):
            self.m.build_reviewer(self.src, self.out)
        self.assertEqual(path.read_bytes(), mutated)
        self.assertEqual((self.out / SIDECAR).read_bytes() if sidecar is not None else None, sidecar)

    def test_an_agent_array_of_the_14_names_is_an_offence_not_a_prior_output(self):
        # FIX CYCLE 3 (source codex; regression from fix cycle 2): a JSON ARRAY of the 14 current names is NOT a prior
        # output shape. Cycle 2 matched `set(data.get("agent") or {})`, and `set()` of a JSON array yields its
        # ELEMENTS, so this array matched the 14-key object shape and was OVERWRITTEN (build_reviewer write, then
        # derive --apply publish). a43fa99 refused it. The damage on the pre-fix tree is this test failing with
        # destination_modified=True.
        names = sorted(EXACT_AGENT_SET)  # six reviewers + seven built-ins + "*" = the 14 current agent names
        self.out.mkdir()
        (self.out / "opencode.json").write_text(json.dumps({"agent": names, "plugins": [], "mcp": {}}))
        before = (self.out / "opencode.json").read_bytes()
        try:
            self.m.build_reviewer(self.src, self.out)
            refused = False
        except self.m.DeriveError:
            refused = True
        after = (self.out / "opencode.json").read_bytes()
        self.assertTrue(refused, f"an agent ARRAY must be refused, not overwritten; destination_modified={before != after}")
        self.assertEqual(before, after)  # a refusal that writes is not a refusal

    def test_a_foreign_14_entry_config_without_a_sidecar_is_refused_unchanged(self):
        empty = {name: {} for name in EXACT_AGENT_SET}
        enabled = {**empty, "build": {"mode": "primary", "tools": {"bash": True}, "permission": {"bash": "allow"}}}
        for agent in (empty, enabled):
            out = Path(tempfile.mkdtemp()) / "foreign"
            out.mkdir()
            (out / "opencode.json").write_text(json.dumps({"agent": agent, "plugins": [], "mcp": {}}))
            before = (out / "opencode.json").read_bytes()
            with self.assertRaises(self.m.DeriveError):
                self.m.build_reviewer(self.src, out)
            self.assertEqual((out / "opencode.json").read_bytes(), before)
            self.assertFalse((out / SIDECAR).exists())

    def test_a_sidecar_mismatch_is_refused_unchanged(self):
        self.build()
        config = (self.out / "opencode.json").read_bytes()
        (self.out / SIDECAR).write_text("0" * 64 + "\n")
        with self.assertRaises(self.m.DeriveError):
            self.m.build_reviewer(self.src, self.out)
        self.assertEqual((self.out / "opencode.json").read_bytes(), config)
        self.assertEqual((self.out / SIDECAR).read_text(), "0" * 64 + "\n")

    def test_a_config_without_a_sidecar_is_refused_unless_it_is_exact_b1(self):
        self.build()
        (self.out / SIDECAR).unlink(missing_ok=True)
        before = (self.out / "opencode.json").read_bytes()
        with self.assertRaises(self.m.DeriveError):
            self.m.build_reviewer(self.src, self.out)  # a genuine CURRENT output is still not B1
        self.assertEqual((self.out / "opencode.json").read_bytes(), before)
        self.assertFalse((self.out / SIDECAR).exists())

    def test_a_noncanonical_or_orphan_sidecar_is_refused_unchanged(self):
        # CANONICAL RECORD is BYTES: exactly `<64 lowercase hex>\n`. An uppercase digest, an extra byte, a missing
        # newline, leading whitespace and undecodable bytes all refuse (no `.strip()` normalisation), and so does an
        # ORPHAN sidecar whose config is ABSENT (it owns nothing; NO opencode.json may be created). Every case leaves
        # the destination, the sidecar - and an absent config - literally as they were.
        self.build()
        good = (self.out / SIDECAR).read_bytes()
        config = (self.out / "opencode.json").read_bytes()
        cases = (("orphan", None, good), ("uppercase", config, good.decode().upper().encode()),
                 ("extra-byte", config, good + b"x"), ("no-newline", config, good.rstrip(b"\n")),
                 ("leading-space", config, b" " + good), ("undecodable", config, b"\xff" + good))
        for label, body, sidecar in cases:
            with self.subTest(label):
                out = Path(tempfile.mkdtemp()) / "sidecar"
                out.mkdir()
                if body is not None:
                    (out / "opencode.json").write_bytes(body)
                (out / SIDECAR).write_bytes(sidecar)
                if label == "undecodable":  # a decode failure must not escape as a traceback past the CLI's DeriveError
                    r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--reviewer",
                                        "--out", str(out)], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
                    self.assertIn(SIDECAR, r.stderr)  # the escaped sidecar path names the defect, bytes never echoed
                else:
                    with self.assertRaises(self.m.DeriveError) as caught:
                        self.m.build_reviewer(self.src, out)
                    self.assertIn(SIDECAR, str(caught.exception))
                self.assertEqual((out / SIDECAR).read_bytes(), sidecar)  # sidecar bytes literally identical after
                if body is None:
                    self.assertFalse((out / "opencode.json").exists())  # and NO config was created for the orphan
                else:
                    self.assertEqual((out / "opencode.json").read_bytes(), body)  # destination unchanged

    def test_it_copies_no_source_discovery_entries(self):
        self.build()
        names = {p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()}
        self.assertEqual(names, {"opencode.json", SIDECAR})  # the sidecar is ours, by design; no source file is copied
        self.assertIn("COPY-CANARY", (self.src / "plugins" / "canary.txt").read_text())  # control: canary exists

    def test_it_is_deterministic(self):
        first = Path(tempfile.mkdtemp()) / "one"
        second = Path(tempfile.mkdtemp()) / "two"
        self.m.build_reviewer(self.src, first)
        self.m.build_reviewer(self.src, second)
        self.assertEqual((first / "opencode.json").read_bytes(), (second / "opencode.json").read_bytes())

    def test_it_resolves_no_environment_credential(self):
        with mock.patch.dict(os.environ, {"POOL_PROXY_KEY": "sk-CANARY-SECRET"}):
            self.build()
        text = (self.out / "opencode.json").read_text()
        self.assertIn("{env:POOL_PROXY_KEY}", text)
        self.assertNotIn("sk-CANARY-SECRET", text)

    def test_a_missing_identity_refuses_and_names_it(self):
        self.refuse(lambda c: c["agent"].pop("asi-review-refuter"), "asi-review-refuter")

    def test_an_extra_review_identity_refuses_and_names_it(self):
        def mutate(c):
            c["agent"]["asi-review-extra"] = dict(c["agent"]["asi-review-risk"])
        self.refuse(mutate, "asi-review-extra")

    def test_divergent_models_are_each_resolved_and_emitted(self):
        # No pin and no equality rule: two identities may name different models, and each is resolved and named by its
        # own identity. HY4 is a second model in the same provider, so the emitted model set is exactly what was named.
        def mutate(c):
            c["provider"]["opencode-go"]["models"]["hy4"] = {"name": "HY4"}
            c["agent"]["asi-review-validator"]["model"] = "opencode-go/hy4"
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["provider"]["opencode-go"]["models"]), {"glm-5.3", "hy4"})
        self.assertEqual(got["agent"]["asi-review-validator"]["model"], "opencode-go/hy4")
        self.assertEqual(got["agent"]["asi-review-risk"]["model"], REVIEWER_MODEL)
        self.assertEqual({agent["variant"] for name, agent in got["agent"].items() if name in REVIEWER_IDS}, {"high"})
        for builtin in REVIEWER_BUILTINS:
            self.assertNotIn("variant", got["agent"][builtin], builtin)  # built-ins carry no variant to select

    def test_an_absent_variant_stays_absent_and_others_keep_theirs(self):
        # An absent key is not defaulted, nulled or written as "<missing>": it simply is not emitted for that identity.
        def mutate(c):
            c["agent"]["asi-review-refuter"].pop("variant")
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)
        self.assertNotIn("variant", got["agent"]["asi-review-refuter"])
        self.assertEqual(got["agent"]["asi-review-risk"]["variant"], "high")

    def test_all_six_absent_variants_are_equal(self):
        # An absent variant is a shape each identity may have on its own: all six absent is the ordinary case, and the
        # projection emits no variant key for any of them rather than inventing one.
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name].pop("variant", None)
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)
        self.assertNotIn("variant", got["agent"]["asi-review-risk"])

    def test_a_literal_missing_variant_marker_is_preserved_verbatim_not_read_as_absence(self):
        # "<missing>" is a variant a canonical config can actually hold, and the projection preserves shapes rather
        # than normalizing them: five identities carry that literal and one omits the key, so the literal must be
        # emitted for the five and the key must stay absent for the refuter. No value is invented for the absent one,
        # and the literal is not rewritten to a null/"" substitution.
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["variant"] = "<missing>"
            c["agent"]["asi-review-refuter"].pop("variant")
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)
        for name in REVIEWER_IDS:
            if name == "asi-review-refuter":
                self.assertNotIn("variant", got["agent"][name], name)
            else:
                self.assertEqual(got["agent"][name]["variant"], "<missing>", name)
        self.assertNotIn('"<missing>": null', json.dumps(got))

    def test_an_unresolvable_model_refuses(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = "anthropic-x/gemini-4-neon"
        self.refuse(mutate, "anthropic-x/gemini-4-neon")

    def test_a_literal_credential_in_an_emitted_provider_entry_refuses(self):
        def mutate(c):
            c["provider"]["opencode-go"]["options"]["apiKey"] = "literal-secret"
        self.refuse(mutate, "apiKey")

    def test_a_file_reference_in_a_reviewer_prompt_refuses(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["prompt"] = "Read {file:./prompt.md}"
        self.refuse(mutate, "{file:")

    def test_a_refusal_never_prints_the_prompt_or_description_text(self):
        # The refusal detail reaches stderr on a refused run, so a prompt (agent-authored, possibly long or sensitive)
        # must be reported by identity and fingerprint, never quoted. A description is free text too and is not part
        # of the refusal at all. The refusal is a real one: variant=5 is a shape the projection cannot emit.
        prompt_canary = "SECRET-PROMPT-" + "x" * 400
        description_canary = "SECRET-DESCRIPTION-" + "y" * 400

        def mutate(c):
            validator = c["agent"]["asi-review-validator"]
            validator["prompt"] = prompt_canary
            validator["description"] = description_canary
            validator["variant"] = 5

        src = reviewer_source(mutate=mutate)
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(self.m.DeriveError) as caught:
                self.m.build_reviewer(src, self.out)
        message = str(caught.exception)
        for text in (message, stderr.getvalue()):
            self.assertNotIn("SECRET-PROMPT", text)  # no prompt text, not even a prefix
            self.assertNotIn("SECRET-DESCRIPTION", text)  # and no description text either
        for needle in ("asi-review-validator", "variant", "<int>"):  # identity, field and the shape stay readable
            self.assertIn(needle, message)
        self.assertNotIn("5", message)  # the raw wrong-type value is not quoted back
        self.assertFalse((self.out / "opencode.json").exists())  # refusals happen before any write

    def test_render_prompt_pins_the_exact_presence_length_and_digest(self):
        # _render_prompt is the diagnostic the old prompt-equality detail relied on and T5 still needs: an exact digest
        # is pinned so the text is provably reported by fingerprint and by nothing else.
        text = "Follow only the provider-materialized review prompt."
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        self.assertEqual(self.m._render_prompt(text), f"<present len={len(text)} sha256={digest}>")
        empty = hashlib.sha256(b"").hexdigest()
        self.assertEqual(self.m._render_prompt(""), f"<present len=0 sha256={empty}>")
        self.assertEqual(self.m._render_prompt(None), "<absent>")
        self.assertNotIn(text, self.m._render_prompt(text))  # the text itself never appears

    def test_render_effect_short_strings_are_type_only_and_never_echo_the_value(self):
        # The short-string branch of `_render_effect` is the only path a refused built-in's short effect takes. Escaping
        # stops terminal injection but says nothing about disclosure, so the value is redacted to TYPE only; the long
        # branch keeps length+digest (`test_a_long_unknown_effect_is_reported_by_digest_not_quoted`).
        hostile = "ask\n\x1b[31mSHORT-CANARY"
        self.assertLessEqual(len(hostile), 32)  # control: this really is the short-string branch
        rendered = self.m._render_effect(hostile)
        self.assertEqual(rendered, "<str>")
        self.assertNotIn("SHORT-CANARY", rendered)
        self.assertNotIn("\x1b", rendered)
        self.assertNotIn("\n", rendered)

    def test_render_variant_renders_absence_and_literals_distinctly(self):
        # Absence, an empty string, null and every wrong type each keep their own marker, and only a real non-empty string
        # is shown as data. The markers stay DISTINCT so a refusal still says which shape was written, while no wrong-type
        # value is quoted back (the detail reaches stderr on a refused run).
        self.assertEqual(self.m._render_variant(self.m._MISSING), "<missing>")
        self.assertEqual(self.m._render_variant("high"), "'high'")
        self.assertEqual(self.m._render_variant(""), "<empty-string>")
        self.assertEqual(self.m._render_variant(None), "<null>")
        self.assertEqual(self.m._render_variant(5), "<int>")
        self.assertEqual(self.m._render_variant([]), "<list>")
        self.assertEqual(self.m._render_variant({}), "<dict>")
        self.assertEqual(self.m._render_variant(True), "<bool>")
        shapes = (self.m._MISSING, "high", "", None, 5, [], {}, True)
        self.assertEqual(len({self.m._render_variant(value) for value in shapes}), len(shapes))  # all eight distinct
        self.assertNotEqual(self.m._render_variant(self.m._MISSING), self.m._render_variant("<missing>"))

    def test_a_present_variant_that_is_not_a_non_empty_string_refuses_by_identity_and_value(self):
        # Only a present, non-empty string is a variant V2 can carry. Each other shape is refused by identity, field and
        # the SHAPE of the value: the type stays readable, and the raw wrong-type value is never quoted back because the
        # refusal detail reaches stderr on a refused run. Nothing here reaches the entry copy.
        for value in ("", None, 5, [], True, False, 0, {}):
            with self.subTest(value=value):
                def mutate(c, value=value):
                    c["agent"]["asi-review-validator"]["variant"] = value
                src = reviewer_source(mutate=mutate)
                out = Path(tempfile.mkdtemp()) / "reviewer"
                with self.assertRaises(self.m.DeriveError) as caught:
                    self.m.build_reviewer(src, out)
                message = str(caught.exception)
                self.assertIn("asi-review-validator", message)
                self.assertIn("variant", message)
                marker = ("<empty-string>" if value == "" else
                          "<null>" if value is None else f"<{type(value).__name__}>")
                self.assertIn(marker, message)  # the shape is still named
                if not isinstance(value, str):
                    self.assertNotIn(repr(value), message)  # the raw wrong-type value never reaches the diagnostic
                self.assertFalse((out / "opencode.json").exists())  # refusals happen before any write

    def test_a_nested_variant_is_validated_by_the_same_rule_as_the_top_level_one(self):
        # A model OBJECT may carry its own `variant`. It is checked by the SAME helper as the agent-level field, so a
        # nested null/""/wrong type refuses by identity and by WHICH SOURCE carried it, and the raw wrong-type value is
        # never quoted back into a diagnostic that reaches stderr.
        for value, marker in ((None, "<null>"), ("", "<empty-string>"), (5, "<int>"), ([], "<list>"), ({}, "<dict>")):
            with self.subTest(value=value):
                def mutate(c, value=value):
                    c["agent"]["asi-review-validator"].pop("variant")
                    c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "glm-5.3",
                                                                   "variant": value}
                src = reviewer_source(mutate=mutate)
                out = Path(tempfile.mkdtemp()) / "reviewer"
                stderr = io.StringIO()
                with redirect_stderr(stderr):
                    with self.assertRaises(self.m.DeriveError) as caught:
                        self.m.build_reviewer(src, out)
                message = str(caught.exception)
                self.assertIn("asi-review-validator", message)
                self.assertIn("model.variant", message)  # the refusal names the nested source, not just the field
                self.assertIn(marker, message)  # and names the shape it found
                if value is not None and value != "":
                    for text in (message, stderr.getvalue()):
                        self.assertNotIn(repr(value), text)  # no raw wrong-type value anywhere in the diagnostics
                self.assertFalse((out / "opencode.json").exists())  # refusals happen before any write

    def test_a_top_level_and_nested_variant_conflict_refuses_naming_both_sources(self):
        # Which place V2 honours is unspecified, so a silent precedence would emit a projection whose selected variant
        # the operator never stated. Both sources are named so the operator can reconcile them.
        def mutate(c):
            c["agent"]["asi-review-validator"]["variant"] = "high"
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "glm-5.3",
                                                           "variant": "medium"}
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(src, out)
        message = str(caught.exception)
        self.assertIn("asi-review-validator", message)
        self.assertIn("conflict", message)
        self.assertIn("model.variant", message)
        self.assertIn("'high'", message)  # the agent-level source
        self.assertIn("'medium'", message)  # the nested source
        self.assertFalse((out / "opencode.json").exists())

    def test_equal_top_level_and_nested_variants_are_accepted_and_emitted_once(self):
        # Equal values state one selection twice, so there is no conflict: the projection accepts it and emits the
        # variant once, through the agent-level field it selected, rather than echoing the same value twice.
        def mutate(c):
            c["agent"]["asi-review-validator"]["variant"] = "high"
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "glm-5.3",
                                                           "variant": "high"}
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        agent = json.loads((out / "opencode.json").read_text())["agent"]["asi-review-validator"]
        self.assertEqual(agent["variant"], "high")
        self.assertNotIn("variant", agent["model"])  # no second copy of the same selection
        self.assertEqual(json.dumps(agent).count('"high"'), 1)

    def test_a_model_object_without_a_nested_variant_is_accepted_and_invents_none(self):
        # Positive control for the nested rule: an ABSENT nested key stays absent at both levels. No default, no null
        # and no "<missing>" placeholder is written for an identity that states no variant at all.
        def mutate(c):
            c["agent"]["asi-review-validator"].pop("variant")
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "glm-5.3"}
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        agent = got["agent"]["asi-review-validator"]
        self.assertNotIn("variant", agent)  # nothing at the agent level
        self.assertEqual(agent["model"], {"providerID": "opencode-go", "id": "glm-5.3"})  # and nothing inside the object
        self.assertNotIn("<missing>", json.dumps(got))

    def test_a_nested_only_variant_is_accepted_and_kept_where_the_operator_put_it(self):
        # A nested-only variant is the operator's single stated selection: it is validated, accepted, and not hoisted
        # into a field the operator did not write, nor duplicated.
        def mutate(c):
            c["agent"]["asi-review-validator"].pop("variant")
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "glm-5.3",
                                                           "variant": "high"}
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        agent = json.loads((out / "opencode.json").read_text())["agent"]["asi-review-validator"]
        self.assertNotIn("variant", agent)  # no invented agent-level key
        self.assertEqual(agent["model"]["variant"], "high")
        self.assertEqual(json.dumps(agent).count('"high"'), 1)

    def test_a_variant_of_one_space_is_accepted_and_preserved_exactly(self):
        # " " is a non-empty string, so it is not the projection's business to trim or reject it: it is carried verbatim.
        def mutate(c):
            c["agent"]["asi-review-validator"]["variant"] = " "
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(got["agent"]["asi-review-validator"]["variant"], " ")

    def test_all_six_empty_variants_refuse_before_any_write(self):
        # Every identity carries "" — equal to each other, so the removed equality rule accepted them and normal-mode
        # `drop_v2_unsupported` would have deleted the key. In the reviewer projection an empty variant is a REFUSAL, not
        # a deletion: the builder never calls drop_v2_unsupported, so the six equal empty strings must refuse and leave
        # the source and the staging tree untouched.
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["variant"] = ""
        src = reviewer_source(mutate=mutate)
        before = (src / "opencode.json").read_bytes()
        out = Path(tempfile.mkdtemp()) / "reviewer"
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(src, out)
        message = str(caught.exception)
        self.assertIn("variant", message)
        self.assertTrue(any(name in message for name in REVIEWER_IDS), message)
        self.assertEqual((src / "opencode.json").read_bytes(), before)  # the canonical source is never rewritten
        self.assertFalse((out / "opencode.json").exists())  # and no staging opencode.json was written

    def test_an_unresolvable_model_is_refused_by_its_own_identity(self):
        # The refuter alone names a model no provider defines: the refusal names the refuter, not a "they differ" summary.
        def mutate(c):
            c["agent"]["asi-review-refuter"]["model"] = "anthropic-x/gemini-4-neon"
        self.refuse(mutate, "asi-review-refuter", "anthropic-x/gemini-4-neon")

    def test_the_risk_identity_alone_unresolvable_refuses_with_the_risk_name(self):
        # A provider outside the canonical map and outside the system-credential allowlist still refuses, and the
        # refusal is the risk identity's model resolution, not a set mismatch.
        def mutate(c):
            c["agent"]["asi-review-risk"]["model"] = "anthropic-x/gemini-4-neon"
        self.refuse(mutate, "asi-review-risk", "anthropic-x/gemini-4-neon", "not a provider object")

    def test_a_present_null_or_non_object_builtin_refuses_while_a_missing_key_neutralizes(self):
        for name in ("build", "general"):
            for value in (None, "disabled", []):
                with self.subTest(name=name, value=value):
                    self.refuse_builtin(name, value, name)
        src = reviewer_source(mutate=lambda c: c["agent"].pop("build"))  # control: a missing key is emitted neutral
        self.m.build_reviewer(src, Path(tempfile.mkdtemp()) / "reviewer")

    def test_a_google_model_object_with_credentials_is_refused_and_nothing_leaks(self):
        model = {"providerID": "google", "modelID": "gemini-4-neon",
                 "options": {"apiKey": "SECRET-KEY-VALUE", "headers": {"x-key": "SECRET-HDR"}},
                 "baseURL": "http://SECRET-HOST"}
        message = self.refuse(lambda c: c["agent"]["asi-review-risk"].__setitem__("model", model), "asi-review-risk")
        for canary in ("SECRET-KEY-VALUE", "SECRET-HDR", "SECRET-HOST"):
            self.assertNotIn(canary, message)

    def test_the_system_credential_allowlist_is_exactly_google(self):
        self.assertEqual(tuple(self.m.REVIEWER_SYSTEM_CREDENTIAL_PROVIDERS), ("google",))

    def test_a_google_model_is_accepted_and_no_provider_entry_is_copied_for_it(self):
        def mutate(c):
            c["agent"]["asi-review-risk"]["model"] = "google/gemini-4-neon"
        src = reviewer_source(mutate=mutate)
        self.m.build_reviewer(src, self.out)
        got = json.loads((self.out / "opencode.json").read_text())
        self.assertEqual(got["agent"]["asi-review-risk"]["model"], "google/gemini-4-neon")
        self.assertNotIn("google", got["provider"])  # no provider object, option or credential for it
        self.assertIn("opencode-go", got["provider"])  # positive control: the other identities' provider remains

    def test_a_resolvable_model_does_not_mask_an_invalid_variant(self):
        # hy4 IS defined here, so model resolution would succeed. The variant refusal must still name the validator on its
        # own: it may not depend on the removed model/variant/prompt equality detail or on resolution order.
        def mutate(c):
            c["provider"]["opencode-go"]["models"]["hy4"] = {"name": "HY4"}
            c["agent"]["asi-review-validator"]["model"] = "opencode-go/hy4"
            c["agent"]["asi-review-validator"]["variant"] = 5
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(src, out)
        message = str(caught.exception)
        self.assertIn("asi-review-validator", message)
        self.assertIn("variant", message)
        self.assertNotIn("differ in model", message)  # the removed equality summary is gone

    def test_divergent_prompts_are_accepted_and_carried_verbatim(self):
        # Prompt equality is no longer a requirement: each identity keeps its own prompt bytes, unnormalized.
        prompts = {name: f"prompt for {name} :: keep bytes exactly\n" for name in REVIEWER_IDS}

        def mutate(c):
            for name, text in prompts.items():
                c["agent"][name]["prompt"] = text
        src = reviewer_source(mutate=mutate)
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        for name, text in prompts.items():
            self.assertEqual(got["agent"][name]["prompt"], text, name)

    def test_a_preexisting_discovery_entry_refuses_and_names_it(self):
        self.out.mkdir(parents=True)
        (self.out / "plugins").mkdir()
        (self.out / "plugins" / "stale.ts").write_text("x")
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, self.out)
        self.assertIn("plugins", str(caught.exception))
        self.assertFalse((self.out / "opencode.json").exists())


class ReviewerHardening(unittest.TestCase):
    """Tier-4 codex findings H1/H2/M1/M2/M3/M4: the reviewer projection refuses a redirecting path, honours only reviewed
    agent fields, requires a real model reference, and never invents a wildcard allow for an absent global key."""

    def setUp(self):
        self.m = load()
        self.src = reviewer_source()
        self.tmp = Path(tempfile.mkdtemp())

    def build(self, out=None):
        out = Path(out or self.tmp / "reviewer")
        self.m.build_reviewer(self.src, out)
        return json.loads((out / "opencode.json").read_text())

    def refuse(self, mutate, *needles):
        src = reviewer_source(mutate=mutate)
        out = self.tmp / "refused"
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(src, out)
        for needle in needles:
            self.assertIn(needle, str(caught.exception))
        self.assertFalse((out / "opencode.json").exists())  # refusals happen before any write
        return caught.exception

    # --- H1a: a symlinked staging root is refused before any write -------------------------------------------------
    def test_h1a_a_symlinked_staging_root_is_refused_before_any_write(self):
        real = self.tmp / "real"
        real.mkdir()
        link = self.tmp / "linked-root"
        link.symlink_to(real)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, link)
        self.assertIn("symlink", str(caught.exception))
        self.assertIn(str(link), str(caught.exception))
        self.assertEqual(list(real.iterdir()), [])  # nothing landed behind the link

    def test_h1a_a_symlinked_ancestor_of_the_staging_root_is_refused(self):
        real = self.tmp / "real-parent"
        (real / "out").mkdir(parents=True)
        link = self.tmp / "linked-parent"
        link.symlink_to(real)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, link / "out")
        self.assertIn(str(link), str(caught.exception))
        self.assertEqual([p for p in real.rglob("*") if p.is_file()], [])

    # --- H1b: a symlinked opencode.json at the staging root is refused --------------------------------------------
    def test_h1b_a_symlinked_staging_opencode_json_is_refused_and_nothing_written_through(self):
        out = self.tmp / "out"
        out.mkdir()
        outside = self.tmp / "outside" / "opencode.json"
        outside.parent.mkdir()
        before = '{"canonical": true}'
        outside.write_text(before)
        (out / "opencode.json").symlink_to(outside)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, out)
        self.assertIn(str(out / "opencode.json"), str(caught.exception))
        self.assertEqual(outside.read_text(), before)  # nothing was written through the link
        self.assertTrue((out / "opencode.json").is_symlink())  # and the link was not replaced

    def test_h1b_a_dangling_staging_opencode_json_symlink_is_refused(self):
        out = self.tmp / "out"
        out.mkdir()
        gone = self.tmp / "gone" / "opencode.json"
        (out / "opencode.json").symlink_to(gone)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, out)
        self.assertIn(str(out / "opencode.json"), str(caught.exception))
        self.assertFalse(gone.exists())  # the dangling target was not created

    # --- H1 main-branch root: build() refuses a symlinked staging root / opencode.json ----------------------------
    def test_h1_main_build_refuses_a_symlinked_staging_root(self):
        src = reviewer_source(self.tmp / "src")
        sandbox = self.tmp / "sb"
        live = self.tmp / "live"
        for name in ("work-unit-commits", "chained-pr"):
            (live / "skills" / name).mkdir(parents=True)
            (live / "skills" / name / "SKILL.md").write_text(name)
        real = self.tmp / "real"
        real.mkdir()
        link = self.tmp / "linked"
        link.symlink_to(real)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build(src, sandbox, link, self.tmp / "v2", gentle_ai_skills_dir=live)
        self.assertIn(str(link), str(caught.exception))
        self.assertEqual(list(real.iterdir()), [])

    def test_h1_main_build_refuses_a_symlinked_staging_opencode_json(self):
        src = reviewer_source(self.tmp / "src")
        sandbox = self.tmp / "sb"
        live = self.tmp / "live"
        for name in ("work-unit-commits", "chained-pr"):
            (live / "skills" / name).mkdir(parents=True)
            (live / "skills" / name / "SKILL.md").write_text(name)
        staging = self.tmp / "staging"
        staging.mkdir()
        outside = self.tmp / "outside.json"
        outside.write_text("keep")
        (staging / "opencode.json").symlink_to(outside)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build(src, sandbox, staging, self.tmp / "v2", gentle_ai_skills_dir=live)
        self.assertIn(str(staging / "opencode.json"), str(caught.exception))
        self.assertEqual(outside.read_text(), "keep")

    # --- H2: only allowlisted agent fields survive; the count is reported -----------------------------------------
    def test_h2_a_canonical_field_outside_the_allowlist_is_dropped_and_counted(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["hidden"] = True
                c["agent"][name]["temperature"] = 0.1
        src = reviewer_source(mutate=mutate)
        canonical = json.loads((src / "opencode.json").read_text())
        self.assertIn("temperature", canonical["agent"]["asi-review-risk"])  # control: the fixture carries the field
        out = self.tmp / "reviewer"
        notes = self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        for name in REVIEWER_IDS:
            self.assertNotIn("temperature", got["agent"][name], name)
            self.assertNotIn("hidden", got["agent"][name], name)  # `hidden` is outside the allowlist too
            self.assertEqual(set(got["agent"][name]) & set(self.m.REVIEWER_AGENT_FIELDS),
                             {"description", "model", "variant", "prompt", "tools", "permission", "mode"}, name)
        self.assertTrue(any("dropped 12 canonical agent field" in note for note in notes), notes)

    def test_h2_an_absent_mode_refuses_by_identity(self):
        def mutate(c):
            c["agent"]["asi-review-risk"].pop("mode")
        self.refuse(mutate, "asi-review-risk", "mode")

    def test_h2_a_primary_mode_refuses_by_identity(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["mode"] = "primary"
        self.refuse(mutate, "asi-review-risk", "subagent")

    def test_h2_a_disabling_flag_refuses_by_identity_and_flag_name(self):
        for flag, value in (("disable", True), ("disabled", True), ("enabled", False)):
            def mutate(c, flag=flag, value=value):
                c["agent"]["asi-review-validator"][flag] = value
            self.refuse(mutate, "asi-review-validator", flag)

    def test_h2_a_false_disable_flag_is_accepted(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["disable"] = False
        src = reviewer_source(mutate=mutate)
        out = self.tmp / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertNotIn("disable", got["agent"]["asi-review-risk"])  # outside the allowlist: dropped either way
        self.assertEqual(set(got["agent"]), EXACT_AGENT_SET)

    # --- S2w B2b: reviewers keep deny-only permissions with every file-access tool off (bytes unchanged) -----------
    def test_b2b_every_file_access_tool_is_denied_or_disabled_for_all_six_reviewers_and_nothing_is_inherited(self):
        tools = self.m.FILE_ACCESS_TOOLS
        self.assertIn("grep", tools)  # reviewers are the one place grep is covered: it is denied here, not left open

        def mutate(c):  # canonical states an allow or ask (global and per agent) and re-enables every tool
            c["permission"].update({tool: "allow" for tool in tools})
            for name in REVIEWER_IDS:
                c["agent"][name]["permission"].update({tool: ("ask" if index % 2 else {"*": "allow"}) for index, tool in enumerate(tools)})
                c["agent"][name]["tools"].update({tool: True for tool in tools})
        canonical = json.loads((reviewer_source(mutate=mutate) / "opencode.json").read_text())
        self.assertTrue(grants(canonical["permission"]) and grants(canonical["agent"]["asi-review-risk"]["permission"]))  # control: inheritable grants exist
        self.assertIn(("grep", "allow"), [(path, leaf) for path, leaf in grants({"grep": "allow"})])  # control: the grant check can fail
        got = self.build_from(mutate)
        self.assertEqual(grants(got["permission"]), [])
        for name in REVIEWER_IDS:
            entry = got["agent"][name]
            self.assertEqual(grants(entry["permission"]), [], name)
            self.assertEqual(grants(entry["tools"]), [], name)
            self.assertIs(entry["tools"]["*"], False, name)
            for tool in tools:
                self.assertEqual(entry["permission"].get(tool), "deny", (name, tool))
                self.assertIs(entry["tools"].get(tool, entry["tools"]["*"]), False, (name, tool))

    def test_b2b_a_tool_canonical_never_names_is_still_disabled_for_every_reviewer(self):
        got = self.build()
        for name in REVIEWER_IDS:
            entry = got["agent"][name]
            self.assertEqual(grants(entry["permission"]), [], name)
            for tool in self.m.FILE_ACCESS_TOOLS:
                self.assertTrue(entry["permission"].get(tool) == "deny" or entry["tools"].get(tool, entry["tools"]["*"]) is False, (name, tool))
        self.assertFalse(any(self.m.FILE_ACCESS_TOOLS[0] in entry["tools"] and entry["tools"][self.m.FILE_ACCESS_TOOLS[0]] for entry in got["agent"].values()))

    def build_from(self, mutate):
        out = self.tmp / "mutated"
        self.m.build_reviewer(reviewer_source(mutate=mutate), out)
        return json.loads((out / "opencode.json").read_text())

    # --- S2w B2b: refusal diagnostics render a raw value through _render_path -------------------------------------
    def test_b2b_the_model_diagnostic_is_byte_identical_for_a_validated_string(self):
        def mutate(c):
            c["agent"]["asi-review-risk"]["model"] = "no\x1b[2Jslash"
        error = self.refuse(mutate, "asi-review-risk")
        self.assertIn(f"model {self.m._render_path(['no\x1b[2Jslash'])} is not a provider/model reference", str(error))
        self.assertIn("model 'no\\x1b[2Jslash' is not", str(error))  # what repr gave before: the bytes did not change
        self.assertNotIn("\x1b", str(error))

    def test_b2b_a_non_string_mode_is_rendered_quoted_and_terminal_safe(self):
        for mode, shown in ((7, "mode is '7'"), (None, "mode is 'None'"), ("p\x1b[2Jrimary", "mode is 'p\\x1b[2Jrimary'")):
            with self.subTest(mode=mode):
                def mutate(c, mode=mode):
                    c["agent"]["asi-review-risk"]["mode"] = mode
                error = self.refuse(mutate, "asi-review-risk", shown)
                self.assertNotIn("\x1b", str(error))

    def test_b2b_a_disabling_flag_value_is_rendered_quoted_and_terminal_safe(self):
        for flag, value, shown in (("disable", True, "disable='True'"), ("disabled", "x\x1b[2J", "disabled='x\\x1b[2J'"),
                                   ("enabled", False, "enabled='False'")):
            with self.subTest(flag=flag):
                def mutate(c, flag=flag, value=value):
                    c["agent"]["asi-review-validator"][flag] = value
                error = self.refuse(mutate, "asi-review-validator", shown)
                self.assertNotIn("\x1b", str(error))

    # --- M1: model reference shapes ------------------------------------------------------------------------------
    def test_m1_an_empty_model_string_refuses_by_identity(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = ""
        self.refuse(mutate, "asi-review-risk", "empty")

    def test_m1_a_model_string_without_a_provider_refuses_by_identity(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = "glm-5.3"
        self.refuse(mutate, "asi-review-risk", "provider/model")

    def test_m1_a_model_object_without_an_id_refuses_by_identity(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = {"providerID": "opencode-go"}
        self.refuse(mutate, "asi-review-risk", "provider")

    def test_m1_a_model_of_an_unsupported_type_refuses_by_identity(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = 42
        self.refuse(mutate, "asi-review-risk", "model")

    def test_m1_a_model_object_shape_is_accepted_and_emitted(self):
        def mutate(c):
            for name in REVIEWER_IDS:
                c["agent"][name]["model"] = {"providerID": "opencode-go", "modelID": "glm-5.3"}
        src = reviewer_source(mutate=mutate)
        out = self.tmp / "reviewer"
        self.m.build_reviewer(src, out)
        got = json.loads((out / "opencode.json").read_text())
        self.assertEqual(set(got["provider"]["opencode-go"]["models"]), {"glm-5.3"})

    def test_m1_a_non_object_providers_map_refuses(self):
        def mutate(c):
            c["provider"] = ["opencode-go"]
        self.refuse(mutate, "provider map")

    def test_m1_a_provider_entry_that_is_not_an_object_refuses_by_identity(self):
        def mutate(c):
            c["provider"]["opencode-go"] = "not-an-object"
        self.refuse(mutate, "opencode-go", "not a provider object")

    def test_m1_a_provider_without_a_models_object_refuses_by_identity(self):
        def mutate(c):
            c["provider"]["opencode-go"].pop("models")
        self.refuse(mutate, "opencode-go", "models object")

    def test_m1_a_model_entry_that_is_not_an_object_refuses_by_identity(self):
        def mutate(c):
            c["provider"]["opencode-go"]["models"]["glm-5.3"] = "not-a-model"
        self.refuse(mutate, "glm-5.3", "not defined")

    # --- M2: a directory or other non-file at a destination is refused -------------------------------------------
    def test_m2_a_directory_at_a_destination_is_refused_by_name(self):
        destination = self.tmp / "dest" / "opencode.json"
        destination.mkdir(parents=True)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.refuse_unsafe_destination(destination)
        self.assertIn(str(destination), str(caught.exception))
        self.assertIn("not a regular file", str(caught.exception))

    def test_m2_a_hardlinked_destination_is_refused_by_name(self):
        destination = self.tmp / "hard.json"
        destination.write_text("x")
        alias = self.tmp / "alias.json"
        os.link(destination, alias)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.refuse_unsafe_destination(destination)
        self.assertIn(str(destination), str(caught.exception))
        self.assertIn("hardlink", str(caught.exception))

    def test_m2_a_regular_file_and_an_absent_path_are_accepted(self):
        plain = self.tmp / "plain.json"
        plain.write_text("x")  # positive control: a real file is fine
        self.assertIsNone(self.m.refuse_unsafe_destination(plain))
        self.assertIsNone(self.m.refuse_unsafe_destination(self.tmp / "absent.json"))

    def test_m2_sync_refuses_a_directory_destination_before_any_copy(self):
        staging = self.tmp / "stage"
        staging.mkdir()
        (staging / "opencode.json").write_text('{"derived": true}')
        (staging / "second.txt").write_text("b")
        target = self.tmp / "target"
        (target / "opencode.json").mkdir(parents=True)
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.sync(staging, target, apply=True)
        self.assertIn(str(target / "opencode.json"), str(caught.exception))
        self.assertFalse((target / "second.txt").exists())  # nothing was copied before the refusal

    # --- M3: the target dir allowlist accepts only the projection and its backups --------------------------------
    def test_m3_a_stray_file_in_the_target_dir_is_refused_by_name(self):
        out = self.tmp / "reviewer"
        out.mkdir()
        stray = out / "stale-notes.txt"
        stray.write_text("x")
        self.assertIn(str(stray), self.m.reviewer_discovery_offences(out))
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.build_reviewer(self.src, out)
        self.assertIn(str(stray), str(caught.exception))

    def test_m3_a_stray_directory_in_the_target_dir_is_refused_by_name(self):
        out = self.tmp / "reviewer"
        (out / "agent").mkdir(parents=True)  # a reviewer-shaped name the sweep list does not cover
        self.assertIn(str(out / "agent"), self.m.reviewer_discovery_offences(out))

    def test_m3_a_timestamped_backup_is_accepted(self):
        out = self.tmp / "reviewer"
        out.mkdir()
        backup = out / "opencode.json.bak-20260101T010203.123456"
        backup.write_text("old")
        self.assertNotIn(str(backup), self.m.reviewer_discovery_offences(out))  # control: the real backup shape passes
        self.m.build_reviewer(self.src, out)
        self.assertTrue((out / "opencode.json").is_file())

    def test_m3_a_malformed_backup_name_is_refused(self):
        for name in ("opencode.json.bak", "opencode.json.bak-notastamp", "opencode.json.bak-20260101T010203",
                     "opencode.json.bak-20260101T010203.123456.extra"):
            out = self.tmp / f"reviewer-{abs(hash(name))}"
            out.mkdir()
            (out / name).write_text("x")
            offences = self.m.reviewer_discovery_offences(out)
            self.assertIn(str(out / name), offences, name)

    def test_m3_a_symlinked_backup_named_entry_is_refused(self):
        out = self.tmp / "reviewer"
        out.mkdir()
        target = self.tmp / "elsewhere" / "f"
        target.parent.mkdir()
        target.write_text("x")
        (out / "opencode.json.bak-20260101T010203.123456").symlink_to(target)
        offences = self.m.reviewer_discovery_offences(out)
        self.assertTrue(any("opencode.json.bak-" in item for item in offences), offences)

    def test_m3_the_enclosing_dir_sweep_is_kept(self):
        target = self.tmp / "root" / "config" / "opencode"
        target.mkdir(parents=True)
        (target.parent / "plugins").mkdir()  # a discovery name the runtime would merge from the enclosing dir
        (target / "mcp").mkdir()  # and one inside the target dir itself
        offences = self.m.reviewer_discovery_offences(target)
        self.assertIn(str(target.parent / "plugins"), offences)
        self.assertIn(str(target / "mcp"), offences)

    # --- M4: an absent global key becomes deny-only, never a synthesized wildcard allow -------------------------
    def test_m4_an_absent_global_key_becomes_a_deny_only_map(self):
        config = {"permission": {"read": {"*": "allow"}}, "agent": {}}
        self.m.apply_v2_reviewer_read_denies(config)
        for key in self.m.REVIEWER_DENY_KEYS:
            if key == "grep":
                continue
            rule = config["permission"][key]
            self.assertNotIn("*", rule, key)  # no invented wildcard allow
            self.assertEqual(set(rule), set(self.m.REVIEWER_DENY_PATTERNS), key)
            self.assertEqual(set(rule.values()), {"deny"}, key)

    def test_m4_a_present_scalar_rule_still_widens_with_its_effect(self):
        config = {"permission": {"read": {"*": "allow"}, "glob": "ask"}, "agent": {}}
        self.m.apply_v2_reviewer_read_denies(config)
        rule = config["permission"]["glob"]
        self.assertEqual(rule["*"], "ask")  # the stated effect survives
        self.assertEqual(list(rule)[-len(self.m.REVIEWER_DENY_PATTERNS):], list(self.m.REVIEWER_DENY_PATTERNS))

    def test_m4_a_present_allow_map_keeps_its_entries_and_denies_last(self):
        config = {"permission": {"read": {"*": "allow"}, "glob": {"src/**": "allow"}}, "agent": {}}
        self.m.apply_v2_reviewer_read_denies(config)
        rule = config["permission"]["glob"]
        self.assertEqual(rule["src/**"], "allow")
        self.assertEqual(list(rule)[-len(self.m.REVIEWER_DENY_PATTERNS):], list(self.m.REVIEWER_DENY_PATTERNS))

    def test_m4_the_derived_root_grants_nothing_that_canonical_did_not_state(self):
        # End-to-end on the real canonical config: every global path key must be either an explicit canonical rule that
        # keeps its effect, or a deny-only map. A synthesized {"*": "allow"} is exactly what this refuses.
        source = json.loads((REPO / "global-config" / "opencode.json").read_text())
        stated = set(source["permission"])
        config = json.loads(json.dumps({"permission": source["permission"], "agent": {}}))
        self.m.apply_v2_reviewer_read_denies(config)
        for key in self.m.REVIEWER_DENY_KEYS:
            if key == "grep":
                continue
            rule = config["permission"][key]
            self.assertEqual(set(rule.values()) - {"deny"}, {source["permission"][key]} if key in stated and isinstance(source["permission"][key], str) and source["permission"][key] != "deny" else set(), key)
            if key not in stated:
                self.assertNotIn("*", rule, key)


class ReviewerCli(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = reviewer_source(self.tmp)

    def run_script(self, *extra, env=None):
        return subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), *extra],
                              capture_output=True, text=True, env={**os.environ, **(env or {})})

    def test_reviewer_needs_no_sandbox_repo_and_prints_a_reviewer_success_line(self):
        out = self.tmp / "out"
        r = self.run_script("--reviewer", "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual({p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()},
                         {"opencode.json", SIDECAR})
        self.assertIn("reviewer projection", r.stdout)
        self.assertNotIn("sandbox tools", r.stdout)

    def test_main_mode_still_requires_the_sandbox_repo(self):
        r = self.run_script("--target", str(self.tmp / "target"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--sandbox-repo", r.stderr)

    def test_reviewer_rejects_both_out_and_target(self):
        r = self.run_script("--reviewer", "--out", str(self.tmp / "o"), "--target", str(self.tmp / "t"))
        self.assertEqual(r.returncode, 2)

    def test_the_default_target_is_the_reviewer_root(self):
        home = self.tmp / "home"
        r = self.run_script("--reviewer", env={"HOME": str(home)})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(home / ".local/share/opencode-v2-reviewer/config/opencode/opencode.json"), r.stdout)
        self.assertFalse((home / ".local/share/opencode-v2-reviewer").exists())  # dry run writes nothing

    def test_an_explicit_target_is_used_instead_of_the_default(self):
        r = self.run_script("--reviewer", "--target", str(self.tmp / "t"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(self.tmp / "t" / "opencode.json"), r.stdout)

    def test_rh1_reviewer_out_refuses_a_link_that_appears_after_validation(self):
        # RED evidence: built in place, `--out` truncated the destination and followed a final-component link, so a link
        # created after the up-front discovery check was written through (observed on the pre-change script). It now
        # stages and publishes, so the link is refused at write time and the bytes never reach its target.
        m = load()
        live = self.tmp / "outside" / "opencode.json"
        live.parent.mkdir()
        before = '{"untouched": true}'
        live.write_text(before)
        out = self.tmp / "out-linked"
        out.mkdir()
        real = m.reviewer_discovery_offences
        seen = []

        def blind(target, *legacy):  # the clean tree passes, then the link appears before the write
            result = real(target, *legacy)
            if not seen:
                seen.append(True)
                (out / "opencode.json").symlink_to(live)
            return result

        with mock.patch.object(m, "reviewer_discovery_offences", blind):
            code = m.main(["--source", str(self.src), "--reviewer", "--out", str(out)])
        self.assertEqual(code, 2)
        self.assertEqual(live.read_text(), before)  # nothing was written through the link
        self.assertTrue((out / "opencode.json").is_symlink())  # and the link itself was not replaced

    def test_rh1_reviewer_out_writes_the_same_bytes_as_a_direct_build(self):
        # Positive control: staging+publish must not change the emitted bytes for a normal --out.
        module = load()
        direct = self.tmp / "direct"
        module.build_reviewer(self.src, direct)
        staged = self.tmp / "staged"
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--reviewer", "--out", str(staged)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((staged / "opencode.json").read_bytes(), (direct / "opencode.json").read_bytes())
        self.assertEqual({p.relative_to(staged).as_posix() for p in staged.rglob("*") if p.is_file()},
                         {"opencode.json", SIDECAR})

    def test_poison_main_leaves_no_usable_tree(self):
        src = reviewer_source(self.tmp / "poison", mutate=lambda c: c["agent"]["asi-review-refuter"].update(model="x/y"))
        out = self.tmp / "poison-out"
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out", str(out)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertEqual([p for p in out.rglob("*") if p.is_file()], [])

    def test_a_foreign_config_is_refused_through_the_cli_with_both_paths_unchanged(self):
        # Production entry point, not a direct call: a config this projection does not own (the 14 shaped names, no exact
        # B1 bytes) together with an EXISTING ownership record must refuse with BOTH the destination and the record
        # untouched. The record is a plausible canonical digest of a DIFFERENT config, so the refusal is a mismatch, not
        # an orphan or an absent-sidecar case.
        out = self.tmp / "foreign-cli"
        out.mkdir()
        foreign = json.dumps({"agent": {name: {} for name in EXACT_AGENT_SET}, "plugins": [], "mcp": {}}).encode()
        (out / "opencode.json").write_bytes(foreign)
        sidecar = hashlib.sha256(b'{"different": "config"}').hexdigest().encode() + b"\n"
        (out / SIDECAR).write_bytes(sidecar)
        r = self.run_script("--reviewer", "--out", str(out))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertEqual((out / "opencode.json").read_bytes(), foreign)  # destination unchanged
        self.assertEqual((out / SIDECAR).read_bytes(), sidecar)  # and the ownership record unchanged

    def test_a_model_object_canary_never_reaches_the_cli_diagnostics(self):
        # The refusal detail reaches stderr on a refused run, so a model OBJECT that cannot be resolved must be reported
        # by identity and by validated ids only - never by repr, which would quote a nested variant payload back. Each
        # case is a real CLI run so the assertion covers the actual streams, not just the exception text.
        canary = "SECRET-VARIANT-" + "z" * 32
        home = Path(tempfile.mkdtemp()) / "home"

        def unresolved_provider(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "ghost-provider", "id": "glm-5.3",
                                                           "variant": {"note": canary}}

        def provider_without_models(c):
            c["provider"]["ghost-provider"] = {"options": {}}
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "ghost-provider", "id": "glm-5.3",
                                                           "variant": {"note": canary}}

        def undefined_model_id(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "id": "ghost-model",
                                                           "variant": [canary]}

        def malformed_object(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "", "modelID": 5, "variant": {"note": canary}}

        cases = ((unresolved_provider, ("asi-review-validator", "ghost-provider", "glm-5.3")),
                 (provider_without_models, ("asi-review-validator", "ghost-provider", "models")),
                 (undefined_model_id, ("asi-review-validator", "ghost-model")),
                 (malformed_object, ("asi-review-validator", "<empty-string>", "<int>", "<dict>")))
        for mutate, needles in cases:
            with self.subTest(mutate=mutate.__name__):
                src = reviewer_source(Path(tempfile.mkdtemp()), mutate=mutate)
                out = Path(tempfile.mkdtemp()) / "out"
                r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer",
                                    "--out", str(out)],
                                   capture_output=True, text=True, env={**os.environ, "HOME": str(home)})
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("[derive-v2] refused:", r.stderr)
                for text in (r.stdout, r.stderr):
                    self.assertNotIn(canary, text)
                    self.assertNotIn("SECRET-VARIANT", text)
                for needle in needles:
                    self.assertIn(needle, r.stderr)  # identity and usable facts stay so the owner can reconcile
                self.assertFalse((out / "opencode.json").exists())

    def test_a_shadowed_id_alias_never_echoes_its_string_into_the_cli_diagnostics(self):
        # The ids are selected in alias order, so a malformed FIRST alias decides the refusal while a LATER alias can
        # hold a value that is never validated and never used. That value must reach stderr as a shape marker, not as
        # repr: this branch runs only after validation failed, so a string id alias here is never a validated value.
        canary = "SECRET-ID-" + "q" * 32
        home = Path(tempfile.mkdtemp()) / "home"

        def shadowed_provider_alias(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": 5, "providerId": canary, "id": "glm-5.3"}

        def shadowed_model_alias(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "opencode-go", "modelID": 5, "id": canary}

        cases = ((shadowed_provider_alias, ("asi-review-validator", "providerID=<int>", "providerId=<str>")),
                 (shadowed_model_alias, ("asi-review-validator", "modelID=<int>", "id=<str>")))
        for mutate, needles in cases:
            with self.subTest(mutate=mutate.__name__):
                src = reviewer_source(Path(tempfile.mkdtemp()), mutate=mutate)
                out = Path(tempfile.mkdtemp()) / "out"
                r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer",
                                    "--out", str(out)],
                                   capture_output=True, text=True, env={**os.environ, "HOME": str(home)})
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("[derive-v2] refused:", r.stderr)
                for text in (r.stdout, r.stderr):
                    self.assertNotIn(canary, text)
                    self.assertNotIn("SECRET-ID", text)
                for needle in needles:
                    self.assertIn(needle, r.stderr)  # identity and per-key shapes stay so the owner can reconcile
                self.assertFalse((out / "opencode.json").exists())

    def test_an_id_carrying_a_newline_and_escape_never_reaches_the_cli_diagnostics_raw(self):
        # A non-empty string is not necessarily terminal-safe: a raw newline forges a stderr line and a raw ESC
        # reprograms the terminal. A real CLI run, so a reader's streams are asserted.
        def hostile_provider_id(c):
            c["agent"]["asi-review-validator"]["model"] = {"providerID": "ghost\n\x1b[31mhostile", "id": "glm-5.3"}
        src = reviewer_source(Path(tempfile.mkdtemp()), mutate=hostile_provider_id)
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out",
                            str(Path(tempfile.mkdtemp()) / "out")], capture_output=True, text=True,
                           env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertIn("asi-review-validator", r.stderr)  # identity stays so the owner can reconcile
        self.assertIn("\\n", r.stderr)  # the newline arrives escaped, as text
        self.assertIn("\\x1b", r.stderr)  # and so does the escape
        for text in (r.stdout, r.stderr):
            self.assertNotIn("\x1b", text)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)  # exactly one refusal, no forged extra line

    def test_a_non_object_agent_name_with_a_newline_and_escape_is_escaped_in_the_cli_refusal(self):
        # O1: replaces the unknown-name test; an other canonical agent is now refused only when not an object.
        name = "ghost-agent\n\x1b[31mforged"
        src = reviewer_source(Path(tempfile.mkdtemp()),
                              mutate=lambda c: c["agent"].__setitem__(name, "primary"))
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out",
                            str(Path(tempfile.mkdtemp()) / "out")], capture_output=True, text=True,
                           env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertIn("not an object", r.stderr)
        self.assertIn("ghost-agent", r.stderr)
        self.assertIn("forged", r.stderr)
        self.assertIn("\\n", r.stderr)
        self.assertIn("\\x1b", r.stderr)
        for text in (r.stdout, r.stderr):
            self.assertNotIn("\x1b", text)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)

    # Mirrors the sandbox installer rule: exactly the six identities and the seven pinned built-ins.
    SANDBOX_REVIEWER_ROWS = {"asi-review-risk", "asi-review-resilience", "asi-review-readability",
                             "asi-review-reliability", "asi-review-refuter", "asi-review-validator",
                             "build", "compaction", "explore", "general", "plan", "summary", "title"}

    def test_the_real_global_config_reviewer_derive_has_exactly_the_13_sandbox_rows(self):
        gc = SCRIPT.parent.parent / "global-config"
        out = Path(tempfile.mkdtemp()) / "reviewer"
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(gc), "--reviewer", "--out", str(out)],
                           capture_output=True, text=True,
                           env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        got = json.loads((out / "opencode.json").read_text())["agent"]
        self.assertEqual(set(got), self.SANDBOX_REVIEWER_ROWS)
        self.assertNotIn("*", got)
        for name in REVIEWER_BUILTINS:
            self.assertIs(got[name]["disable"], True, name)
            self.assertEqual(got[name]["tools"], {"*": False, "task": False}, name)
        real = json.loads((gc / "opencode.json").read_text())["agent"]
        self.assertGreater(len([n for n in real if n not in self.SANDBOX_REVIEWER_ROWS]), 15)  # control: some dropped
        self.assertIn("dropped", r.stdout + r.stderr)

    def test_an_extra_review_identity_name_with_a_newline_and_escape_is_escaped_in_the_cli_refusal(self):
        # `extra` is the sibling of the unknown-name branch: a name outside the six but matching the asi-review-* prefix
        # is named so the owner can reconcile it, and a raw newline/ESC in that name must arrive escaped, on one line.
        name = "asi-review-ghost\n\x1b[31mforged"
        src = reviewer_source(Path(tempfile.mkdtemp()),
                              mutate=lambda c: c["agent"].__setitem__(name, {"mode": "primary"}))
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--reviewer", "--out",
                            str(Path(tempfile.mkdtemp()) / "out")], capture_output=True, text=True,
                           env={**os.environ, "HOME": str(Path(tempfile.mkdtemp()) / "home")})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("[derive-v2] refused:", r.stderr)
        self.assertIn("extra:", r.stderr)
        self.assertIn("asi-review-ghost", r.stderr)  # the name stays reconcilable, never replaced by a count
        self.assertIn("forged", r.stderr)
        self.assertIn("\\n", r.stderr)  # the newline arrives escaped, as text
        self.assertIn("\\x1b", r.stderr)  # and so does the escape
        for text in (r.stdout, r.stderr):
            self.assertNotIn("\x1b", text)
        self.assertEqual(len(r.stderr.splitlines()), 1, r.stderr)  # exactly one refusal, no forged extra line


class ReviewerConfigNameScreen(unittest.TestCase):
    """B3a (R-M3): the reviewer CLI refuses when ANY occupant (file, link, directory, uninspectable) holds a config name the
    runtime would merge: opencode.json/.jsonc at the target's parent or in the launcher HOME's config dir
    (<root>/home/.config/opencode for the agreed XDG_CONFIG_HOME=<root>/config, HOME=<root>/home layout), and opencode.jsonc
    at the target. OPENCODE_CONFIG_DIR in the inherited environment refuses too, by name and never by value."""

    SECRET = "sk-LIVE-secret-value-9f3a"

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = reviewer_source(self.tmp)
        self.root = self.tmp / "root"
        self.target = self.root / "config" / "opencode"
        self.target.mkdir(parents=True)
        self.real_home = self.tmp / "operator-home"
        (self.real_home / ".config/opencode").mkdir(parents=True)
        (self.real_home / ".config/opencode/opencode.json").write_text("{}")  # canary: the operator's real HOME is never screened
        self.home_cfg = self.root / "home" / ".config" / "opencode"
        self.home_cfg.mkdir(parents=True)

    def run_cli(self, *extra, env=None, mode="--reviewer"):
        base = {k: v for k, v in os.environ.items() if k != "OPENCODE_CONFIG_DIR"}
        return subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), mode, "--target", str(self.target), *extra],
                              capture_output=True, text=True, env={**base, "HOME": str(self.real_home), **(env or {})})

    def occupy(self, directory, name, form):
        path = directory / name
        if form == "file":
            path.write_text("{}")
        elif form == "symlink":
            path.symlink_to(self.tmp / "nowhere")
        elif form == "dir":
            path.mkdir()
        return path

    def test_the_clean_layout_succeeds_and_screens_no_real_home(self):  # positive control for every refusal below
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_every_base_and_form_refuses_with_exit_2(self):
        cases = [(self.root / "config", name, form) for name in ("opencode.json", "opencode.jsonc") for form in ("file", "symlink", "dir")]
        cases += [(self.home_cfg, name, form) for name in ("opencode.json", "opencode.jsonc") for form in ("file", "symlink", "dir")]
        cases += [(self.target, "opencode.jsonc", form) for form in ("file", "symlink", "dir")]
        cases += [(self.target, "opencode.json", form) for form in ("symlink", "dir")]  # a plain file is the owned config; uninspectable cases are injected below
        for directory, name, form in cases:
            with self.subTest(directory=str(directory.relative_to(self.tmp)), name=name, form=form):
                self.tearDown_dirs()
                path = self.occupy(directory, name, form)
                r = self.run_cli()
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("refused", r.stderr)
                self.assertIn(path.name, r.stderr)
                self.assertFalse((self.target / "opencode.json").is_file())  # refusal wrote nothing

    def tearDown_dirs(self):
        """Reset every probed directory to empty and searchable between subtests."""
        for directory in (self.root / "config", self.home_cfg, self.target):
            for entry in directory.iterdir():
                if directory == self.root / "config" and entry == self.target:
                    continue
                if entry.is_dir() and not entry.is_symlink():
                    entry.rmdir()
                else:
                    entry.unlink()

    def test_every_base_renders_its_path_escaped_exactly_once(self):
        weird = self.tmp / "r\nq\x1b[2Jt"
        self.root.rename(weird)
        target = weird / "config" / "opencode"
        self.target = target
        cases = [(target.parent / "opencode.json", "symlink"), (target.parent / "opencode.jsonc", "file"),
                 (target / "opencode.jsonc", "symlink"), (target / "opencode.json", "symlink"),
                 (weird / "home/.config/opencode/opencode.json", "file"), (weird / "home/.config/opencode/opencode.jsonc", "symlink")]
        for path, form in cases:
            with self.subTest(path=path.name, base=path.parent.name, form=form):
                self.tearDown_dirs_at(weird)
                self.occupy(path.parent, path.name, form)
                r = self.run_cli()
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                for stream in (r.stdout, r.stderr):
                    self.assertNotIn("\x1b", stream)
                    self.assertNotIn("\n", stream.rstrip("\n"))  # one line: the raw newline in the name never reaches the output
                self.assertEqual(r.stderr.count(repr(str(path))), 1, r.stderr)  # escaped, and listed once

    def tearDown_dirs_at(self, root):
        self.root = root
        self.home_cfg = root / "home" / ".config" / "opencode"
        self.tearDown_dirs()

    def test_apply_refusals_leave_config_sidecar_and_occupant_untouched(self):
        self.assertEqual(self.run_cli("--apply").returncode, 0)  # control: a clean --apply publishes the owned config and sidecar
        self.assertTrue((self.target / "opencode.json").is_file() and (self.root / "derive-records" / SIDECAR).is_file())
        self.assertFalse((self.target / SIDECAR).exists())  # Q190: the record is not inside config/opencode

        def snapshot():
            out = {}
            for path in sorted(self.tmp.rglob("*"), key=str):
                if path == self.src or self.src in path.parents:
                    continue
                st = os.lstat(path)
                out[str(path)] = (st.st_ino, st.st_mode, st.st_size, None if stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode) else path.read_bytes(),
                                  os.readlink(path) if stat.S_ISLNK(st.st_mode) else None)
            return out
        for directory, name in ((self.root / "config", "opencode.jsonc"), (self.home_cfg, "opencode.json"), (self.target, "opencode.jsonc")):
            with self.subTest(directory=str(directory.relative_to(self.tmp)), name=name):
                self.occupy(directory, name, "file")
                before = snapshot()
                r = self.run_cli("--apply")
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(snapshot(), before)  # bytes, modes, inodes, and the set of files: nothing written or backed up
                (directory / name).unlink()

    def test_a_target_not_shaped_root_config_opencode_infers_no_home(self):
        alt = self.tmp / "alt" / "opencode"  # grandparent is self.tmp, whose home/.config/opencode must NOT be screened here
        (self.tmp / "home" / ".config" / "opencode").mkdir(parents=True)
        (self.tmp / "home" / ".config" / "opencode" / "opencode.json").write_text("{}")
        self.target = alt
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.target = self.root / "config" / "opencode"  # control: the SAME planted file refuses under the real layout
        (self.root / "home/.config/opencode/opencode.json").write_text("{}")
        self.assertEqual(self.run_cli().returncode, 2)

    def test_an_uninspectable_name_refuses_in_process_without_relying_on_permissions(self):
        m = load()
        real = os.lstat
        names = (self.root / "config" / "opencode.json", self.root / "config" / "opencode.jsonc", self.target / "opencode.jsonc",
                 self.target / "opencode.json", self.home_cfg / "opencode.json", self.home_cfg / "opencode.jsonc")

        def run(denied):
            def lstat(path, *a, **k):
                if str(path) == str(denied):
                    raise PermissionError(13, "denied")
                return real(path, *a, **k)
            err = io.StringIO()
            with mock.patch.object(m.os, "lstat", lstat), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target)])
            return code, err.getvalue()
        self.assertEqual(run(self.tmp / "unrelated")[0], 0)  # control: the injection alone does not refuse
        for denied in names:
            with self.subTest(denied=str(denied.relative_to(self.tmp))):
                code, err = run(denied)
                self.assertEqual(code, 2, err)
                self.assertEqual(err.count(repr(str(denied))), 1, err)

    def test_a_stat_failure_before_the_screen_is_an_escaped_refusal_not_a_traceback(self):
        m = load()
        real = os.stat
        denied_paths = (self.target, self.target / "opencode.json", self.root / "derive-records" / SIDECAR, self.target.parent / "opencode.json")

        def run(denied):
            def stat_(path, *a, **k):
                if str(path) == str(denied):
                    raise PermissionError(13, "denied")
                return real(path, *a, **k)
            err = io.StringIO()
            with mock.patch.object(m.os, "stat", stat_), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target)])
            return code, err.getvalue()
        self.assertEqual(run(self.tmp / "unrelated")[0], 0)  # control: the injection alone does not refuse
        for denied in denied_paths:
            with self.subTest(denied=str(denied.relative_to(self.tmp))):
                code, err = run(denied)
                self.assertEqual(code, 2, err)
                self.assertEqual(err.count(repr(str(denied))), 1, err)
                self.assertNotIn("Traceback", err)

    def test_a_later_stat_failure_at_the_ownership_decision_refuses_and_publishes_nothing(self):
        m = load()
        self.assertEqual(self.run_cli("--apply").returncode, 0)  # an owned config and sidecar exist
        config, sidecar = self.target / "opencode.json", self.root / "derive-records" / SIDECAR
        before = [(p.read_bytes(), os.lstat(p).st_ino, os.lstat(p).st_mode) for p in (config, sidecar)]
        real_stat = os.stat

        def run(denied, allowed):
            calls = []

            def guard(real):
                def inner(path, *a, **k):
                    if str(path) == str(denied):
                        calls.append(1)
                        if len(calls) > allowed:  # the first `allowed` inspections succeed, every later one fails
                            raise PermissionError(13, "denied")
                    return real(path, *a, **k)
                return inner
            err = io.StringIO()
            # Only `stat` is injected: `lstat` keeps answering "regular file", which is exactly the shape-only view that let an
            # existing config skip its ownership check when the pathlib predicate read the stat error as "absent".
            with mock.patch.object(m.os, "stat", guard(real_stat)), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = m.main(["--source", str(self.src), "--reviewer", "--apply", "--target", str(self.target)])
            return code, err.getvalue()
        self.assertEqual(run(self.tmp / "unrelated", 0)[0], 0)  # control: no failure, the owned config is re-published fine
        before = [(p.read_bytes(), os.lstat(p).st_ino, os.lstat(p).st_mode) for p in (config, sidecar)]
        code, err = run(config, 1)  # the probe's stat succeeds; the next inspection of the same path fails
        self.assertEqual(code, 2, err)
        self.assertEqual(err.count(repr(str(config))), 1, err)
        self.assertEqual([(p.read_bytes(), os.lstat(p).st_ino, os.lstat(p).st_mode) for p in (config, sidecar)], before)

    def test_files_refuses_on_a_stat_error_instead_of_dropping_the_staged_file(self):
        m = load()
        root = self.tmp / "stage"
        (root / "d").mkdir(parents=True)
        (root / "a.json").write_text("{}")
        (root / "d" / "b.json").write_text("{}")
        self.assertEqual(m.files(root), [Path("a.json"), Path("d/b.json")])  # control: all staged files are listed
        real = os.stat

        def stat_(path, *a, **k):
            if str(path) == str(root / "d" / "b.json"):
                raise PermissionError(13, "denied")
            return real(path, *a, **k)
        with mock.patch.object(m.os, "stat", stat_):
            with self.assertRaises(m.DeriveError) as caught:
                m.files(root)
        self.assertEqual(str(caught.exception).count(repr(str(root / "d" / "b.json"))), 1)

    def test_a_relative_or_dotted_target_infers_the_same_home_as_the_absolute_one(self):
        def run(spelling):
            return subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--reviewer", "--target", spelling], cwd=self.root / "config",
                                  capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k != "OPENCODE_CONFIG_DIR"})
        spellings = ("opencode", "./opencode", "../config/opencode")
        self.assertEqual([run(spelling).returncode for spelling in spellings], [0, 0, 0])  # control: the spelling alone does not refuse
        (self.home_cfg / "opencode.json").write_text("{}")
        for spelling in spellings:
            with self.subTest(spelling=spelling):
                r = run(spelling)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(r.stderr.count("home/.config/opencode/opencode.json"), 1, r.stderr)  # relative spellings render relative

    def test_discovery_and_backup_inspection_errors_after_the_probe_are_escaped_offences(self):
        m = load()
        real = {"lstat": os.lstat, "stat": os.stat}

        def run(denied, which):
            def inner(path, *a, **k):
                if str(path) == str(denied):
                    raise PermissionError(13, "denied")
                return real[which](path, *a, **k)
            err = io.StringIO()
            with mock.patch.object(m.os, which, inner), redirect_stderr(err), redirect_stdout(io.StringIO()):
                code = m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target)])
            return code, err.getvalue()
        self.assertEqual(run(self.tmp / "unrelated", "lstat")[0], 0)  # control: the injection alone does not refuse
        for denied, which in ((self.root / "config" / "mcp", "lstat"), (self.target / "skills", "lstat")):
            with self.subTest(denied=denied.name, which=which):
                code, err = run(denied, which)
                self.assertEqual(code, 2, err)
                self.assertEqual(err.count(repr(str(denied))), 1, err)

    def test_opencode_config_dir_refuses_by_name_and_never_echoes_the_value(self):
        r = self.run_cli(env={"OPENCODE_CONFIG_DIR": self.SECRET})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("OPENCODE_CONFIG_DIR", r.stderr)
        self.assertNotIn(self.SECRET, r.stdout + r.stderr)
        self.assertEqual(self.run_cli().returncode, 0)  # control: the same run with the variable unset succeeds

    def test_main_mode_is_unaffected_by_the_screen_and_the_variable(self):
        (self.tmp / "m").mkdir()
        src = main_source(self.tmp / "m")
        empty_tool_table(self.tmp / "sb/opencode/plugins/lib")
        for directory, name in ((self.root / "config", "opencode.jsonc"), (self.home_cfg, "opencode.json"), (self.target, "opencode.jsonc")):
            (directory / name).write_text("{}")
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(src), "--sandbox-repo", str(self.tmp / "sb"), "--target", str(self.target)],
                           capture_output=True, text=True, env={**os.environ, "HOME": str(self.real_home), "OPENCODE_CONFIG_DIR": self.SECRET})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class ReviewerOverlap(unittest.TestCase):
    """--out and --target are guarded against the main V2 root and the V1 roots, prefix-aware and symlink-aware."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.src = reviewer_source(self.tmp)
        self.main = self.tmp / "main"
        self.main.mkdir()
        self.v1 = self.tmp / "v1"
        self.v1.mkdir()
        self.m.DEFAULT_ROOT = self.main
        self.m.V1_ROOTS = (self.v1,)

    def run_main(self, *extra):
        return self.m.main(["--source", str(self.src), "--reviewer", *extra])

    def test_equal_child_and_parent_overlaps_refuse(self):
        for candidate in (self.main, self.main / "child", self.main.parent):
            self.assertEqual(self.run_main("--out", str(candidate)), 2, candidate)

    def test_a_v1_overlap_refuses(self):
        self.assertEqual(self.run_main("--target", str(self.v1 / "nested")), 2)
        self.assertEqual(self.run_main("--out", str(self.v1)), 2)

    def test_a_symlink_does_not_bypass_the_overlap_guard(self):
        link = self.tmp / "link"
        link.symlink_to(self.main)
        self.assertEqual(self.run_main("--out", str(link / "bypass")), 2)

    def test_a_sibling_is_accepted(self):
        out = self.tmp / "sibling"
        self.assertEqual(self.run_main("--out", str(out)), 0)
        self.assertTrue((out / "opencode.json").is_file())


def main_source(root):
    """A tempfile canonical config small enough for a whole main-mode derive (and a reviewer derive)."""
    src = Path(root) / "gc"
    (src / "skills").mkdir(parents=True)
    (src.parent / "WORKFLOW.md").write_text("recipe\n")
    (src / "opencode.json").write_text(json.dumps({"plugin": ["a@1.0.0"], "permission": {}, "agent": {}}))
    for name in ("work-unit-commits", "chained-pr"):
        skill = src / "skills" / name
        skill.mkdir()
        (skill / "SKILL.md").write_text(name)
    (src / "cli.json").write_text('{"plugins": []}')
    for name in ("AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json"):
        (src / name).write_text(name)
    return src


class MainOverlapGuard(unittest.TestCase):
    """The MAIN branch accepts its own derived root, yet refuses any overlap with a V1 root or the reviewer root."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "home"
        self.src = main_source(self.tmp)
        self.sandbox = self.tmp / "sb"
        empty_tool_table(self.sandbox / "opencode/plugins/lib")

    def run_main(self, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src),
                               "--sandbox-repo", str(self.sandbox), *extra],
                              capture_output=True, text=True, env={**os.environ, "HOME": str(self.home)})

    def test_the_main_branch_accepts_its_own_default_target(self):
        target = self.home / ".local/share/opencode-v2/config/opencode"
        r = self.run_main("--target", str(target))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(target), r.stdout)  # it planned the write
        self.assertFalse(target.exists())  # dry run writes nothing

    def test_a_target_or_out_inside_the_reviewer_root_refuses_and_writes_nothing(self):
        reviewer = self.home / ".local/share/opencode-v2-reviewer"
        for flag in ("--target", "--out"):
            candidate = reviewer / "config/opencode" / "nested"
            r = self.run_main(flag, str(candidate))
            self.assertEqual(r.returncode, 2, flag + r.stdout + r.stderr)
            self.assertIn("overlap", r.stderr)
            self.assertFalse(candidate.exists(), flag)
        self.assertEqual([p for p in reviewer.rglob("*") if p.is_file()], [])  # nothing appeared under the root

    def test_the_source_tree_is_refused_as_a_destination(self):
        before = (self.src / "opencode.json").read_bytes()
        for flag in ("--target", "--out"):
            for candidate in (self.src, self.src / "nested"):
                r = self.run_main(flag, str(candidate), *(["--apply"] if flag == "--target" else []))
                self.assertEqual(r.returncode, 2, f"{flag} {candidate}" + r.stdout + r.stderr)
                self.assertIn("source", r.stderr)
        self.assertEqual((self.src / "opencode.json").read_bytes(), before)

    def test_a_sibling_of_the_live_target_cannot_replace_the_live_systematic_overlay(self):
        r = self.run_main("--target", str(self.home / ".local/share/opencode-v2/config/opencode-test"), "--apply")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("live Systematic overlay", r.stderr)
        self.assertFalse((self.home / ".local/share/opencode-v2/config").exists())

    def test_an_empty_tool_inventory_is_refused(self):
        r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--sandbox-repo", str(self.tmp / "missing"),
                            "--target", str(self.tmp / "t")], capture_output=True, text=True, env={**os.environ, "HOME": str(self.home)})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("no sandbox tools", r.stderr)

    def test_a_v1_root_is_still_refused(self):
        r = self.run_main("--target", str(self.home / ".config/opencode"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("overlap", r.stderr)

    def test_the_guarded_roots_are_not_nested_either_way(self):
        # Control for the two rules above: if a guard root nested under another, one of the refusals would be
        # unavoidable for a legitimate sibling target.
        roots = (*self.m.V1_ROOTS, self.m.REVIEWER_ROOT)
        for index, first in enumerate(roots):
            for second in roots[index + 1:]:
                self.assertNotEqual(first, second)
                self.assertNotIn(second, first.parents)
                self.assertNotIn(first, second.parents)


class ProtectedConfigFileLinks(unittest.TestCase):
    """A `<path>/opencode.json` link can reach a protected root even while the link itself dangles."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.src = reviewer_source(self.tmp)
        self.main = self.tmp / "main"
        self.main.mkdir()
        self.v1 = self.tmp / "v1"
        self.v1.mkdir()
        self.m.DEFAULT_ROOT = self.main
        self.m.V1_ROOTS = (self.v1,)

    def test_a_dangling_output_config_symlink_into_a_protected_root_refuses(self):
        out = self.tmp / "out"
        out.mkdir()
        guarded = self.main / "sub" / "opencode.json"  # absent, so the link dangles
        (out / "opencode.json").symlink_to(guarded)
        self.assertEqual(self.m.main(["--source", str(self.src), "--reviewer", "--out", str(out)]), 2)
        self.assertFalse(guarded.exists())  # nothing was written through the link
        self.assertTrue((out / "opencode.json").is_symlink())  # and the link itself was not replaced

    def test_protected_overlap_follows_a_config_file_link(self):
        out = self.tmp / "out2"
        out.mkdir()
        (out / "opencode.json").symlink_to(self.main / "opencode.json")
        self.assertIsNotNone(self.m.protected_overlap(out))
        self.assertIsNone(self.m.protected_overlap(self.tmp / "free"))

    def test_a_dangling_discovery_symlink_is_an_offence(self):
        out = self.tmp / "out3"
        out.mkdir()
        (out / "plugins").symlink_to(self.tmp / "gone")
        self.assertTrue((out / "plugins").is_symlink())
        self.assertFalse((out / "plugins").exists())
        self.assertIn(str(out / "plugins"), self.m.reviewer_discovery_offences(out))

    def test_a_dangling_sibling_config_symlink_is_an_offence(self):
        out = self.tmp / "root3" / "config/opencode"
        out.mkdir(parents=True)
        (out.parent / "opencode.json").symlink_to(self.tmp / "gone")
        self.assertIn(str(out.parent / "opencode.json"), self.m.reviewer_discovery_offences(out))

    def test_a_dangling_existing_output_symlink_is_an_offence(self):
        out = self.tmp / "out4"
        out.mkdir()
        (out / "opencode.json").symlink_to(self.tmp / "gone")
        self.assertIn(str(out / "opencode.json"), self.m.reviewer_discovery_offences(out))

    def test_sync_refuses_to_write_through_a_target_symlink(self):
        # `sync` decides replace-vs-write by sniffing the destination, so it must refuse a link before that sniff:
        # a live link would be overwritten through, and a dangling one created at its target.
        cases = ((True, "live"), (False, "dangling"))
        for link_is_live, label in cases:
            staging = self.tmp / f"stage-{label}"
            staging.mkdir()
            (staging / "opencode.json").write_text('{"derived": true}')
            target = self.tmp / f"target-{label}"
            target.mkdir()
            outside = self.tmp / f"outside-{label}" / "opencode.json"
            outside.parent.mkdir()
            before = None
            if link_is_live:
                before = '{"outside": "untouched"}'
                outside.write_text(before)
            (target / "opencode.json").symlink_to(outside)
            with self.assertRaises(self.m.DeriveError) as caught:
                self.m.sync(staging, target, apply=True)
            self.assertIn(str(target / "opencode.json"), str(caught.exception))
            self.assertTrue((target / "opencode.json").is_symlink())  # the link was not replaced
            if link_is_live:
                self.assertEqual(outside.read_text(), before, label)  # nothing was written through
            else:
                self.assertFalse(outside.exists(), label)  # the dangling target was not created

    def test_a_symlinked_target_directory_is_an_offence(self):
        real = self.tmp / "real"
        real.mkdir()
        link = self.tmp / "link-target"
        link.symlink_to(real)
        self.assertIn(str(link), self.m.reviewer_discovery_offences(link))

    def test_a_live_output_symlink_to_a_reviewer_shaped_config_is_an_offence(self):
        # A LIVE link resolves, so `.is_file()` alone can never see the redirect: only the link-first refusal does.
        # (Its CONTENT is irrelevant here and, since fix cycle 4, not reviewer-shaped anyway.)
        live = self.tmp / "elsewhere" / "opencode.json"
        live.parent.mkdir()
        live.write_text(json.dumps({"agent": {name: {} for name in REVIEWER_IDS}, "plugins": [], "mcp": {}}))
        out = self.tmp / "out-live"
        out.mkdir()
        (out / "opencode.json").symlink_to(live)
        self.assertTrue((out / "opencode.json").is_file())  # control: the link resolves, so is_file() alone would pass
        self.assertIn(str(out / "opencode.json"), self.m.reviewer_discovery_offences(out))

    def test_a_live_output_symlink_to_a_reviewer_shaped_config_refuses_and_writes_nothing_through(self):
        live = self.tmp / "outside" / "opencode.json"
        live.parent.mkdir()
        before = json.dumps({"agent": {name: {} for name in REVIEWER_IDS}, "plugins": [], "mcp": {}})
        live.write_text(before)
        out = self.tmp / "out-live-cli"
        out.mkdir()
        (out / "opencode.json").symlink_to(live)
        self.assertEqual(self.m.main(["--source", str(self.src), "--reviewer", "--out", str(out)]), 2)
        self.assertEqual(live.read_text(), before)  # nothing was written through the link
        self.assertTrue((out / "opencode.json").is_symlink())  # and the link itself was not replaced
        self.assertEqual((out / "opencode.json").resolve(), live.resolve())


class MainReviewerReadDenies(unittest.TestCase):
    """The main config denies the reviewer root on read and on every non-path key that could reach it."""

    KEYS = ("glob", "list", "aft_zoom", "aft_outline", "ast_grep_search",
            "codegraph_codegraph_explore", "external_directory")

    def setUp(self):
        self.m = load()
        self.denies = list(self.m.REVIEWER_DENY_PATTERNS)

    GLOBAL_EXPLICIT = KEYS

    def config(self):
        # Every path key the projection now handles is stated EXPLICITLY. derive no longer synthesizes a bare wildcard
        # allow for an absent key (M4), so a fixture that omitted `list` would no longer exercise a real "allow
        # widened" rule there; state all of them so each assertion still describes what the pass does.
        agents = {"a": {"permission": {"read": "allow"}}}
        for index, key in enumerate(self.KEYS):
            agents[f"a{index}"] = {"permission": {key: "allow"}}
        agents["orchestrator"] = {"permission": {"grep": "allow"}}
        return {"permission": {"read": {"*": "allow", "**/.env": "deny"}, "grep": "deny",
                               **{key: "allow" for key in self.GLOBAL_EXPLICIT}},
                "agent": agents}

    def test_the_read_map_gets_both_path_forms_last(self):
        config = self.config()
        notes = self.m.apply_v2_reviewer_read_denies(config)
        read = config["permission"]["read"]
        self.assertEqual(read["**/.env"], "deny")
        self.assertEqual(list(read)[-len(self.denies):], self.denies)
        self.assertTrue(any(pattern.startswith("~/") for pattern in self.denies))
        self.assertTrue(any(pattern.startswith("/") for pattern in self.denies))
        self.assertTrue(notes)

    def test_each_formerly_allow_agent_gets_denies_last(self):
        config = self.config()
        self.m.apply_v2_reviewer_read_denies(config)
        read = config["agent"]["a"]["permission"]["read"]
        self.assertEqual(list(read)[-len(self.denies):], self.denies)
        for index, key in enumerate(self.KEYS):
            rule = config["agent"][f"a{index}"]["permission"][key]
            self.assertEqual(rule["*"], "allow", key)
            self.assertEqual(list(rule)[-len(self.denies):], self.denies, key)

    def test_each_global_scalar_key_becomes_a_wildcard_allow_map_with_denies_last(self):
        config = self.config()
        self.m.apply_v2_reviewer_read_denies(config)
        for key in self.KEYS:
            rule = config["permission"][key]
            self.assertEqual(rule["*"], "allow", key)
            self.assertEqual(list(rule)[-len(self.denies):], self.denies, key)

    def test_the_count_matches_the_enumerated_agent_overrides(self):
        config = self.config()
        notes = self.m.apply_v2_reviewer_read_denies(config)
        # read + one per key; the grep allow is named, not counted as protected
        self.assertIn(f"{len(self.KEYS) + 1} agent override(s)", notes[0])
        self.assertIn("without a path limit for: orchestrator", notes[0])

    def test_a_scalar_ask_is_widened_to_a_wildcard_allow_map_with_denies_last(self):
        # V2's documented precedence is the last matching rule, so a scalar "ask" has to become a map whose
        # wildcard keeps the ask and whose tail carries the reviewer denies; dropping the scalar would silently
        # turn an ask into an allow.
        config = {"permission": {"glob": "ask"}, "agent": {"a": {"permission": {"glob": "ask"}}}}
        self.m.apply_v2_reviewer_read_denies(config)
        for rule in (config["permission"]["glob"], config["agent"]["a"]["permission"]["glob"]):
            self.assertEqual(rule["*"], "ask")
            self.assertEqual(list(rule)[-len(self.denies):], self.denies)

    def test_the_deny_last_helper_widens_every_scalar_effect(self):
        for effect in ("allow", "ask"):
            rule = self.m._deny_last(effect, {"p": "deny"})
            self.assertEqual(rule, {"*": effect, "p": "deny"}, effect)
        self.assertIsNone(self.m._deny_last(None, {"p": "deny"}))  # nothing to widen: the caller keeps the key alone

    def test_grep_stays_deny_and_the_orchestrator_allow_is_preserved(self):
        config = self.config()
        notes = self.m.apply_v2_reviewer_read_denies(config)
        self.assertEqual(config["permission"]["grep"], "deny")
        self.assertEqual(config["agent"]["orchestrator"]["permission"]["grep"], "allow")
        self.assertIn("R1", notes[0])

    def test_it_is_deterministic_and_idempotent(self):
        config = self.config()
        first = self.m.apply_v2_reviewer_read_denies(config)
        before = json.loads(json.dumps(config))
        second = self.m.apply_v2_reviewer_read_denies(config)
        self.assertEqual(config, before)
        self.assertEqual(second, first)

    def test_a_config_without_a_permission_map_is_left_alone(self):
        config = {"agent": {"a": {"permission": {"read": "allow"}}}}
        self.assertEqual(self.m.apply_v2_reviewer_read_denies(config), [])
        self.assertEqual(config["agent"]["a"]["permission"]["read"], "allow")


class FileAccessInventory(unittest.TestCase):
    """S2w B2b: one canonical tuple of file-access tools; in main mode each carries the secret-file deny (grep alone is the
    pinned R1 exception), and in reviewer mode each is denied. A check that cannot fail is not a check, so the gap finder
    is also run against a tampered config."""

    @classmethod
    def setUpClass(cls):
        cls.m = load()
        tmp = Path(tempfile.mkdtemp())
        src = tmp / "gc"
        shutil.copytree(REPO / "global-config", src)
        (tmp / "WORKFLOW.md").write_text("recipe\n")
        cls.canonical = json.loads((src / "opencode.json").read_text())
        cls.canonical["plugin"] = ["@fro.bot/systematic@3.31.4"]
        (src / "opencode.json").write_text(json.dumps(cls.canonical))
        empty_tool_table(tmp / "sb/opencode/plugins/lib")
        live = tmp / "live"
        for name in ("work-unit-commits", "chained-pr"):
            (live / "skills" / name).mkdir(parents=True)
            (live / "skills" / name / "SKILL.md").write_text(name)
        cls.m.build(src, tmp / "sb", tmp / "out", tmp / "target", gentle_ai_skills_dir=live)
        cls.got = json.loads((tmp / "out" / "opencode.json").read_text())
        cls.secret = [pattern for pattern, effect in cls.canonical["permission"]["read"].items() if effect == "deny"]

    def gaps(self, config, tools):
        """-> every `scope.tool` whose rule is neither an outright deny nor a map ending with the secret denies."""
        denies = [pattern for pattern, effect in config["permission"]["read"].items() if effect == "deny"]
        self.assertTrue(set(self.secret) <= set(denies) and self.secret)  # control: there are secret patterns to look for
        scopes = [("global", config["permission"])] + [(name, agent["permission"]) for name, agent in config["agent"].items()
                                                         if isinstance(agent.get("permission"), dict)]
        found = []
        for scope, rules in scopes:
            for tool in tools:
                rule = rules.get(tool)
                if scope != "global" and tool not in rules:
                    continue  # inherits the global rule, which is checked on its own
                if rule == "deny":
                    continue
                if not (isinstance(rule, dict) and list(rule)[-len(denies):] == denies and set(rule[p] for p in denies) == {"deny"}):
                    found.append(f"{scope}.{tool}")
        return found

    def test_the_inventory_is_one_pinned_tuple_the_other_constants_derive_from(self):
        self.assertEqual(self.m.FILE_ACCESS_TOOLS, ("read", "grep", "glob", "list", "aft_zoom", "aft_outline", "ast_grep_search",
                                                    "codegraph_codegraph_explore", "external_directory"))
        self.assertEqual(self.m.REVIEWER_DENY_KEYS, tuple(t for t in self.m.FILE_ACCESS_TOOLS if t != "read"))

    def test_main_mode_every_file_tool_but_grep_carries_the_secret_deny(self):
        tools = tuple(t for t in self.m.FILE_ACCESS_TOOLS if t != "grep")
        self.assertEqual(self.gaps(self.got, tools), [])
        self.assertTrue(any(tool in (agent.get("permission") or {}) for agent in self.got["agent"].values() for tool in tools[1:]))  # control: agents do override
        self.assertEqual(self.got["permission"]["grep"], "deny")  # R1 exception, pinned: checker-mandated global deny ...
        self.assertEqual(self.got["agent"]["gentle-orchestrator"]["permission"]["grep"], "allow")  # ... and the orchestrator's plain allow

    def test_the_gap_finder_fails_when_a_tool_leaves_the_deny_set(self):
        tampered = json.loads(json.dumps(self.got))
        self.assertEqual(self.gaps(tampered, self.m.FILE_ACCESS_TOOLS[2:]), [])
        tampered["permission"]["glob"] = {"*": "allow"}  # global rule loses the denies
        tampered["agent"]["gentle-orchestrator"]["permission"]["aft_zoom"] = "allow"  # an agent override loses them
        del tampered["permission"]["list"]  # a tool dropped from the permission map altogether
        self.assertEqual(self.gaps(tampered, self.m.FILE_ACCESS_TOOLS[2:]),
                         ["global.glob", "global.list", "gentle-orchestrator.aft_zoom"])
        # grep really is the exception: the finder sees it open. stage-review (from main) pins grep "allow" in its own
        # tests, so it is a second known R1-open grep reader beside the orchestrator.
        self.assertEqual(self.gaps(self.got, ("grep",)), ["gentle-orchestrator.grep", "stage-review.grep"])

    def test_reviewer_mode_every_file_tool_is_denied(self):
        out = Path(tempfile.mkdtemp()) / "reviewer"
        self.m.build_reviewer(reviewer_source(), out)
        got = json.loads((out / "opencode.json").read_text())
        def denied(entry, tool):
            return entry["permission"].get(tool) == "deny" or entry["tools"].get(tool, entry["tools"]["*"]) is False
        for name in REVIEWER_IDS:
            for tool in self.m.FILE_ACCESS_TOOLS:
                self.assertTrue(denied(got["agent"][name], tool), (name, tool))
        broken = json.loads(json.dumps(got["agent"]["asi-review-risk"]))
        broken["tools"]["glob"] = True  # control: the SAME predicate rejects an enabled tool that is not denied
        broken["permission"]["glob"] = "allow"
        self.assertFalse(denied(broken, "glob"))
        self.assertTrue(denied(broken, "list"))  # and still accepts an untouched one


class MainProjectionOnCanonical(unittest.TestCase):
    """The real global-config/ gets the reviewer denies without needing the external sandbox checkout."""

    def test_the_canonical_main_projection_denies_the_reviewer_root_last(self):
        m = load()
        tmp = Path(tempfile.mkdtemp())
        src = tmp / "gc"
        shutil.copytree(REPO / "global-config", src)  # same agents/permissions as canonical
        (tmp / "WORKFLOW.md").write_text("recipe\n")
        config = json.loads((src / "opencode.json").read_text())
        config["plugin"] = ["@fro.bot/systematic@3.31.4"]  # the fork/vendor path is not under test here
        (src / "opencode.json").write_text(json.dumps(config))
        empty_tool_table(tmp / "sb/opencode/plugins/lib")  # empty tool table: no external checkout needed
        live = tmp / "live"
        for name in ("work-unit-commits", "chained-pr"):
            (live / "skills" / name).mkdir(parents=True)
            (live / "skills" / name / "SKILL.md").write_text(name)
        out = tmp / "out"
        m.build(src, tmp / "sb", out, tmp / "target", gentle_ai_skills_dir=live)
        got = json.loads((out / "opencode.json").read_text())
        denies = list(m.REVIEWER_DENY_PATTERNS)
        self.assertEqual(list(got["permission"]["read"])[-len(denies):], denies)
        self.assertEqual(got["permission"]["grep"], "deny")  # checker invariant survives
        self.assertEqual(got["agent"]["gentle-orchestrator"]["permission"]["grep"], "allow")  # R1 preserved
        for key in ("glob", "list", "aft_zoom", "aft_outline", "ast_grep_search",
                    "codegraph_codegraph_explore", "external_directory"):
            self.assertEqual(list(got["permission"][key])[-len(denies):], denies, key)
        for name, agent in got["agent"].items():
            read = (agent.get("permission") or {}).get("read")
            self.assertNotEqual(read, "allow", name)
            if isinstance(read, dict):
                self.assertEqual(list(read)[-len(denies):], denies, name)


PINNED_HOME = "/home/pinned"
# A fixed, valid main-mode source: the plugin pin exercises the V2 rewrite, and the permission map is already deny-shaped so the
# pinned bytes stay small while `read` still exercises the deny-last insertion.
PINNED_SOURCE_CONFIG = {
    "plugin": ["a@1.0.0"],
    "permission": {"read": {"*": "allow"}, "grep": "deny", "glob": "deny", "list": "deny",
                   "aft_zoom": "deny", "aft_outline": "deny", "ast_grep_search": "deny",
                   "codegraph_codegraph_explore": "deny", "external_directory": "deny"},
    "agent": {},
}
PINNED_MAIN_OUTPUT = """\
{
  "plugins": [
    "a@1.0.0"
  ],
  "permission": {
    "read": {
      "*": "allow",
      "~/.local/share/opencode-v2-reviewer/**": "deny",
      "~/.local/share/opencode-v2-reviewer/secrets/**": "deny",
      "/home/pinned/.local/share/opencode-v2-reviewer/**": "deny",
      "/home/pinned/.local/share/opencode-v2-reviewer/secrets/**": "deny"
    },
    "grep": "deny",
    "glob": "deny",
    "list": "deny",
    "aft_zoom": "deny",
    "aft_outline": "deny",
    "ast_grep_search": "deny",
    "codegraph_codegraph_explore": "deny",
    "external_directory": "deny"
  },
  "agent": {}
}
"""


class MainModeContract(unittest.TestCase):
    """R-M5: every guard runs before the run's first write. R-M6: the main-mode emitted bytes are pinned.

    The two rules do not conflict: R-M6 pins what a VALID input emits, while `test_h1_main_build_refuses_a_symlinked_staging_root`
    fixes a DEFECT path (`build` refusing a redirecting staging root before it writes through it). Both tests stay."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "home"
        self.sandbox = self.tmp / "sb"
        empty_tool_table(self.sandbox / "opencode/plugins/lib")

    def run_main(self, source, target, home, *extra):
        return subprocess.run([sys.executable, str(SCRIPT), "--source", str(source),
                               "--sandbox-repo", str(self.sandbox), "--target", str(target), *extra],
                              capture_output=True, text=True, env={**os.environ, "HOME": str(home)})

    def test_m5_an_unsafe_systematic_home_refuses_before_the_primary_tree_is_written(self):
        src = main_source(self.tmp)
        for shape in ("absent", "unchanged"):
            with self.subTest(shape=shape):
                root = self.tmp / shape
                target = root / "config" / "opencode"
                outside = root / "outside"
                outside.mkdir(parents=True)
                # The Systematic overlay is published at <target parent>/home; a link there redirects that write.
                home_link = target.parent / "home"
                home_link.parent.mkdir(parents=True, exist_ok=True)
                home_link.symlink_to(outside)
                before = None
                if shape == "unchanged":
                    target.mkdir()
                    (target / "opencode.json").write_text('{"live": true}')
                    before = (target / "opencode.json").read_bytes()
                r = self.run_main(src, target, self.home, "--apply")
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("refused", r.stderr)
                self.assertIn(str(home_link), r.stderr)
                self.assertEqual([p for p in outside.rglob("*") if p.is_file()], [])  # nothing written through the link
                if before is None:
                    self.assertFalse(target.exists())  # no partial primary tree was written before the refusal
                else:
                    self.assertEqual((target / "opencode.json").read_bytes(), before)  # unchanged, not re-published
                    self.assertEqual(sorted(p.name for p in target.iterdir()), ["opencode.json"])  # and no .bak either

    def test_m5_a_staged_overlay_is_gated_on_staged_content(self):
        # The overlay test must read STAGING, not the source. Since Q184 a `{file:...}` reference must resolve in
        # global-config/ (no live-root materialisation), so the overlay arrives from the source; it must still be refused
        # when its COMPUTED destination sits inside a V1 root.
        src = main_source(self.tmp)
        (src / "systematic.jsonc").write_text('{"repo": true}')
        config = json.loads((src / "opencode.json").read_text())
        config["agent"] = {"probe": {"mode": "subagent", "prompt": "{file:./systematic.jsonc}"}}
        (src / "opencode.json").write_text(json.dumps(config))
        live = self.home / ".config" / "opencode"  # the live V1 root, and the COMPUTED overlay destination
        live.mkdir(parents=True)
        (live / "systematic.jsonc").write_text('{"live": true}')
        target = self.tmp / "opencode"  # target.parent/home IS self.home, so the overlay lands in the V1 root
        self.assertEqual(target.parent / "home" / ".config/opencode/systematic.jsonc", live / "systematic.jsonc")
        r = self.run_main(src, target, self.home, "--apply")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("refused", r.stderr)
        self.assertIn(str(live / "systematic.jsonc"), r.stderr)  # the refusal names the computed destination
        self.assertEqual((live / "systematic.jsonc").read_text(), '{"live": true}')  # not overwritten by the copy
        self.assertEqual(sorted(p.name for p in live.iterdir()), ["systematic.jsonc"])  # nothing else published there
        self.assertFalse(target.exists())  # and no primary tree was written

    def staged_only_overlay_main(self, target, v1_root):
        """Run main() in-process with a source that has NO systematic.jsonc while `build` leaves one in STAGING.

        Since Q184 no CLI input can do that, so the staging-only overlay is injected by wrapping `build`. A gate that reads
        the source sees no overlay; a gate that reads the staged tree sees it."""
        src = main_source(self.tmp)
        (src / "systematic.jsonc").unlink()
        real_build = self.m.build

        def build_with_staged_overlay(source_dir, sandbox_repo, staging, *args, **kwargs):
            result = real_build(source_dir, sandbox_repo, staging, *args, **kwargs)
            (Path(staging) / "systematic.jsonc").write_text('{"staged": true}')
            return result

        self.m.build = build_with_staged_overlay
        self.m.V1_ROOTS = (v1_root,)
        empty = self.tmp / "no-skill-dir"
        argv = ["--source", str(src), "--sandbox-repo", str(self.sandbox), "--target", str(target), "--apply",
                "--gentle-ai-skills-dir", str(empty), "--rate-limit-fork-source", str(empty)]
        err, out = io.StringIO(), io.StringIO()
        with contextlib.redirect_stderr(err), contextlib.redirect_stdout(out):
            rc = self.m.main(argv)
        return rc, err.getvalue()

    def test_m5_an_overlay_that_exists_only_in_staging_is_refused_when_it_lands_in_a_v1_root(self):
        v1 = self.home / ".config" / "opencode"
        v1.mkdir(parents=True)
        (v1 / "systematic.jsonc").write_text('{"live": true}')
        target = self.tmp / "opencode"  # target.parent/home IS self.home, so the overlay lands in the V1 root
        rc, err = self.staged_only_overlay_main(target, v1)
        self.assertEqual(rc, 2, err)
        self.assertIn(str(v1 / "systematic.jsonc"), err)
        self.assertEqual((v1 / "systematic.jsonc").read_text(), '{"live": true}')
        self.assertFalse(target.exists())  # refused before the primary tree was written

    def test_m5_control_a_staging_only_overlay_in_a_safe_home_derives_and_publishes(self):
        v1 = self.tmp / "elsewhere" / ".config" / "opencode"  # protected, but the computed home is not inside it
        target = self.tmp / "safe" / "opencode"
        rc, err = self.staged_only_overlay_main(target, v1)
        self.assertEqual(rc, 0, err)
        self.assertEqual((target.parent / "home" / ".config/opencode/systematic.jsonc").read_text(), '{"staged": true}')
        self.assertTrue((target / "opencode.json").is_file())

    def test_the_computed_systematic_home_is_guarded_against_a_v1_root(self):
        # Observed geometry (no symlink anywhere): the overlay is published at <target parent>/home/.config/opencode, so a
        # target that is a SIBLING of $HOME (here $HOME is named "home") makes that computed path $HOME/.config/opencode/...
        # - a V1 root. The named --target is innocent, which is why the named-target overlap guard does not see it.
        src = main_source(self.tmp)
        target = self.tmp / "opencode"
        computed = self.home / ".config/opencode/systematic.jsonc"
        self.assertEqual(computed, target.parent / "home" / ".config/opencode/systematic.jsonc")
        self.assertFalse(target.is_symlink() or self.home.is_symlink())  # the guard, not a link check, must catch this
        self.assertIsNone(self.m.protected_overlap(str(target), roots=(self.home / ".config/opencode", self.home / ".opencode",
                                                                        self.m.REVIEWER_ROOT)))  # innocent by name
        r = self.run_main(src, target, self.home, "--apply")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("refused", r.stderr)
        self.assertIn(str(computed), r.stderr)  # the refusal names the COMPUTED path
        self.assertEqual([p for p in self.home.rglob("*") if p.is_file()], [])  # nothing reached the V1 root
        self.assertFalse(target.exists())  # and the refusal came before the primary tree was written

    def test_rm6_a_home_ending_target_collides_with_the_computed_overlay_and_refuses(self):
        # Observed geometry, no symlink: `--target <X>/home` makes the computed Systematic HOME destination
        # `<X>/home/.config/opencode/systematic.jsonc` - a path INSIDE the primary tree. Since Q184 a `{file:...}` ref can no
        # longer materialise that path into the primary staging tree (it must resolve in global-config/), so the collision
        # is driven at the publish preflight, where two plans claiming one destination must still refuse before any write.
        primary, home_stage = self.tmp / "stage-primary", self.tmp / "stage-home"
        for root, body in ((primary, "primary"), (home_stage, "home")):
            (root / ".config/opencode").mkdir(parents=True)
            (root / ".config/opencode/systematic.jsonc").write_text(body)
        target = self.tmp / "home"
        overlay = target / ".config/opencode/systematic.jsonc"
        self.assertEqual(overlay, target.parent / "home" / ".config/opencode/systematic.jsonc")  # the collision
        with self.assertRaises(self.m.DeriveError) as ctx:
            self.m.publish([(primary, target), (home_stage, target.parent / "home")], True)
        self.assertIn(str(overlay), str(ctx.exception))  # the refusal names the path both plans claim
        self.assertFalse(target.exists())  # and nothing was published anywhere in either tree
        self.assertEqual([p for p in self.tmp.rglob("*.bak-*")], [])

    def test_rm6_control_two_plans_that_do_not_collide_publish_both_files(self):
        # Positive control for the collision test: the SAME call shape with a target that does not end in `home`.
        primary, home_stage = self.tmp / "stage-primary", self.tmp / "stage-home"
        for root, body in ((primary, "primary"), (home_stage, "home")):
            (root / ".config/opencode").mkdir(parents=True)
            (root / ".config/opencode/systematic.jsonc").write_text(body)
        target = self.tmp / "opencode"
        self.m.publish([(primary, target), (home_stage, target.parent / "home")], True)
        self.assertEqual((target / ".config/opencode/systematic.jsonc").read_text(), "primary")
        self.assertEqual((target.parent / "home" / ".config/opencode/systematic.jsonc").read_text(), "home")

    def test_m6_main_mode_emits_the_pinned_bytes_for_a_fixed_fixture(self):
        src = main_source(self.tmp)
        (src / "opencode.json").write_text(json.dumps(PINNED_SOURCE_CONFIG))
        target = self.tmp / "pinned" / "config" / "opencode"
        r = self.run_main(src, target, PINNED_HOME, "--apply")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((target / "opencode.json").read_bytes(), PINNED_MAIN_OUTPUT.encode("utf-8"))


class ReviewerPublishBinding(unittest.TestCase):
    """B3b: the reviewer publish writes only over the pair-or-absence snapshot discovery approved. A change injected AFTER
    discovery (the hook wraps `reviewer_discovery_offences`) refuses with exit 2, no new backup, files untouched."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.src = reviewer_source(self.tmp)
        self.src_b = reviewer_source(self.tmp / "b", mutate=lambda c: c["agent"][REVIEWER_IDS[0]].update(description="changed"))
        self.target = self.tmp / "t"
        self.cfg, self.side = self.target / "opencode.json", self.target / SIDECAR

    def state(self, root=None):
        root = root or self.target
        return {p.name: (os.lstat(p).st_ino, stat.S_IMODE(os.lstat(p).st_mode), p.read_bytes()) for p in (root.iterdir() if root.is_dir() else ()) if not p.name.startswith(".derive-v2-")}  # the run's own work dir is not a published file

    def run_main(self, source=None, mutate=None, target=None, *extra):
        real, fired = self.m.reviewer_discovery_offences, []

        def hooked(target, *rest):
            result = real(target, *rest)
            if mutate and not result and not fired:
                fired.append(True)
                mutate()
                self.after_hook = self.state()
            return result
        err = io.StringIO()
        with mock.patch.object(self.m, "reviewer_discovery_offences", hooked), redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = self.m.main(["--source", str(source or self.src), "--reviewer", "--target", str(target or self.target), "--apply", *extra])
        return code, err.getvalue()

    def fresh(self, owned):
        shutil.rmtree(self.target, ignore_errors=True)
        self.target.mkdir()
        if owned:
            self.assertEqual(self.run_main()[0], 0)  # publishes config + sidecar from source A

    def swap_inode(self, path):
        data, mode = path.read_bytes(), stat.S_IMODE(os.lstat(path).st_mode)
        twin = path.with_name("twin")
        twin.write_bytes(data)
        os.chmod(twin, mode)
        os.replace(twin, path)

    def assert_refused_untouched(self, mutate, source=None):
        code, err = self.run_main(source, mutate)
        self.assertEqual(code, 2, err)
        self.assertIn("refused", err)
        self.assertEqual(self.state(), self.after_hook)  # bytes, inodes, modes and the file set: nothing written
        self.assertFalse([n for n in self.state() if ".bak-" in n])  # and no backup

    def test_a_change_after_discovery_is_refused_and_each_control_publishes(self):
        def append(path):
            return lambda: path.write_bytes(path.read_bytes() + b" ")
        pair = lambda: (self.cfg.write_bytes(b"{}\n"), self.side.write_text(hashlib.sha256(b"{}\n").hexdigest() + "\n"))
        cases = [("stale config bytes", True, lambda: append(self.cfg)()),
                 ("stale sidecar", True, lambda: self.side.write_text("0" * 64 + "\n")),
                 ("inode swap, same bytes (config)", True, lambda: self.swap_inode(self.cfg)),
                 ("inode swap, same bytes (sidecar)", True, lambda: self.swap_inode(self.side)),
                 ("hard link", True, lambda: os.link(self.cfg, self.target / "alias")),
                 ("planned absence now holds a config", False, lambda: self.cfg.write_text("{}")),
                 ("planned absence now holds a sidecar", False, lambda: self.side.write_text("0" * 64 + "\n")),
                 ("a pair that newly matches is not approved", False, pair)]
        for label, owned, mutate in cases:
            with self.subTest(label):
                self.fresh(owned)
                self.assert_refused_untouched(mutate, self.src_b)
                self.fresh(owned)  # control: the same state with no injected change publishes
                self.assertEqual(self.run_main(self.src_b)[0], 0)
                self.assertEqual(json.loads(self.cfg.read_bytes())["agent"][REVIEWER_IDS[0]]["description"], "changed")

    def run_verifying(self, before=None, after=None, source=None):
        """Run --apply with `fn` injected before/after the Nth `_verify_approved` call (1 start, 2 decision, 3 the
        group's pre-staging check, then per commit step a check before and an identity-only check after; the sidecar's
        backup, the config's backup, the sidecar and the config are committed in that order)."""
        real, count, hits, err = self.m._verify_approved, [0], [], io.StringIO()

        def wrapped(*args, **kwargs):
            count[0] += 1
            if count[0] in (before or {}):
                hits.append(count[0])
                before[count[0]]()
                self.after_hook = self.state()
            result = real(*args, **kwargs)
            if count[0] in (after or {}):
                hits.append(count[0])
                after[count[0]]()
            return result
        with mock.patch.object(self.m, "_verify_approved", wrapped), redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = self.m.main(["--source", str(source or self.src), "--reviewer", "--target", str(self.target), "--apply"])
        self.assertEqual(sorted(hits), sorted([*(before or {}), *(after or {})]))  # the injection fired: no vacuous pass
        return code, err.getvalue()

    def test_a_change_at_each_publish_phase_is_refused_with_an_accurate_message(self):
        stale = lambda: self.cfg.write_bytes(self.cfg.read_bytes() + b" ")
        for label, call in (("after the initial verify", 2), ("after staging, before the first rename", 4)):
            with self.subTest(label):
                self.fresh(True)
                code, err = self.run_verifying(before={call: stale}, source=self.src_b)
                self.assertEqual(code, 2, err)
                self.assertIn("nothing was published", err)
                self.assertEqual(self.state(), self.after_hook)  # no write, no backup
                self.fresh(True)  # control: no injection publishes
                self.assertEqual(self.run_verifying(source=self.src_b)[0], 0)
        with self.subTest("between the sidecar and the config"):
            self.fresh(True)
            code, err = self.run_verifying(before={10: stale}, source=self.src_b)
            self.assertEqual(code, 2, err)
            self.assertIn(repr(str(self.side)), err)  # the published file, escaped once
            self.assertIn("already published", err)
            self.assertIn("inconsistent", err)
            self.assertEqual(self.cfg.read_bytes(), self.after_hook["opencode.json"][2])  # the stale config was not replaced
            self.assertEqual(self.run_main(self.src_b)[0], 2)  # the next run fails closed on the mismatched pair

    def test_a_detached_or_replaced_target_root_is_refused_and_nothing_is_published(self):
        detached = self.tmp / "detached"
        for (label, replace), owned in ((c, o) for c in (("renamed away", False), ("replaced by a new empty dir", True)) for o in (True, False)):
            with self.subTest(label, owned=owned):  # owned = approved pair; not owned = planned absence
                shutil.rmtree(detached, ignore_errors=True)
                self.fresh(owned)
                before = self.state()

                def detach():
                    os.rename(self.target, detached)
                    if replace:
                        self.target.mkdir()
                code, err = self.run_verifying(before={4: detach}, source=self.src_b)  # after staging, before the first rename
                self.assertEqual(code, 2, err)
                self.assertIn("pinned", err)
                self.assertIn("nothing was published", err)
                self.assertEqual(self.state(detached), before)  # the detached dir: no rename landed, no backup, no work dir
                self.assertEqual(self.state(), {})  # the new dir (or the missing one) holds nothing
                shutil.rmtree(detached)
                self.fresh(owned)  # control: no detach publishes
                self.assertEqual(self.run_verifying(source=self.src_b)[0], 0)

    def test_a_root_detached_between_the_last_check_and_the_rename_is_reported_after_the_fact(self):
        """A detach just BEFORE the rename and one just AFTER it leave identical end states (the approved bytes in the
        approved inode), and the after-case can never be prevented, so the before-case is REPORTED (exit 2, "already
        published ... moved"), not refused. Both operands are descriptors, so no tree other than the pinned one is touched."""
        detached, real = self.tmp / "detached", os.replace
        for (label, replace), owned in ((c, o) for c in (("renamed away", False), ("replaced by a new empty dir", True)) for o in (True, False)):
            with self.subTest(label, owned=owned):
                shutil.rmtree(detached, ignore_errors=True)
                self.fresh(owned)
                before, fired = self.state(), []

                def detaching(*args, **kwargs):
                    if kwargs.get("dst_dir_fd") is not None and not fired:  # the first rename into the pinned parent
                        fired.append(True)
                        os.rename(self.target, detached)
                        if replace:
                            self.target.mkdir()
                    return real(*args, **kwargs)
                with mock.patch.object(os, "replace", detaching):
                    code, err = self.run_main(self.src_b)
                self.assertTrue(fired)
                self.assertEqual(code, 2, err)
                self.assertIn("already published", err)
                self.assertIn("moved", err)
                landed = {k: v for k, v in self.state(detached).items() if k not in before or before[k] != v}
                self.assertEqual(len(landed), 1, sorted(landed))  # exactly one rename landed, in the pinned (detached) root
                name = next(iter(landed))
                if owned:  # the first step is the sidecar's backup, holding the snapshot bytes
                    self.assertEqual((name.startswith(SIDECAR + ".bak-"), landed[name][2]), (True, before[SIDECAR][2]))
                else:
                    self.assertEqual(name, SIDECAR)
                self.assertEqual(self.state(), {})  # the named (replacement or missing) root holds nothing
                shutil.rmtree(detached)
                self.fresh(owned)  # control: the same run with no detach publishes
                self.assertEqual(self.run_main(self.src_b)[0], 0)

    def test_t1_a_replacement_root_holding_a_decoy_work_dir_imports_nothing(self):
        detached, real = self.tmp / "detached", os.replace
        for owned in (True, False):
            with self.subTest(owned=owned):
                shutil.rmtree(detached, ignore_errors=True)
                self.fresh(owned)
                before, fired = self.state(), []

                def decoying(*args, **kwargs):
                    if not fired:  # the first rename of the run
                        fired.append(True)
                        works = [p.name for p in self.target.glob(".derive-v2-*")]
                        os.rename(self.target, detached)
                        self.target.mkdir()
                        (self.target / works[0]).mkdir()
                        for leaf in ("new", "old"):
                            (self.target / works[0] / leaf).write_bytes(b"DECOY")
                    return real(*args, **kwargs)
                with mock.patch.object(os, "replace", decoying):
                    code, err = self.run_main(self.src_b)
                self.assertTrue(fired)
                self.assertEqual(code, 2, err)
                landed = {k: v for k, v in self.state(detached).items() if k not in before or before[k] != v}
                self.assertFalse([k for k, v in landed.items() if b"DECOY" in v[2]], sorted(landed))  # nothing decoy-derived anywhere published
                self.assertEqual([p.name for p in self.target.iterdir() if not p.name.startswith(".derive-v2-")], [])  # nor into the named root
                for decoy in self.target.glob(".derive-v2-*/*"):
                    self.assertEqual(decoy.read_bytes(), b"DECOY")  # the decoy leaves are untouched, not consumed
                shutil.rmtree(detached)
                shutil.rmtree(self.target)
                self.fresh(owned)  # control: no decoy publishes
                self.assertEqual(self.run_main(self.src_b)[0], 0)

    def test_t2_a_staged_file_swapped_before_the_rename_is_refused(self):
        def swap_replace(path):
            decoy = path.with_name("decoy")
            decoy.write_bytes(b"DECOY")
            os.replace(decoy, path)

        def overwrite(path):
            with open(path, "r+b") as handle:  # same inode, different bytes
                handle.write(b"DECOY")
        for label, tamper in (("another inode", swap_replace), ("in place", overwrite)):
            for owned in (True, False):
                with self.subTest(label, owned=owned):
                    self.fresh(owned)
                    before = self.state()
                    leaf = SIDECAR + ".old" if owned else SIDECAR  # the first commit step's staged leaf
                    code, err = self.run_verifying(before={4: lambda: tamper(next(self.target.glob(".derive-v2-*")) / leaf)}, source=self.src_b)
                    self.assertEqual(code, 2, err)
                    self.assertIn("changed before publish", err)
                    self.assertEqual(self.state(), before)
                    left = list(self.target.glob(".derive-v2-*"))
                    if label == "another inode":  # the foreign inode in our real work dir is not ours to delete
                        self.assertEqual([p.read_bytes() for p in left[0].iterdir()], [b"DECOY"])
                        self.assertIn("left in place", err)
                    else:  # a leaf that is still the staged inode is cleaned up with its work dir
                        self.assertEqual(left, [])
                    self.fresh(owned)  # control: untouched staging publishes
                    self.assertEqual(self.run_verifying(source=self.src_b)[0], 0)

    def test_t3_a_work_dir_moved_out_and_replaced_by_a_lookalike_is_refused(self):
        for owned in (True, False):
            with self.subTest(owned=owned):
                self.fresh(owned)
                before, seen = self.state(), []

                def lookalike():
                    work = next(self.target.glob(".derive-v2-*"))
                    seen.append(work.name)
                    shutil.rmtree(self.tmp / "elsewhere", ignore_errors=True)
                    os.rename(work, self.tmp / "elsewhere")
                    work.mkdir()  # same name, different directory
                    for leaf in (self.tmp / "elsewhere").iterdir():  # and its leaves are foreign inodes now
                        (self.tmp / "marker").write_bytes(b"MARKER")
                        os.replace(self.tmp / "marker", leaf)
                code, err = self.run_verifying(before={4: lookalike}, source=self.src_b)
                self.assertEqual(code, 2, err)
                self.assertIn("changed before publish", err)
                self.assertEqual(self.state(), before)
                moved = sorted((self.tmp / "elsewhere").iterdir())
                names = ([SIDECAR, SIDECAR + ".old", "opencode.json", "opencode.json.old"] if owned
                         else [SIDECAR, "opencode.json"])
                self.assertEqual([(p.name, p.read_bytes()) for p in moved],  # exactly the foreign entries survive, bytes unchanged
                                 [(name, b"MARKER") for name in names])
                self.assertIn("left in place", err)
                self.assertNotIn(seen[0], err)  # the detached work dir's old path is not reported as where entries are
                self.fresh(owned)
                self.assertEqual(self.run_verifying(source=self.src_b)[0], 0)  # control

    def test_b3c_t0_a_prepare_failure_renames_nothing(self):
        self.fresh(True)
        before, opened, real = self.state(), [], os.open

        def failing(name, flags, *args, **kwargs):
            if flags & os.O_EXCL:
                opened.append(name)
                if len(opened) == 4:  # the config leaf, while every leaf is still being staged
                    raise OSError(28, "No space left on device")
            return real(name, flags, *args, **kwargs)
        with mock.patch.object(os, "open", failing):
            code, err = self.run_main(self.src_b)
        self.assertEqual(len(opened), 4, "the injection fired on a staged leaf")  # no vacuous pass
        self.assertEqual(code, 2, err)
        self.assertIn("nothing was published", err)
        self.assertEqual(self.state(), before)  # ZERO renames: both live files are unchanged
        self.assertFalse([name for name in self.state() if ".bak-" in name])
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])  # prepare cleaned its own scratch up

    def test_b3c_t1_a_backup_only_failure_leaves_the_live_pair_and_a_later_run_succeeds(self):
        self.fresh(True)
        before, fired, real = self.state(), [], os.replace

        def failing(src, dst, *args, **kwargs):
            if kwargs.get("dst_dir_fd") is not None and str(dst).startswith("opencode.json.bak-") and not fired:
                fired.append(True)
                raise OSError(5, "Input/output error")
            return real(src, dst, *args, **kwargs)
        with mock.patch.object(os, "replace", failing):
            code, err = self.run_main(self.src_b)
        self.assertTrue(fired)
        self.assertEqual(code, 2, err)
        self.assertEqual({name: value for name, value in self.state().items() if ".bak-" not in name}, before)
        self.assertIn("live files are unchanged", err)
        self.assertIn(SIDECAR + ".bak-", err)  # lists the sidecar backup that DID complete
        self.assertEqual(self.run_main(self.src_b)[0], 0)  # a later run succeeds (the .bak is an allowed entry)
        self.assertEqual(self.run_main(self.src_b)[0], 0)  # and the next one is a no-op

    def test_b3c_t2_a_failure_before_the_config_rename_on_a_fresh_target_refuses_the_next_run(self):
        self.fresh(False)  # CONTROL (outcome table): a fresh target, no approved pair
        fired, real = [], os.replace

        def failing(src, dst, *args, **kwargs):
            if kwargs.get("dst_dir_fd") is not None and str(dst) == "opencode.json" and not fired:
                fired.append(True)
                raise OSError(5, "Input/output error")
            return real(src, dst, *args, **kwargs)
        with mock.patch.object(os, "replace", failing):
            code, err = self.run_main()
        self.assertTrue(fired)
        self.assertEqual(code, 2, err)
        self.assertIn("nothing further was published", err)
        self.assertTrue(self.side.is_file())  # the new sidecar was already renamed into place
        self.assertFalse(self.cfg.exists())  # the config was not
        self.assertEqual(self.run_main()[0], 2)  # the orphan sidecar is refused by discovery

    def test_b3c_t3_a_failure_before_the_config_rename_during_b1_migration_refuses_the_next_run(self):
        fresh = self.tmp / "legacy"
        self.m.build_reviewer(self.src, fresh)
        legacy = self.m._b1_reviewer_bytes(json.loads((fresh / "opencode.json").read_bytes()))[0]
        self.fresh(False)  # CONTROL (outcome table): the B1 migration shape, no sidecar before
        self.cfg.write_bytes(legacy)
        fired, real = [], os.replace

        def failing(src, dst, *args, **kwargs):
            if kwargs.get("dst_dir_fd") is not None and str(dst) == "opencode.json" and not fired:
                fired.append(True)
                raise OSError(5, "Input/output error")
            return real(src, dst, *args, **kwargs)
        with mock.patch.object(os, "replace", failing):
            code, err = self.run_main()
        self.assertTrue(fired)
        self.assertEqual(code, 2, err)
        self.assertTrue(self.side.is_file())
        self.assertEqual(self.cfg.read_bytes(), legacy)  # the B1 bytes were not replaced
        self.assertEqual(self.run_main()[0], 2)  # sidecar present + non-matching config is refused

    def test_b3c_t4_an_orphan_sidecar_is_refused_and_left_alone(self):
        self.fresh(False)  # CONTROL: pins the outcome table
        self.side.write_text("0" * 64 + "\n")
        before = self.state()
        code, err = self.run_main()
        self.assertEqual(code, 2, err)
        self.assertIn(repr(str(self.side)), err)
        self.assertFalse(self.cfg.exists())
        self.assertEqual(self.state(), before)

    def test_b3c_t5_a_sidecar_swapped_after_its_rename_refuses_and_keeps_the_old_config(self):
        self.fresh(True)
        before, fired, real = self.state(), [], os.replace
        decoy = self.tmp / "decoy-sidecar"
        decoy.write_text("f" * 64 + "\n")

        def swapping(src, dst, *args, **kwargs):
            result = real(src, dst, *args, **kwargs)
            if kwargs.get("dst_dir_fd") is not None and str(dst) == SIDECAR and not fired:
                fired.append(True)
                os.replace(decoy, self.side)  # a different inode with different bytes at the published name
            return result
        with mock.patch.object(os, "replace", swapping):
            code, err = self.run_main(self.src_b)
        self.assertTrue(fired)
        self.assertEqual(code, 2, err)
        self.assertIn("the config was not published", err)
        self.assertEqual(self.cfg.read_bytes(), before["opencode.json"][2])  # the old config is intact
        self.assertEqual(self.side.read_bytes(), b"f" * 64 + b"\n")  # the swapped file, never the new sidecar
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])

    def test_b3c_t5b_a_fifo_planted_after_the_sidecar_rename_is_refused_without_blocking(self):
        """A fifo has no bytes: the recheck must open it O_NONBLOCK, prove it is not a regular file and refuse, not hang."""
        self.fresh(True)
        before = self.cfg.read_bytes()
        driver = self.tmp / "fifo_driver.py"
        driver.write_text("\n".join([
            "import importlib.util as u, os, sys",
            "spec = u.spec_from_file_location('derive_v2', sys.argv[1])",
            "m = u.module_from_spec(spec)",
            "spec.loader.exec_module(m)",
            "real, fired = os.replace, []",
            "def planting(src, dst, *args, **kwargs):",
            "    result = real(src, dst, *args, **kwargs)",
            "    work = kwargs.get('dst_dir_fd')",
            "    if work is not None and str(dst) == sys.argv[4] and not fired:",
            "        fired.append(True)",
            "        os.unlink(dst, dir_fd=work)",
            "        os.mkfifo(dst, dir_fd=work)",
            "    return result",
            "os.replace = planting",
            "sys.exit(m.main(['--source', sys.argv[2], '--reviewer', '--target', sys.argv[3], '--apply']))",
        ]) + "\n")
        # A subprocess, not main() in-process: today the recheck's open blocks forever and only the timeout ends it.
        r = subprocess.run([sys.executable, str(driver), str(SCRIPT), str(self.src_b), str(self.target), SIDECAR],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("not a regular file", r.stderr)
        self.assertIn("the config was not published", r.stderr)
        self.assertEqual(self.cfg.read_bytes(), before)  # the old config is intact: the pair was not completed
        self.assertTrue(stat.S_ISFIFO(os.lstat(self.side).st_mode))  # the planted fifo stays where it was put
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])  # cleanup removed only its own scratch

    def test_b3c_t5c_a_sidecar_swapped_between_the_read_and_the_recheck_is_refused(self):
        """The descriptor proves what was READ; the pathname must still name that same inode afterwards."""
        self.fresh(True)
        before = self.cfg.read_bytes()
        twin = self.tmp / "twin-sidecar"
        twin.write_bytes(self.side.read_bytes())
        os.chmod(twin, stat.S_IMODE(os.lstat(self.side).st_mode))
        twin_ino = os.lstat(twin).st_ino
        published, fired = [], []
        real_replace, real_lstat = os.replace, os.lstat

        def publishing(src, dst, *args, **kwargs):
            result = real_replace(src, dst, *args, **kwargs)
            if kwargs.get("dst_dir_fd") is not None and str(dst) == SIDECAR:
                published.append(True)  # the sidecar now sits at its final name in the pinned root
            return result

        def swap_before_recheck(path, *args, **kwargs):
            # After the sidecar's rename the only relative-name lstat of it in the pinned root is the recheck's own.
            if published and not fired and path == SIDECAR and kwargs.get("dir_fd") is not None:
                fired.append(True)
                real_replace(twin, self.side)  # a DIFFERENT inode, identical bytes, after the descriptor read
            return real_lstat(path, *args, **kwargs)

        with mock.patch.object(os, "replace", publishing), mock.patch.object(os, "lstat", swap_before_recheck):
            code, err = self.run_main(self.src_b)
        self.assertEqual(code, 2, err)  # RED: without the recheck the swap is ACCEPTED and the config published
        self.assertTrue(fired)  # the injection fired: no vacuous pass
        self.assertIn("the config was not published", err)
        self.assertEqual(self.cfg.read_bytes(), before)  # the old config is intact
        self.assertEqual(os.lstat(self.side).st_ino, twin_ino)  # the swapped inode, never the staged sidecar
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])

    def test_b3c_t6_a_successful_pair_publish_keeps_both_backups_and_leaves_no_scratch(self):
        self.fresh(True)  # CONTROL: the undisturbed success shape
        old_cfg, old_side = self.cfg.read_bytes(), self.side.read_bytes()
        self.assertEqual(self.run_main(self.src_b)[0], 0)
        config_backups = list(self.target.glob("opencode.json.bak-*"))
        sidecar_backups = list(self.target.glob(SIDECAR + ".bak-*"))
        self.assertEqual([p.read_bytes() for p in config_backups], [old_cfg])
        self.assertEqual([p.read_bytes() for p in sidecar_backups], [old_side])
        self.assertEqual([stat.S_IMODE(p.lstat().st_mode) & 0o077 for p in config_backups + sidecar_backups], [0, 0])
        self.assertEqual(stat.S_IMODE(self.cfg.lstat().st_mode), 0o600)
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])

    def test_b3c_t7_an_absent_sidecar_gets_only_the_config_backup_and_the_config_is_last(self):
        fresh = self.tmp / "legacy"
        self.m.build_reviewer(self.src, fresh)
        legacy = self.m._b1_reviewer_bytes(json.loads((fresh / "opencode.json").read_bytes()))[0]
        self.fresh(False)  # CONTROL: absent sidecar
        self.cfg.write_bytes(legacy)
        self.assertEqual(self.run_main()[0], 0)
        backups = [p for p in self.target.iterdir() if ".bak-" in p.name]
        self.assertEqual([(p.name.startswith("opencode.json.bak-"), p.read_bytes()) for p in backups], [(True, legacy)])
        self.assertTrue(self.side.is_file())
        self.assertEqual(self.side.read_bytes(), hashlib.sha256(self.cfg.read_bytes()).hexdigest().encode("ascii") + b"\n")

    def test_a_work_dir_detached_between_two_leaf_unlinks_stops_the_cleanup(self):
        real, seen, calls = os.unlink, [], []
        self.fresh(True)
        before = self.state()

        def refuse_with_a_foreign_entry():  # a refusal (stale config) leaves both leaves for the cleanup, plus a foreign entry
            work = next(self.target.glob(".derive-v2-*"))
            seen.append(work.name)
            (work / "foreign").write_bytes(b"FOREIGN")
            self.cfg.write_bytes(self.cfg.read_bytes() + b" ")

        def detaching(*args, **kwargs):
            result = real(*args, **kwargs)
            if kwargs.get("dir_fd") is not None and not calls:  # after the first leaf unlink: detach the work dir
                calls.append(True)
                os.rename(self.target / seen[0], self.tmp / "elsewhere")
            return result
        with mock.patch.object(os, "unlink", detaching):
            code, err = self.run_verifying(before={4: refuse_with_a_foreign_entry}, source=self.src_b)
        self.assertTrue(calls)
        self.assertEqual(code, 2, err)
        self.assertEqual(sorted(p.name for p in (self.tmp / "elsewhere").iterdir()),
                         [SIDECAR, "foreign", "opencode.json", "opencode.json.old"])  # nothing further deleted after the detach
        self.assertEqual((self.tmp / "elsewhere" / "foreign").read_bytes(), b"FOREIGN")
        self.assertIn("location unknown", err)
        self.assertNotIn(seen[0], err)  # the old path is not reported
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])

    def test_a_root_that_vanishes_after_creation_is_refused_and_nothing_lands_in_the_cwd(self):
        cwd = self.tmp / "cwd"
        cwd.mkdir()
        previous = os.getcwd()
        os.chdir(cwd)
        self.addCleanup(os.chdir, previous)
        real, fired = self.m._create_missing_parent_dirs, []

        def vanishing(*args, **kwargs):
            result = real(*args, **kwargs)
            if not fired and self.target.is_dir():  # the run's own creation of the root, then the root is removed
                fired.append(True)
                shutil.rmtree(self.target)
            return result
        for inject in (True, False):
            with self.subTest(inject=inject):
                shutil.rmtree(self.target, ignore_errors=True)  # a root that does not exist yet
                for leftover in cwd.iterdir():
                    leftover.unlink()
                fired.clear()
                with mock.patch.object(self.m, "_create_missing_parent_dirs", vanishing if inject else real):
                    code, err = self.run_main()
                self.assertEqual(code, 2 if inject else 0, err)
                self.assertEqual(bool(fired), inject)  # the injection fired exactly when asked: no vacuous pass
                self.assertEqual(list(cwd.iterdir()), [])  # nothing was written relative to the caller's cwd
                self.assertEqual(self.target.is_dir() and sorted(p.name for p in self.target.iterdir()) != [], not inject)

    def test_w2a_a_root_swapped_after_the_run_created_it_is_refused_before_any_rename(self):
        real, fired = self.m._create_missing_parent_dirs, []
        aside = self.tmp / "aside"

        def swapping(*args, **kwargs):
            result = real(*args, **kwargs)
            if not fired and self.target.is_dir():  # the run's own mkdir of the root: swap in R' holding opencode.jsonc
                fired.append(True)
                os.rename(self.target, aside)
                self.target.mkdir()
                (self.target / "opencode.jsonc").write_text("{}")
            return result
        shutil.rmtree(self.target, ignore_errors=True)
        with mock.patch.object(self.m, "_create_missing_parent_dirs", swapping):
            code, err = self.run_main()
        self.assertTrue(fired)
        self.assertEqual(code, 2, err)
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), ["opencode.jsonc"])  # nothing published into R'
        self.assertEqual(list(aside.iterdir()), [])
        shutil.rmtree(self.target)
        shutil.rmtree(aside)
        code, err = self.run_main()  # control: undisturbed absent root publishes both, finalises the staged mode, files are 0600
        self.assertEqual(code, 0, err)
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), sorted(["opencode.json", SIDECAR]))
        self.assertEqual((stat.S_IMODE(os.lstat(self.target).st_mode), stat.S_IMODE(os.lstat(self.cfg).st_mode)), (0o700, 0o600))

    def test_w2b_a_root_removed_after_the_pin_is_refused_and_never_recreated(self):
        real = os.mkdir
        for owned in (True, False):  # an existing root pinned at the start, then a root this run created and pinned
            with self.subTest(owned=owned):
                self.fresh(owned)

                def removing(*args, **kwargs):
                    if kwargs.get("dir_fd") is not None:  # the work dir is created inside the pinned root
                        shutil.rmtree(self.target)
                    return real(*args, **kwargs)
                with mock.patch.object(os, "mkdir", removing):
                    code, err = self.run_main(self.src_b)
                self.assertEqual(code, 2, err)
                self.assertIn("refused", err)
                self.assertFalse(self.target.exists())  # nothing recreated it
                self.fresh(owned)  # control
                self.assertEqual(self.run_main(self.src_b)[0], 0)

    def test_w3_a_root_swapped_for_one_holding_the_approved_files_is_refused(self):
        real, aside = self.m.build_reviewer, self.tmp / "aside"

        def swapping(*args, **kwargs):
            result = real(*args, **kwargs)  # discovery has now approved this root's inode
            os.rename(self.target, aside)
            self.target.mkdir()
            for name in os.listdir(aside):  # the approved files, same inodes, in a different directory
                os.rename(aside / name, self.target / name)
            return result
        for hooked in (True, False):
            with self.subTest(hooked=hooked):
                shutil.rmtree(aside, ignore_errors=True)
                self.fresh(True)
                before = self.state()
                with mock.patch.object(self.m, "build_reviewer", swapping if hooked else real):
                    code, err = self.run_main(self.src_b)
                self.assertEqual(code, 2 if hooked else 0, err)
                self.assertEqual(self.state() == before, hooked)  # refused: R' untouched; control: published

    def test_w4_a_skipped_entry_is_still_verified_before_the_sidecar_is_published(self):
        m, real = self.m, os.mkdir
        stage = self.tmp / "stage"
        stage.mkdir()
        (stage / "opencode.json").write_bytes(b"same\n")
        (stage / SIDECAR).write_text("0" * 64 + "\n")
        for hooked in (True, False):
            with self.subTest(hooked=hooked):
                shutil.rmtree(self.target, ignore_errors=True)
                self.target.mkdir()
                self.cfg.write_bytes(b"same\n")  # equal to the staged bytes: skipped, no write
                info = os.lstat(self.target)
                approved = {"opencode.json": m._read_nofollow(str(self.cfg)), SIDECAR: None, "root": (info.st_dev, info.st_ino)}

                def editing(*args, **kwargs):
                    if hooked and kwargs.get("dir_fd") is not None:  # while the sidecar (the only write) is being staged
                        self.cfg.write_bytes(b"edited concurrently\n")
                    return real(*args, **kwargs)
                with mock.patch.object(os, "mkdir", editing), redirect_stdout(io.StringIO()):
                    if hooked:
                        with self.assertRaises(m.DeriveError):
                            m.publish([(stage, self.target)], True, fresh_mode=0o600, approved=approved)
                        self.assertFalse(self.side.exists())  # the sidecar was not published
                    else:
                        m.publish([(stage, self.target)], True, fresh_mode=0o600, approved=approved)
                        self.assertTrue(self.side.is_file())

    def test_a_dry_run_writes_nothing_for_an_absent_and_for_an_existing_root(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                shutil.rmtree(self.target, ignore_errors=True)
                if existing:
                    self.target.mkdir()
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                    self.assertEqual(self.m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target)]), 0)
                self.assertEqual(self.target.is_dir() and list(self.target.iterdir()), [] if existing else False)

    def test_a_transient_absence_at_planning_still_produces_the_approved_backup(self):
        self.fresh(True)
        old, aside = self.cfg.read_bytes(), self.target.parent / "aside"
        code, err = self.run_verifying(after={1: lambda: os.rename(self.cfg, aside)}, before={2: lambda: os.rename(aside, self.cfg)}, source=self.src_b)
        self.assertEqual(code, 0, err)
        self.assertEqual([p.read_bytes() for p in self.target.glob("opencode.json.bak-*")], [old])

    def test_an_unchanged_owned_config_is_a_noop_without_a_backup(self):
        self.fresh(True)
        before = self.state()
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.state(), before)

    def test_a_changed_owned_config_publishes_keeps_its_mode_and_backs_up_the_old_bytes(self):
        self.fresh(True)
        old = self.cfg.read_bytes()
        os.chmod(self.cfg, 0o640)
        self.assertEqual(self.run_main(self.src_b)[0], 0)
        self.assertNotEqual(self.cfg.read_bytes(), old)
        self.assertEqual(stat.S_IMODE(os.lstat(self.cfg).st_mode), 0o640)
        backups = [p for p in self.target.iterdir() if p.name.startswith("opencode.json.bak-")]
        self.assertEqual([(p.read_bytes(), stat.S_IMODE(os.lstat(p).st_mode)) for p in backups], [(old, 0o600)])  # tightened to owner-only

    def test_the_backup_is_never_more_permissive_than_the_original(self):
        # The snapshot cannot carry the original's ACL, so the backup keeps owner bits only: no group or other access.
        for mode, expected in ((0o644, 0o600), (0o640, 0o600), (0o600, 0o600), (0o400, 0o400)):
            with self.subTest(mode=oct(mode)):
                self.fresh(True)
                old = self.cfg.read_bytes()
                os.chmod(self.cfg, mode)
                self.assertEqual(self.run_main(self.src_b)[0], 0)
                backups = list(self.target.glob("opencode.json.bak-*"))
                self.assertEqual([(p.read_bytes(), stat.S_IMODE(os.lstat(p).st_mode)) for p in backups], [(old, expected)])
                self.assertEqual(stat.S_IMODE(os.lstat(self.cfg).st_mode), mode)  # the config itself keeps its mode

    def test_an_exact_b1_migration_still_works_and_a_stale_b1_is_refused(self):
        fresh = self.tmp / "fresh"
        self.m.build_reviewer(self.src, fresh)
        legacy = self.m._b1_reviewer_bytes(json.loads((fresh / "opencode.json").read_bytes()))[0]
        for stale in (False, True):
            with self.subTest(stale=stale):
                self.fresh(False)
                self.cfg.write_bytes(legacy)
                if not stale:
                    self.assertEqual(self.run_main()[0], 0)
                    self.assertTrue(self.side.is_file())
                    self.assertEqual([p.read_bytes() for p in self.target.glob("opencode.json.bak-*")], [legacy])
                else:
                    self.assert_refused_untouched(lambda: self.cfg.write_bytes(legacy + b" "))
                    self.assertFalse(self.side.exists())

    def test_target_dot_screens_the_real_parent(self):
        parent = self.tmp / "p"
        target = parent / "t"
        target.mkdir(parents=True)
        for name in ("opencode.json", "opencode.jsonc"):
            with self.subTest(name=name):
                (parent / name).write_text("{}")
                r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--reviewer", "--target", "."],
                                   capture_output=True, text=True, cwd=target)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn(str(parent / name), r.stderr)
                (parent / name).unlink()
                r = subprocess.run([sys.executable, str(SCRIPT), "--source", str(self.src), "--reviewer", "--target", "."],
                                   capture_output=True, text=True, cwd=target)  # control: nothing planted
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_production_launcher_home_layout_is_screened(self):
        # HOME=<root>/config/home (start-secure-opencode-v2-reviewer), beside the probe layout <root>/home.
        root = self.tmp / "root"
        target = root / "config" / "opencode"
        target.mkdir(parents=True)
        home_cfg = root / "config" / "home" / ".config" / "opencode"
        home_cfg.mkdir(parents=True)
        self.assertEqual(self.run_main(target=target, mutate=None)[0], 0)  # control: clean layout
        for name in ("opencode.json", "opencode.jsonc"):
            with self.subTest(name=name):
                (home_cfg / name).write_text("{}")
                code, err = self.run_main(target=target)
                self.assertEqual(code, 2, err)
                self.assertIn(repr(str(home_cfg / name)), err)
                (home_cfg / name).unlink()
        with self.subTest("uninspectable"):
            os.chmod(home_cfg.parent, 0)
            self.addCleanup(os.chmod, home_cfg.parent, 0o755)
            code, err = self.run_main(target=target)
            os.chmod(home_cfg.parent, 0o755)
            self.assertEqual(code, 2, err)
        self.assertEqual(self.run_main(target=target)[0], 0)  # control again once cleared


class LeftoverScratchDir(unittest.TestCase):
    """B3c P2: a leftover `.derive-v2-<16 hex>` work directory is still REFUSED (never allowlisted); only its message is
    targeted manual remediation, and derive never deletes it."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.src = reviewer_source(self.tmp)
        self.target = self.tmp / "t"
        self.target.mkdir()

    def run_main(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = self.m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target), "--apply"])
        return code, err.getvalue()

    def test_t8_a_leftover_scratch_dir_is_refused_with_manual_remediation(self):
        scratch = self.target / (".derive-v2-" + "0123456789abcdef")
        scratch.mkdir(mode=0o700)
        os.chmod(scratch, 0o700)  # empty and 0700: still not owned by this run
        code, err = self.run_main()
        self.assertEqual(code, 2, err)
        self.assertIn(repr(str(scratch)), err)  # the path is escaped exactly once
        self.assertIn("leftover scratch directory", err)
        self.assertIn("interrupted derive run", err)
        self.assertIn("remove", err)
        self.assertIn("not running", err)
        self.assertTrue(scratch.is_dir())  # derive never deletes it
        self.assertEqual(sorted(p.name for p in self.target.iterdir()), [scratch.name])

    def test_t9_a_plain_stray_directory_keeps_the_generic_message(self):
        stray = self.target / "agent"
        stray.mkdir()
        code, err = self.run_main()
        self.assertEqual(code, 2, err)
        self.assertIn(repr(str(stray)), err)
        self.assertIn("unexpected pre-existing config discovery entries", err)
        self.assertNotIn("leftover scratch directory", err)

    def test_t10_two_successive_runs_leave_no_scratch(self):
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual(list(self.target.glob(".derive-v2-*")), [])


def _effective_permission(global_perm, agent_perm, tool):
    """Evaluate V2 last-match-wins permission across global and agent maps."""
    value = None
    for layer in (global_perm, agent_perm):
        if not isinstance(layer, dict):
            continue
        for pattern, effect in layer.items():
            if not fnmatch.fnmatchcase(tool, pattern):
                continue
            if isinstance(effect, dict):
                sub_effect = None
                for sub_pat, sub_val in effect.items():
                    if sub_pat == "*":
                        sub_effect = sub_val
                value = sub_effect
            else:
                value = effect
    return value


class EngramReadOnlyConfig(unittest.TestCase):
    """R3 U2: read-only Engram MCP in global-config/opencode.json and derived V2 output."""

    READERS = ("gentle-orchestrator", "explore", "gentle-ai-explore")
    READ_TOOLS = ("engram_mem_search", "engram_mem_get_observation", "engram_mem_context", "engram_mem_current_project")
    WRITE_TOOLS = ("engram_mem_save", "engram_mem_update", "engram_mem_delete")
    EXPECTED_COMMAND = [
        "/home/linuxbrew/.linuxbrew/bin/engram",
        "mcp",
        "--tools=mem_search,mem_get_observation,mem_context,mem_current_project",
    ]
    EXPECTED_ENV = {
        "ENGRAM_DATA_DIR": "/home/james/.engram",
        "ENGRAM_NO_UPDATE_CHECK": "1",
    }

    @classmethod
    def _derive_into_temp(cls, source_dir):
        tmp_dir = tempfile.TemporaryDirectory()
        root = Path(tmp_dir.name)
        derive = load()

        skills_dir = root / "gentle-skills"
        for skill in derive.GENTLE_AI_SKILLS:
            sd = skills_dir / "skills" / skill
            sd.mkdir(parents=True)
            (sd / "SKILL.md").write_text(f"# {skill}\n", encoding="utf-8")

        fork_dir = root / "fork"
        fork_dir.mkdir()
        (fork_dir / "package.json").write_text(
            json.dumps({"name": derive.FORK_NAME, "exports": "./index.ts"}),
            encoding="utf-8",
        )
        (fork_dir / "index.ts").write_text("export default {}\n", encoding="utf-8")

        if SANDBOX.exists():
            sandbox_repo = SANDBOX
        else:
            sandbox_repo = root / "sandbox"
            (sandbox_repo / "opencode" / "plugins" / "lib").mkdir(parents=True)

        target = root / "v2-target"
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--source",
                str(source_dir),
                "--sandbox-repo",
                str(sandbox_repo),
                "--target",
                str(target),
                "--apply",
                "--gentle-ai-skills-dir",
                str(skills_dir),
                "--rate-limit-fork-source",
                str(fork_dir),
            ],
            capture_output=True,
            text=True,
        )
        return proc, target, tmp_dir

    @classmethod
    def setUpClass(cls):
        cls._tmp_dir = None
        proc, target, tmp_dir = cls._derive_into_temp(REPO / "global-config")
        cls._tmp_dir = tmp_dir
        if proc.returncode != 0:
            raise AssertionError(f"derive failed ({proc.returncode}): {proc.stdout}\n{proc.stderr}")
        cls.derived = json.loads((target / "opencode.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        if cls._tmp_dir is not None:
            cls._tmp_dir.cleanup()

    def _assert_reader_write_denies(self, derived):
        for reader in self.READERS:
            for tool in self.WRITE_TOOLS:
                self.assertEqual(
                    _effective_permission(
                        derived.get("permission"),
                        derived["agent"][reader].get("permission"),
                        tool,
                    ),
                    "deny",
                    f"{reader}.{tool}",
                )

    def test_derived_mcp_engram_keeps_command_environment_and_codemode_false(self):
        self.assertIn("engram", self.derived["mcp"])
        engram = self.derived["mcp"]["engram"]
        self.assertEqual(engram.get("type"), "local")
        self.assertIs(engram.get("enabled"), True)
        self.assertEqual(engram.get("command"), self.EXPECTED_COMMAND)
        self.assertEqual(engram.get("environment"), self.EXPECTED_ENV)
        self.assertIs(engram.get("codemode"), False)
        self.assertIs(self.derived["tools"].get("engram_*"), False)
        self.assertEqual(self.derived["permission"].get("engram_*"), "deny")
        self.assertEqual(self.derived["permission"].get("mem_*"), "deny")

    def test_reader_agents_allow_only_the_three_read_tools_and_deny_writes_by_last_match(self):
        for reader in self.READERS:
            with self.subTest(reader=reader):
                agent = self.derived["agent"][reader]
                tools = agent.get("tools") or {}
                # V2 does not let an exact agent tools name override the global
                # tools["engram_*"]=false: the reader must use the wildcard, as github_ro
                # does (R3 live check 07/12/26). Writes stay blocked by the MCP --tools
                # list, the permission denies below and the broker inventory.
                self.assertIs(tools.get("engram_*"), True, f"{reader}.tools.engram_*")
                enabled_engram = {
                    k for k, v in tools.items() if k.startswith("engram_") and v is True
                }
                self.assertEqual(enabled_engram, {"engram_*"}, reader)

                perm = agent.get("permission") or {}
                keys = list(perm.keys())
                self.assertIn("engram_*", perm, reader)
                self.assertIn("mem_*", perm, reader)
                self.assertEqual(perm["engram_*"], "deny", reader)
                self.assertEqual(perm["mem_*"], "deny", reader)
                deny_end = max(keys.index("engram_*"), keys.index("mem_*"))
                allow_indices = [keys.index(t) for t in self.READ_TOOLS]
                self.assertTrue(all(idx > deny_end for idx in allow_indices), reader)
                self.assertEqual(allow_indices, sorted(allow_indices), reader)
                for tool in self.READ_TOOLS:
                    self.assertEqual(perm[tool], "allow", f"{reader}.{tool}")
                    self.assertEqual(
                        _effective_permission(self.derived.get("permission"), perm, tool),
                        "allow",
                        f"{reader}.{tool}",
                    )
        self._assert_reader_write_denies(self.derived)

    def test_non_readers_astra_aliases_and_systematic_mirrors_deny_engram_mem_search(self):
        agents = self.derived["agent"]
        self.assertIn("stage-review", agents)
        self.assertIn("gentle-ai-worker", agents)
        self.assertEqual(
            _effective_permission(
                self.derived.get("permission"),
                agents["stage-review"].get("permission"),
                "engram_mem_search",
            ),
            "deny",
        )
        self.assertEqual(
            _effective_permission(
                self.derived.get("permission"),
                agents["gentle-ai-worker"].get("permission"),
                "engram_mem_search",
            ),
            "deny",
        )

        astra_non_readers = sorted(
            n for n in agents if n.endswith("-astra") and n[: -len("-astra")] not in self.READERS
        )
        self.assertTrue(astra_non_readers)
        for name in astra_non_readers:
            self.assertEqual(
                _effective_permission(
                    self.derived.get("permission"),
                    agents[name].get("permission"),
                    "engram_mem_search",
                ),
                "deny",
                name,
            )

        mirrors = sorted(load().ACCESS_MIRRORS)
        self.assertTrue(mirrors)
        for name in mirrors:
            self.assertIn(name, agents)
            self.assertEqual(
                _effective_permission(
                    self.derived.get("permission"),
                    agents[name].get("permission"),
                    "engram_mem_search",
                ),
                "deny",
                name,
            )

        for name, agent in agents.items():
            if name in self.READERS:
                continue
            self.assertEqual(
                _effective_permission(
                    self.derived.get("permission"),
                    agent.get("permission"),
                    "engram_mem_search",
                ),
                "deny",
                name,
            )
            tools = agent.get("tools") or {}
            for key, value in tools.items():
                if key.startswith("engram_"):
                    self.assertIsNot(value, True, f"{name}.tools.{key}")

    def test_positive_control_engram_wildcard_allow_last_on_explore_fails_write_deny(self):
        with tempfile.TemporaryDirectory() as src_tmp:
            mutated_src = Path(src_tmp) / "global-config"
            shutil.copytree(REPO / "global-config", mutated_src)
            (mutated_src.parent / "WORKFLOW.md").write_text("recipe\n")
            cfg_path = mutated_src / "opencode.json"
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
            explore_perm = data["agent"]["explore"]["permission"]
            explore_perm.pop("engram_*", None)
            explore_perm["engram_*"] = "allow"
            cfg_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

            proc, target, out_tmp = self._derive_into_temp(mutated_src)
            try:
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                mutated_derived = json.loads((target / "opencode.json").read_text(encoding="utf-8"))
            finally:
                out_tmp.cleanup()

        with self.assertRaises(AssertionError):
            self._assert_reader_write_denies(mutated_derived)




class ReviewerInstallerEntries(unittest.TestCase):
    """Q190: the sandbox installer's anchor and plugins/ are accepted only when every property holds, the manifest is
    used only for the two plugin hashes, and the derive never changes them."""

    PLUGIN_FILES = {"reviewer-server-isolation.ts": b"// entry\n", "lib/reviewer-isolation-policy.ts": b"// policy\n"}

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.src = reviewer_source(self.tmp / "src")
        self.target = self.tmp / "root" / "config" / "opencode"
        self.target.mkdir(parents=True)
        self.manifest = self.tmp / "root" / "control" / "q178-reviewer-manifest-v1.json"
        self.manifest.parent.mkdir()
        patch = mock.patch.object(self.m, "REVIEWER_MANIFEST_PATH", self.manifest)
        patch.start()
        self.addCleanup(patch.stop)
        self.install()

    def install(self):
        anchor = self.target / ".q178-projection-anchor"
        anchor.write_bytes(b"q178-reviewer-projection/v1\n")
        os.chmod(anchor, 0o644)
        for relative, data in self.PLUGIN_FILES.items():
            path = self.target / "plugins" / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            os.chmod(path, 0o644)
        for directory in (self.target / "plugins", self.target / "plugins" / "lib"):
            os.chmod(directory, 0o755)
        self.write_manifest({k: hashlib.sha256(v).hexdigest() for k, v in self.PLUGIN_FILES.items()})

    def write_manifest(self, plugins, **extra):
        self.manifest.write_text(json.dumps({"kind": "x", "plugins": plugins, **extra}))
        os.chmod(self.manifest, 0o600)

    def snapshot(self):
        out = {}
        for path in sorted([*self.target.rglob("*"), self.manifest]):
            if path.is_file() and not path.is_symlink() and path.name not in ("opencode.json", SIDECAR) \
                    and ".derive-v2-" not in str(path):
                out[str(path)] = (path.read_bytes(), os.lstat(path).st_ino, stat.S_IMODE(os.lstat(path).st_mode))
        return out

    def derive(self):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = self.m.main(["--source", str(self.src), "--reviewer", "--target", str(self.target), "--apply"])
        return code, err.getvalue()

    def refuses(self):
        code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("unexpected pre-existing config discovery entries", err)
        self.assertFalse((self.target / "opencode.json").exists())

    def test_the_verified_installer_entries_are_accepted_and_kept_byte_identical(self):
        before = self.snapshot()
        self.assertEqual(len(before), 4)  # control: anchor, two plugins, manifest
        code, err = self.derive()
        self.assertEqual(code, 0, err)
        self.assertTrue((self.target / "opencode.json").exists())
        self.assertEqual(self.snapshot(), before)  # publish kept every entry byte- and inode-identical
        self.assertEqual(self.derive()[0], 0)  # and a re-derive still works
        self.assertEqual(self.snapshot(), before)

    def test_anchor_refusals(self):
        anchor = self.target / ".q178-projection-anchor"
        cases = {
            "wrong bytes": lambda: anchor.write_bytes(b"q178-reviewer-projection/v1"),
            "group writable": lambda: os.chmod(anchor, 0o664),
            "other writable": lambda: os.chmod(anchor, 0o646),
            "symlink": lambda: (anchor.unlink(), anchor.symlink_to(self.tmp / "elsewhere")),
            "directory": lambda: (anchor.unlink(), anchor.mkdir()),
        }
        for name, mutate in cases.items():
            with self.subTest(name):
                shutil.rmtree(self.target)
                self.target.mkdir(parents=True)
                self.install()
                if name == "symlink":
                    (self.tmp / "elsewhere").write_bytes(b"q178-reviewer-projection/v1\n")
                mutate()
                self.refuses()

    def test_anchor_owned_by_another_uid_is_refused(self):
        shutil.rmtree(self.target / "plugins")  # isolate the anchor: plugins would also refuse on the manifest owner
        with mock.patch.object(self.m.os, "getuid", return_value=os.getuid() + 1):
            self.refuses()
        self.assertEqual(self.derive()[0], 0)  # positive control: the real uid accepts the same anchor

    def test_plugins_refusals(self):
        plugins = self.target / "plugins"
        def extra_top(): (plugins / "extra.ts").write_bytes(b"x")
        def extra_lib(): (plugins / "lib" / "extra.ts").write_bytes(b"x")
        def missing_file(): (plugins / "lib" / "reviewer-isolation-policy.ts").unlink()
        def symlink_file():
            real = self.tmp / "real.ts"; real.write_bytes(self.PLUGIN_FILES["reviewer-server-isolation.ts"])
            (plugins / "reviewer-server-isolation.ts").unlink(); (plugins / "reviewer-server-isolation.ts").symlink_to(real)
        def symlink_lib():
            real = self.tmp / "reallib"; shutil.copytree(plugins / "lib", real)
            shutil.rmtree(plugins / "lib"); (plugins / "lib").symlink_to(real)
        def symlink_plugins():
            real = self.tmp / "realplugins"; shutil.copytree(plugins, real)
            shutil.rmtree(plugins); plugins.symlink_to(real)
        def hash_mismatch(): (plugins / "reviewer-server-isolation.ts").write_bytes(b"tampered")
        def group_writable(): os.chmod(plugins / "lib", 0o775)
        def file_writable(): os.chmod(plugins / "reviewer-server-isolation.ts", 0o666)
        def manifest_missing(): self.manifest.unlink()
        def manifest_extra_key(): self.write_manifest({**{k: hashlib.sha256(v).hexdigest() for k, v in self.PLUGIN_FILES.items()}, "x.ts": "0" * 64})
        def manifest_missing_key(): self.write_manifest({"reviewer-server-isolation.ts": hashlib.sha256(self.PLUGIN_FILES["reviewer-server-isolation.ts"]).hexdigest()})
        def manifest_bad_json(): self.manifest.write_text("{not json")
        def manifest_symlink():
            real = self.tmp / "m.json"; real.write_bytes(self.manifest.read_bytes()); self.manifest.unlink(); self.manifest.symlink_to(real)
        cases = (extra_top, extra_lib, missing_file, symlink_file, symlink_lib, symlink_plugins, hash_mismatch,
                 group_writable, file_writable, manifest_missing, manifest_extra_key, manifest_missing_key,
                 manifest_bad_json, manifest_symlink)
        for mutate in cases:
            with self.subTest(mutate.__name__):
                shutil.rmtree(self.target)
                self.target.mkdir(parents=True)
                self.install()
                mutate()
                self.refuses()

    def test_other_entries_still_refuse_even_beside_verified_ones(self):
        (self.target / "stray.txt").write_text("x")
        self.refuses()

    def test_the_manifest_is_used_only_for_hashes(self):
        self.write_manifest({k: hashlib.sha256(v).hexdigest() for k, v in self.PLUGIN_FILES.items()},
                            roots={"pluginsDir": "/nonexistent"}, agents={"x": 1})
        self.assertEqual(self.derive()[0], 0)

    def test_a_hardlinked_plugin_anchor_or_manifest_is_refused(self):
        for name, path in (("plugin", self.target / "plugins" / "reviewer-server-isolation.ts"),
                           ("lib plugin", self.target / "plugins" / "lib" / "reviewer-isolation-policy.ts"),
                           ("anchor", self.target / ".q178-projection-anchor"), ("manifest", self.manifest)):
            with self.subTest(name):
                shutil.rmtree(self.target)
                self.target.mkdir(parents=True)
                self.install()
                self.assertEqual(os.stat(path).st_nlink, 1)  # control: single link before the extra link
                os.link(path, self.tmp / f"alias-{name.replace(' ', '-')}")
                self.refuses()

    def test_a_manifest_failure_has_its_own_message_and_comes_before_any_digest_compare(self):
        plugins = self.target / "plugins"
        (plugins / "reviewer-server-isolation.ts").write_bytes(b"tampered")  # a digest mismatch exists too
        os.chmod(self.manifest, 0o666)  # and the manifest itself is writable
        code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("manifest: not owner-owned or writable", err)
        self.assertNotIn("digest does not match", err)  # the manifest stage ended the check first
        os.chmod(self.manifest, 0o600)  # control: with a valid manifest the same tamper is a DIGEST message
        code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("digest does not match", err)
        self.assertNotIn("manifest:", err)

    def test_manifest_stage_refusals_name_the_manifest(self):
        good = {k: hashlib.sha256(v).hexdigest() for k, v in self.PLUGIN_FILES.items()}
        cases = {"extra key": {**good, "x.ts": "0" * 64}, "short digest": {**good, "reviewer-server-isolation.ts": "ab"},
                 "upper-case digest": {**good, "reviewer-server-isolation.ts": "A" * 64}}
        for name, plugins in cases.items():
            with self.subTest(name):
                self.write_manifest(plugins)
                code, err = self.derive()
                self.assertEqual(code, 2, err)
                self.assertIn("manifest:", err)
        self.write_manifest(good)  # control
        self.assertEqual(self.derive()[0], 0)

    def test_installer_entries_are_not_accepted_at_other_discovery_bases(self):
        (self.target.parent / "plugins").mkdir()  # the parent (config/) is also a discovery base; target's stay valid
        self.refuses()


class ReviewerRecordsDir(unittest.TestCase):
    """Q190 part 2: for a `<root>/config/opencode` target the ownership record and every backup live in
    `<root>/derive-records/`, never in config/opencode (the sandbox launcher refuses any other entry there)."""

    def setUp(self):
        self.m = load()
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.src = reviewer_source(self.tmp / "src")
        self.src2 = reviewer_source(self.tmp / "src2", mutate=lambda c: c["agent"][REVIEWER_IDS[0]].update(description="changed"))
        self.root = self.tmp / "root"
        self.target = self.root / "config" / "opencode"
        self.records = self.root / "derive-records"

    def derive(self, source=None, extra=("--apply",), target=None):
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = self.m.main(["--source", str(source or self.src), "--reviewer", "--target", str(target or self.target), *extra])
        return code, err.getvalue()

    def names(self, directory):
        return sorted(p.name for p in directory.iterdir())

    def test_apply_keeps_the_config_dir_clean_and_the_record_and_backups_in_derive_records(self):
        self.assertEqual(self.derive()[0], 0)
        self.assertEqual(self.names(self.target), ["opencode.json"])
        self.assertEqual(self.names(self.records), [SIDECAR])
        self.assertEqual(stat.S_IMODE(os.lstat(self.records).st_mode), 0o700)
        self.assertEqual(self.derive()[0], 0)  # a re-derive reads the record from the new place; nothing changes
        self.assertEqual(self.names(self.records), [SIDECAR])
        # a changed source replaces both files: the backups land in derive-records, not beside the config
        self.assertEqual(self.derive(self.src2)[0], 0)
        self.assertEqual(self.names(self.target), ["opencode.json"])
        names = self.names(self.records)
        self.assertEqual(len(names), 3, names)
        self.assertTrue(any(n.startswith("opencode.json.bak-") for n in names), names)
        self.assertTrue(any(n.startswith(SIDECAR + ".bak-") for n in names), names)
        recorded = (self.records / SIDECAR).read_text().strip()
        self.assertEqual(recorded, hashlib.sha256((self.target / "opencode.json").read_bytes()).hexdigest())
        self.assertEqual(self.derive(self.src2)[0], 0)  # and the new record keeps working

    def test_installer_entries_stay_untouched_beside_the_records_move(self):
        self.target.mkdir(parents=True)
        (self.target / ".q178-projection-anchor").write_bytes(b"q178-reviewer-projection/v1\n")
        os.chmod(self.target / ".q178-projection-anchor", 0o644)
        before = (self.target / ".q178-projection-anchor").read_bytes()
        self.assertEqual(self.derive()[0], 0)
        self.assertEqual(self.names(self.target), [".q178-projection-anchor", "opencode.json"])
        self.assertEqual((self.target / ".q178-projection-anchor").read_bytes(), before)

    def test_a_legacy_record_or_backup_in_the_config_dir_refuses_by_name_and_is_not_moved(self):
        self.assertEqual(self.derive()[0], 0)
        for legacy in (SIDECAR, "opencode.json.bak-20260101T000000.1", SIDECAR + ".bak-20260101T000000.1"):
            with self.subTest(legacy):
                shutil.rmtree(self.root)
                self.assertEqual(self.derive()[0], 0)  # control: the clean tree derives
                (self.target / legacy).write_text("legacy\n")
                code, err = self.derive(self.src2)
                self.assertEqual(code, 2, err)
                self.assertIn(legacy, err)
                self.assertIn("derive-records", err)
                self.assertEqual((self.target / legacy).read_text(), "legacy\n")  # not moved or deleted
                if (self.records / legacy).exists():  # the record itself exists there from the control derive
                    self.assertNotEqual((self.records / legacy).read_text(), "legacy\n")  # never replaced by the legacy file

    def test_an_unsafe_records_dir_refuses(self):
        def link():
            self.records.symlink_to(self.tmp / "elsewhere")
        def group_writable():
            self.records.mkdir(); os.chmod(self.records, 0o770)
        def not_a_dir():
            self.records.write_text("x")
        for name, mutate in (("symlink", link), ("group-writable", group_writable), ("file", not_a_dir)):
            with self.subTest(name):
                shutil.rmtree(self.root, ignore_errors=True)
                (self.tmp / "elsewhere").mkdir(exist_ok=True)
                self.root.mkdir()
                mutate()
                code, err = self.derive()
                self.assertEqual(code, 2, err)
                self.assertIn("derive-records", err)
                self.assertFalse((self.target / "opencode.json").exists())
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir()
        self.records.mkdir(mode=0o700)
        self.assertEqual(self.derive()[0], 0)  # control: a private existing records dir is accepted

    def test_a_records_dir_owned_by_another_uid_refuses(self):
        self.records.mkdir(parents=True, mode=0o700)
        with mock.patch.object(self.m.os, "getuid", return_value=os.getuid() + 1):
            code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("derive-records", err)
        self.assertEqual(self.derive()[0], 0)  # control: the real uid is accepted

    STAMP = "20990101T000000.000001"

    def derive_at_fixed_stamp(self, source):
        class Fixed:
            @staticmethod
            def now():
                class Moment:
                    @staticmethod
                    def strftime(_fmt):
                        return ReviewerRecordsDir.STAMP
                return Moment()
        with mock.patch.object(self.m, "datetime", Fixed):
            return self.derive(source)

    def tree_state(self):
        return {str(p.relative_to(self.root)): (p.read_bytes() if p.is_file() and not p.is_symlink() else None)
                for p in sorted(self.root.rglob("*"))}

    def test_a_link_at_a_planned_backup_name_in_derive_records_refuses_before_any_write(self):
        for name in ("opencode.json", SIDECAR):
            with self.subTest(name):
                shutil.rmtree(self.root, ignore_errors=True)
                self.assertEqual(self.derive()[0], 0)
                planned = self.records / f"{name}.bak-{self.STAMP}"
                planned.symlink_to(self.tmp / "elsewhere")
                before = self.tree_state()
                code, err = self.derive_at_fixed_stamp(self.src2)  # a changed source plans both backups
                self.assertEqual(code, 2, err)
                self.assertIn("symlink", err)
                self.assertEqual(self.tree_state(), before)  # nothing written: config, record and links untouched
                self.assertFalse((self.tmp / "elsewhere").exists())  # and the link was never written through
        shutil.rmtree(self.root, ignore_errors=True)  # control: with no link the same fixed-stamp run publishes
        self.assertEqual(self.derive()[0], 0)
        self.assertEqual(self.derive_at_fixed_stamp(self.src2)[0], 0)
        self.assertTrue((self.records / f"opencode.json.bak-{self.STAMP}").is_file())

    def test_a_record_replaced_after_publish_refuses_the_config_and_leaves_it_unchanged(self):
        self.assertEqual(self.derive()[0], 0)
        config_before = (self.target / "opencode.json").read_bytes()
        real = self.m._revalidate_published

        def swapped(root_fd, name, ident, data):
            decoy = self.records / "decoy"
            decoy.write_text("0" * 64 + "\n")
            os.replace(decoy, self.records / SIDECAR)  # another inode, other bytes, after step 1
            return real(root_fd, name, ident, data)
        with mock.patch.object(self.m, "_revalidate_published", swapped):
            code, err = self.derive(self.src2)
        self.assertEqual(code, 2, err)
        self.assertIn("config was not published", err)
        self.assertEqual((self.target / "opencode.json").read_bytes(), config_before)
        shutil.rmtree(self.root, ignore_errors=True)
        self.assertEqual(self.derive()[0], 0)
        self.assertEqual(self.derive(self.src2)[0], 0)

    def test_a_dry_run_creates_nothing(self):
        code, err = self.derive(extra=())
        self.assertEqual(code, 0, err)
        self.assertFalse(self.root.exists())

    def test_other_target_shapes_keep_the_record_beside_the_config(self):
        flat = self.tmp / "flat"
        self.assertEqual(self.derive(target=flat)[0], 0)
        self.assertEqual(self.names(flat), [SIDECAR, "opencode.json"])
        self.assertFalse((self.tmp / "derive-records").exists())


    # --- Codex round 1 (Q190): records dir hardening -------------------------------------------------------------
    def test_a_records_dir_with_mode_0755_is_refused_not_chmodded(self):
        self.records.mkdir(parents=True)
        os.chmod(self.records, 0o755)
        code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("0700", err)
        self.assertEqual(stat.S_IMODE(os.lstat(self.records).st_mode), 0o755)  # never chmodded
        os.chmod(self.records, 0o700)  # control: exactly 0700 is accepted
        self.assertEqual(self.derive()[0], 0)

    def test_a_computed_records_path_inside_a_protected_root_is_refused(self):
        with mock.patch.object(self.m, "V1_ROOTS", (self.records,)):
            code, err = self.derive()
        self.assertEqual(code, 2, err)
        self.assertIn("protected config root", err)
        self.assertFalse(self.root.exists())
        with mock.patch.object(self.m, "V1_ROOTS", (self.tmp / "unrelated",)):  # control: an unrelated protected root
            self.assertEqual(self.derive()[0], 0)

    def test_stale_scratch_in_derive_records_is_refused(self):
        self.assertEqual(self.derive()[0], 0)
        scratch = self.records / ".derive-v2-0123456789abcdef"
        scratch.mkdir()
        before = self.tree_state()
        code, err = self.derive(self.src2)
        self.assertEqual(code, 2, err)
        self.assertIn(".derive-v2-0123456789abcdef", err)
        self.assertEqual(self.tree_state(), before)
        scratch.rmdir()  # control: without the scratch the same run publishes
        self.assertEqual(self.derive(self.src2)[0], 0)

    def test_a_config_staging_failure_leaves_the_live_record_and_config_a_matching_pair(self):
        self.assertEqual(self.derive()[0], 0)
        before = self.tree_state()
        real_open = os.open

        def failing(path, flags, *a, **k):
            if path == "opencode.json" and flags & os.O_CREAT and k.get("dir_fd") is not None:
                raise OSError(28, "No space left on device")
            return real_open(path, flags, *a, **k)
        with mock.patch.object(self.m.os, "open", failing):
            code, err = self.derive(self.src2)
        self.assertEqual(code, 2, err)
        self.assertEqual(self.tree_state(), before)  # record, backups and config: nothing changed
        self.assertEqual(self.derive(self.src2)[0], 0)  # control: without the failure the run publishes
        recorded = (self.records / SIDECAR).read_text().strip()
        self.assertEqual(recorded, hashlib.sha256((self.target / "opencode.json").read_bytes()).hexdigest())

    def test_the_records_dir_gets_the_preflight_root_check_even_when_discovery_is_bypassed(self):
        staging = self.tmp / "stage"
        approved = {}
        self.m.build_reviewer(self.src, staging, self.target, approved)  # records absent at discovery
        self.records.parent.mkdir(parents=True)
        (self.tmp / "elsewhere").mkdir()
        self.records.symlink_to(self.tmp / "elsewhere")  # appears after discovery
        with self.assertRaises(self.m.DeriveError) as caught:
            self.m.publish([(staging, self.target)], False, fresh_mode=0o600, approved=approved)
        self.assertIn("symlink", str(caught.exception))
        self.records.unlink()  # control: with no link the same dry run passes
        self.m.publish([(staging, self.target)], False, fresh_mode=0o600, approved=approved)


if __name__ == "__main__":
    unittest.main()
