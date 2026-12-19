"""Q102 R1a: stage-review primary agent configuration, prompt, fallback opt-out, derive, and V2 checker controls.

Run: python3 -m unittest tests/test_stage_review.py -v
"""

import copy
import fnmatch
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG_PATH = REPO / "global-config" / "opencode.json"
PROMPT_PATH = REPO / "global-config" / "prompts" / "stage-review.md"
FALLBACK_PATH = REPO / "global-config" / "rate-limit-fallback.json"
DERIVE_PATH = REPO / "scripts" / "derive-v2-config.py"
SECTION_9_PATH = REPO / "verify" / "59-section-8-9-config-runtime.sh"
CHECKER_PATH = REPO / "verify" / "checkers" / "check-runtime-agents.cjs"
V2_ENTRY_PATH = REPO / "verify" / "checkers" / "check-stage-review-v2.cjs"

STAGE_REVIEW = "stage-review"
READ_TOOLS = ("host_stage_list", "host_stage_show")
DECISION_TOOLS = (
    "host_stage_approve",
    "host_stage_reject",
    "host_stage_apply",
    "host_stage_reconcile",
)
ALL_STAGE_TOOLS = READ_TOOLS + DECISION_TOOLS
ALLOWED_TOOLS = ("read", "grep", "glob") + READ_TOOLS
SANDBOX_TOOLS = (
    "sandbox_read",
    "sandbox_list",
    "sandbox_grep",
    "sandbox_diff",
    "sandbox_bash",
    "sandbox_edit",
    "sandbox_write",
    "sandbox_apply_patch",
    "sandbox_apply",
    "sandbox_copy_in",
    "sandbox_copy_out",
    "sandbox_discard",
    "sandbox_finish",
)


