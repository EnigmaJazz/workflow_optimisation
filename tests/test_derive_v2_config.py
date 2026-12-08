"""scripts/derive-v2-config.py: derive the V2 config root from global-config/ (queue Q46, item "V2 config source").

The V1 config stays the single source of truth. The V2 root differs only where V2 requires it: the plugin list (V2 key
`plugins`; `~x.y.z` patch ranges for registry packages; the rate-limit fork as a DIRECTORY entry because V2 does not load
a single-file path; the auto-update fork and V1-only packages dropped) and the files V2 does not use are left out.
Permissions are NOT rewritten (the V1 policy denies the sandbox and host tools globally and grants them per agent; the
V2 fragment would weaken that), but the V2 rule "a tool with no rule is silently allowed" is enforced as a check.
"""
import contextlib
import fnmatch
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "derive-v2-config.py"
SANDBOX = Path.home() / "agent-sandbox-integration"
CHECKER = REPO / "verify" / "checkers" / "v2-config-check.py"


def load():
    spec = importlib.util.spec_from_file_location("derive_v2", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["derive_v2"] = mod
    spec.loader.exec_module(mod)
    return mod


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

    def test_registry_pins_become_patch_ranges(self):
        out, _ = self.derive(["@fro.bot/systematic@3.27.2", "@cortexkit/opencode-magic-context@0.49.29", "plain-pkg@1.2.3"])
        self.assertEqual(out, ["@fro.bot/systematic@~3.27.2", "@cortexkit/opencode-magic-context@~0.49.29", "plain-pkg@~1.2.3"])

    def test_the_fork_becomes_a_directory_entry(self):
        out, _ = self.derive([FORK_FILE])
        self.assertEqual(out, [f"file://{self.fork}"])

    def test_the_fork_directory_must_declare_exports(self):
        (self.fork / "package.json").write_text(json.dumps({"name": "x", "main": "index.ts"}))
        with self.assertRaisesRegex(self.m.DeriveError, "exports"):
            self.derive([FORK_FILE])

    def test_auto_update_and_v1_only_packages_are_dropped_and_reported(self):
        out, notes = self.derive([AUTO, "opencode-usage-total@0.3.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(out, ["@fro.bot/systematic@~3.27.2"])
        self.assertEqual(len(notes), 2)

    def test_an_unknown_local_path_or_unversioned_spec_needs_a_decision(self):
        for spec in ("file:///somewhere/else.js", "unpinned-package", "pkg@^1.0.0", "pkg@latest"):
            with self.assertRaises(self.m.DeriveError, msg=spec):
                self.derive([spec])

    def test_order_is_preserved(self):
        out, _ = self.derive(["b@1.0.0", "a@2.0.0"])
        self.assertEqual(out, ["b@~1.0.0", "a@~2.0.0"])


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

    def test_no_agent_is_intended_to_allow_an_approval_tool(self):
        # Owner 2026-11-22 (Q173 S3): the orchestrator's host_review_start is "ask", so no allow is intended.
        self.assertEqual(self.m.INTENDED_APPROVAL_ALLOWS, set())

    def test_an_orchestrator_review_start_allow_now_warns(self):
        config = {"permission": {"host_review_start": "deny"},
                  "agent": {"gentle-orchestrator": {"permission": {"host_review_start": "allow"}}}}
        warnings = self.m.check_rules(config, {"host_review_start": True})
        self.assertEqual(len(warnings), 1)
        self.assertIn("gentle-orchestrator", warnings[0])

    def test_ask_or_deny_for_approval_tools_gives_no_warning(self):
        config = {"permission": {"tool_plain": "deny", "tool_asks": "deny"}, "agent": {"a": {"permission": {"tool_asks": "ask"}}}}
        self.assertEqual(self.m.check_rules(config, {"tool_plain": False, "tool_asks": True}), [])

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
        # Secret files are unreadable for every agent, asserted on the derived file: no agent-level read rule may allow them.
        denies = {p for p, e in self.src["permission"]["read"].items() if e == "deny"}
        for name, agent in got["agent"].items():
            read = (agent.get("permission") or {}).get("read")
            self.assertNotEqual(read, "allow", name)
            if isinstance(read, dict):
                self.assertTrue(all(read.get(p) == "deny" for p in denies), name)
                self.assertEqual(list(read)[-len(denies):] and set(list(read)[-len(denies):]), denies, name)  # and they come last
        mirrored = got["agent"]["systematic-implementer"]
        reference = got["agent"]["gentle-ai-worker"]
        self.assertEqual(mirrored["permission"]["sandbox_bash"], "allow")
        self.assertEqual({k: v for k, v in mirrored["permission"].items()}, {k: v for k, v in reference["permission"].items() if k.startswith(("sandbox_", "host_"))})

    def test_the_plugin_list_is_v2_shaped(self):
        plugins = json.loads((self.out / "opencode.json").read_text())["plugins"]
        self.assertTrue(all("auto-update" not in p and "usage-total" not in p for p in plugins))
        self.assertTrue(any(p.startswith("@fro.bot/systematic@~") for p in plugins))
        self.assertTrue(any(p.endswith("opencode-rate-limit-fallback-mapped") for p in plugins))

    def test_the_root_has_the_files_v2_reads_and_not_the_ones_it_ignores(self):
        names = {p.relative_to(self.out).as_posix() for p in self.out.rglob("*") if p.is_file()}
        for needed in ("opencode.json", "cli.json", "AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json",
                       "plugins/systematic-routing-guard.ts", "plugins/workflow-health-check.ts", "plugins/astra-sol-upgrade.ts",
                       "plugins/lib/routing-guard-helpers.ts"):
            self.assertIn(needed, names)
        self.assertNotIn("tui.json", names)

    def test_every_file_reference_in_the_config_resolves_inside_the_root(self):
        import re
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
    def setUp(self):
        self.m = load()
        self.config = {"agent": {"ref": {"permission": {"sandbox_bash": "allow", "sandbox_apply": "ask", "edit": "deny"}, "tools": {"sandbox_bash": True, "grep": False}}}}

    def test_only_sandbox_and_host_rules_are_copied(self):
        notes = self.m.mirror_agent_access(self.config, {"target": "ref"})
        self.assertEqual(self.config["agent"]["target"], {"permission": {"sandbox_bash": "allow", "sandbox_apply": "ask"}, "tools": {"sandbox_bash": True}})
        self.assertEqual(len(notes), 1)

    def test_existing_target_settings_are_kept_and_mirrored_rules_win(self):
        self.config["agent"]["target"] = {"permission": {"sandbox_bash": "deny", "edit": "deny"}, "model": "m"}
        self.m.mirror_agent_access(self.config, {"target": "ref"})
        self.assertEqual(self.config["agent"]["target"]["permission"], {"sandbox_bash": "allow", "edit": "deny", "sandbox_apply": "ask"})
        self.assertEqual(self.config["agent"]["target"]["model"], "m")

    def test_a_missing_reference_agent_is_skipped_and_reported(self):
        config = {"agent": {}}
        notes = self.m.mirror_agent_access(config, {"target": "ref"})
        self.assertEqual(config["agent"], {})
        self.assertIn("skipped", notes[0])

    def test_every_overlay_agent_that_allows_sandbox_mutation_is_mirrored(self):
        # An overlay allow alone loses to the category denies on V2, so each such agent needs the mirror. This catches a new one.
        import re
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
        self.assertIn("1 agent(s): a", notes[0])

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
        import re
        for name, value in (("SOL_MODEL", self.m.ASTRA_SOL_MODEL), ("ASTRA_MODEL", self.m.ASTRA_MODEL), ("ASTRA_VARIANT", self.m.ASTRA_VARIANT), ("ASTRA_SUFFIX", self.m.ASTRA_SUFFIX)):
            self.assertEqual(re.search(rf'const {name} = "([^"]+)"', ts).group(1), value, name)
        block = re.search(r"function isImplementationRoute.*?\n}\n", ts, re.S).group(0)
        self.assertEqual(tuple(re.findall(r'name === "([^"]+)"', block)), self.m.ASTRA_IMPLEMENTATION_NAMES)
        self.assertEqual(tuple(re.findall(r"test\(name\)", block)).__len__(), len(self.m.ASTRA_IMPLEMENTATION_PATTERNS))
        for pattern in self.m.ASTRA_IMPLEMENTATION_PATTERNS:
            self.assertIn("/" + pattern + "/", block)
        self.assertIn("/" + self.m.ASTRA_REVIEW_ACTOR + "/", ts)


class V2PluginVersions(unittest.TestCase):
    """V2 can run a newer plugin than the shared source pins, so V1 (the rollback path) is untouched."""

    def setUp(self):
        self.m = load()

    def test_v2_runs_aft_0660_while_v1_keeps_the_shared_pin(self):
        # 0.66.0 checked 2026-11-18 under nono with the V2 profile (isolated test); 0.63.5 remains the rollback.
        self.assertEqual(self.m.V2_PLUGIN_VERSIONS, {"@cortexkit/aft-opencode": "0.66.0"})
        out, notes = self.m.derive_plugins(["@cortexkit/aft-opencode@0.62.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(out, ["@cortexkit/aft-opencode@~0.66.0", "@fro.bot/systematic@~3.27.2"])
        self.assertTrue(any("aft-opencode: V2 runs 0.66.0" in n and "0.62.0 for V1" in n for n in notes))

    def test_an_override_still_moves_v2_ahead_of_the_shared_pin_on_v2_only(self):
        self.m.V2_PLUGIN_VERSIONS = {"@cortexkit/aft-opencode": "0.63.4"}
        out, notes = self.m.derive_plugins(["@cortexkit/aft-opencode@0.62.0", "@fro.bot/systematic@3.27.2"])
        self.assertEqual(out, ["@cortexkit/aft-opencode@~0.63.4", "@fro.bot/systematic@~3.27.2"])
        self.assertTrue(any("aft-opencode: V2 runs 0.63.4" in n and "0.62.0 for V1" in n for n in notes))

    def test_a_source_pin_already_at_the_override_adds_no_note(self):
        self.m.V2_PLUGIN_VERSIONS = {"@cortexkit/aft-opencode": "0.63.4"}
        out, notes = self.m.derive_plugins(["@cortexkit/aft-opencode@0.63.4"])
        self.assertEqual((out, notes), (["@cortexkit/aft-opencode@~0.63.4"], []))

    def test_the_shared_v1_source_still_pins_the_old_aft(self):
        source = json.loads((REPO / "global-config" / "opencode.json").read_text())
        self.assertIn("@cortexkit/aft-opencode@0.62.0", source["plugin"])  # V1 rollback keeps the version it was proven with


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
        self.write_config({"plugin": [], "permission": {"tool_plain": "deny"}})
        self.m.HOME = self.tmp
        self.m.V1_ROOTS = (self.v1,)
        self.m.DEFAULT_ROOT = self.tmp / "default-root"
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


class Apply(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.src = self.tmp / "gc"
        (self.src / "plugins").mkdir(parents=True)
        (self.src / "opencode.json").write_text(json.dumps({"plugin": ["a@1.0.0"], "permission": {}, "agent": {}}))
        for name in ("work-unit-commits", "chained-pr"):
            skill = self.src / "skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(name)
        (self.src / "cli.json").write_text('{"plugins": []}')
        for name in ("AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json"):
            (self.src / name).write_text(name)
        self.sandbox = self.tmp / "sb"
        (self.sandbox / "opencode/plugins/lib").mkdir(parents=True)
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
        self.assertEqual(json.loads((self.target / "opencode.json").read_text())["plugins"], ["a@~1.0.0"])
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

    def test_apply_refuses_a_v1_root(self):
        r = self.run_script("--target", str(Path.home() / ".config/opencode"), "--apply")
        self.assertNotEqual(r.returncode, 0)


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


if __name__ == "__main__":
    unittest.main()
