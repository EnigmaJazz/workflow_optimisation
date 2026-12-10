"""verify/20-helpers.sh plugin load check after Q184 S2 U2.

The tracked plugins (astra-sol-upgrade.ts, systematic-routing-guard.ts, workflow-health-check.ts) must
export a callable `setup` and must not carry an own `server` property (Q184 S2 U2). The tracked probe
calls setup with a stub context, requires at least one hook registration (`agent.transform` counts),
requires cleanup to dispose every registered handle, writes its success marker to a separate file
only after that, and reports a missing setup as a fatal
shape failure under exit 6. V1 shapes remain valid only for untracked plugins.
"""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOOKS = '{ "experimental.chat.system.transform": async () => {} }'
V2_SETUP = 'async setup(ctx) { const reg = await ctx.session.hook("context", () => {}); return async () => { await reg.dispose() } }'
TRANSFORM_SETUP = 'async setup(ctx) { const reg = await ctx.agent.transform(() => {}); return async () => { await reg.dispose() } }'


def run_check(source, mode="factory", name="workflow-health-check.ts"):
    d = Path(tempfile.mkdtemp())
    try:
        (d / name).write_text(source, encoding="utf-8")
        env = {**os.environ, "WORKFLOW_VERIFY_PLUGIN_LOADS_ONLY": "1", "WORKFLOW_VERIFY_PLUGIN_LOAD_MODE": mode,
               "WORKFLOW_VERIFY_PLUGIN_LOAD_DIR": str(d)}
        out = subprocess.run(["bash", str(REPO / "verify-workflow.sh")], env=env, cwd=str(REPO), stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, timeout=120)
        if out.returncode:  # the load-only run is advisory, so any non-zero exit is a harness failure
            raise AssertionError(f"verify-workflow.sh exit {out.returncode}: {out.stdout}{out.stderr}")
        return out.stdout + out.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)


def run_fatal(source, mode="factory", name="workflow-health-check.ts"):
    """Drive the same helper with the fatal policy, the way section 6 calls it on a deployed tree."""
    d = Path(tempfile.mkdtemp())
    try:
        (d / name).write_text(source, encoding="utf-8")
        helper = (REPO / "verify/20-helpers.sh").read_text(encoding="utf-8")
        script = ("FAIL=0\nFAIL_MESSAGES=()\nSKIPPED_MESSAGES=()\nRECOVERY_ONLY=1\nC_RED=\nC_RESET=\n"
                  + helper
                  + f'\ncheck_plugin_loads "{d}" {mode} fatal\nprintf "FATAL=%s\\n" "$FAIL"\nexit "$FAIL"\n')
        out = subprocess.run(["bash", "-c", script], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        return out.returncode, out.stdout + out.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)


def passed(output):
    return "OK plugin" in output and "plugin load check failed" not in output


