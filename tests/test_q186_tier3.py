"""Q186 Tier 3 (Antigravity through Orca): hook, dispatch, release and change-set tests.

Every test uses a temporary HOME and a fake `orca`. Nothing here runs `agy` or the real Orca.
Every deny or absence assertion is paired with a positive control through the same entry point.
"""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "scripts" / "antigravity-tier3-hook.py"
DISPATCH_ID = "ctx_abc123"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class HookBase(unittest.TestCase):
    """A temporary HOME with one registered Tier 3 worktree, a draft directory and a valid slot."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(os.path.realpath(self.tmp.name))
        self.wt = self.home / "ai-workspace/worktrees/repo/tier3-a"
        (self.wt / "sub").mkdir(parents=True)
        (self.wt / "a.txt").write_text("alpha\n")
        (self.wt / "sub/b.txt").write_text("beta\n")
        (self.home / "outside.txt").write_text("secret\n")
        os.symlink(self.home / "outside.txt", self.wt / "esc")
        self.other = self.home / "ai-workspace/worktrees/repo/tier3-b"
        self.other.mkdir(parents=True)
        self.ordinary = self.home / "ai-workspace/worktrees/repo/feature-x"
        self.ordinary.mkdir(parents=True)
        self.drafts = self.home / "orca/plan-drafts/repo"
        self.drafts.mkdir(parents=True)
        self.draft = self.drafts / "chg-1.md"
        self.slot_path = self.home / ".local/state/orca/tier3-worker.json"
        self.slot_path.parent.mkdir(parents=True)
        self.write_slot()

    def write_slot(self, **over):
        slot = {"worktree": str(self.wt), "runId": "run_1", "dispatchId": DISPATCH_ID,
                "repo": "repo", "changeId": "chg-1"}
        slot.update(over)
        self.slot_path.write_text(json.dumps(slot))

    def payload(self, tool, args, cwd="wt", paths="wt"):
        resolve = {"wt": str(self.wt), "ordinary": str(self.ordinary), "other": str(self.other)}
        p = {"hookEventName": "PreToolUse", "toolCall": {"id": "t1", "name": tool, "args": args}}
        if cwd is not None:
            p["cwd"] = resolve.get(cwd, cwd)
        if paths is not None:
            p["workspacePaths"] = [resolve.get(paths, paths)]
        return p

    def run_hook(self, payload, stdin=None):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home)}
        raw = stdin if stdin is not None else json.dumps(payload)
        out = subprocess.run([sys.executable, str(HOOK)], input=raw, env=env, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def cmd(self, line, **kw):
        return self.run_hook(self.payload("run_command", {"CommandLine": line}, **kw))

    def allow(self, d):
        self.assertEqual(d.get("decision"), "allow", d)
        self.assertNotIn("permissionOverrides", d)

    def deny(self, d):
        self.assertEqual(d.get("decision"), "deny", d)
        self.assertTrue(d.get("reason"), d)
        self.assertNotIn("permissionOverrides", d)

    def control(self):
        """Positive control: the same entry point, tool and effect detector must allow a valid call."""
        self.allow(self.cmd("pwd"))


class HookScope(HookBase):
    def test_outside_reserved_namespace_no_decision_and_same_payload_inside_decides(self):
        self.assertEqual(self.cmd("rm -rf x", cwd="ordinary", paths="ordinary"), {})
        self.deny(self.cmd("rm -rf x"))
        self.allow(self.cmd("pwd"))

    def test_ordinary_workspace_ignores_missing_or_corrupt_slot(self):
        self.slot_path.write_text("{not json")
        self.assertEqual(self.cmd("pwd", cwd="ordinary", paths="ordinary"), {})
        self.slot_path.unlink()
        self.assertEqual(self.cmd("pwd", cwd="ordinary", paths="ordinary"), {})

    def test_reserved_scope_with_bad_slot_denies_and_valid_slot_allows(self):
        self.control()
        self.slot_path.write_text("{not json")
        self.deny(self.cmd("pwd"))
        self.slot_path.write_text("[]")
        self.deny(self.cmd("pwd"))
        self.write_slot(dispatchId="not-ctx")
        self.deny(self.cmd("pwd"))
        self.write_slot(repo="../x")
        self.deny(self.cmd("pwd"))
        self.slot_path.unlink()
        self.deny(self.cmd("pwd"))
        self.write_slot()
        self.control()

    def test_wrong_missing_or_changed_cwd_denies(self):
        self.control()
        self.deny(self.cmd("pwd", cwd="other", paths="other"))
        self.deny(self.cmd("pwd", cwd=str(self.wt / "sub")))
        self.deny(self.cmd("pwd", cwd=None))
        self.deny(self.cmd("pwd", cwd="ordinary", paths="wt"))
        self.deny(self.cmd("pwd", cwd="wt", paths="other"))

    def test_malformed_scope_fields_inside_the_namespace_deny_instead_of_crashing(self):
        self.control()
        base = self.payload("run_command", {"CommandLine": "pwd"})
        for name, over in (("cwd int", {"cwd": 5}), ("cwd list", {"cwd": [str(self.wt)]}),
                           ("paths string", {"workspacePaths": str(self.wt)}),
                           ("paths dict", {"workspacePaths": {"a": str(self.wt)}}),
                           ("paths non-string item", {"workspacePaths": [str(self.wt), 5]}),
                           ("paths nul", {"workspacePaths": [str(self.wt), str(self.wt) + "/a\0b"]}),
                           ("cwd nul", {"cwd": str(self.wt) + "/a\0b"}),
                           ("args list", {"toolCall": {"name": "run_command", "args": ["pwd"]}}),
                           ("no tool call", {"toolCall": None}),
                           ("tool name int", {"toolCall": {"name": 5, "args": {}}})):
            with self.subTest(name=name):
                self.deny(self.run_hook(dict(base, **over)))

    def test_scope_is_decided_before_field_types_so_ordinary_workspaces_get_no_decision(self):
        base = self.payload("run_command", {"CommandLine": "pwd"}, cwd="ordinary", paths="ordinary")
        for name, over in (("paths item", {"workspacePaths": [str(self.ordinary), 5]}),
                           ("paths dict", {"workspacePaths": {"a": 1}}),
                           ("no tool call", {"toolCall": None}),
                           ("args list", {"toolCall": {"name": "run_command", "args": ["x"]}})):
            with self.subTest(name=name):
                self.assertEqual(self.run_hook(dict(base, **over)), {})
                inside = self.payload("run_command", {"CommandLine": "pwd"})  # same malformation inside denies
                self.deny(self.run_hook(dict(inside, **over)))

    def test_reserved_path_that_resolves_outside_the_namespace_is_denied_not_ignored(self):
        link = self.home / "ai-workspace/worktrees/repo/tier3-link"
        os.symlink(self.ordinary, link)
        self.control()
        self.assertEqual(self.cmd("pwd", cwd="ordinary", paths="ordinary"), {})  # control: truly ordinary
        self.deny(self.cmd("pwd", cwd=str(link), paths=str(link)))
        self.deny(self.cmd("pwd", cwd="wt", paths=str(link)))

    def test_scalar_workspace_path_naming_a_reserved_path_establishes_scope(self):
        base = self.payload("run_command", {"CommandLine": "pwd"}, cwd=None, paths=None)
        self.deny(self.run_hook(dict(base, workspacePaths=str(self.wt))))
        self.assertEqual(self.run_hook(dict(base, workspacePaths=str(self.ordinary))), {})  # control
        self.deny(self.run_hook(dict(base, cwd=str(self.wt), workspacePaths=str(self.wt))))

    def test_ids_with_a_trailing_newline_are_not_ids(self):
        self.control()
        self.write_slot(dispatchId=DISPATCH_ID + "\n")
        self.deny(self.cmd("pwd"))
        self.write_slot(repo="repo\n")
        self.deny(self.cmd("pwd"))
        self.write_slot()
        self.control()

    def test_unparseable_stdin_gives_no_decision_and_valid_stdin_decides(self):
        self.assertEqual(self.run_hook(None, stdin="garbage"), {})
        self.assertEqual(self.run_hook(None, stdin="[]"), {})
        self.control()


ALLOWED = [
    "pwd", "date -u", "ls", "ls -la", "ls sub", "ls -la sub", "ls a.txt",
    "cat -- a.txt", "cat -- sub/b.txt", "head -n 5 -- a.txt", "tail -n 500 -- a.txt", "head -n 1 -- a.txt",
    "grep -nF -- alpha a.txt", "grep -nF -- 'two words' a.txt",
    "rg --no-config -nF -- alpha a.txt",
    "git --no-pager status --short", "git --no-pager rev-parse HEAD", "git --no-pager ls-files",
    "git --no-pager log -n 3 --oneline",
    "git --no-pager diff --no-ext-diff --no-textconv",
    "git --no-pager show --no-ext-diff --no-textconv HEAD",
]

DENIED = [
    "ls | cat", "ls > x", "ls < x", "ls; pwd", "ls && pwd", "ls || pwd", "pwd &", "pwd\npwd", "pwd # c",
    "echo $(pwd)", "echo `pwd`", "pwd $HOME", "FOO=1 pwd", "ls *", "ls ?", "ls ~", "cat -- 'a\\.txt' x",
    'cat -- "a.txt"', "cat -- a\\ .txt", "cat a.txt", "cat -- a.txt sub/b.txt", "cat -- ../../../../outside.txt",
    "cat -- /etc/hostname", "cat -- esc", "cat -- sub", "cat -- missing.txt", "cat -- ''",
    "head -n 501 -- a.txt", "head -n 0 -- a.txt", "head -n x -- a.txt", "head -f -- a.txt", "tail -f -- a.txt",
    "grep -nF -- '' a.txt", "grep -n -- alpha a.txt", "grep -nF -- alpha a.txt sub/b.txt",
    "rg --no-config -nF --pre cat -- alpha a.txt", "rg -nF -- alpha a.txt", "sort -o x a.txt",
    "ls -R", "ls -la -x", "ls a.txt b.txt", "date", "date -u -R",
    "git --no-pager log -n 5 --oneline --all", "git --no-pager log -n 501 --oneline",
    "git --no-pager diff --output=x --no-ext-diff --no-textconv", "git --no-pager diff",
    "git --no-pager show --no-ext-diff --no-textconv HEAD~1", "git commit -m x", "git status --short",
    "bash -c pwd", "sh -c 'pwd'", "python3 -c 'print(1)'", "env pwd", "xargs pwd", "eval pwd",
    "orca", "orca orchestration worker-list --json", "orca orchestration check --run r",
    "orca orchestration worker-start --worktree path:x", "orca terminal list --json",
    "'cat' -- 'a.txt' ; pwd", "pwd\x00", "pwd\ttab", "pwd\\\npwd", "unterminated 'quote",
    "", "   ", "'ab'cd",
]


class HookCommands(HookBase):
    def test_each_listed_form_is_allowed(self):
        for line in ALLOWED:
            with self.subTest(line=line):
                self.allow(self.cmd(line))

    def test_each_unlisted_form_is_denied_with_a_reason(self):
        self.control()
        for line in DENIED:
            with self.subTest(line=line):
                self.deny(self.cmd(line))

    def test_denial_does_not_depend_on_a_cached_orca_grant(self):
        # The hook answers deny, never ask: a cached `command(orca)` grant cannot turn it into a pass.
        self.control()
        for line in ("orca orchestration worker-list --json", "orca orchestration check --ack x"):
            self.assertEqual(self.cmd(line).get("decision"), "deny")

    def test_unknown_command_argument_keys_are_denied(self):
        self.control()
        for key in ("SafeToAutoRun", "Env", "Stdin", "Extra"):
            with self.subTest(key=key):
                self.deny(self.run_hook(self.payload("run_command", {"CommandLine": "pwd", key: "x"})))
        self.deny(self.run_hook(self.payload("run_command", {})))
        self.deny(self.run_hook(self.payload("run_command", {"CommandLine": 5})))

    def test_working_directory_override_and_background(self):
        self.control()
        ok = self.payload("run_command", {"CommandLine": "pwd", "Cwd": str(self.wt)})
        self.allow(self.run_hook(ok))
        for key, val in (("Cwd", str(self.other)), ("Cwd", str(self.wt / "sub")), ("WorkingDirectory", "/tmp"),
                         ("Background", True), ("IsBackground", True)):
            with self.subTest(key=key, val=val):
                self.deny(self.run_hook(self.payload("run_command", {"CommandLine": "pwd", key: val})))


def send_line(dispatch=DISPATCH_ID, outcome="succeeded", extra="", handle="term_1", task="task_9"):
    return ("orca orchestration send --from %s --type worker_done --subject 'S' --body 'done' "
            "--task-id %s --dispatch-id %s --outcome %s%s" % (handle, task, dispatch, outcome, extra))


class HookOrcaMail(HookBase):
    def test_exact_mail_forms_allowed_and_variants_denied(self):
        self.allow(self.cmd("orca orchestration ask --from term_1 --question 'May I proceed?'"))
        self.allow(self.cmd(send_line()))
        self.allow(self.cmd(send_line(outcome="failed")))
        self.allow(self.cmd(send_line(extra=" --report-path %s" % self.draft)))
        for line in (
            send_line(dispatch="ctx_other"),
            send_line(outcome="partial"),
            send_line(extra=" --report-path %s" % (self.drafts / "other.md")),
            send_line(extra=" --report-path %s --extra x" % self.draft),
            send_line(extra=" --to term_9"),
            "orca orchestration send --type worker_done --from term_1 --subject S --body b --task-id t "
            "--dispatch-id %s --outcome succeeded" % DISPATCH_ID,
            "orca orchestration send --from term_1 --type worker_done --subject S --body b --task-id t "
            "--dispatch-id %s" % DISPATCH_ID,
            "orca orchestration ask --from term_1 --question ''",
            "orca orchestration ask --from term_1",
            "orca orchestration ask --from term_1 --question 'q' --to term_2",
            "orca orchestration ask --question 'q' --from term_1",
            "orca orchestration send --from term_1 --type ask --subject S --body b --task-id t --dispatch-id %s "
            "--outcome succeeded" % DISPATCH_ID,
            "orca orchestration send --from term_1 --type worker_done --subject S --body b --task-id t "
            "--dispatch-id %s --outcome succeeded --body-file x" % DISPATCH_ID,
        ):
            with self.subTest(line=line):
                self.deny(self.cmd(line))

    def test_slot_without_a_dispatch_key_is_malformed_and_explicit_null_is_pending(self):
        self.write_slot(dispatchId=None)
        self.allow(self.cmd("pwd"))  # control: an explicit null is a pending slot
        slot = json.loads(self.slot_path.read_text())
        del slot["dispatchId"]
        self.slot_path.write_text(json.dumps(slot))
        self.deny(self.cmd("pwd"))

    def test_pending_slot_enforces_policy_but_blocks_mail(self):
        self.write_slot(dispatchId=None)
        self.allow(self.cmd("pwd"))
        self.deny(self.cmd("rm x"))
        self.deny(self.cmd("orca orchestration ask --from term_1 --question 'q'"))
        self.deny(self.cmd(send_line()))
        self.write_slot()
        self.allow(self.cmd("orca orchestration ask --from term_1 --question 'q'"))

    def test_body_only_mode_rejects_report_path_and_still_accepts_the_worker_done_form(self):
        mod = load(HOOK, "tier3_hook_a")
        pay = lambda line: self.payload("run_command", {"CommandLine": line})
        d = mod.decide(pay(send_line()), home=str(self.home), mode="body")
        self.assertEqual(d["decision"], "allow")
        d = mod.decide(pay(send_line(extra=" --report-path %s" % self.draft)), home=str(self.home), mode="body")
        self.assertEqual(d["decision"], "deny")


class HookTools(HookBase):
    def tool(self, name, args, **kw):
        return self.run_hook(self.payload(name, args, **kw))

    def test_read_tools_stay_in_the_worktree(self):
        self.allow(self.tool("view_file", {"AbsolutePath": str(self.wt / "a.txt")}))
        self.allow(self.tool("list_dir", {"DirectoryPath": str(self.wt)}))
        self.allow(self.tool("grep_search", {"SearchPath": str(self.wt), "Query": "alpha"}))
        self.allow(self.tool("find_by_name", {"SearchDirectory": str(self.wt), "Pattern": "*.txt"}))
        self.deny(self.tool("view_file", {"AbsolutePath": str(self.home / "outside.txt")}))
        self.deny(self.tool("view_file", {"AbsolutePath": str(self.wt / "esc")}))
        self.deny(self.tool("list_dir", {"DirectoryPath": "/etc"}))
        self.deny(self.tool("grep_search", {"SearchPath": str(self.other), "Query": "x"}))
        self.deny(self.tool("find_by_name", {"SearchDirectory": "../..", "Pattern": "*"}))

    def test_read_tools_need_their_path_field_and_known_keys_only(self):
        ok = {"view_file": {"AbsolutePath": str(self.wt / "a.txt")}, "list_dir": {"DirectoryPath": str(self.wt)},
              "grep_search": {"SearchPath": str(self.wt), "Query": "alpha"},
              "find_by_name": {"SearchDirectory": str(self.wt), "Pattern": "*.txt"}}
        for name, args in ok.items():
            with self.subTest(name=name):
                self.allow(self.tool(name, args))  # control
                self.deny(self.tool(name, {k: v for k, v in args.items() if k in ("Query", "Pattern")}))
                self.deny(self.tool(name, {}))
                self.deny(self.tool(name, dict(args, Cwd=str(self.other))))
                self.deny(self.tool(name, dict(args, Unknown="x")))
        self.deny(self.tool("view_file", {"Path": str(self.wt / "a.txt")}))  # unrecognised path field

    def test_write_and_explorer_tools_reject_extra_arguments_and_cwd_overrides(self):
        for name in ("write_to_file", "replace_file_content", "multi_replace_file_content"):
            with self.subTest(name=name):
                self.allow(self.tool(name, {"TargetFile": str(self.draft)}))  # control
                self.deny(self.tool(name, {"TargetFile": str(self.draft), "Cwd": str(self.other)}))
                self.deny(self.tool(name, {"TargetFile": str(self.draft), "Unknown": "x"}))
        good = {"TypeName": "tier3_explorer", "Model": "inherit"}
        self.allow(self.tool("invoke_subagent", good))
        self.deny(self.tool("invoke_subagent", dict(good, Cwd=str(self.other))))
        self.deny(self.tool("invoke_subagent", dict(good, Unknown="x")))

    def test_hard_linked_draft_is_denied(self):
        self.draft.write_text("x")
        self.allow(self.tool("write_to_file", {"TargetFile": str(self.draft)}))  # control: one link
        os.link(self.draft, self.home / "second-link.md")
        self.deny(self.tool("write_to_file", {"TargetFile": str(self.draft)}))

    def test_mcp_and_unsupported_tools_denied_with_a_supported_read_as_control(self):
        self.allow(self.tool("view_file", {"AbsolutePath": str(self.wt / "a.txt")}))
        for name in ("mcp_engram_mem_search", "mcp_anything", "browser_navigate", "run_terminal",
                     "delete_file", "send_message", ""):
            with self.subTest(name=name):
                self.deny(self.tool(name, {}))

    def test_write_tools_allow_only_the_exact_draft(self):
        for name in ("write_to_file", "replace_file_content", "multi_replace_file_content"):
            with self.subTest(name=name):
                self.allow(self.tool(name, {"TargetFile": str(self.draft)}))
                for target in (str(self.wt / "a.txt"), str(self.wt / "new.txt"), str(self.drafts / "sibling.md"),
                               str(self.drafts / "chg-1.md.bak"), str(self.drafts / ".." / "chg-1.md"),
                               "~/orca/plan-drafts/repo/chg-1.md", "chg-1.md", "", str(self.home / "x.md")):
                    self.deny(self.tool(name, {"TargetFile": target}))
                self.deny(self.tool(name, {}))

    def test_write_target_symlinks_special_files_and_missing_directory_denied(self):
        self.allow(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        os.symlink(self.home / "outside.txt", self.draft)
        self.deny(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        self.draft.unlink()
        os.mkfifo(self.draft)
        self.deny(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        self.draft.unlink()
        self.draft.write_text("x")
        self.allow(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        real = self.home / "elsewhere"
        real.mkdir()
        self.draft.unlink()
        self.drafts.rmdir()
        os.symlink(real, self.drafts)
        self.deny(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        self.drafts.unlink()
        self.deny(self.tool("write_to_file", {"TargetFile": str(self.draft)}))
        self.drafts.mkdir()
        self.allow(self.tool("write_to_file", {"TargetFile": str(self.draft)}))

    def test_body_only_mode_denies_all_three_write_tools(self):
        mod = load(HOOK, "tier3_hook_b")
        for name in ("write_to_file", "replace_file_content", "multi_replace_file_content"):
            with self.subTest(name=name):
                pay = self.payload(name, {"TargetFile": str(self.draft)})
                self.assertEqual(mod.decide(pay, home=str(self.home), mode="file")["decision"], "allow")
                self.assertEqual(mod.decide(pay, home=str(self.home), mode="body")["decision"], "deny")

    def test_explorer_invocation_needs_the_exact_type_and_inherit_model(self):
        good = {"TypeName": "tier3_explorer", "Model": "inherit"}
        self.allow(self.tool("invoke_subagent", good))
        self.allow(self.tool("invoke_subagent", {"TypeName": "tier3_explorer"}))  # Model omitted
        for bad in ({"TypeName": "tier3_explorer", "Model": "gemini-4-hydrogen-medium"},
                    {"TypeName": "tier3_explorer", "Model": "pro"},
                    {"TypeName": "tier3_explorer", "Model": "flash"},
                    {"Model": "inherit"},
                    {"TypeName": "argon_advisor", "Model": "inherit"},
                    {"TypeName": "general", "Model": "inherit"},
                    {}):
            with self.subTest(bad=bad):
                self.deny(self.tool("invoke_subagent", bad))
        self.deny(self.tool("invoke_subagent", good, cwd="other", paths="other"))

    def test_run_command_accepts_wait_and_summary_keys_only_with_valid_values(self):
        self.allow(self.run_hook(self.payload("run_command", {"CommandLine": "pwd"})))  # control
        self.allow(self.run_hook(self.payload("run_command", {
            "CommandLine": "pwd", "WaitMsBeforeAsync": 5000, "toolSummary": "show cwd"})))
        self.allow(self.run_hook(self.payload("run_command", {"CommandLine": "pwd", "WaitMsBeforeAsync": 0})))
        for bad in ({"WaitMsBeforeAsync": -1}, {"WaitMsBeforeAsync": "5000"}, {"WaitMsBeforeAsync": True},
                    {"WaitMsBeforeAsync": 1.5}, {"toolSummary": 5}, {"toolSummary": ["x"]}):
            with self.subTest(bad=bad):
                self.deny(self.run_hook(self.payload("run_command", dict(bad, CommandLine="pwd"))))
        # the summary is never interpreted: a forbidden command stays denied whatever it says
        self.deny(self.run_hook(self.payload("run_command", {"CommandLine": "rm -rf x", "toolSummary": "pwd"})))

    def test_run_command_accepts_notification_timeout_only_as_non_negative_int(self):
        # Q188 U5: Antigravity sends NotificationTimeoutSeconds on normal commands.
        for ok in (0, 30):
            with self.subTest(ok=ok):
                self.allow(self.run_hook(self.payload("run_command", {
                    "CommandLine": "pwd", "NotificationTimeoutSeconds": ok})))
        for bad in (True, "30", -1, 1.5):
            with self.subTest(bad=bad):
                self.deny(self.run_hook(self.payload("run_command", {
                    "CommandLine": "pwd", "NotificationTimeoutSeconds": bad})))
        self.deny(self.run_hook(self.payload("run_command", {
            "CommandLine": "rm -rf x", "NotificationTimeoutSeconds": 30})))

    def test_write_file_uses_path_and_only_the_exact_draft(self):
        self.allow(self.tool("write_file", {"Path": str(self.draft), "Content": "x"}))
        for target in (str(self.wt / "a.txt"), str(self.wt / "new.txt"), str(self.drafts / "sibling.md"),
                       "chg-1.md", "", str(self.home / "x.md")):
            with self.subTest(target=target):
                self.deny(self.tool("write_file", {"Path": target, "Content": "x"}))
        self.deny(self.tool("write_file", {"TargetFile": str(self.draft)}))  # wrong field name for this tool
        self.deny(self.tool("write_file", {"Content": "x"}))
        self.deny(self.tool("write_file", {"Path": str(self.draft), "Unknown": "x"}))
        self.deny(self.tool("write_to_file", {"Path": str(self.draft)}))
        mod = load(HOOK, "tier3_hook_c")
        pay = self.payload("write_file", {"Path": str(self.draft), "Content": "x"})
        self.assertEqual(mod.decide(pay, home=str(self.home), mode="file")["decision"], "allow")
        self.assertEqual(mod.decide(pay, home=str(self.home), mode="body")["decision"], "deny")

    def test_exit_plan_mode_is_allowed_inside_scope_only(self):
        self.allow(self.tool("exit_plan_mode", {}))
        self.allow(self.tool("exit_plan_mode", {"toolSummary": "x"}))
        self.deny(self.tool("exit_plan_mode", {}, cwd="other", paths="other"))  # control: scope still applies
        self.assertEqual(self.tool("exit_plan_mode", {}, cwd="ordinary", paths="ordinary"), {})


class HookNonTier3(HookBase):
    """Item 5: a workspace outside tier3-* must always get `{}`, whatever else is odd in the payload."""

    def test_probe_namespace_worktree_always_gets_no_decision(self):
        probe = self.home / "ai-workspace/worktrees/workflow_optimisation/q186-u0-probe"
        probe.mkdir(parents=True)
        base = self.payload("exit_plan_mode", {}, cwd=str(probe), paths=str(probe))
        self.assertEqual(self.run_hook(base), {})
        self.deny(self.run_hook(self.payload("exit_plan_mode", {}, cwd="other", paths="other")))  # control
        for name, over in (("no cwd", {"cwd": None}), ("no paths", {"workspacePaths": None}),
                           ("empty paths", {"workspacePaths": []}), ("nul in cwd", {"cwd": str(probe) + "/a\0b"}),
                           ("nul in path", {"workspacePaths": [str(probe) + "/a\0b"]}),
                           ("cwd int", {"cwd": 5}), ("paths dict", {"workspacePaths": {"a": 1}}),
                           ("no tool call", {"toolCall": None}), ("slot absent", {"_slot": False})):
            with self.subTest(name=name):
                pay = dict(base)
                if over.pop("_slot", True) is False:
                    self.slot_path.unlink()
                for k, v in over.items():
                    pay.pop(k) if v is None else pay.__setitem__(k, v)
                self.assertEqual(self.run_hook(pay), {})
                self.write_slot()


class HookLog(HookBase):
    def log(self):
        return self.home / ".local/state/orca/tier3-hook.log"

    def test_each_call_appends_one_json_line_without_argument_values(self):
        self.allow(self.cmd("pwd"))
        self.deny(self.run_hook(self.payload("run_command", {"CommandLine": "rm SECRETVALUE", "Zeta": 1})))
        self.assertEqual(self.run_hook(self.payload("run_command", {"CommandLine": "pwd"}, cwd="ordinary",
                                                    paths="ordinary")), {})
        text = self.log().read_text()
        self.assertNotIn("SECRETVALUE", text)
        rows = [json.loads(x) for x in text.splitlines()]
        self.assertEqual([r["decision"] for r in rows], ["allow", "deny", "none"])
        self.assertEqual(rows[1]["tool"], "run_command")
        self.assertEqual(rows[1]["argKeys"], ["CommandLine", "Zeta"])
        self.assertEqual(rows[0]["cwd"], str(self.wt))
        self.assertIn("unknown argument key", rows[1]["reason"])
        self.assertTrue(rows[0]["time"])

    def plant(self, link, target):
        link.symlink_to(target)
        self.addCleanup(lambda: link.unlink() if link.is_symlink() else None)

    def test_log_link_is_never_followed(self):
        target = self.wt / "planted.txt"
        self.log().parent.mkdir(parents=True, exist_ok=True)
        self.plant(self.log(), target)
        self.allow(self.cmd("pwd"))  # decision unaffected
        self.assertFalse(target.exists())

    def test_rotation_link_suppresses_the_append(self):
        self.log().parent.mkdir(parents=True, exist_ok=True)
        self.log().write_text("old\n")
        self.plant(self.log().with_name("tier3-hook.log.1"), self.wt / "planted.txt")
        self.allow(self.cmd("pwd"))
        self.assertEqual(self.log().read_text(), "old\n")
        self.assertFalse((self.wt / "planted.txt").exists())

    def test_state_directory_link_is_never_followed(self):
        state = self.log().parent
        moved = state.with_name("orca-real")
        state.rename(moved)
        self.addCleanup(lambda: moved.rename(state) if moved.exists() else None)
        self.plant(state, self.wt)
        self.cmd("pwd")  # the slot moved with the directory, so the decision is deny; only the log matters here
        self.assertFalse((self.wt / "tier3-hook.log").exists())

    def test_ancestor_link_is_checked_before_mkdir(self):
        local_state = self.home / ".local/state"
        moved = local_state.with_name("state-real")
        local_state.rename(moved)
        self.addCleanup(lambda: moved.rename(local_state) if moved.exists() else None)
        self.plant(local_state, self.wt)
        self.cmd("pwd")
        self.assertFalse((self.wt / "orca").exists())

    def test_plain_log_control(self):
        self.allow(self.cmd("pwd"))
        self.assertTrue(self.log().is_file())
        self.assertFalse(self.log().is_symlink())

    def test_log_failure_never_changes_the_decision_and_large_log_rotates(self):
        self.log().parent.joinpath("tier3-hook.log").mkdir()  # a directory: the write must fail
        self.allow(self.cmd("pwd"))  # control: decision unaffected
        self.deny(self.cmd("rm x"))
        self.log().rmdir()
        self.log().write_text("x" * (1024 * 1024 + 1))
        self.allow(self.cmd("pwd"))
        self.assertTrue(self.log().with_name("tier3-hook.log.1").exists())
        self.assertLess(self.log().stat().st_size, 4096)
        self.assertEqual(len(self.log().read_text().splitlines()), 1)


# ---------------------------------------------------------------- U2b: fake Orca, release, dispatch, change-set
import copy
import shutil
import stat
import time
import threading

RELEASE = ROOT / "scripts" / "release-settled-workers.py"
DISPATCH = ROOT / "scripts" / "dispatch-worker.sh"
CHANGESET = ROOT / "scripts" / "changeset.py"
SET_DIR = ROOT / "changesets" / "q186-antigravity-tier3"
FIX = json.loads((ROOT / "tests" / "fixtures" / "q186-worker-list.json").read_text())
TRACKER_HOOK = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
                "scripts/antigravity-tier3-hook.py")

FAKE_ORCA = r'''#!/usr/bin/env python3
import json, os, sys, time
cfg_path = os.environ["FAKE_ORCA_CFG"]
cfg = json.load(open(cfg_path))
a = sys.argv[1:]
with open(cfg["log"], "a") as f:
    f.write(json.dumps(a) + "\n")
def out(o, code=0):
    print(json.dumps(o)); sys.exit(code)
def flag(n):
    return a[a.index(n) + 1] if n in a else None
if a[:2] == ["orchestration", "worker-list"]:
    if cfg.get("list_fail"):
        out({"ok": False, "error": {"code": "boom"}}, 1)
    extra = cfg.get("list_extra") or {}
    if cfg.get("post_extra") and any(json.loads(l)[:2] == ["orchestration", "worker-release"]
                                     for l in open(cfg["log"])):
        extra = cfg["post_extra"]
    cur = flag("--cursor")
    i = 0 if cur is None else int(cur.split("_")[-1]) - 1
    pages = cfg["pages"]
    nxt = "CURSOR_PAGE_%d" % (i + 2) if i + 1 < len(pages) else None
    out(dict(extra, ok=True, result={"workers": pages[i], "scope": cfg["scope"],
                                     "page": {"hasMore": nxt is not None, "nextCursor": nxt}}))
if a[:2] == ["orchestration", "worker-release"]:
    d = flag("--dispatch")
    res = cfg.get("release", {}).get(d, "released")
    tail = res.split("!")[1] if "!" in res else ""
    cfg["_released"] = True
    res = res.split("!")[0]
    if res == "error":
        out({"ok": False, "error": {"code": "x"}}, 1)
    if res == "envelope_error":
        out({"ok": False, "error": {"code": "x"}}, 0)
    st = {"released": ("released", "released", "released"), "pending": ("release_pending", "owned", "requested"),
          "unknown": ("release_unknown", "owned", "unknown"), "retained": ("retained", "owned", "retained")}[res]
    for page in cfg["pages"]:
        for w in page:
            if w["dispatchId"] == d:
                w["terminalState"] = st[0]
                w["resource"]["ownershipState"], w["resource"]["releaseState"] = st[1], st[2]
    json.dump(cfg, open(cfg_path, "w"))
    if tail == "fail":
        out({"ok": False, "error": {"code": "x"}}, 1)
    if tail == "envelope":
        out({"ok": False, "error": {"code": "x"}}, 0)
    if tail == "errskey":
        out({"ok": True, "errors": [{"code": "x"}], "result": {}}, 0)
    if tail == "errkey":
        out({"ok": True, "error": {"code": "x"}, "result": {}}, 0)
    if tail == "errnull":
        out({"ok": True, "error": None, "result": {}}, 0)
    if tail == "errsempty":
        out({"ok": True, "errors": [], "result": {}}, 0)
    out({"ok": True, "result": {"dispatchId": d}}, 1 if res == "unknown" else 0)
if a[:2] == ["orchestration", "worker-start"]:
    slot = os.path.expanduser("~/.local/state/orca/tier3-worker.json")
    with open(cfg["log"] + ".slot", "a") as f:
        f.write(json.dumps(open(slot).read() if os.path.exists(slot) else None) + "\n")
    time.sleep(cfg.get("sleep", 0))
    if cfg.get("drop_file"):
        os.unlink(cfg["drop_file"])
    if cfg.get("drop_hook"):
        hp = os.path.expanduser("~/.gemini/config/hooks.json")
        h = json.load(open(hp)); h.pop("tier3-readonly", None); json.dump(h, open(hp, "w"))
    m = cfg.get("start", "ok")
    if m == "ok":
        out({"ok": True, "result": {"dispatch": {"dispatchId": "ctx_new1"}}})
    if m == "error":
        out({"ok": False, "error": {"code": "consumer_fenced"}}, 1)
    if m == "timeout":
        sys.exit(124)
    if m == "badid":
        out({"ok": True, "result": {"dispatch": {"dispatchId": "ctx_a-b"}}})
    if m == "newline":
        out({"ok": True, "result": {"dispatch": {"dispatchId": "ctx_new1\n"}}})
    if m == "nested":
        out({"ok": True, "result": {"note": {"dispatchId": "ctx_new1"}}})
    if m == "nook":
        out({"result": {"dispatch": {"dispatchId": "ctx_new1"}}})
    if m == "garbage":
        print("not json"); sys.exit(0)
    out({"ok": True, "result": {}})
if a[:2] == ["terminal", "list"]:
    out({"ok": True, "result": {"terminals": cfg.get("terminals", [])}})
out({"ok": True})
'''


def row(dispatch="ctx_e1", run="run_1", worker="succeeded", terminal="reclaimable", owner="owned",
        release="not_requested", handle=None, owner_dispatch=None):
    """A full-view row cloned from the captured one, then set to the requested state."""
    w = copy.deepcopy(FIX["full"]["result"]["workers"][0])
    handle = handle or "term_" + dispatch
    w.update(dispatchId=dispatch, runId=run, workerState=worker, terminalState=terminal,
             agentTerminalHandle=handle)
    w["resource"].update(ownershipState=owner, releaseState=release, terminalHandle=handle,
                         ownerDispatchId=owner_dispatch or dispatch, originDispatchId=dispatch)
    return w


class FakeOrcaBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(os.path.realpath(self.tmp.name))
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.log = self.home / "orca.log"
        self.cfg_path = self.home / "orca.json"
        self.cfg = {"log": str(self.log), "pages": [[]], "scope": {"run": "run_1", "source": "flag"}}
        self.save()
        for name, body in (("orca", FAKE_ORCA), ("gentle-ai", '#!/usr/bin/env bash\nmkdir -p "${@: -1}/.codegraph"\n')):
            f = self.bin / name
            f.write_text(body)
            f.chmod(f.stat().st_mode | stat.S_IXUSR)
        self.slot_path = self.home / ".local/state/orca/tier3-worker.json"

    def save(self):
        self.cfg_path.write_text(json.dumps(self.cfg))

    def env(self):
        return {"PATH": "%s:%s" % (self.bin, os.environ["PATH"]), "HOME": str(self.home),
                "FAKE_ORCA_CFG": str(self.cfg_path), "GIT_CONFIG_GLOBAL": "/dev/null"}

    def calls(self, verb=None):
        rows = [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.exists() else []
        return [r for r in rows if verb is None or r[:2] == ["orchestration", verb]]

    def slot(self):
        return json.loads(self.slot_path.read_text()) if self.slot_path.exists() else None

    def put_slot(self, dispatch="ctx_e1", run="run_1", wt="/x/tier3-a"):
        self.slot_path.parent.mkdir(parents=True, exist_ok=True)
        self.slot_path.write_text(json.dumps({"worktree": wt, "runId": run, "dispatchId": dispatch,
                                              "repo": "repo", "changeId": "chg-1"}))


class ReleaseTier3(FakeOrcaBase):
    def release(self, *args):
        return subprocess.run([sys.executable, str(RELEASE), *args], env=self.env(), capture_output=True, text=True)

    def released(self):
        return [c[3] for c in self.calls("worker-release")]

    def test_captured_rows_skip_and_a_synthetic_owned_row_after_a_cursor_is_released(self):
        # The captured concise view has no `resource`; the captured full view does and is what we read.
        self.assertTrue(all("resource" not in w for w in FIX["concise"]["result"]["workers"]))
        self.assertTrue(all("resource" in w for w in FIX["full"]["result"]["workers"]))
        self.cfg["pages"] = [FIX["full"]["result"]["workers"]]
        for w in self.cfg["pages"][0]:
            w["runId"] = "run_1"
        self.save()
        done = self.release("--run", "run_1")
        self.assertEqual((done.returncode, self.released()), (0, []), done.stderr)
        self.cfg["pages"].append([row("ctx_e1")])
        self.save()
        done = self.release("--run", "run_1")
        self.assertEqual((done.returncode, self.released()), (0, ["ctx_e1"]), done.stderr)
        self.assertTrue(all("--full" in c and "--run" in c for c in self.calls("worker-list")))
        cursors = [c[c.index("--cursor") + 1] for c in self.calls("worker-list") if "--cursor" in c]
        self.assertEqual(set(cursors), {"CURSOR_PAGE_2"})

    def test_each_skip_is_paired_with_an_eligible_row(self):
        skips = {
            "retained": row("ctx_s", terminal="retained"),
            "user owned": row("ctx_s", owner="user_owned"),
            "still working": row("ctx_s", worker="ready", terminal="active"),
            "release requested": row("ctx_s", release="requested"),
            "already released": row("ctx_s", terminal="released", owner="released", release="released"),
            "wrong run": row("ctx_s", run="run_2"),
            "terminal not proven": dict(row("ctx_s"), agentTerminalHandle="term_other"),
            "owner dispatch differs": row("ctx_s", owner_dispatch="ctx_zz"),
            "release unknown": row("ctx_s", terminal="release_unknown"),
            "retained resource": row("ctx_s", terminal="retained", release="retained"),
            "captured retained opencode2": dict(copy.deepcopy(FIX["full"]["result"]["workers"][1]), runId="run_1"),
            "captured external": dict(copy.deepcopy(FIX["full"]["result"]["workers"][2]), runId="run_1"),
        }
        for name, skip in skips.items():
            with self.subTest(name=name):
                self.log.unlink(missing_ok=True)
                self.cfg["pages"] = [[skip], [row("ctx_e1")]]
                self.save()
                done = self.release("--run", "run_1")
                self.assertEqual((done.returncode, self.released()), (0, ["ctx_e1"]), done.stderr)
                self.log.unlink()
                self.cfg["pages"] = [[skip]]
                self.save()
                self.release("--run", "run_1")
                self.assertEqual(self.released(), [])

    def test_outcomes_are_reported_truthfully_and_exit_status_follows(self):
        want = {"released": (0, "1 released"), "pending": (1, "0 released"), "retained": (0, "0 released"),
                "unknown": (1, "0 released"), "error": (1, "0 released"), "envelope_error": (1, "0 released")}
        for result, (code, summary) in want.items():
            with self.subTest(result=result):
                self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": result})
                self.save()
                done = self.release("--run", "run_1")
                self.assertEqual(done.returncode, code, done.stdout + done.stderr)
                self.assertIn(summary, done.stdout)
                shown = {"pending": "release_pending", "unknown": "release_unknown",
                         "envelope_error": "error"}.get(result, result)
                self.assertIn("ctx_e1 " + shown, done.stdout)

    def test_a_failed_release_request_never_clears_the_slot_even_if_the_post_list_looks_released(self):
        self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": "released"})
        self.save()
        self.put_slot()
        done = self.release("--run", "run_1")
        self.assertEqual((done.returncode, self.slot()), (0, None), done.stderr)  # control: clean release
        for tail in ("fail", "envelope", "errkey", "errskey", "errnull", "errsempty"):
            with self.subTest(tail=tail):
                self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": "released!" + tail})
                self.save()
                self.put_slot()
                done = self.release("--run", "run_1")
                self.assertEqual(done.returncode, 1, done.stdout)
                self.assertIsNotNone(self.slot())
                self.assertIn("ctx_e1 error", done.stdout)

    def test_error_or_errors_on_any_envelope_is_a_failure_with_no_slot_clear(self):
        for extra in ({"error": {"code": "x"}}, {"errors": [{"code": "x"}]}, {"error": None}, {"errors": []}):
            with self.subTest(list_extra=extra):  # the list envelope itself carries the error
                self.log.unlink(missing_ok=True)
                self.cfg.update(pages=[[row("ctx_e1")]], release={}, list_extra=extra, post_extra=None)
                self.save()
                self.put_slot()
                done = self.release("--run", "run_1")
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(self.released(), [])
                self.assertIsNotNone(self.slot())
            with self.subTest(post_extra=extra):  # only the post-release list carries it
                self.log.unlink(missing_ok=True)
                self.cfg.update(pages=[[row("ctx_e1")]], list_extra=None, post_extra=extra)
                self.save()
                self.put_slot()
                done = self.release("--run", "run_1")
                self.assertNotEqual(done.returncode, 0)
                self.assertIsNotNone(self.slot())
        self.log.unlink(missing_ok=True)
        self.cfg.update(pages=[[row("ctx_e1")]], list_extra=None, post_extra=None)  # control: no error keys
        self.save()
        self.put_slot()
        done = self.release("--run", "run_1")
        self.assertEqual((done.returncode, self.slot()), (0, None), done.stderr)

    def test_orca_calls_for_the_local_slot_pass_environment_local(self):
        self.cfg["pages"] = [[row("ctx_e1")]]
        self.save()
        self.release("--run", "run_1")
        calls = self.calls("worker-list") + self.calls("worker-release")
        self.assertTrue(calls)
        for c in calls:
            self.assertEqual(c[c.index("--environment") + 1], "local")

    def test_one_release_per_id_even_if_listed_twice(self):
        self.cfg["pages"] = [[row("ctx_e1")], [row("ctx_e1")]]
        self.save()
        self.release("--run", "run_1")
        self.assertEqual(self.released(), ["ctx_e1"])

    def test_dry_run_never_releases_or_clears_the_slot(self):
        self.cfg["pages"] = [[row("ctx_e1")]]
        self.save()
        self.put_slot()
        done = self.release("--run", "run_1", "--dry-run")
        self.assertEqual((done.returncode, self.released()), (0, []))
        self.assertIn("would release ctx_e1", done.stdout)
        self.assertIsNotNone(self.slot())
        self.release("--run", "run_1")
        self.assertEqual(self.released(), ["ctx_e1"])
        self.assertIsNone(self.slot())

    def test_slot_cleared_only_for_the_exact_confirmed_dispatch_and_run(self):
        cases = [  # (slot dispatch, slot run, release result, expect slot cleared)
            ("ctx_e1", "run_1", "released", True),
            ("ctx_e1", "run_1", "pending", False),
            ("ctx_e1", "run_1", "unknown", False),
            ("ctx_e1", "run_1", "error", False),
            ("ctx_e1", "run_1", "retained", False),
            ("ctx_e1", "run_2", "released", False),
            ("ctx_other", "run_1", "released", False),
            (None, "run_1", "released", False),
        ]
        for dispatch, run, result, cleared in cases:
            with self.subTest(dispatch=dispatch, run=run, result=result):
                self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": result})
                self.save()
                self.put_slot(dispatch=dispatch, run=run)
                self.release("--run", "run_1")
                self.assertEqual(self.slot() is None, cleared)

    def test_slot_needs_the_resource_release_confirmed_not_only_the_terminal(self):
        good = row("ctx_e1", terminal="released", owner="released", release="released")
        weak = {"terminal released, resource owned": row("ctx_e1", terminal="released", owner="owned", release="released"),
                "terminal released, release requested": row("ctx_e1", terminal="released", owner="released", release="requested"),
                "resource owned by another dispatch": row("ctx_e1", terminal="released", owner="released",
                                                          release="released", owner_dispatch="ctx_zz"),
                "resource terminal differs": dict(good, agentTerminalHandle="term_other")}
        self.cfg["pages"] = [[good]]
        self.save()
        self.put_slot()
        self.release("--run", "run_1")
        self.assertIsNone(self.slot())  # control: the confirmed row clears the slot
        for name, w in weak.items():
            with self.subTest(name=name):
                self.cfg["pages"] = [[w]]
                self.save()
                self.put_slot()
                self.release("--run", "run_1")
                self.assertIsNotNone(self.slot())

    def test_auto_release_seen_before_the_pass_clears_the_slot_without_a_release_call(self):
        gone = row("ctx_e1", terminal="released", owner="released", release="released")
        self.cfg["pages"] = [[gone]]
        self.save()
        self.put_slot()
        done = self.release("--run", "run_1")
        self.assertEqual((done.returncode, self.released(), self.slot()), (0, [], None), done.stderr)
        self.put_slot(run="run_2")
        self.release("--run", "run_1")
        self.assertIsNotNone(self.slot())

    def test_malformed_slot_is_left_alone(self):
        self.cfg["pages"] = [[row("ctx_e1")]]
        self.save()
        self.slot_path.parent.mkdir(parents=True, exist_ok=True)
        self.slot_path.write_text("{bad")
        self.release("--run", "run_1")
        self.assertEqual(self.released(), ["ctx_e1"])
        self.assertEqual(self.slot_path.read_text(), "{bad")

    def test_list_error_releases_nothing_and_fails(self):
        self.cfg.update(pages=[[row("ctx_e1")]])
        self.save()
        self.assertEqual(self.release("--run", "run_1").returncode, 0)
        self.log.unlink()
        self.cfg.update(list_fail=True, pages=[[row("ctx_e1")]])
        self.save()
        done = self.release("--run", "run_1")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.released(), [])

    def test_run_selection_only_when_orca_resolves_one_run(self):
        self.cfg.update(pages=[[row("ctx_e1")]], scope={"run": "run_1", "source": "bound"})
        self.save()
        done = self.release()
        self.assertEqual((done.returncode, self.released()), (0, ["ctx_e1"]), done.stderr)
        self.log.unlink()
        self.cfg.update(pages=[[row("ctx_e1")]], scope={"run": None, "source": "all"})
        self.save()
        done = self.release()
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(self.released(), [])


class DispatchBase(FakeOrcaBase):
    hook_override = True  # tests point the expected hook command at this checkout's hook

    def env(self):
        env = super().env()
        if self.hook_override:
            env["WORKFLOW_TIER3_HOOK"] = str(HOOK)
        return env

    ARGS = ["--environment", "local", "--agent", "antigravity", "--run", "run_x", "--change-id", "chg-1",
            "--task-title", "T", "--spec", "PLAN IT"]

    def setUp(self):
        super().setUp()
        self.wt = self.make_worktree("tier3-a")
        self.ARGS = self.ARGS + ["--base-commit", self.head]
        self.hooks_path = self.home / ".gemini/config/hooks.json"
        self.write_hooks()

    def make_worktree(self, name, repo="repo"):
        wt = self.home / "ai-workspace/worktrees" / repo / name
        wt.mkdir(parents=True)
        g = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=wt,
                                      check=True, capture_output=True, text=True)
        g("init", "-q")
        (wt / "f.txt").write_text("x\n")
        g("add", "f.txt")
        g("commit", "-qm", "base")
        self.head = g("rev-parse", "HEAD").stdout.strip()
        return wt

    def write_hooks(self, tier3="ok"):
        hooks = {"orca-status": {"PreToolUse": [{"matcher": "*", "hooks": [{"command": "true"}]}]},
                 "herdr": {"Stop": [{"command": "true"}]}}
        entry = {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command",
                                                            "command": "/usr/bin/python3 %s" % HOOK, "timeout": 10}]}]}
        if tier3 == "disabled":
            entry["enabled"] = False
        elif tier3 == "matcher":
            entry["PreToolUse"][0]["matcher"] = "run_command"
        elif tier3 == "path":
            entry["PreToolUse"][0]["hooks"][0]["command"] = "/usr/bin/python3 /nonexistent/antigravity-tier3-hook.py"
        elif tier3 == "elsewhere":
            entry["PreToolUse"][0]["hooks"][0]["command"] = "/usr/bin/python3 %s" % (
                self.home / "other/antigravity-tier3-hook.py")
        elif tier3 == "timeout":
            del entry["PreToolUse"][0]["hooks"][0]["timeout"]
        if tier3 != "absent":
            hooks["tier3-readonly"] = entry
        self.hooks_path.parent.mkdir(parents=True, exist_ok=True)
        self.hooks_path.write_text(json.dumps(hooks, indent=2))

    def dispatch(self, *args, wt=None):
        return subprocess.run([str(DISPATCH), str(wt or self.wt), *args], env=self.env(), capture_output=True, text=True)

    def starts(self):
        return self.calls("worker-start")

    def refused(self, *args, wt=None, why=""):
        before = len(self.starts())
        done = self.dispatch(*args, wt=wt)
        self.assertNotEqual(done.returncode, 0, why)
        self.assertEqual(len(self.starts()), before, why)
        return done


class DispatchTier3(DispatchBase):
    def test_script_parses(self):
        self.assertEqual(subprocess.run(["bash", "-n", str(DISPATCH)]).returncode, 0)

    def test_launch_reserves_before_start_binds_after_and_builds_the_argv(self):
        done = self.dispatch(*self.ARGS)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("ctx_new1", done.stdout)
        (argv,) = self.starts()
        self.assertEqual(argv[:4], ["orchestration", "worker-start", "--worktree", "path:%s" % self.wt])
        self.assertEqual(argv[argv.index("--agent") + 1], "antigravity")
        self.assertEqual(argv[argv.index("--model") + 1], "gemini-pro-orchestrator-neon")
        self.assertEqual(argv[argv.index("--run") + 1], "run_x")
        self.assertEqual(argv[argv.index("--environment") + 1], "local")
        self.assertNotIn("--change-id", argv)
        self.assertEqual(argv[-1], "--json")
        spec = argv[argv.index("--spec") + 1]
        self.assertTrue(spec.startswith((ROOT / "roles/tier-3.md").read_text()))
        self.assertTrue(spec.endswith("## Task\nPLAN IT"))
        self.assertIn(str(self.home / "orca/plan-drafts/repo/chg-1.md"), spec)
        seen = json.loads(json.loads((self.home / "orca.log.slot").read_text().splitlines()[0]))
        self.assertEqual(seen, {"worktree": str(self.wt), "runId": "run_x", "dispatchId": None,
                                "repo": "repo", "changeId": "chg-1", "model": "gemini-pro-orchestrator-neon"})
        self.assertEqual(self.slot(), dict(seen, dispatchId="ctx_new1"))
        self.assertEqual(stat.S_IMODE(self.slot_path.stat().st_mode), 0o600)
        self.assertEqual(self.calls("worker-retain"), [])

    def test_refusals_each_paired_with_a_successful_launch(self):
        swaps = {"bad change id": ("--change-id", "../x"), "dash change id": ("--change-id", "-x"),
                 "slash change id": ("--change-id", "a/b"), "non-local env": ("--environment", "remote"),
                 "other agent value": ("--agent", "antigravityx")}
        for name, (flag, val) in swaps.items():
            with self.subTest(name=name):
                args = list(self.ARGS)
                args[args.index(flag) + 1] = val
                self.refused(*args, why=name)
        for name, flag in {"no change id": "--change-id", "no run": "--run", "no environment": "--environment",
                           "no spec": "--spec"}.items():
            with self.subTest(name=name):
                args = list(self.ARGS)
                i = args.index(flag)
                del args[i:i + 2]
                self.refused(*args, why=name)
        extras = {"other model": ["--model", "gemini-3-pro"], "terminal reuse": ["--terminal", "term_1"],
                  "skip permissions": ["--dangerously-skip-permissions"], "stdin brief": ["--spec-stdin"],
                  "two briefs": ["--spec-file", "/etc/hostname"], "duplicate run": ["--run", "run_y"],
                  "duplicate base": ["--base-commit", self.head], "duplicate change id": ["--change-id", "c2"],
                  "unknown flag": ["--bogus", "x"], "worktree override": ["--worktree", "path:/tmp"],
                  "json flag": ["--json"], "positional": ["stray"]}
        for name, extra in extras.items():
            with self.subTest(name=name):
                self.refused(*self.ARGS, *extra, why=name)
        with self.subTest(name="missing spec file alone"):
            args = list(self.ARGS)
            i = args.index("--spec")
            args[i:i + 2] = ["--spec-file", "/nonexistent"]
            done = self.refused(*args, why="missing spec file")
            self.assertIn("--spec-file", done.stderr)
        with self.subTest(name="empty spec"):
            args = list(self.ARGS)
            args[args.index("--spec") + 1] = ""
            self.refused(*args, why="empty spec")
        self.assertIsNone(self.slot())
        self.assertEqual(self.dispatch(*self.ARGS, "--model", "gemini-pro-orchestrator-neon").returncode, 0)  # control

    def test_spec_file_is_read_and_sent_inline(self):
        f = self.home / "brief.txt"
        f.write_text("FROM FILE")
        args = list(self.ARGS)
        i = args.index("--spec")
        args[i:i + 2] = ["--spec-file", str(f)]
        self.assertEqual(self.dispatch(*args).returncode, 0)
        (argv,) = self.starts()
        self.assertNotIn("--spec-file", argv)
        self.assertTrue(argv[argv.index("--spec") + 1].endswith("## Task\nFROM FILE"))

    def test_checkout_must_be_canonical_reserved_root_clean_and_at_base(self):
        link = self.home / "link"
        os.symlink(self.wt, link)
        plain = self.make_worktree("feature-x")
        (self.wt / "sub").mkdir()
        self.refused(*self.ARGS, wt=link, why="noncanonical")
        self.refused(*self.ARGS, wt=plain, why="not reserved")
        self.refused(*self.ARGS, wt=self.wt / "sub", why="not the root")
        bad = list(self.ARGS)
        bad[bad.index("--base-commit") + 1] = "0" * 40
        self.refused(*bad, why="not at base")
        no_base = list(self.ARGS)
        del no_base[no_base.index("--base-commit"):]
        self.refused(*no_base, why="base commit is required")
        short = list(self.ARGS)
        short[short.index("--base-commit") + 1] = self.head[:8]
        self.refused(*short, why="base commit must be a full sha")
        (self.wt / "dirty.txt").write_text("x")
        self.refused(*self.ARGS, why="dirty")
        (self.wt / "dirty.txt").unlink()
        (self.wt / ".codegraph").mkdir()  # the generated index is ignored (ensure skips /tmp, so make it here)
        (self.wt / ".codegraph/index.db").write_text("i")
        index = (self.wt / ".git/index").read_bytes()
        (self.wt / ".git/index").write_bytes(b"garbage")
        self.refused(*self.ARGS, why="git status fails")
        (self.wt / ".git/index").write_bytes(index)
        done = self.dispatch(*self.ARGS)  # control
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue((self.wt / ".codegraph").is_dir())

    def test_hook_entry_must_be_installed_enabled_and_cover_the_tools(self):
        elsewhere = self.home / "other/antigravity-tier3-hook.py"  # same file name, another source
        elsewhere.parent.mkdir()
        elsewhere.write_text("#!/usr/bin/env python3\n")
        for bad in ("absent", "disabled", "matcher", "path", "timeout", "elsewhere"):
            with self.subTest(bad=bad):
                self.write_hooks(bad)
                done = self.refused(*self.ARGS, why=bad)
                self.assertIn("hooks.json", done.stderr)
        self.hooks_path.write_text("{bad")
        self.refused(*self.ARGS, why="corrupt")
        self.hooks_path.unlink()
        self.refused(*self.ARGS, why="missing")
        self.write_hooks()
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)

    def test_second_launch_refused_in_any_run_and_unreadable_slot_blocks(self):
        other = self.make_worktree("tier3-b")
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)
        args = list(self.ARGS)
        args[args.index("run_x")] = "run_other"
        self.refused(*args, wt=other, why="second launch")
        self.slot_path.write_text("{bad")
        self.refused(*self.ARGS, wt=other, why="malformed slot")
        self.slot_path.unlink()
        self.assertEqual(self.dispatch(*args, wt=other).returncode, 0)

    def test_concurrent_launches_start_exactly_one_worker(self):
        other = self.make_worktree("tier3-b")
        self.cfg["sleep"] = 1
        self.save()
        codes = []
        run = lambda wt: codes.append(self.dispatch(*self.ARGS, wt=wt).returncode)
        threads = [threading.Thread(target=run, args=(w,)) for w in (self.wt, other)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(c == 0 for c in codes), [False, True])
        self.assertEqual(len(self.starts()), 1)

    def test_slot_follows_the_start_outcome(self):
        # Orca documents failed starts that leave a live terminal, so no start failure clears the slot.
        for mode, kept in (("error", True), ("timeout", True), ("garbage", True), ("nodispatch", True)):
            with self.subTest(mode=mode):
                self.slot_path.unlink(missing_ok=True)
                self.cfg["start"] = mode
                self.save()
                done = self.dispatch(*self.ARGS)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(self.slot_path.exists(), kept)
                if kept:
                    self.assertIsNone(self.slot()["dispatchId"])
                    self.refused(*self.ARGS, why="retained pending slot blocks")
        self.slot_path.unlink()
        self.cfg["start"] = "ok"
        self.save()
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)

    def test_receipt_must_be_ok_with_one_dispatch_id_the_hook_accepts(self):
        for mode in ("badid", "nested", "nook"):
            with self.subTest(mode=mode):
                self.slot_path.unlink(missing_ok=True)
                self.cfg["start"] = mode
                self.save()
                done = self.dispatch(*self.ARGS)
                self.assertNotEqual(done.returncode, 0, mode)
                self.assertEqual(done.stdout, "")  # no receipt is exposed before validation
                self.assertIsNone(self.slot()["dispatchId"])  # kept pending, never bound to a doubtful id
        self.slot_path.unlink()
        self.cfg["start"] = "ok"
        self.save()
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)  # control

    def test_dispatch_ids_and_run_ids_with_a_trailing_newline_are_refused(self):
        for flag, val in (("--run", "run_x\n"), ("--change-id", "chg-1\n")):
            with self.subTest(flag=flag):
                args = list(self.ARGS)
                args[args.index(flag) + 1] = val
                self.refused(*args, why=flag)
        for rid in ("ctx_new1\n",):
            with self.subTest(rid=rid):
                self.slot_path.unlink(missing_ok=True)
                self.cfg["start"] = "newline"
                self.save()
                done = self.dispatch(*self.ARGS)
                self.assertNotEqual(done.returncode, 0)
                self.assertEqual(done.stdout, "")
        self.slot_path.unlink(missing_ok=True)
        self.cfg["start"] = "ok"
        self.save()
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)  # control

    def test_hook_command_must_name_the_tracker_checkout_not_the_callers(self):
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)  # control: override names this checkout's hook
        self.slot_path.unlink()
        # The caller's hook must never be the tracker path, wherever the suite runs (Q189 live advice): in the
        # tracker checkout HOOK equals the built-in constant, so name a real file under the temp HOME instead.
        caller = self.home / "caller/scripts/antigravity-tier3-hook.py"
        caller.parent.mkdir(parents=True)
        caller.write_text("#!/usr/bin/env python3\n")  # a real file, so only the path can fail the check
        hooks = json.loads(self.hooks_path.read_text())
        hooks["tier3-readonly"]["PreToolUse"][0]["hooks"][0]["command"] = "/usr/bin/python3 %s" % caller
        self.hooks_path.write_text(json.dumps(hooks))
        self.hook_override = False  # the guard falls back to its built-in tracker constant
        self.refused(*self.ARGS, why="caller checkout is not the tracker path")
        self.hook_override = True
        self.write_hooks()
        self.assertEqual(self.dispatch(*self.ARGS).returncode, 0)

    def test_hook_lost_after_launch_is_reported_unguarded_and_the_slot_is_kept(self):
        self.cfg["drop_hook"] = True
        self.save()
        done = self.dispatch(*self.ARGS)
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")  # no receipt is exposed when the hook recheck fails
        self.assertIn("unguarded", done.stderr.lower())
        self.assertIn("ctx_new1", done.stderr)
        self.assertEqual(self.slot()["dispatchId"], "ctx_new1")

    def test_reused_opencode2_terminal_is_retained_only_with_ownership_proof(self):
        plain = self.home / "plain"
        plain.mkdir()
        subprocess.run(["git", "init", "-q", str(plain)], check=True)
        self.cfg["terminals"] = [{"handle": "term_t", "agentIdentity": "opencode2"}]
        for owner, retained in (("owned", True), ("user_owned", False)):
            with self.subTest(owner=owner):
                self.log.unlink(missing_ok=True)
                w = row("ctx_new1", handle="term_t", owner=owner)
                self.cfg["pages"] = [[w]]
                self.save()
                done = self.dispatch("--terminal", "term_t", "--spec", "X", "--run", "run_x", "--routine", "t", wt=plain)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(len(self.calls("worker-retain")), 1 if retained else 0)
                self.assertEqual(self.starts()[-1], ["orchestration", "worker-start", "--worktree", "path:%s" % plain,
                                                     "--terminal", "term_t", "--spec", "X", "--run", "run_x", "--json"])
                self.assertEqual(done.stdout.strip(), json.dumps(
                    {"ok": True, "result": {"dispatch": {"dispatchId": "ctx_new1"}}}))

    def test_codex_and_opencode2_dispatches_are_unchanged_and_touch_no_slot(self):
        policy = (ROOT / "roles/tier-4.md").read_text().rstrip("\n")  # the script strips trailing newlines
        plain = self.home / "plain"
        plain.mkdir()
        subprocess.run(["git", "init", "-q", str(plain)], check=True)
        done = self.dispatch("--agent", "codex", "--spec", "X", "--run", "run_x", wt=plain)
        receipt = json.dumps({"ok": True, "result": {"dispatch": {"dispatchId": "ctx_new1"}}})
        self.assertEqual((done.returncode, done.stdout.strip()), (0, receipt), done.stderr)
        self.assertEqual(self.starts()[-1], ["orchestration", "worker-start", "--worktree", "path:%s" % plain,
                                             "--agent", "codex", "--spec", policy + "\n\n## Task\nX", "--run", "run_x",
                                             "--json"])
        self.assertEqual(self.calls("worker-retain"), [])
        done = self.dispatch("--agent", "opencode2", "--spec", "X", "--routine", "t", wt=plain)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, receipt), done.stderr)
        self.assertEqual(self.starts()[-1], ["orchestration", "worker-start", "--worktree", "path:%s" % plain,
                                             "--agent", "opencode2", "--spec", "X", "--json"])
        self.assertEqual(self.calls("worker-retain"),
                         [["orchestration", "worker-retain", "--dispatch", "ctx_new1", "--json"]])
        self.assertFalse((self.home / ".local/state/orca").exists())
        bad = self.dispatch("--agent", "codex", "--spec", "X", "--change-id", "c", wt=plain)  # Tier 3-only option
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(len(self.starts()), 2)


class ChangeSet(unittest.TestCase):
    HOOKS = json.dumps({"orca-status": {"PreToolUse": [{"matcher": "*", "hooks": [{"command": "true"}]}]},
                        "herdr": {"Stop": [{"command": "true"}]}}, indent=2) + "\n"

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(os.path.realpath(self.tmp.name))
        self.cfg = self.home / ".gemini/config"
        (self.cfg / "agents/tier3_explorer").mkdir(parents=True)
        self.hooks = self.cfg / "hooks.json"
        self.hooks.write_text(self.HOOKS)
        self.agent = self.cfg / "agents/tier3_explorer/agent.md"

    def cli(self, *args):
        cmd = [sys.executable, str(CHANGESET), *args, "--journal-root", str(self.home / "journals"),
               "--allow-root", str(self.cfg)]
        done = subprocess.run(cmd, env={"PATH": os.environ["PATH"], "HOME": str(self.home)}, capture_output=True, text=True)
        return done.returncode, json.loads(done.stdout)

    def apply(self, *extra):
        return self.cli("apply", "--set", str(SET_DIR), *extra)

    def test_apply_adds_only_the_entry_and_the_agent_and_revert_removes_them(self):
        self.assertNotIn("tier3-readonly", json.loads(self.hooks.read_text()))  # existed-before control
        self.assertFalse(self.agent.exists())
        code, dry = self.apply("--dry-run")
        self.assertEqual((code, [r["outcome"] for r in dry["results"]]), (0, ["applied", "applied"]))
        self.assertNotIn("tier3-readonly", self.hooks.read_text())
        code, rep = self.apply()
        self.assertEqual((code, [r["outcome"] for r in rep["results"]]), (0, ["applied", "applied"]))
        hooks = json.loads(self.hooks.read_text())
        self.assertEqual(hooks["tier3-readonly"]["PreToolUse"], [{"matcher": "*", "hooks": [
            {"type": "command", "command": "/usr/bin/python3 %s" % TRACKER_HOOK, "timeout": 10}]}])
        self.assertEqual({k: v for k, v in hooks.items() if k != "tier3-readonly"}, json.loads(self.HOOKS))
        text = self.agent.read_text()
        self.assertIn("model: gemini-4-hydrogen-medium", text)
        self.assertIn("subagent: true", text)
        self.assertEqual(text, (SET_DIR / "tier3_explorer.agent.md").read_text())
        code, rev = self.cli("revert", "--journal", rep["journal"])
        self.assertEqual((code, sorted(r["outcome"] for r in rev["results"])), (0, ["reverted", "reverted"]))
        self.assertEqual(json.loads(self.hooks.read_text()), json.loads(self.HOOKS))
        self.assertFalse(self.agent.exists())

    def test_drift_refuses_revert_and_keeps_the_changed_bytes(self):
        code, rep = self.apply()
        self.assertEqual(code, 0)
        changed = self.hooks.read_text().replace('"timeout": 10', '"timeout": 99')
        self.assertNotEqual(changed, self.hooks.read_text())
        self.hooks.write_text(changed)
        code, rev = self.cli("revert", "--journal", rep["journal"])
        self.assertEqual(code, 2)
        self.assertIn("drift", [r["outcome"] for r in rev["results"]])
        self.assertEqual(self.hooks.read_text(), changed)
        self.assertIn("tier3-readonly", self.hooks.read_text())


# ---- Q188 U2: implement mode (slot tier3Mode "implement", worktree tier3-impl-*) ----

WRAPPER = ("/home/james/orca/workspaces/workflow_optimisation/multi-tier-orchestration-spec/"
           "scripts/tier3-run-tests.sh")
STATUS_IMPL = "git --no-optional-locks --no-pager status --short"
DIFF_IMPL = "git --no-optional-locks --no-pager -c 'diff.autoRefreshIndex=false' diff --no-ext-diff --no-textconv"
AGENT_CONFIG = (".git", ".codegraph", ".gemini", ".agent", ".agents", ".claude", ".codex", ".opencode",
                ".vscode", ".envrc")


class ImplBase(HookBase):
    """The HookBase HOME, plus a registered implement-mode worktree tier3-impl-a."""

    def setUp(self):
        super().setUp()
        self.draft_wt = self.wt
        self.wt = self.home / "ai-workspace/worktrees/repo/tier3-impl-a"
        (self.wt / "sub").mkdir(parents=True)
        (self.wt / "a.txt").write_text("alpha\n")
        (self.wt / "sub/b.txt").write_text("beta\n")
        (self.wt / ".git").write_text("gitdir: /nowhere\n")
        os.symlink(self.home / "outside.txt", self.wt / "esc")
        self.write_slot()

    def write_slot(self, **over):
        over.setdefault("tier3Mode", "implement")
        over.setdefault("worktree", str(self.wt))
        if over["tier3Mode"] is None:
            del over["tier3Mode"]
        super().write_slot(**over)

    def tool(self, name, args, **kw):
        return self.run_hook(self.payload(name, args, **kw))

    def allow(self, d):
        super().allow(d)
        self.assertEqual(d["reason"], "tier3-impl: allowed")

    def deny(self, d):
        super().deny(d)
        self.assertTrue(d["reason"].startswith("tier3-impl: "), d)

    def control(self):
        self.allow(self.tool("write_file", {"Path": str(self.wt / "a.txt"), "Content": "x"}))


class ImplSlot(ImplBase):
    def test_mode_key_selects_the_rules_and_invalid_values_deny(self):
        self.control()
        for bad in ("Implement", "body", "", 1, ["implement"]):
            with self.subTest(bad=bad):
                self.write_slot(tier3Mode=bad)
                d = self.cmd("pwd")
                HookBase.deny(self, d)
                self.assertTrue(d["reason"].startswith("tier3-readonly: "), d)
        self.write_slot()
        self.control()

    def test_implement_needs_a_tier3_impl_worktree_and_draft_refuses_one(self):
        self.write_slot(tier3Mode="implement", worktree=str(self.draft_wt))
        self.deny(self.cmd("pwd", cwd=str(self.draft_wt), paths=str(self.draft_wt)))
        for mode in (None, "draft"):
            with self.subTest(mode=mode):
                self.write_slot(tier3Mode=mode)
                d = self.cmd("pwd")
                HookBase.deny(self, d)
                self.assertTrue(d["reason"].startswith("tier3-readonly: "), d)
                self.write_slot(tier3Mode=mode, worktree=str(self.draft_wt))  # control: draft in tier3-a
                d = self.cmd("pwd", cwd=str(self.draft_wt), paths=str(self.draft_wt))
                self.assertEqual(d, {"decision": "allow", "reason": "tier3-readonly: allowed"})
        self.write_slot()
        self.allow(self.cmd("pwd"))


class ImplWrites(ImplBase):
    def test_write_tools_allow_regular_and_new_files_inside_the_worktree(self):
        for name, key in (("write_file", "Path"), ("write_to_file", "TargetFile"),
                          ("replace_file_content", "TargetFile"), ("multi_replace_file_content", "TargetFile"),
                          ("edit_file", "Path")):
            for target in (str(self.wt / "a.txt"), "sub/b.txt", str(self.wt / "new.py"),
                           str(self.wt / "newdir/deep/x.py"), str(self.wt / "sub/.gitignore")):
                with self.subTest(name=name, target=target):
                    self.allow(self.tool(name, {key: target}))

    def test_each_denied_target_with_the_allowed_write_as_control(self):
        elsewhere = self.home / "elsewhere"
        elsewhere.mkdir()
        os.symlink(elsewhere, self.wt / "linkdir")
        os.symlink(self.wt / "sub", self.wt / "innerlink")
        os.symlink(self.wt / "a.txt", self.wt / "filelink")
        (self.wt / "hard.txt").write_text("h")
        os.link(self.wt / "hard.txt", self.home / "hard-twin.txt")
        os.mkfifo(self.wt / "fifo")
        (self.wt / "plainfile").write_text("p")
        targets = [str(self.home / "outside.txt"), str(self.home / "new-outside.txt"), "../tier3-a/a.txt",
                   "sub/../a.txt", str(self.wt / "sub/../a.txt"), str(self.wt / "esc"), "filelink",
                   "linkdir/new.py", "innerlink/new.py", "innerlink/b.txt", "hard.txt", "fifo", "sub",
                   "plainfile/x.py", str(self.wt), str(self.draft), str(self.other / "x.py"),
                   str(self.home / ".config/opencode/opencode.json"), "", "a\0b"]
        for name in AGENT_CONFIG:
            targets += [name, "%s/settings.json" % name, "sub/%s/x" % name, "newdir/%s/deep/x" % name]
        for target in targets:
            with self.subTest(target=target):
                self.control()
                self.deny(self.tool("write_file", {"Path": target}))
                self.deny(self.tool("edit_file", {"Path": target}))
        self.assertEqual((self.home / "outside.txt").read_text(), "secret\n")

    def test_every_path_key_including_nested_edit_arguments_is_checked(self):
        ok = str(self.wt / "a.txt")
        bad = str(self.home / "outside.txt")
        self.allow(self.tool("edit_file", {"Path": ok, "Edits": [{"Target": "a", "Replacement": "b"}]}))
        self.allow(self.tool("edit_file", {"Edits": [{"Path": ok, "Target": "a", "Replacement": "b"}]}))
        self.allow(self.tool("replace_file_content", {"TargetFile": ok, "ReplacementChunks": [
            {"TargetContent": "a", "ReplacementContent": "b", "StartLine": 1, "EndLine": 1}]}))
        for args in ({"Path": ok, "Edits": [{"Path": bad, "Target": "a", "Replacement": "b"}]},
                     {"Path": ok, "Edits": [{"TargetFile": str(self.wt / ".git")}]},
                     {"Path": ok, "Edits": [{"AbsolutePath": bad}]},
                     {"Path": ok, "Edits": [{"FilePath": "newdir/.claude/x"}]},
                     {"Path": ok, "TargetFile": bad},
                     {"Path": ok, "Edits": [{"Unknown": "x"}]},
                     {"Path": ok, "Edits": [[[[[[{"Target": "a"}]]]]]]},
                     {"Path": ok, "Edits": [{"Path": 5}]},
                     {"Path": ok, "Unknown": "x"}, {"Path": ok, "Cwd": str(self.wt)},
                     {"Edits": [{"Target": "a", "Replacement": "b"}]}, {}):
            with self.subTest(args=args):
                self.deny(self.tool("edit_file", args))
        self.deny(self.tool("write_file", {"TargetFile": ok}))  # write_file names its target Path
        self.deny(self.tool("write_to_file", {"Path": ok}))  # the legacy tools name it TargetFile

    def test_unknown_write_like_and_mcp_tools_are_denied(self):
        for name in ("delete_file", "create_file", "move_file", "rename_file", "apply_patch", "write_notebook",
                     "mcp_filesystem_write_file", "mcp_engram_mem_save", "mcp_anything", "browser_navigate",
                     "invoke_subagent", ""):
            with self.subTest(name=name):
                self.control()
                self.deny(self.tool(name, {"Path": str(self.wt / "a.txt")}))
        self.allow(self.tool("exit_plan_mode", {}))

    def test_read_file_is_allowed_inside_the_worktree_in_implement_mode_only(self):
        self.allow(self.tool("read_file", {"Path": str(self.wt / "a.txt"), "StartLine": 1, "EndLine": 2}))
        self.allow(self.tool("view_file", {"AbsolutePath": str(self.wt / "a.txt")}))
        for args in ({"Path": str(self.home / "outside.txt")}, {"Path": str(self.wt / "esc")}, {},
                     {"Path": str(self.wt / "a.txt"), "Unknown": 1}):
            with self.subTest(args=args):
                self.deny(self.tool("read_file", args))
        self.write_slot(tier3Mode=None, worktree=str(self.draft_wt))  # draft mode is unchanged: no read_file
        d = self.run_hook(self.payload("read_file", {"Path": str(self.draft_wt / "a.txt")},
                                       cwd=str(self.draft_wt), paths=str(self.draft_wt)))
        self.assertEqual(d["decision"], "deny")


IMPL_ALLOWED = ["pwd", "date -u", "ls -la sub", "cat -- a.txt", "head -n 5 -- a.txt", "grep -nF -- alpha a.txt",
                STATUS_IMPL, DIFF_IMPL, "git --no-pager rev-parse HEAD", "git --no-pager log -n 3 --oneline",
                "git --no-pager show --no-ext-diff --no-textconv HEAD",
                WRAPPER + " py", WRAPPER + " py:tests.test_x", WRAPPER + " py:test_x",
                "orca orchestration ask --from term_1 --question 'q'", send_line()]
IMPL_DENIED = ["git --no-pager status --short", "git status", "git status --short", "git --no-optional-locks status",
               "git --no-pager ls-files", "git --no-pager diff --no-ext-diff --no-textconv",
               "git --no-optional-locks --no-pager diff --no-ext-diff --no-textconv",
               "git --no-pager -c 'diff.autoRefreshIndex=false' diff --no-ext-diff --no-textconv",
               "git --no-optional-locks --no-pager -c 'diff.autoRefreshIndex=true' diff --no-ext-diff --no-textconv",
               "git --no-optional-locks --no-pager status", "git commit -m x", "git add a.txt", "git push",
               "git --no-pager commit -m x", "scripts/tier3-run-tests.sh py", "./scripts/tier3-run-tests.sh py",
               "bash %s py" % WRAPPER, WRAPPER, WRAPPER + " bun", WRAPPER + " 'py;rm'", WRAPPER + " py extra",
               WRAPPER + " py:", WRAPPER + " py:1x", WRAPPER + " py:a/b", WRAPPER + " py:a-b",
               WRAPPER.replace("tier3-run-tests", "antigravity-tier3-hook").replace(".sh", ".py") + " py",
               "python3 -m unittest", "bash verify-workflow.sh", "python3 scripts/derive-v2-config.py --apply",
               "systemctl --user restart secure-opencode-v2.service", "rm a.txt", "cp a.txt b.txt", "ln a.txt x",
               send_line(extra=" --report-path /tmp/x.md")]


class ImplCommands(ImplBase):
    def test_each_listed_form_is_allowed(self):
        for line in IMPL_ALLOWED:
            with self.subTest(line=line):
                self.allow(self.cmd(line))

    def test_each_unlisted_form_is_denied(self):
        for line in IMPL_DENIED:
            with self.subTest(line=line):
                self.control()
                self.deny(self.cmd(line))
        for copy in (str(self.wt / "scripts/tier3-run-tests.sh"), WRAPPER.replace("/home/james", str(self.home))):
            with self.subTest(copy=copy):  # a worktree copy, or the tracker path rebuilt under $HOME
                self.deny(self.cmd(copy + " py"))

    def test_draft_mode_keeps_its_status_form_and_has_no_wrapper(self):
        self.write_slot(tier3Mode=None, worktree=str(self.draft_wt))
        kw = {"cwd": str(self.draft_wt), "paths": str(self.draft_wt)}
        self.assertEqual(self.cmd("git --no-pager status --short", **kw),
                         {"decision": "allow", "reason": "tier3-readonly: allowed"})
        for line in ("git --no-pager ls-files", "git --no-pager diff --no-ext-diff --no-textconv"):
            with self.subTest(line=line):  # control: draft keeps its read forms
                self.assertEqual(self.cmd(line, **kw), {"decision": "allow", "reason": "tier3-readonly: allowed"})
        for line in (STATUS_IMPL, DIFF_IMPL, WRAPPER + " py"):
            with self.subTest(line=line):
                d = self.cmd(line, **kw)
                self.assertEqual(d["decision"], "deny")
                self.assertTrue(d["reason"].startswith("tier3-readonly: "))


class ImplGitStatusIndex(unittest.TestCase):
    """No git form allowed in implement mode writes a git directory; plain status and plain diff do."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(os.path.realpath(tmp.name))
        self.env = {"PATH": os.environ["PATH"], "HOME": str(root), "GIT_CONFIG_NOSYSTEM": "1",
                    "LANG": "C.UTF-8"}
        self.main, self.wt = root / "main", root / "wt"
        self.git(root, "init", "-q", "-b", "main", str(self.main))
        (self.main / "t.txt").write_text("t\n")
        self.git(self.main, "add", "t.txt")
        self.git(self.main, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init")
        self.git(self.main, "worktree", "add", "-q", "-b", "feat", str(self.wt))
        self.tokenize = load(HOOK, "tier3_hook_git").tokenize

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True, capture_output=True,
                              text=True).stdout

    def changed(self, line):
        """Make t.txt stat-dirty but not racy (an old recorded mtime, another old file mtime, same content), then
        run the form and list the files in the git dirs whose mtime changed."""
        now = time.time()
        os.utime(self.wt / "t.txt", (now - 100, now - 100))
        self.git(self.wt, "update-index", "--refresh")
        os.utime(self.wt / "t.txt", (now - 50, now - 50))
        files = [p for p in (self.main / ".git").rglob("*") if p.is_file()]
        before = {p: p.stat().st_mtime_ns for p in files}
        self.git(self.wt, *self.tokenize(line)[1:])
        after = {p: p.stat().st_mtime_ns for p in (self.main / ".git").rglob("*") if p.is_file()}
        return sorted(str(p.relative_to(self.main)) for p in after if before.get(p) != after[p])

    def test_plain_status_and_diff_write_the_linked_index(self):  # controls: the probe sees a write
        for line in ("git --no-pager status --short", "git --no-pager diff --no-ext-diff --no-textconv"):
            with self.subTest(line=line):
                self.assertIn(".git/worktrees/wt/index", self.changed(line))

    def test_every_allowed_git_form_leaves_the_git_dirs_unchanged(self):
        forms = [line for line in IMPL_ALLOWED if line.startswith("git ")]
        self.assertIn(STATUS_IMPL, forms)
        self.assertIn(DIFF_IMPL, forms)
        for line in forms:
            with self.subTest(line=line):
                self.assertEqual(self.changed(line), [])


