"""R3 U4: verifier checks for read-only Engram MCP and permissions on V1 and V2."""

import copy
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_PATH = REPO / "global-config" / "opencode.json"
FALLBACK_PATH = REPO / "global-config" / "rate-limit-fallback.json"
SECTION_9_PATH = REPO / "verify" / "59-section-8-9-config-runtime.sh"
CHECKER_PATH = REPO / "verify" / "checkers" / "check-runtime-agents.cjs"
V2_ENTRY_PATH = REPO / "verify" / "checkers" / "check-engram-v2.cjs"


def make_debug_agent(name, agent_cfg, global_perm):
    """Build a V1-shaped debug agent JSON matching v2-agents-shim.cjs output."""
    perms = []
    for pmap in (global_perm, agent_cfg.get("permission")):
        if not isinstance(pmap, dict):
            continue
        for k, v in pmap.items():
            if isinstance(v, dict):
                perms.extend({"permission": k, "pattern": pat, "action": act} for pat, act in v.items())
            elif isinstance(v, str):
                perms.append({"permission": k, "pattern": "*", "action": v})
    tools = {
        r["permission"]: r["action"] != "deny"
        for r in perms
        if r["permission"] != "*" and r["pattern"] == "*" and r["action"] in ("allow", "ask", "deny")
    }
    return {"name": name, "mode": agent_cfg.get("mode", "subagent"), "permission": perms, "tools": tools}