@unittest.skipUnless(shutil.which("bun"), "bun is required to execute plugins")
class LoadCheckShapes(unittest.TestCase):
    def test_v1_shapes_still_pass_for_an_untracked_plugin(self):
        self.assertTrue(passed(run_check(f"export default async () => ({HOOKS})", name="someone-elses-plugin.ts")))
        self.assertTrue(passed(run_check(f"export const SamplePlugin = async () => ({HOOKS})", name="someone-elses-plugin.ts")))

    def test_a_tracked_v2_only_plugin_passes_and_reports_its_setup_hook(self):
        rc, out = run_fatal(f'export default {{ id: "x", {V2_SETUP} }}')
        self.assertEqual(rc, 0, out)
        self.assertTrue(passed(out), out)
        self.assertIn("recognized hooks: session.hook:context", out)
        self.assertIn("dispose completed", out)

    def test_tracked_plugin_with_server_fails(self):
        rc, out = run_fatal(f'export default {{ id: "x", {V2_SETUP}, async server() {{ return {HOOKS} }} }}')
        self.assertEqual(rc, 1, out)
        self.assertIn("(exit 6)", out)
        self.assertIn("default export must not have own property server", out)
        self.assertIn("workflow-health-check.ts", out)
        self.assertNotIn("dispose completed", out)
        # A non-function value is still an own property, so it fails the same way.
        rc, out = run_fatal(f'export default {{ id: "x", {V2_SETUP}, server: undefined }}')
        self.assertEqual(rc, 1, out)
        self.assertIn("own property server", out)

    def test_tracked_v2_only_plugin_passes(self):
        # Positive control for the server rule: the same fixture without `server` passes.
        rc, out = run_fatal(f'export default {{ id: "x", {V2_SETUP} }}')
        self.assertEqual(rc, 0, out)
        self.assertTrue(passed(out), out)
        self.assertNotIn("own property server", out)

    def test_untracked_plugin_with_server_is_report_only(self):
        source = f'export default {{ id: "x", {V2_SETUP}, async server() {{ return {HOOKS} }} }}'
        rc, out = run_fatal(source, name="someone-elses-plugin.ts")
        self.assertEqual(rc, 0, out)
        self.assertIn("FATAL=0", out)
        self.assertNotIn("plugin load check failed", out)
        # Control: the same bytes under a tracked name are fatal, so the scope is the name only.
        rc, out = run_fatal(source)
        self.assertEqual(rc, 1, out)

    def test_agent_transform_counts_as_a_registered_hook(self):
        rc, out = run_fatal(f'export default {{ id: "x", {TRANSFORM_SETUP} }}')
        self.assertEqual(rc, 0, out)
        self.assertTrue(passed(out), out)
        self.assertIn("recognized hooks: agent.transform", out)

    def test_a_tracked_plugin_without_setup_is_a_fatal_shape_failure(self):
        rc, out = run_fatal(f'export default {{ id: "x", async server() {{ return {HOOKS} }} }}')
        self.assertEqual(rc, 1, out)
        self.assertIn("needs a callable setup", out)
        self.assertIn("(exit 6)", out)

    def test_tracked_failures_without_the_post_dispose_marker_are_fatal(self):
        for setup, why in (('async setup(ctx) { ctx.event.subscribe(); return async () => {} }', "(exit 5)"),
                           ('async setup(ctx) { await ctx.session.hook("c", () => {}); return async () => { throw new Error("d") } }', "dispose failed"),
                           ('async setup(ctx) { await ctx.session.hook("c", () => {}); return async () => { process.exit(0) } }', "(exit 7)")):
            rc, out = run_fatal(f'export default {{ id: "x", {setup} }}')
            self.assertEqual(rc, 1, out)
            self.assertIn(why, out)
            self.assertNotIn("dispose completed", out)

    def test_a_tracked_cleanup_that_leaves_a_handle_undisposed_is_fatal(self):
        rc, out = run_fatal('export default { id: "x", async setup(ctx) { await ctx.session.hook("c", () => {}); '
                            'await ctx.tool.hook("execute.before", () => {}); return async () => {} } }')
        self.assertEqual(rc, 1, out)
        self.assertIn("cleanup left registered handles undisposed: session.hook:c, tool.hook:execute.before", out)
        self.assertIn("(exit 5)", out)

    def test_a_tracked_setup_that_disposes_its_only_hook_is_fatal(self):
        rc, out = run_fatal('export default { id: "x", async setup(ctx) { const reg = await ctx.session.hook("c", () => {}); '
                            'await reg.dispose(); return async () => {} } }')
        self.assertEqual(rc, 1, out)
        self.assertIn("setup registered no recognized hook", out)
        self.assertIn("(exit 5)", out)
        self.assertNotIn("dispose completed", out)

    def test_shutdown_output_after_dispose_does_not_fail_a_tracked_plugin(self):
        rc, out = run_fatal('export default { id: "x", async setup(ctx) { const reg = await ctx.session.hook("c", () => {}); '
                            'return async () => { await reg.dispose(); process.on("exit", () => console.log("plugin x: shut down")) } } }')
        self.assertEqual(rc, 0, out)
        self.assertTrue(passed(out), out)
        self.assertIn("plugin x: shut down", out)

    def test_object_without_id_fails(self):
        out = run_check(f'export default {{ {V2_SETUP} }}')
        self.assertFalse(passed(out))
        self.assertIn("needs a string id", out)

    def test_setup_that_registers_no_hook_fails(self):
        out = run_check('export default { id: "x", async setup() { return async () => {} } }')
        self.assertFalse(passed(out))
        self.assertIn("registered no recognized hook", out)

    def test_extra_function_export_next_to_a_dual_default_fails(self):
        out = run_check(f'export default {{ id: "x", {V2_SETUP} }}\nexport function helper() {{}}')
        self.assertFalse(passed(out))
        self.assertIn("unexpected function-valued plugin exports", out)

    def test_dual_default_plus_a_named_factory_fails_because_v1_would_load_both(self):
        out = run_check(f'export default {{ id: "x", {V2_SETUP} }}\nexport const SamplePlugin = async () => ({HOOKS})')
        self.assertFalse(passed(out))
        self.assertIn("must not be combined with named Plugin factory exports", out)

    def test_untracked_plugin_with_a_bad_shape_is_report_only(self):
        rc, out = run_fatal('export default { id: "x" }', name="someone-elses-plugin.ts")
        self.assertEqual(rc, 0, out)
        self.assertIn("PLUGIN_LOAD_REPORT_ONLY", out)


if __name__ == "__main__":
    unittest.main()