def load_derive():
    spec = importlib.util.spec_from_file_location("derive_v2_stage_review", DERIVE_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["derive_v2_stage_review"] = mod
    spec.loader.exec_module(mod)
    return mod


def effective_permission(global_perm, agent_perm, tool):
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


def effective_task_permission(global_perm, agent_perm, target=STAGE_REVIEW):
    """Evaluate V2 last-match-wins task permission for target."""
    value = None
    g_task = global_perm.get("task") if isinstance(global_perm, dict) else None
    if isinstance(g_task, str):
        value = g_task
    elif isinstance(g_task, dict):
        for pat, eff in g_task.items():
            if pat == target or ("*" in pat and fnmatch.fnmatchcase(target, pat)):
                value = eff

    if isinstance(agent_perm, str):
        return agent_perm
    if not isinstance(agent_perm, dict):
        return value
    for key, eff in agent_perm.items():
        if key == "*" and isinstance(eff, str):
            value = eff
        elif key == "task":
            if isinstance(eff, str):
                value = eff
            elif isinstance(eff, dict):
                for pat, sub_eff in eff.items():
                    if pat == target or ("*" in pat and fnmatch.fnmatchcase(target, pat)):
                        value = sub_eff
    return value


def make_debug_agent(name, agent_cfg, global_perm):
    """Build a V1-shaped debug agent JSON matching v2-agents-shim.cjs output."""
    perms = []

    def push_perm_map(pmap):
        if not isinstance(pmap, dict):
            return
        for k, v in pmap.items():
            if k == "task":
                if isinstance(v, str):
                    perms.append({"permission": "task", "pattern": "*", "action": v})
                elif isinstance(v, dict):
                    for pat, act in v.items():
                        perms.append({"permission": "task", "pattern": pat, "action": act})
            elif isinstance(v, dict):
                for pat, act in v.items():
                    perms.append({"permission": k, "pattern": pat, "action": act})
            elif isinstance(v, str):
                perms.append({"permission": k, "pattern": "*", "action": v})

    push_perm_map(global_perm)
    push_perm_map(agent_cfg.get("permission"))

    tools = {}
    for r in perms:
        if r["permission"] != "*" and r["pattern"] == "*" and r["action"] in ("allow", "ask", "deny"):
            tools[r["permission"]] = r["action"] != "deny"

    return {
        "name": name,
        "mode": agent_cfg.get("mode", "subagent"),
        "permission": perms,
        "tools": tools,
    }


def make_runtime_stage_review_agent(agent_cfg, global_perm):
    """Build the runtime stage-review agent with V2's real permission order.

    The shim preserves the order opencode reports in `agent.permissions`. V2 appends agent-level keys that are new
    relative to the global permission after the inherited global keys, so an agent-level `host_*` deny lands after the
    global `host_stage_*` grants and wins the last match. Modeling that order here makes the fixture reproduce the
    runtime failure instead of hiding it behind the config-side order.
    """
    dbg = make_debug_agent(STAGE_REVIEW, agent_cfg, global_perm)
    host_rule = (agent_cfg.get("permission") or {}).get("host_*")
    if host_rule is None:
        return dbg
    dbg["permission"] = [
        rule for rule in dbg["permission"]
        if not (rule["permission"] == "host_*" and rule["pattern"] == "*")
    ] + [{"permission": "host_*", "pattern": "*", "action": host_rule}]
    return dbg


class StageReviewConfigShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        cls.agents = cls.config["agent"]
        cls.global_perm = cls.config["permission"]

    def test_agent_exists_with_primary_mode_model_description_and_prompt(self):
        self.assertIn(STAGE_REVIEW, self.agents)
        sr = self.agents[STAGE_REVIEW]
        self.assertEqual(sr.get("mode"), "primary")
        self.assertEqual(sr.get("model"), "opencode-go/muse-ember-1.1")
        self.assertIsInstance(sr.get("description"), str)
        self.assertTrue(sr["description"].strip())
        self.assertEqual(sr.get("prompt"), "{file:./prompts/stage-review.md}")
        if "variant" in sr:
            self.assertNotEqual(sr["variant"], "")

    def test_prompt_file_exists_and_contains_required_instructions(self):
        self.assertTrue(PROMPT_PATH.is_file(), f"missing prompt file: {PROMPT_PATH}")
        text = PROMPT_PATH.read_text(encoding="utf-8")
        lower = text.lower()
        for tool in ALL_STAGE_TOOLS:
            self.assertIn(tool, text)
        self.assertIn("summary", lower)
        self.assertIn("valid", lower)
        self.assertIn("reason", lower)
        self.assertIn("never write", lower)
        self.assertIn("truncated", lower)
        self.assertIn("absent", lower)
        self.assertIn("reject", lower)
        self.assertIn("rebuild", lower)
        self.assertIn("smaller", lower)
        self.assertIn("tier 1", lower)
        self.assertIn("owner", lower)
        self.assertIn("revision note", lower)
        self.assertIn("s17", lower)
        self.assertIn("protected", lower)
        self.assertIn("time", lower)
        self.assertIn("retry", lower)

    def test_stage_review_permissions_are_deny_by_default_with_exact_grants(self):
        sr = self.agents[STAGE_REVIEW]
        perm = sr.get("permission")
        self.assertIsInstance(perm, dict)
        keys = list(perm.keys())
        self.assertEqual(keys[0], "*", "deny-by-default wildcard must be first")
        self.assertEqual(perm["*"], "deny")
        # No agent-level host_* wildcard: V2 appends new agent keys after the inherited global host_stage_* rules, so a
        # broad host_* deny would win the last match and block every stage tool at runtime.
        self.assertNotIn("host_*", perm)
        for tool in ALL_STAGE_TOOLS:
            self.assertIn(tool, keys)

        for tool in ALLOWED_TOOLS:
            self.assertEqual(effective_permission(self.global_perm, perm, tool), "allow", tool)
        for tool in DECISION_TOOLS:
            self.assertEqual(effective_permission(self.global_perm, perm, tool), "ask", tool)

        other_host_tools = [
            k for k in self.global_perm
            if k.startswith("host_") and k not in ALL_STAGE_TOOLS
        ]
        forbidden = [
            "task", "edit", "write", "apply_patch",
            "bash", "bash_status", "bash_watch", "bash_write", "bash_kill",
            "webfetch", "ctx_memory", "mem_save", "engram_save",
            *SANDBOX_TOOLS,
            *other_host_tools,
            "unknown_synthetic_tool",
        ]
        for tool in forbidden:
            self.assertEqual(effective_permission(self.global_perm, perm, tool), "deny", tool)
        self.assertEqual(effective_task_permission(self.global_perm, perm, "*"), "deny")
        self.assertEqual(effective_task_permission(self.global_perm, perm, "gentle-ai-worker"), "deny")

    def test_stage_review_tools_surface_matches_read_and_stage_tools_only(self):
        tools = self.agents[STAGE_REVIEW].get("tools")
        self.assertIsInstance(tools, dict)
        self.assertIs(tools.get("*"), False)
        enabled = {k for k, v in tools.items() if v is True}
        self.assertEqual(enabled, set(ALLOWED_TOOLS) | set(DECISION_TOOLS))
        for forbidden in ("task", "edit", "write", "bash", *SANDBOX_TOOLS):
            self.assertIs(tools.get(forbidden), False, forbidden)

    def test_global_host_stage_denied_and_orchestrator_reads_only(self):
        for tool in ALL_STAGE_TOOLS:
            self.assertEqual(self.global_perm.get(tool), "deny", tool)
        orch_perm = self.agents["gentle-orchestrator"].get("permission", {})
        orch_tools = self.agents["gentle-orchestrator"].get("tools", {})
        for tool in READ_TOOLS:
            self.assertEqual(orch_perm.get(tool), "allow", tool)
            self.assertIs(orch_tools.get(tool), True, tool)
        for tool in DECISION_TOOLS:
            self.assertNotIn(tool, orch_perm)  # global deny applies
            self.assertNotIn(tool, orch_tools)
        for name, agent in self.agents.items():
            if name in (STAGE_REVIEW, "gentle-orchestrator"):
                continue
            for tool in ALL_STAGE_TOOLS:
                self.assertNotIn(tool, agent.get("permission") or {}, f"{name}.{tool}")
                self.assertNotIn(tool, agent.get("tools") or {}, f"{name}.{tool}")


class StageReviewTaskDenies(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        cls.agents = cls.config["agent"]
        cls.global_perm = cls.config["permission"]

    def test_global_task_denies_stage_review(self):
        g_task = self.global_perm.get("task")
        self.assertIsInstance(g_task, dict)
        self.assertEqual(g_task.get(STAGE_REVIEW), "deny")

    def test_every_other_agent_explicitly_denies_stage_review_after_wildcards(self):
        for name, agent in self.agents.items():
            if name == STAGE_REVIEW:
                continue
            with self.subTest(agent=name):
                task = (agent.get("permission") or {}).get("task")
                self.assertIsInstance(task, dict, f"{name}.permission.task must be a dict")
                self.assertEqual(task.get(STAGE_REVIEW), "deny", f"{name} missing explicit stage-review deny")
                keys = list(task.keys())
                if "*" in keys:
                    self.assertGreater(keys.index(STAGE_REVIEW), keys.index("*"), f"{name}: stage-review must follow *")
                self.assertEqual(
                    effective_task_permission(self.global_perm, agent.get("permission"), STAGE_REVIEW),
                    "deny",
                )


class StageReviewFallbackOptOut(unittest.TestCase):
    def test_stage_review_is_in_no_fallback_agents_with_no_agent_chain(self):
        fallback = json.loads(FALLBACK_PATH.read_text(encoding="utf-8"))
        self.assertIn(STAGE_REVIEW, fallback.get("noFallbackAgents", []))
        self.assertNotIn(STAGE_REVIEW, fallback.get("agentFallbackModels", {}))


class StageReviewDeriveOutput(unittest.TestCase):
    def test_derive_preserves_stage_review_permissions_denies_and_no_astra_alias(self):
        derive = load_derive()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sandbox = root / "sandbox"
            lib = sandbox / "opencode" / "plugins" / "lib"
            lib.mkdir(parents=True)
            (lib / "tool-specs-stage.ts").write_text(
                "export const stageTools = {\n"
                "  host_stage_list: defineTool({ execute: async () => 'ok' }),\n"
                "  host_stage_show: defineTool({ execute: async () => 'ok' }),\n"
                "  host_stage_approve: defineTool({ execute: async (a, ctx) => { await ctx.ask({}); } }),\n"
                "  host_stage_reject: defineTool({ execute: async (a, ctx) => { await ctx.ask({}); } }),\n"
                "  host_stage_apply: defineTool({ execute: async (a, ctx) => { await ctx.ask({}); } }),\n"
                "  host_stage_reconcile: defineTool({ execute: async (a, ctx) => { await ctx.ask({}); } }),\n"
                "};\n",
                encoding="utf-8",
            )
            skills_dir = root / "gentle-skills"
            for skill in derive.GENTLE_AI_SKILLS:
                sd = skills_dir / "skills" / skill
                sd.mkdir(parents=True)
                (sd / "SKILL.md").write_text(f"# {skill}\n", encoding="utf-8")

            fork_src = root / "fork"
            fork_src.mkdir()
            (fork_src / "package.json").write_text(json.dumps({"name": "fork", "exports": "./index.ts"}), encoding="utf-8")
            (fork_src / "index.ts").write_text("export default {}\n", encoding="utf-8")

            staging = root / "staging"
            notes, warnings, tool_count = derive.build(
                REPO / "global-config",
                sandbox,
                staging,
                root / "v2-live",
                gentle_ai_skills_dir=skills_dir,
                rate_limit_fork_source=fork_src,
            )
            self.assertEqual(tool_count, 6)
            self.assertEqual(warnings, [], f"derive warnings: {warnings}")

            derived_cfg = json.loads((staging / "opencode.json").read_text(encoding="utf-8"))
            self.assertIn(STAGE_REVIEW, derived_cfg["agent"])
            self.assertNotIn("stage-review-astra", derived_cfg["agent"])
            self.assertTrue((staging / "prompts" / "stage-review.md").is_file())

            sr = derived_cfg["agent"][STAGE_REVIEW]
            self.assertEqual(sr["mode"], "primary")
            self.assertEqual(sr["model"], "opencode-go/muse-ember-1.1")
            perm = sr["permission"]
            self.assertEqual(list(perm.keys())[0], "*")
            self.assertEqual(perm["*"], "deny")
            self.assertIsInstance(perm["read"], dict)
            self.assertEqual(perm["read"]["*"], "allow")
            self.assertEqual(perm["read"]["**/.env"], "deny")
            self.assertEqual(perm["grep"], "allow")
            # S2w file-access inventory: glob is a path reader, so it is allow-by-default with the same secret denies as read.
            self.assertIsInstance(perm["glob"], dict)
            self.assertEqual(perm["glob"]["*"], "allow")
            self.assertEqual(perm["glob"]["**/.env"], "deny")
            read_denies = {k: v for k, v in perm["read"].items() if v == "deny"}
            self.assertTrue(read_denies)  # control: there are secret denies to compare
            self.assertEqual({k: v for k, v in perm["glob"].items() if v == "deny"}, read_denies)
            for tool in READ_TOOLS:
                self.assertEqual(perm[tool], "allow")
            for tool in DECISION_TOOLS:
                self.assertEqual(perm[tool], "ask")

            self.assertEqual(derived_cfg["permission"]["task"][STAGE_REVIEW], "deny")
            for name, agent in derived_cfg["agent"].items():
                if name == STAGE_REVIEW:
                    continue
                self.assertEqual(
                    effective_task_permission(derived_cfg["permission"], agent.get("permission"), STAGE_REVIEW),
                    "deny",
                    name,
                )

            derived_fallback = json.loads((staging / "rate-limit-fallback.json").read_text(encoding="utf-8"))
            self.assertIn(STAGE_REVIEW, derived_fallback["noFallbackAgents"])


class StageReviewV2CheckerControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = shutil.which("node") or shutil.which("bun")
        if cls.runtime is None:
            raise unittest.SkipTest("no JavaScript runtime found (node or bun)")
        cls.source_cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        cls.source_fallback = json.loads(FALLBACK_PATH.read_text(encoding="utf-8"))

    def derived_fixture(self):
        cfg = copy.deepcopy(self.source_cfg)
        derive = load_derive()
        agents = cfg["agent"]
        agents["frontend-dev-premium-astra"] = copy.deepcopy(agents["frontend-dev-premium"])
        # Build the four Systematic access mirrors the way derive does, including their permission.task maps. A mirror
        # whose task map has no explicit stage-review deny fails STAGE_REVIEW_TASK_NOT_DENIED on the checker.
        derive.mirror_agent_access(cfg)
        gp = cfg["permission"]
        runtime_agents = {}
        for name, agent in agents.items():
            runtime_agents[name] = make_debug_agent(name, agent, gp)
        # Include plugin-owned agents that only exist at runtime (no opencode.json entry or minimal mirror).
        runtime_agents["correctness-reviewer"] = make_debug_agent(
            "correctness-reviewer",
            {"mode": "subagent", "permission": {"grep": "deny"}},
            gp,
        )
        runtime_agents[STAGE_REVIEW] = make_runtime_stage_review_agent(agents[STAGE_REVIEW], gp)
        return cfg, copy.deepcopy(self.source_fallback), runtime_agents

    def run_checker(self, cfg, fallback, runtime_agents=None, checker_path=CHECKER_PATH):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg_path = root / "opencode.json"
            fb_path = root / "rate-limit-fallback.json"
            cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
            fb_path.write_text(json.dumps(fallback) if isinstance(fallback, dict) else str(fallback), encoding="utf-8")
            argv = [self.runtime, str(V2_ENTRY_PATH), str(cfg_path), str(fb_path), str(checker_path)]
            if runtime_agents is not None:
                dbg_dir = root / "debug"
                dbg_dir.mkdir()
                for name, obj in runtime_agents.items():
                    (dbg_dir / f"{name}.json").write_text(json.dumps(obj), encoding="utf-8")
                argv.append(str(dbg_dir))
            result = subprocess.run(argv, capture_output=True, text=True, check=False)
        failures = [line.strip()[3:].strip() for line in result.stderr.splitlines() if line.strip().startswith("!!")]
        return result.returncode, failures, result.stdout + result.stderr

    def test_clean_derived_fixture_passes(self):
        cfg, fb, runtime_agents = self.derived_fixture()
        code, failures, output = self.run_checker(cfg, fb, runtime_agents)
        self.assertEqual((code, failures), (0, []), output)

    def test_derived_mirror_agents_deny_stage_review_task(self):
        cfg, fb, rt = self.derived_fixture()
        code, failures, output = self.run_checker(cfg, fb, rt)
        task_failures = [f for f in failures if f.startswith("STAGE_REVIEW_TASK_NOT_DENIED")]
        self.assertEqual(task_failures, [], output)

    def test_runtime_stage_tools_use_specific_grants_not_host_wildcard(self):
        cfg, fb, rt = self.derived_fixture()
        code, failures, output = self.run_checker(cfg, fb, rt)
        runtime_failures = [
            f for f in failures
            if f.startswith(("STAGE_REVIEW_RUNTIME_READ_TOOL_NOT_ALLOW", "STAGE_REVIEW_RUNTIME_DECISION_TOOL_NOT_ASK"))
        ]
        self.assertEqual(runtime_failures, [], output)

    def test_clean_fixture_keeps_forbidden_host_and_task_denials(self):
        # Positive control: dropping the broad host_* rule must not open a named host tool or a Task target.
        cfg, fb, rt = self.derived_fixture()
        code, failures, output = self.run_checker(cfg, fb, rt)
        leaked = [f for f in failures if "FORBIDDEN_TOOL_EXPOSED" in f]
        self.assertEqual(leaked, [], output)

    def test_planted_task_deny_violations_fail(self):
        # 1. Missing deny on gentle-orchestrator
        cfg, fb, rt = self.derived_fixture()
        del cfg["agent"]["gentle-orchestrator"]["permission"]["task"][STAGE_REVIEW]
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_TASK_NOT_DENIED: gentle-orchestrator") for f in failures), failures)

        # 2. Late wildcard on frontend-dev-premium-astra
        cfg, fb, rt = self.derived_fixture()
        task = cfg["agent"]["frontend-dev-premium-astra"]["permission"]["task"]
        task["*"] = task.pop("*")
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_TASK_NOT_DENIED: frontend-dev-premium-astra") for f in failures), failures)

        # 3. Missing global permission.task["stage-review"]
        cfg, fb, rt = self.derived_fixture()
        del cfg["permission"]["task"][STAGE_REVIEW]
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_GLOBAL_TASK_DENY_MISSING") for f in failures), failures)

        # 4. Runtime plugin agent missing deny
        cfg, fb, rt = self.derived_fixture()
        rt["correctness-reviewer"]["permission"] = [
            r for r in rt["correctness-reviewer"]["permission"]
            if not (r["permission"] == "task" and r["pattern"] == STAGE_REVIEW)
        ]
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_RUNTIME_TASK_NOT_DENIED: correctness-reviewer") for f in failures), failures)

    def test_planted_host_stage_scoping_violations_fail(self):
        # 5a. Configured other agent granted host_stage_list
        cfg, fb, rt = self.derived_fixture()
        cfg["agent"]["frontend-dev"]["permission"]["host_stage_list"] = "allow"
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_HOST_STAGE_EXPOSED: frontend-dev.host_stage_list") for f in failures), failures)

        # 5c. R1c: orchestrator gains a decision tool (configured and runtime)
        for tool in DECISION_TOOLS:
            cfg, fb, rt = self.derived_fixture()
            cfg["agent"]["gentle-orchestrator"]["permission"][tool] = "ask"
            rt["gentle-orchestrator"] = make_debug_agent("gentle-orchestrator", cfg["agent"]["gentle-orchestrator"], cfg["permission"])
            code, failures, _ = self.run_checker(cfg, fb, rt)
            self.assertEqual(code, 1, tool)
            self.assertTrue(any(f.startswith(f"STAGE_REVIEW_HOST_STAGE_EXPOSED: gentle-orchestrator.{tool}") for f in failures), failures)
            self.assertTrue(any(f.startswith(f"STAGE_REVIEW_RUNTIME_HOST_STAGE_EXPOSED: gentle-orchestrator.{tool}") for f in failures), failures)

        # 5d. R1c: orchestrator loses a read tool
        cfg, fb, rt = self.derived_fixture()
        del cfg["agent"]["gentle-orchestrator"]["permission"]["host_stage_show"]
        rt["gentle-orchestrator"] = make_debug_agent("gentle-orchestrator", cfg["agent"]["gentle-orchestrator"], cfg["permission"])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_ORCHESTRATOR_READ_TOOL_NOT_ALLOW: host_stage_show") for f in failures), failures)
        # 5b. Runtime plugin agent granted host_stage_*
        cfg, fb, rt = self.derived_fixture()
        rt["correctness-reviewer"]["permission"].append({"permission": "host_stage_approve", "pattern": "*", "action": "ask"})
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_RUNTIME_HOST_STAGE_EXPOSED: correctness-reviewer.host_stage_approve") for f in failures), failures)

        # 6. Decision tool set to allow on stage-review (configured and runtime)
        for tool in DECISION_TOOLS:
            cfg, fb, rt = self.derived_fixture()
            cfg["agent"][STAGE_REVIEW]["permission"][tool] = "allow"
            rt[STAGE_REVIEW] = make_debug_agent(STAGE_REVIEW, cfg["agent"][STAGE_REVIEW], cfg["permission"])
            code, failures, _ = self.run_checker(cfg, fb, rt)
            self.assertEqual(code, 1)
            self.assertTrue(any(f.startswith(f"STAGE_REVIEW_DECISION_TOOL_NOT_ASK: {tool}") for f in failures), failures)
            self.assertTrue(any(f.startswith(f"STAGE_REVIEW_RUNTIME_DECISION_TOOL_NOT_ASK: {tool}") for f in failures), failures)

        # 7. Read tool not allow on stage-review
        cfg, fb, rt = self.derived_fixture()
        cfg["agent"][STAGE_REVIEW]["permission"]["host_stage_show"] = "ask"
        rt[STAGE_REVIEW] = make_debug_agent(STAGE_REVIEW, cfg["agent"][STAGE_REVIEW], cfg["permission"])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_READ_TOOL_NOT_ALLOW: host_stage_show") for f in failures), failures)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_RUNTIME_READ_TOOL_NOT_ALLOW: host_stage_show") for f in failures), failures)

        # 8. Global host_stage_* not deny
        cfg, fb, rt = self.derived_fixture()
        cfg["permission"]["host_stage_list"] = "allow"
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_GLOBAL_HOST_STAGE_NOT_DENY: host_stage_list") for f in failures), failures)

    def test_planted_surface_lockdown_violations_fail(self):
        for key, val in (
            ("bash", "allow"),
            ("edit", "allow"),
            ("write", "allow"),
            ("sandbox_read", "allow"),
            ("sandbox_bash", "allow"),
            ("webfetch", "allow"),
            ("ctx_memory", "allow"),
            ("host_git_commit", "ask"),
        ):
            with self.subTest(tool=key):
                cfg, fb, rt = self.derived_fixture()
                cfg["agent"][STAGE_REVIEW]["permission"][key] = val
                rt[STAGE_REVIEW] = make_debug_agent(STAGE_REVIEW, cfg["agent"][STAGE_REVIEW], cfg["permission"])
                code, failures, _ = self.run_checker(cfg, fb, rt)
                self.assertEqual(code, 1)
                self.assertTrue(any(f.startswith(f"STAGE_REVIEW_FORBIDDEN_TOOL_EXPOSED: {key}") for f in failures), failures)
                self.assertTrue(any(f.startswith(f"STAGE_REVIEW_RUNTIME_FORBIDDEN_TOOL_EXPOSED: {key}") for f in failures), failures)

        # Task tool grant on stage-review
        cfg, fb, rt = self.derived_fixture()
        cfg["agent"][STAGE_REVIEW]["permission"]["task"] = {"*": "allow"}
        rt[STAGE_REVIEW] = make_debug_agent(STAGE_REVIEW, cfg["agent"][STAGE_REVIEW], cfg["permission"])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_FORBIDDEN_TOOL_EXPOSED: task") for f in failures), failures)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_RUNTIME_FORBIDDEN_TOOL_EXPOSED: task") for f in failures), failures)

        # Scoped Task grant to one registered subagent (Codex R1a r1 B1)
        cfg, fb, rt = self.derived_fixture()
        cfg["agent"][STAGE_REVIEW]["permission"]["task"] = {"*": "deny", "frontend-dev": "allow"}
        rt[STAGE_REVIEW] = make_debug_agent(STAGE_REVIEW, cfg["agent"][STAGE_REVIEW], cfg["permission"])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_FORBIDDEN_TOOL_EXPOSED: task") and "frontend-dev" in f
                            for f in failures), failures)
        self.assertTrue(any(f.startswith("STAGE_REVIEW_RUNTIME_FORBIDDEN_TOOL_EXPOSED: task") and "frontend-dev" in f
                            for f in failures), failures)

    def test_planted_fallback_and_astra_violations_fail(self):
        # 10. Removed from noFallbackAgents
        cfg, fb, rt = self.derived_fixture()
        fb["noFallbackAgents"] = [a for a in fb["noFallbackAgents"] if a != STAGE_REVIEW]
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertIn("STAGE_REVIEW_NO_FALLBACK_MISSING", failures)

        # 11. Added to agentFallbackModels
        cfg, fb, rt = self.derived_fixture()
        fb["agentFallbackModels"][STAGE_REVIEW] = [{"providerID": "deepseek", "modelID": "deepseek-flash"}]
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertIn("STAGE_REVIEW_FALLBACK_CHAIN_FORBIDDEN", failures)

        # 12. stage-review-astra planted in config, fallback, or runtime
        cfg, fb, rt = self.derived_fixture()
        cfg["agent"]["stage-review-astra"] = copy.deepcopy(cfg["agent"][STAGE_REVIEW])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertIn("STAGE_REVIEW_ASTRA_ALIAS_FORBIDDEN: config", failures)

        cfg, fb, rt = self.derived_fixture()
        fb["agentFallbackModels"]["stage-review-astra"] = []
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertIn("STAGE_REVIEW_ASTRA_ALIAS_FORBIDDEN: fallback", failures)

        cfg, fb, rt = self.derived_fixture()
        rt["stage-review-astra"] = make_debug_agent("stage-review-astra", cfg["agent"][STAGE_REVIEW], cfg["permission"])
        code, failures, _ = self.run_checker(cfg, fb, rt)
        self.assertEqual(code, 1)
        self.assertIn("STAGE_REVIEW_ASTRA_ALIAS_FORBIDDEN: runtime", failures)

    def test_missing_shared_function_is_input_error(self):
        cfg, fb, rt = self.derived_fixture()
        with tempfile.TemporaryDirectory() as tmp:
            bad_checker = Path(tmp) / "check-runtime-agents.cjs"
            bad_checker.write_text(
                CHECKER_PATH.read_text(encoding="utf-8").replace("function stageReviewTaskDenyFailures(", "function renamedFn("),
                encoding="utf-8",
            )
            code, failures, _ = self.run_checker(cfg, fb, rt, checker_path=bad_checker)
        self.assertEqual(code, 2)
        self.assertTrue(failures[0].startswith("STAGE_REVIEW_V2_INPUT_INVALID"), failures)

    def test_section_9_wires_stage_review_v2_checker_and_probe(self):
        text = SECTION_9_PATH.read_text(encoding="utf-8")
        probe_start = text.index("PROBE_NAMES=(")
        self.assertIn("stage-review", text[probe_start:text.index(")", probe_start)])
        v2_branch = text[text.index('if [ "${OC_MAJOR:-0}" = "2" ]; then'):text.index("SECTION_9_RUNTIME_AGENT_CHECKER_NOT_RUN")]
        self.assertIn('"$VERIFY_MODULE_DIR/checkers/check-stage-review-v2.cjs"', v2_branch)
        self.assertIn('fail "STAGE_REVIEW_V2_POLICY_CHECK_FAILED"', v2_branch)


if __name__ == "__main__":
    unittest.main()