class EngramVerifierV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")
        cls.source_cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

    def derived_fixture(self):
        cfg = copy.deepcopy(self.source_cfg)
        cfg["mcp"]["engram"]["codemode"] = False
        agents = cfg["agent"]
        agents["frontend-dev-premium-astra"] = copy.deepcopy(agents["frontend-dev-premium"])
        agents["systematic-implementer"] = {"permission": {"sandbox_apply": "ask"}, "tools": {"sandbox_apply": True}}
        gp = cfg["permission"]
        return cfg, {
            **{name: make_debug_agent(name, agent, gp) for name, agent in agents.items()},
            "correctness-reviewer": make_debug_agent("correctness-reviewer", {"mode": "subagent", "permission": {"grep": "deny"}}, gp),
        }

    def run_checker(self, cfg, runtime_agents=None, checker_path=CHECKER_PATH):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "opencode.json"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            argv = [self.runtime, str(V2_ENTRY_PATH), str(cfg_path), str(FALLBACK_PATH), str(checker_path)]
            if runtime_agents is not None:
                dbg_dir = root / "debug"
                dbg_dir.mkdir()
                for name, obj in runtime_agents.items():
                    (dbg_dir / f"{name}.json").write_text(json.dumps(obj), encoding="utf-8")
                argv.append(str(dbg_dir))
            result = subprocess.run(argv, capture_output=True, text=True, check=False)
        failures = [line.strip()[3:].strip() for line in result.stderr.splitlines() if line.strip().startswith("!!")]
        return result.returncode, failures, result.stdout + result.stderr

    def assert_fails_with(self, cfg, rt, code_prefix, msg=""):
        code, failures, output = self.run_checker(cfg, rt)
        self.assertEqual(code, 1, msg or output)
        self.assertTrue(any(f.startswith(code_prefix) for f in failures), f"{msg}: {failures}")
        return failures

    def test_good_config_passes_with_and_without_debug_dir(self):
        cfg, rt = self.derived_fixture()
        self.assertEqual(self.run_checker(cfg, rt)[:2], (0, []))
        self.assertEqual(self.run_checker(cfg, None)[:2], (0, []))

    def test_reader_astra_alias_is_not_a_reader(self):
        # derive-v2-config.py never derives an alias of a reader, so a copied alias must fail (Codex R3 r2).
        cfg, rt = self.derived_fixture()
        cfg["agent"]["explore-astra"] = copy.deepcopy(cfg["agent"]["explore"])
        self.assert_fails_with(cfg, None, "ENGRAM_READER_SET_INVALID", "config alias")
        rt["explore-astra"] = make_debug_agent("explore-astra", cfg["agent"]["explore-astra"], cfg["permission"])
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "runtime alias")

    def test_reader_needs_tools_wildcard_and_exact_write_tool_still_fails(self):
        # V2 hides exact tools names under the global tools["engram_*"]=false (R3 live check 07/12/26).
        cfg, rt = self.derived_fixture()
        tools = cfg["agent"]["explore"]["tools"]
        tools.pop("engram_*", None)
        tools.update({t: True for t in ("engram_mem_search", "engram_mem_get_observation", "engram_mem_context")})
        failures = self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "exact names only")
        self.assertTrue(any('tools["engram_*"]' in f for f in failures), failures)
        cfg, rt = self.derived_fixture()
        cfg["agent"]["explore"]["tools"]["engram_mem_save"] = True
        self.assert_fails_with(cfg, rt, "ENGRAM_WRITE_ALLOWED", "reader exact write tool true")

    def test_engram_mcp_invalid_mutations(self):
        mutations = [
            ("tools=agent", lambda c: c["mcp"]["engram"]["command"].__setitem__(2, "--tools=agent")),
            ("mem_save in --tools", lambda c: c["mcp"]["engram"]["command"].__setitem__(2, "--tools=mem_search,mem_get_observation,mem_context,mem_save")),
            ("second engram server", lambda c: c["mcp"].__setitem__("engram-extra", {"type": "local", "command": ["/home/linuxbrew/.linuxbrew/bin/engram", "mcp"], "enabled": True})),
            ("second server named engram-copy with unrelated command", lambda c: c["mcp"].__setitem__("engram-copy", {"type": "local", "command": ["/usr/bin/env", "true"], "enabled": True})),
            ("ENGRAM_DATA_DIR absent", lambda c: c["mcp"]["engram"]["environment"].pop("ENGRAM_DATA_DIR")),
            ("enabled false", lambda c: c["mcp"]["engram"].__setitem__("enabled", False)),
            ("type remote", lambda c: c["mcp"]["engram"].__setitem__("type", "remote")),
        ]
        for label, mutate in mutations:
            with self.subTest(case=label):
                cfg, rt = self.derived_fixture()
                mutate(cfg)
                self.assert_fails_with(cfg, rt, "ENGRAM_MCP_INVALID", label)

    def test_engram_codemode_on_mutations(self):
        for label, mutate in [("codemode true", lambda c: c["mcp"]["engram"].__setitem__("codemode", True)),
                              ("codemode absent", lambda c: c["mcp"]["engram"].pop("codemode"))]:
            with self.subTest(case=label):
                cfg, rt = self.derived_fixture()
                mutate(cfg)
                self.assert_fails_with(cfg, rt, "ENGRAM_CODEMODE_ON", label)

    def test_engram_global_deny_missing_mutations(self):
        cfg, rt = self.derived_fixture()
        del cfg["permission"]["engram_*"]
        failures = self.assert_fails_with(cfg, rt, "ENGRAM_GLOBAL_DENY_MISSING", "global engram_* absent")
        self.assertFalse(any(f.startswith(("ENGRAM_READER_SET_INVALID", "ENGRAM_WRITE_ALLOWED")) for f in failures), failures)
        for label, mutate in [("global mem_* absent", lambda c: c["permission"].pop("mem_*")),
                              ("top-level tools engram_* true", lambda c: c["tools"].__setitem__("engram_*", True))]:
            cfg, rt = self.derived_fixture()
            mutate(cfg)
            self.assert_fails_with(cfg, rt, "ENGRAM_GLOBAL_DENY_MISSING", label)

    def test_engram_reader_set_invalid_mutations(self):
        for label, name, mutate in [
            ("stage-review allows engram_mem_search", "stage-review", lambda p: p.__setitem__("engram_mem_search", "allow")),
            ("gentle-orchestrator missing engram_mem_search", "gentle-orchestrator", lambda p: p.pop("engram_mem_search")),
        ]:
            cfg, rt = self.derived_fixture()
            mutate(cfg["agent"][name]["permission"])
            rt[name] = make_debug_agent(name, cfg["agent"][name], cfg["permission"])
            self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", label)
        cfg, rt = self.derived_fixture()
        rt["correctness-reviewer"]["permission"].append({"permission": "engram_mem_search", "pattern": "*", "action": "allow"})
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "runtime-only non-reader leak")

        cfg, rt = self.derived_fixture()
        cfg["agent"]["gentle-ai-worker-astra"] = copy.deepcopy(cfg["agent"]["gentle-ai-worker"])
        cfg["agent"]["gentle-ai-worker-astra"]["permission"]["engram_mem_search"] = "allow"
        rt["gentle-ai-worker-astra"] = make_debug_agent("gentle-ai-worker-astra", cfg["agent"]["gentle-ai-worker-astra"], cfg["permission"])
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "non-reader -astra alias allows engram_mem_search")

        cfg, rt = self.derived_fixture()
        cfg["agent"]["explore-astra"] = copy.deepcopy(cfg["agent"]["explore"])
        cfg["agent"]["explore-astra"]["permission"]["engram_extra"] = "allow"
        rt["explore-astra"] = make_debug_agent("explore-astra", cfg["agent"]["explore-astra"], cfg["permission"])
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "fake explore-astra with extra Engram allow")

        cfg, rt = self.derived_fixture()
        cfg["agent"]["explore-astra"] = copy.deepcopy(cfg["agent"]["explore"])
        rt["explore-astra"] = make_debug_agent("explore-astra", cfg["agent"]["explore-astra"], cfg["permission"])
        rt["explore-astra"]["permission"].append({"permission": "engram_extra", "pattern": "*", "action": "allow"})
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "runtime-only fake explore-astra with extra Engram allow")

        cfg, rt = self.derived_fixture()
        rt["correctness-reviewer"] = {
            "name": "correctness-reviewer",
            "mode": "subagent",
            "permission": [{"permission": "grep", "pattern": "*", "action": "deny"}],
            "tools": {"grep": False},
        }
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "runtime non-reader missing engram rules")

        cfg, rt = self.derived_fixture()
        rt["correctness-reviewer"] = {
            "name": "correctness-reviewer",
            "mode": "subagent",
            "permission": [
                {"permission": "engram_*", "pattern": "*", "action": "unknown"},
                {"permission": "mem_*", "pattern": "*", "action": "unknown"},
            ],
            "tools": {"grep": False},
        }
        self.assert_fails_with(cfg, rt, "ENGRAM_READER_SET_INVALID", "runtime non-reader unknown action on engram rules")

    def test_engram_write_allowed_mutations(self):
        cfg, rt = self.derived_fixture()
        cfg["agent"]["explore"]["permission"].pop("engram_*", None)
        cfg["agent"]["explore"]["permission"]["engram_*"] = "allow"
        rt["explore"] = make_debug_agent("explore", cfg["agent"]["explore"], cfg["permission"])
        self.assert_fails_with(cfg, rt, "ENGRAM_WRITE_ALLOWED", "explore wildcard allow last")
        for agent_name, tool_name in [
            ("gentle-orchestrator", "engram_mem_save"),
            ("explore", "mem_save"),
            ("gentle-orchestrator", "engram_mem_session_end"),
            ("gentle-orchestrator", "engram_mem_custom_write"),
        ]:
            cfg, rt = self.derived_fixture()
            cfg["agent"][agent_name]["permission"][tool_name] = "allow"
            rt[agent_name] = make_debug_agent(agent_name, cfg["agent"][agent_name], cfg["permission"])
            self.assert_fails_with(cfg, rt, "ENGRAM_WRITE_ALLOWED", f"{agent_name}.{tool_name}")
        cfg, rt = self.derived_fixture()
        rt["explore"]["permission"].append({"permission": "engram_mem_judge", "pattern": "*", "action": "allow"})
        self.assert_fails_with(cfg, rt, "ENGRAM_WRITE_ALLOWED", "runtime-only write leak")

    def test_missing_shared_function_is_input_error(self):
        cfg, rt = self.derived_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "check-runtime-agents.cjs"
            bad.write_text(CHECKER_PATH.read_text(encoding="utf-8").replace("function engramMcpFailures(", "function renamedFn("), encoding="utf-8")
            code, failures, _ = self.run_checker(cfg, rt, checker_path=bad)
        self.assertEqual(code, 2)
        self.assertTrue(failures[0].startswith("ENGRAM_V2_INPUT_INVALID"), failures)

    def test_v1_checker_and_section_9_wiring(self):
        checker_text = CHECKER_PATH.read_text(encoding="utf-8")
        self.assertNotIn("ENGRAM_UNEXPECTEDLY_ENABLED", checker_text)
        for fn in ("engramMcpFailures", "engramGlobalDenyFailures", "engramReaderSetFailures", "engramWriteAllowedFailures"):
            self.assertIn(f"{fn}(", checker_text)
        text = SECTION_9_PATH.read_text(encoding="utf-8")
        v2_branch = text[text.index('if [ "${OC_MAJOR:-0}" = "2" ]; then'):text.index("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN")]
        self.assertIn('"$VERIFY_MODULE_DIR/checkers/check-engram-v2.cjs"', v2_branch)
        self.assertIn('fail "ENGRAM_V2_POLICY_CHECK_FAILED"', v2_branch)


if __name__ == "__main__":
    unittest.main()
