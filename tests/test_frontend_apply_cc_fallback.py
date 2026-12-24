"""frontend-apply runs on hy4-flash (Hy4.1 Flash on OpenCode Go), which the proxy serves on Go only. When Go quota runs out,
its first fallback must be the @worker alias, which the proxy sends to Command Code first
(owner, 04/12/26)."""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FALLBACK = json.loads((ROOT / "global-config" / "rate-limit-fallback.json").read_text())
CONFIG = json.loads((ROOT / "global-config" / "opencode.json").read_text())
WORKER = ("opencode-go", "deepseek-v4.1-flash@worker")


def first(chain):
    return (chain[0]["providerID"], chain[0]["modelID"])


class FrontendApplyCommandCodeFallback(unittest.TestCase):
    def test_frontend_apply_is_on_go_only_hy4_flash(self):
        self.assertEqual(CONFIG["agent"]["frontend-apply"]["model"], "opencode-go/hy4-flash")

    def test_first_fallback_is_the_command_code_worker_alias(self):
        self.assertEqual(first(FALLBACK["agentFallbackModels"]["frontend-apply"]), WORKER)

    def test_agent_is_not_excluded_from_fallback(self):
        self.assertNotIn("frontend-apply", FALLBACK.get("excludeAgents", []))
        self.assertNotIn("frontend-apply", FALLBACK.get("noFallbackAgents", []))

    def test_positive_control_the_model_chain_uses_the_same_alias(self):
        self.assertEqual(first(FALLBACK["fallbackModels"]["opencode-go/hy4-flash"]), WORKER)


if __name__ == "__main__":
    unittest.main()