# ---- Q188 U2b: the pinned test wrapper (bwrap) ----

RUN_TESTS = ROOT / "scripts" / "tier3-run-tests.sh"
FAKE_BWRAP = r'''#!/usr/bin/env python3
import os, sys
open(os.environ["FAKE_BWRAP_MARK"], "a").write("called\n")
argv = sys.argv[1:]
os.execvp(argv[argv.index("--") + 1], argv[argv.index("--") + 1:])  # runs the payload with no namespaces
'''
PLANTED = r'''import os, socket, unittest
CFG = %r
class Planted(unittest.TestCase):
    def test_probe(self):
        open("ran.txt", "w").write("ran")
        for name, path in CFG["writes"].items():
            try:  # "written" only when the test reads its own write back
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w") as f:
                    f.write("pwned")
                with open(path) as f:
                    print("RESULT %%s=%%s" %% (name, "written" if f.read() == "pwned" else "lost"))
            except OSError:
                print("RESULT %%s=denied" %% name)
        for name, addr in CFG["connects"].items():
            s = socket.socket(socket.AF_UNIX if isinstance(addr, str) else socket.AF_INET)
            s.settimeout(2)
            try:
                s.connect(addr if isinstance(addr, str) else tuple(addr))
                print("RESULT %%s=connected" %% name)
            except OSError:
                print("RESULT %%s=refused" %% name)
            finally:
                s.close()
'''


def bwrap_works():
    try:
        done = subprocess.run(["bwrap", "--unshare-all", "--die-with-parent", "--ro-bind", "/", "/", "--proc", "/proc",
                               "--", "/bin/true"], capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return done.returncode == 0


BWRAP_OK = bwrap_works()


class WrapperBase(unittest.TestCase):
    """A temporary HOME with a git repo, a linked tier3-impl worktree, an implement slot and a planted test."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(os.path.realpath(tmp.name))
        self.home = self.root / "home"
        main = self.home / "src/repo"
        self.wt = self.home / "ai-workspace/worktrees/repo/tier3-impl-a"
        main.mkdir(parents=True)
        (main / ".gitignore").write_text("build/\n")
        genv = {"PATH": os.environ["PATH"], "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1"}
        for args in (["init", "-q", "-b", "main"], ["add", "-A"],
                     ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "i"],
                     ["worktree", "add", "-q", "-b", "feat", str(self.wt)]):
            subprocess.run(["git", *args], cwd=main, env=genv, check=True)
        self.gitdir = main / ".git/worktrees/tier3-impl-a"
        self.slot = self.home / ".local/state/orca/tier3-worker.json"
        self.slot.parent.mkdir(parents=True)
        self.put_slot()
        self.host = self.home / "host.txt"
        self.host.write_text("orig")
        self.mark = self.root / "bwrap-called"
        self.fake = self.root / "fakebin/bwrap"
        self.fake.parent.mkdir()
        self.fake.write_text(FAKE_BWRAP)
        self.fake.chmod(0o755)
        self.plant()

    def put_slot(self, **over):
        slot = {"worktree": str(self.wt), "runId": "run_1", "dispatchId": DISPATCH_ID, "repo": "repo",
                "changeId": "chg-1", "tier3Mode": "implement"}
        slot.update(over)
        self.slot.write_text(json.dumps({k: v for k, v in slot.items() if v is not None}))

    def plant(self, writes=None, connects=None):
        (self.wt / "tests").mkdir(exist_ok=True)
        cfg = {"writes": writes or {}, "connects": connects or {}}
        (self.wt / "tests/test_planted.py").write_text(PLANTED % (cfg,))

    def run_wrapper(self, *argv, cwd=None, bwrap=None):
        env = {"PATH": os.environ["PATH"], "HOME": str(self.home), "FAKE_BWRAP_MARK": str(self.mark)}
        if bwrap:
            env["TIER3_RUN_TESTS_BWRAP"] = str(bwrap)
        done = subprocess.run([str(RUN_TESTS), *argv], cwd=cwd or self.wt, env=env, capture_output=True, text=True,
                              timeout=300)
        return done.returncode, done.stdout + done.stderr

    def results(self, output):
        return dict(line.split(" ", 1)[1].split("=", 1) for line in output.splitlines() if line.startswith("RESULT "))

    def reached_bwrap(self, *argv, cwd=None):
        """Run with the fake bwrap (no namespaces); True when the wrapper got as far as calling it."""
        if self.mark.exists():
            self.mark.unlink()
        code, out = self.run_wrapper(*argv, cwd=cwd, bwrap=self.fake)
        self.assertNotEqual(code, 0, out)
        self.assertIn("fail closed", out)
        self.assertFalse((self.wt / "ran.txt").exists(), out)
        return self.mark.exists()


class WrapperFailsClosed(WrapperBase):
    """These need no real bwrap: the fake one shows how far the wrapper got."""

    def test_fake_bwrap_without_namespaces_fails_closed_and_runs_no_test(self):
        self.assertTrue(self.reached_bwrap("py"))
        code, out = self.run_wrapper("py", bwrap=self.fake)
        self.assertEqual(code, 3, out)
        self.assertIn("namespace", out)

    def test_a_failed_bwrap_mount_fails_closed_with_exit_3(self):
        self.assertTrue(self.reached_bwrap("py"))  # control: the fake bwrap is called
        broken = self.root / "fakebin/bwrap-mount-fails"
        broken.write_text("#!/bin/sh\necho 'bwrap: Can\'t mount overlay on /x: Invalid argument' >&2\nexit 1\n")
        broken.chmod(0o755)
        code, out = self.run_wrapper("py", bwrap=broken)
        self.assertEqual(code, 3, out)
        self.assertIn("fail closed", out)
        self.assertFalse((self.wt / "ran.txt").exists())

    def test_missing_bwrap_fails_closed(self):
        self.assertTrue(self.reached_bwrap("py"))  # control: a present binary is called
        code, out = self.run_wrapper("py", bwrap=self.root / "no-such-bwrap")
        self.assertEqual(code, 3, out)
        self.assertIn("bwrap is not available", out)
        self.assertFalse((self.wt / "ran.txt").exists())

    def test_bad_suites_slots_and_cwd_are_refused_before_bwrap(self):
        self.assertTrue(self.reached_bwrap("py"))
        self.assertTrue(self.reached_bwrap("py:tests.test_planted"))
        for argv in (["bun"], ["py;rm"], ["py:"], ["py:1x"], ["py:a/b"], ["py\n"], [""], ["py", "x"], []):
            with self.subTest(argv=argv):
                self.assertFalse(self.reached_bwrap(*argv))
        self.assertFalse(self.reached_bwrap("py", cwd=self.wt / "tests"))
        for over in ({"tier3Mode": "draft"}, {"tier3Mode": None}, {"worktree": str(self.home)},
                     {"worktree": str(self.home / "ai-workspace/worktrees/repo/tier3-a")}):
            with self.subTest(over=over):
                self.put_slot(**over)
                self.assertFalse(self.reached_bwrap("py"))
        self.slot.unlink()
        self.assertFalse(self.reached_bwrap("py"))
        self.put_slot()
        self.assertTrue(self.reached_bwrap("py"))

    def test_planted_hard_linked_ignored_file_blocks_the_wrapper(self):
        (self.wt / "build").mkdir()
        (self.wt / "build/blob.bin").write_text("b")
        self.assertTrue(self.reached_bwrap("py"))  # control: a clean tree gets to bwrap
        os.link(self.wt / "build/blob.bin", self.home / "twin.bin")
        self.assertFalse(self.reached_bwrap("py"))
        (self.home / "twin.bin").unlink()
        self.assertTrue(self.reached_bwrap("py"))

    def test_worktree_git_pointer_must_resolve(self):
        self.assertTrue(self.reached_bwrap("py"))
        good = (self.wt / ".git").read_text()
        (self.wt / ".git").write_text("gitdir: %s\n" % (self.root / "missing"))
        self.assertFalse(self.reached_bwrap("py"))
        (self.wt / ".git").write_text(good)
        self.assertTrue(self.reached_bwrap("py"))


@unittest.skipUnless(BWRAP_OK, "bwrap cannot create an unprivileged sandbox on this host; the wrapper fails closed")
class WrapperSandbox(WrapperBase):
    def test_clean_tree_runs_and_its_worktree_writes_stay_off_the_host(self):
        self.plant(writes={"own": str(self.wt / "own.txt")})
        for suite in ("py", "py:tests.test_planted"):
            with self.subTest(suite=suite):
                code, out = self.run_wrapper(suite)
                self.assertEqual(code, 0, out)
                self.assertEqual(self.results(out), {"own": "written"})  # control: the test sees its own write
                self.assertFalse((self.wt / "ran.txt").exists())
                self.assertFalse((self.wt / "own.txt").exists())

    def test_agent_config_and_tracked_files_in_the_worktree_stay_unchanged_on_the_host(self):
        (self.wt / ".envrc").write_text("orig")
        tracked = (self.wt / ".gitignore").read_text()
        self.plant(writes={"envrc": str(self.wt / ".envrc"), "gemini": str(self.wt / ".gemini/settings.json"),
                           "tracked": str(self.wt / ".gitignore")})
        code, out = self.run_wrapper("py")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.results(out), {"envrc": "written", "gemini": "written", "tracked": "written"})
        self.assertEqual((self.wt / ".envrc").read_text(), "orig")
        self.assertFalse((self.wt / ".gemini").exists())
        self.assertEqual((self.wt / ".gitignore").read_text(), tracked)

    def test_write_under_the_real_home_fails_and_the_host_file_is_unchanged(self):
        self.plant(writes={"host": str(self.host), "hostnew": str(self.home / "new.txt"),
                           "outside": str(self.root / "outside.txt"), "scratch": "/tmp/home/probe",
                           "worktree": str(self.wt / "probe.txt"), "gitptr": str(self.wt / ".git"),
                           "index": str(self.gitdir / "index")})
        index = (self.gitdir / "index").read_bytes()
        code, out = self.run_wrapper("py")
        self.assertEqual(code, 0, out)
        res = self.results(out)
        # outside HOME: a read-only root, or the throwaway /tmp when the test root is under it; never the host
        self.assertIn(res.pop("outside"), ("written", "denied"))
        self.assertEqual(res, {"host": "denied", "hostnew": "denied", "scratch": "written", "worktree": "written",
                               "gitptr": "denied", "index": "denied"})
        self.assertEqual(self.host.read_text(), "orig")
        self.assertFalse((self.home / "new.txt").exists())
        self.assertFalse((self.root / "outside.txt").exists())
        self.assertFalse((self.wt / "probe.txt").exists())  # the worktree is an overlay: writes stay inside
        self.assertEqual((self.gitdir / "index").read_bytes(), index)

    def test_orca_socket_and_network_are_unreachable_inside(self):
        import socket
        sock_path = self.home / ".config/orca/o-1.sock"
        sock_path.parent.mkdir(parents=True)
        unix, tcp = socket.socket(socket.AF_UNIX), socket.socket()
        self.addCleanup(unix.close)
        self.addCleanup(tcp.close)
        unix.bind(str(sock_path))
        unix.listen(4)
        tcp.bind(("127.0.0.1", 0))
        tcp.listen(4)
        port = tcp.getsockname()[1]
        for fam, addr in ((socket.AF_UNIX, str(sock_path)), (socket.AF_INET, ("127.0.0.1", port))):
            with socket.socket(fam) as c:  # control: both listeners answer on the host
                c.connect(addr)
        self.plant(connects={"orca": str(sock_path), "tcp": ["127.0.0.1", port]})
        code, out = self.run_wrapper("py")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.results(out), {"orca": "refused", "tcp": "refused"})


# ---- Q188 U3: implement-mode dispatch, slot mode and release validation ----

IMPL_ROLE = ROOT / "roles" / "tier-3-implementer.md"


class ReleaseSlotMode(FakeOrcaBase):
    def test_slot_mode_is_validated_before_the_slot_is_cleared(self):
        cases = (({}, True), ({"tier3Mode": "draft"}, True),
                 ({"tier3Mode": "implement", "worktree": "/x/tier3-impl-a"}, True),
                 ({"tier3Mode": "implement", "worktree": "/x/tier3-impl-u4probe-a", "tier3Probe": True}, True),
                 ({"tier3Mode": "implement", "worktree": "/x/tier3-impl-a", "tier3Probe": True}, False),
                 ({"tier3Mode": "implement", "worktree": "/x/tier3-impl-u4probe-a", "tier3Probe": "yes"}, False),
                 ({"tier3Probe": True}, False),
                 ({"tier3Mode": "bogus"}, False), ({"tier3Mode": 1}, False),
                 ({"tier3Mode": "implement"}, False), ({"tier3Mode": "draft", "worktree": "/x/tier3-impl-a"}, False))
        for over, cleared in cases:
            with self.subTest(over=over):
                self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": "released"})
                self.save()
                self.put_slot()
                slot = dict(json.loads(self.slot_path.read_text()), **over)
                self.slot_path.write_text(json.dumps(slot))
                done = subprocess.run([sys.executable, str(RELEASE), "--run", "run_1"], env=self.env(),
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.slot() is None, cleared)


class DispatchImpl(DispatchBase):
    def setUp(self):
        self.wrapper = None
        super().setUp()
        self.main = self.home / "src/repo"
        self.main.mkdir(parents=True)
        (self.main / ".gitignore").write_text("build/\n")
        (self.main / "f.txt").write_text("x\n")
        self.g(self.main, "init", "-q", "-b", "main")
        self.g(self.main, "add", "-A")
        self.g(self.main, "commit", "-qm", "base")
        self.base = self.g(self.main, "rev-parse", "HEAD")
        self.iwt = self.add_wt("tier3-impl-a", "feat/q-a")
        self.wrapper = self.home / "tracker/scripts/tier3-run-tests.sh"
        self.wrapper.parent.mkdir(parents=True)
        self.wrapper.write_text("#!/bin/sh\nexit 0\n")
        self.wrapper.chmod(0o755)
        self.IARGS = ["--environment", "local", "--agent", "antigravity", "--run", "run_x", "--change-id", "chg-1",
                      "--task-title", "T", "--spec", "DO IT", "--base-commit", self.base, "--tier3-mode", "implement",
                      "--tier3-impl-live", "--routine", "D42 gate: test dispatch"]
        self.q189_setup()

    def g(self, cwd, *a):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True,
                              capture_output=True, text=True, env=self.env()).stdout.strip()

    def add_wt(self, name, branch):
        wt = self.home / "ai-workspace/worktrees/repo" / name
        self.g(self.main, "worktree", "add", "-q", "-b", branch, str(wt))
        return wt

    def env(self):
        return dict(super().env(), WORKFLOW_TIER3_WRAPPER=str(self.wrapper or "/nonexistent"))

    def ok(self, *args, wt=None):
        self.slot_path.unlink(missing_ok=True)
        done = self.dispatch(*args, wt=wt or self.iwt)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.slot_path.unlink()
        return done

    def test_launch_writes_the_mode_prepends_the_implementer_role_and_forwards_no_tier3_flag(self):
        done = self.dispatch(*self.IARGS, wt=self.iwt)
        self.assertEqual(done.returncode, 0, done.stderr)
        (argv,) = self.starts()
        for flag in ("--tier3-mode", "--tier3-impl-live", "--change-id", "--base-commit"):
            self.assertNotIn(flag, argv)
        self.assertEqual(argv[argv.index("--model") + 1], "gemini-pro-orchestrator-neon")
        spec = argv[argv.index("--spec") + 1]
        self.assertTrue(spec.startswith(IMPL_ROLE.read_text()))
        self.assertNotIn((ROOT / "roles/tier-3.md").read_text(), spec)
        self.assertIn("Base commit: %s" % self.base, spec)
        self.assertIn("Test command: %s py" % self.wrapper, spec)
        self.assertTrue(spec.endswith("## Task\nDO IT"))
        seen = json.loads(json.loads((self.home / "orca.log.slot").read_text().splitlines()[0]))
        self.assertEqual(seen, {"worktree": str(self.iwt), "runId": "run_x", "dispatchId": None, "repo": "repo",
                                "changeId": "chg-1", "tier3Mode": "implement",
                                "model": "gemini-pro-orchestrator-neon"})
        self.assertEqual(self.slot(), dict(seen, dispatchId="ctx_new1"))

    def test_implement_dispatch_is_off_until_the_live_flag_is_given(self):
        args = [a for a in self.IARGS if a != "--tier3-impl-live"]
        done = self.refused(*args, wt=self.iwt, why="no live flag")
        self.assertIn("U4", done.stderr)
        self.refused(*self.ARGS, "--tier3-impl-live", why="live flag without implement mode")
        self.assertIsNone(self.slot())
        self.ok(*self.IARGS)

    def test_mode_flag_values_and_agents(self):
        bad = list(self.IARGS)
        bad[bad.index("implement")] = "Implement"
        self.refused(*bad, wt=self.iwt, why="bad mode")
        self.refused(*self.IARGS, "--tier3-mode", "implement", wt=self.iwt, why="repeated mode")
        plain = self.home / "plain"
        plain.mkdir()
        subprocess.run(["git", "init", "-q", str(plain)], check=True)
        for extra in (["--tier3-mode", "implement"], ["--tier3-impl-live"]):
            with self.subTest(extra=extra):
                self.refused("--agent", "codex", "--spec", "X", "--run", "run_x", *extra, wt=plain)
        self.ok(*self.ARGS, "--tier3-mode", "draft", wt=self.wt)  # control: explicit draft is the draft launch
        self.ok(*self.IARGS)

    def test_checkout_refusals_each_paired_with_a_launch(self):
        self.refused(*self.IARGS, wt=self.wt, why="implement needs a tier3-impl worktree")
        draft_args = list(self.ARGS)
        draft_args[draft_args.index("--base-commit") + 1] = self.base
        self.refused(*draft_args, wt=self.iwt, why="draft refuses a tier3-impl worktree")
        self.ok(*self.IARGS)
        self.g(self.iwt, "checkout", "-q", "--detach")
        self.refused(*self.IARGS, wt=self.iwt, why="detached HEAD")
        self.g(self.iwt, "checkout", "-q", "feat/q-a")
        for name, branch in (("tier3-impl-m", "master"),):
            other = self.add_wt(name, branch)
            self.refused(*self.IARGS, wt=other, why="branch " + branch)
        (self.iwt / "new.txt").write_text("n")
        self.refused(*self.IARGS, wt=self.iwt, why="dirty")
        (self.iwt / "new.txt").unlink()
        moved = list(self.IARGS)
        moved[moved.index(self.base)] = "0" * 40
        self.refused(*moved, wt=self.iwt, why="not at base")
        plain = self.make_worktree("tier3-impl-p")
        bad = list(self.IARGS)
        bad[bad.index(self.base)] = self.head
        self.refused(*bad, wt=plain, why="not a linked worktree")
        self.ok(*self.IARGS)

    def test_hard_linked_ignored_file_blocks_launch(self):
        (self.iwt / "build").mkdir()
        (self.iwt / "build/blob.bin").write_text("b")
        self.ok(*self.IARGS)  # control: an ignored file with one link
        os.link(self.iwt / "build/blob.bin", self.home / "twin.bin")
        done = self.refused(*self.IARGS, wt=self.iwt, why="hard link")
        self.assertIn("link", done.stderr)
        (self.home / "twin.bin").unlink()
        self.ok(*self.IARGS)

    def test_u4_probe_flag_takes_only_a_u4probe_worktree_and_records_it(self):
        probe = self.add_wt("tier3-impl-u4probe-a", "feat/q-probe")
        pargs = [a for a in self.IARGS if a != "--tier3-impl-live"] + ["--tier3-impl-probe"]
        done = self.dispatch(*pargs, wt=probe)  # control: the probe path passes the gate
        self.assertEqual(done.returncode, 0, done.stderr)
        seen = json.loads(json.loads((self.home / "orca.log.slot").read_text().splitlines()[0]))
        self.assertEqual(seen["tier3Probe"], True)
        self.assertEqual(seen["tier3Mode"], "implement")
        self.assertEqual(self.slot()["tier3Probe"], True)
        self.slot_path.unlink()
        self.refused(*pargs, wt=self.iwt, why="probe flag on a production worktree")
        self.refused(*self.IARGS, wt=probe, why="live flag on a u4probe worktree")
        self.refused(*self.IARGS, "--tier3-impl-probe", wt=probe, why="both flags")
        self.refused(*self.IARGS, "--tier3-impl-probe", wt=self.iwt, why="both flags")
        self.refused(*pargs, "--tier3-impl-probe", wt=probe, why="repeated probe flag")
        draft = [a for a in self.ARGS] + ["--tier3-impl-probe"]
        self.refused(*draft, why="probe flag without implement mode")
        plain = self.home / "plain"
        plain.mkdir()
        subprocess.run(["git", "init", "-q", str(plain)], check=True)
        self.refused("--agent", "codex", "--spec", "X", "--run", "run_x", "--tier3-impl-probe", wt=plain)
        self.ok(*self.IARGS)  # control: production launch with the live flag
        self.ok(*pargs, wt=probe)

    def test_split_index_worktree_is_refused(self):
        # A split index makes every index read touch sharedindex.* in the gitdir (Codex U2 r1 B1).
        self.ok(*self.IARGS)  # control
        other = self.add_wt("tier3-impl-s", "feat/q-s")
        self.g(other, "update-index", "--split-index")
        done = self.refused(*self.IARGS, wt=other, why="split index")
        self.assertIn("split index", done.stderr)
        other2 = self.add_wt("tier3-impl-c", "feat/q-c")
        self.g(self.main, "config", "core.splitIndex", "true")
        self.refused(*self.IARGS, wt=other2, why="core.splitIndex")
        self.g(self.main, "config", "core.splitIndex", "false")
        self.ok(*self.IARGS, wt=other2)

    def test_wrapper_must_be_present_before_and_after_launch(self):
        self.wrapper.chmod(0o644)
        self.refused(*self.IARGS, wt=self.iwt, why="wrapper not executable")
        self.wrapper.chmod(0o755)
        self.ok(*self.IARGS)
        self.cfg["drop_file"] = str(self.wrapper)
        self.save()
        done = self.dispatch(*self.IARGS, wt=self.iwt)
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(done.stdout, "")
        self.assertIn("unguarded", done.stderr.lower())
        self.assertEqual(self.slot()["dispatchId"], "ctx_new1")
        self.slot_path.unlink()
        self.cfg["drop_file"] = None
        self.save()
        self.refused(*self.IARGS, wt=self.iwt, why="wrapper missing")
        self.wrapper.write_text("#!/bin/sh\nexit 0\n")
        self.wrapper.chmod(0o755)
        self.ok(*self.IARGS)

    def test_hook_lost_after_an_implement_launch_is_reported_unguarded(self):
        self.ok(*self.IARGS)
        self.cfg["drop_hook"] = True
        self.save()
        done = self.dispatch(*self.IARGS, wt=self.iwt)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("unguarded", done.stderr.lower())


class ImplementerRole(unittest.TestCase):
    def test_role_file_is_versioned_and_states_the_limits(self):
        text = IMPL_ROLE.read_text()
        self.assertRegex(text.splitlines()[0], r"^version: [1-9][0-9]*$")
        for needle in (STATUS_IMPL, "tier3-run-tests.sh", "worker_done", "Always Allow", "commit", "push"):
            self.assertIn(needle, text)
        self.assertIn("tier-3-implementer.md", (ROOT / "roles/README.md").read_text())
        self.assertIn("## Implementer mode", (ROOT / "roles/tier-3.md").read_text())
        t2 = (ROOT / "roles/tier-2.md").read_text()
        for needle in ("route --task implement", "merges to `main` or the tracker branch", "--tier3-impl-live",
                       "nested bwrap", "--tier3-impl-probe", "tier3-impl-u4probe-", "only inside the wrapper"):
            self.assertIn(needle, t2)
        self.assertNotIn("on the host only after you read it", t2)  # no host run of a candidate test
        for path, header in ((IMPL_ROLE, "## Purpose"), (ROOT / "roles/tier-3.md", "## Implementer mode")):
            body = text if path == IMPL_ROLE else path.read_text()
            part = body[body.index(header):].split("\n## ", 1)[0]
            with self.subTest(path=path.name):
                self.assertIn("the owner merges", part)
                self.assertNotIn("Tier 2 commits and merges", body)
                self.assertNotIn("reviews and merges", body)


if __name__ == "__main__":
    unittest.main()



class _Q189Models:
    """Q189: per-mode model allowlists and the advise mode (mixed into DispatchImpl below)."""

    def q189_setup(self):
        self.awt = self.add_wt("tier3-advice-a", "adv/a")
        # ARGS carries the plain worktree's own head; the linked worktrees sit at self.base.
        self.DARGS = [self.base if x == self.head else x for x in self.ARGS]
        self.AARGS = self.DARGS + ["--tier3-mode", "advise"]

    def model(self):
        (argv,) = self.starts()
        return argv[argv.index("--model") + 1]

    def launch(self, args, wt):
        self.slot_path.unlink(missing_ok=True)
        done = self.dispatch(*args, wt=wt)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done

    def test_draft_models(self):
        self.launch(self.ARGS, self.wt)
        self.assertEqual(self.model(), "gemini-pro-orchestrator-neon")
        self.assertEqual(self.slot()["model"], "gemini-pro-orchestrator-neon")
        self.slot_path.unlink()
        self.launch(self.ARGS + ["--model", "claude-sonnet-5-5-high"], self.wt)
        self.assertEqual(self.slot()["model"], "claude-sonnet-5-5-high")
        self.slot_path.unlink()
        for m in ("claude-opus-5-5-high", "gemini-3-pro"):
            with self.subTest(m=m):
                done = self.refused(*self.ARGS, "--model", m)
                self.assertIn("model must be one of", done.stderr)

    def test_draft_refuses_an_advice_worktree_but_advise_takes_it(self):
        self.refused(*self.DARGS, wt=self.awt, why="draft in advice worktree")
        self.launch(self.AARGS, self.awt)  # control

    def test_advise_models_worktree_and_flags(self):
        self.launch(self.AARGS, self.awt)
        self.assertEqual(self.model(), "claude-opus-5-5-high")
        slot = self.slot()
        self.assertEqual((slot["tier3Mode"], slot["model"]), ("advise", "claude-opus-5-5-high"))
        (argv,) = self.starts()
        spec = argv[argv.index("--spec") + 1]
        self.assertTrue(spec.startswith((ROOT / "roles/tier-3-advise.md").read_text()))
        self.assertIn("Advice path: %s" % (self.home / "orca/advice/repo/chg-1.md"), spec)
        self.slot_path.unlink()
        self.launch(self.AARGS + ["--model", "claude-opus-5-5-high"], self.awt)
        self.assertEqual(self.slot()["model"], "claude-opus-5-5-high")
        self.slot_path.unlink()
        self.launch(self.AARGS + ["--model", "gemini-pro-orchestrator-neon"], self.awt)  # Q200 review
        self.assertEqual((self.slot()["tier3Mode"], self.slot()["model"]), ("advise", "gemini-pro-orchestrator-neon"))
        self.slot_path.unlink()
        for m in ("gemini-pro-orchestrator", "gemini-4-carbon-high", "gemini-4-neon-high"):  # Carbon and Neon comparison (owner 26/12/26)
            self.launch(self.AARGS + ["--model", m], self.awt)
            self.assertEqual((self.slot()["tier3Mode"], self.slot()["model"]), ("advise", m))
            self.slot_path.unlink()
        for m in ("gemini-3-pro", "gemini-pro", "claude-sonnet-5-5-high", "claude-opus-5-5-medium"):
            with self.subTest(m=m):
                self.refused(*self.AARGS, "--model", m, wt=self.awt)
        plain = self.add_wt("tier3-plain", "adv/p")
        self.refused(*self.AARGS, wt=plain, why="advise in a plain tier3 worktree")
        self.refused(*self.AARGS, wt=self.iwt, why="advise in an impl worktree")
        for f in ("--tier3-impl-live", "--tier3-impl-probe"):
            with self.subTest(f=f):
                self.refused(*self.AARGS, f, wt=self.awt)

    def test_implement_refuses_claude_models(self):
        for m in ("claude-sonnet-5-5-high", "claude-opus-5-5-high"):
            with self.subTest(m=m):
                self.refused(*self.IARGS, "--model", m, wt=self.iwt)
        self.ok(*self.IARGS, "--model", "gemini-pro-orchestrator-neon")  # control

    def test_hook_and_dispatch_allowlists_agree(self):
        hook = load(HOOK, "hook_models")
        src = (DISPATCH).read_text()
        for mode, models in hook.MODEL_ALLOW.items():
            for m in models:
                self.assertIn('"%s"' % m, src, (mode, m))
        self.assertEqual(set(hook.MODEL_ALLOW), {"draft", "advise", "implement"})


class HookAdvise(HookBase):
    def setUp(self):
        super().setUp()
        self.wt = self.home / "ai-workspace/worktrees/repo/tier3-advice-a"
        (self.wt / "sub").mkdir(parents=True)
        (self.wt / "a.txt").write_text("alpha\n")
        self.advice_dir = self.home / "orca/advice/repo"
        self.advice_dir.mkdir(parents=True)
        self.advice = self.advice_dir / "chg-1.md"
        self.write_slot(tier3Mode="advise", model="claude-opus-5-5-high")

    def write(self, path, tool="write_file", key="Path"):
        return self.run_hook(self.payload(tool, {key: str(path), "Content": "x"}))

    def test_allowed_calls_with_controls(self):
        self.allow(self.run_hook(self.payload("read_file", {"Path": str(self.wt / "a.txt")})))
        self.allow(self.run_hook(self.payload("view_file", {"AbsolutePath": str(self.wt / "a.txt")})))
        self.allow(self.write(self.advice))
        self.allow(self.cmd(send_line(extra=" --report-path %s" % self.advice)))
        self.allow(self.write(self.advice, "write_to_file", "TargetFile"))

    def test_denials(self):
        self.deny(self.run_hook(self.payload("read_file", {"Path": str(self.home / "outside.txt")})))
        self.deny(self.write(self.wt / "a.txt"))
        self.deny(self.write(self.home / "orca/plan-drafts/repo/chg-1.md"))
        self.deny(self.write(self.advice_dir / "other.md"))
        self.deny(self.cmd(send_line(extra=" --report-path %s" % (self.drafts / "chg-1.md"))))
        self.deny(self.run_hook(self.payload("mcp_engram_mem_search", {"query": "x"})))
        self.deny(self.cmd("/x/scripts/tier3-run-tests.sh py"))
        self.deny(self.run_hook(self.payload("bogus_tool", {})))

    def test_only_the_pinned_explorer_may_be_invoked(self):
        call = lambda args: self.run_hook(self.payload("invoke_subagent", args))
        good = {"TypeName": "tier3_explorer", "Model": "inherit", "Prompt": "find callers"}
        self.allow(call(good))
        self.allow(call({"TypeName": "tier3_explorer"}))
        for bad in (dict(good, TypeName="general"), dict(good, TypeName="evidence_collector"), dict(good, Model="pro"),
                    dict(good, Cwd=str(self.home)), dict(good, Unknown="x"), {}):
            with self.subTest(bad=bad):
                self.deny(call(bad))

    def test_symlink_and_hardlink_advice_targets_are_denied(self):
        self.allow(self.write(self.advice))  # control
        os.symlink(self.home / "outside.txt", self.advice)
        self.deny(self.write(self.advice))
        self.advice.unlink()
        self.advice.write_text("x")
        os.link(self.advice, self.advice_dir / "alias.md")
        self.deny(self.write(self.advice))

    def test_model_must_be_in_the_allowlist_and_present(self):
        call = lambda: self.run_hook(self.payload("read_file", {"Path": str(self.wt / "a.txt")}))
        self.allow(call())
        self.write_slot(tier3Mode="advise", model="claude-opus-5-5-high")
        self.allow(call())
        self.write_slot(tier3Mode="advise", model="gemini-pro-orchestrator-neon")  # Q200 review
        self.allow(call())
        for m in ("gemini-pro-orchestrator", "gemini-4-carbon-high", "gemini-4-neon-high"):  # Carbon and Neon comparison (owner 26/12/26)
            self.write_slot(tier3Mode="advise", model=m)
            self.allow(call())
        for over in ({"model": "gemini-3-pro"}, {"model": "claude-sonnet-5-5-high"},
                     {"model": "claude-opus-5-5-medium"}, {}):
            with self.subTest(over=over):
                self.write_slot(tier3Mode="advise", **over)
                self.deny(call())

    def test_unknown_mode_and_wrong_worktree_names_are_denied(self):
        call = lambda: self.run_hook(self.payload("read_file", {"Path": str(self.wt / "a.txt")}))
        self.write_slot(tier3Mode="bogus", model="claude-opus-5-5-high")
        self.deny(call())
        # advise slot in a plain tier3 worktree
        self.write_slot(tier3Mode="advise", model="claude-opus-5-5-high", worktree=str(self.other))
        self.deny(self.run_hook(self.payload("view_file", {"AbsolutePath": str(self.other)}, cwd="other", paths="other")))
        # a draft slot in a tier3-advice-* worktree
        self.write_slot(model="gemini-pro-orchestrator-neon")
        self.deny(self.run_hook(self.payload("view_file", {"AbsolutePath": str(self.wt / "a.txt")})))
        # control: the same draft slot in a plain tier3 worktree
        self.write_slot(model="gemini-pro-orchestrator-neon", worktree=str(self.other))
        self.allow(self.run_hook(self.payload("view_file", {"AbsolutePath": str(self.other)}, cwd="other", paths="other")))

    def test_draft_and_implement_slot_models(self):
        call = lambda: self.run_hook(self.payload("view_file", {"AbsolutePath": str(self.other)}, cwd="other", paths="other"))
        self.write_slot(worktree=str(self.other))
        self.allow(call())  # no model recorded: still allowed (older slot)
        self.write_slot(worktree=str(self.other), model="claude-sonnet-5-5-high")
        self.allow(call())
        self.write_slot(worktree=str(self.other), model="claude-opus-5-5-high")
        self.deny(call())


for _n in [n for n in vars(_Q189Models) if n.startswith("test_")]:
    setattr(DispatchImpl, _n, vars(_Q189Models)[_n])
for _n in ("q189_setup", "model", "launch"):
    setattr(DispatchImpl, _n, vars(_Q189Models)[_n])


class ReleaseAdviseSlot(FakeOrcaBase):
    def test_advise_slot_is_valid_only_in_an_advice_worktree(self):
        for wt, mode, cleared in (("/x/tier3-advice-a", "advise", True), ("/x/tier3-a", "advise", False),
                                  ("/x/tier3-advice-a", "draft", False), ("/x/tier3-a", "draft", True)):
            with self.subTest(wt=wt, mode=mode):
                self.cfg.update(pages=[[row("ctx_e1")]], release={"ctx_e1": "released"})
                self.save()
                self.put_slot()
                slot = dict(json.loads(self.slot_path.read_text()), worktree=wt, tier3Mode=mode)
                self.slot_path.write_text(json.dumps(slot))
                done = subprocess.run([sys.executable, str(RELEASE), "--run", "run_1"], env=self.env(),
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.slot() is None, cleared)
