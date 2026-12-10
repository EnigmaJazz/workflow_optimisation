"""Q182: the staged supported-variant table covers every live seat.

The verifier carries ``supportedVariantFailure`` between the
``// supported-variant-validator:begin`` and ``:end`` markers. These tests
execute that production block against every agent in
``global-config/opencode.json`` that names a model, using the seat's variant.
An empty-string variant means "no variant" and is passed as absent.

Run: python3 -m unittest discover -s tests -p test_q182_supported_variant_live_seats.py -v
"""

import json, shutil, subprocess, unittest
from pathlib import Path
try:
    from tests.verifier_source import verifier_text
except ImportError:  # run as a script from tests/
    from verifier_source import verifier_text

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / "global-config" / "opencode.json"
BEGIN = "// supported-variant-validator:begin"
END = "// supported-variant-validator:end"
UNCLASSIFIED = "SUPPORTED_VARIANT_MODEL_UNCLASSIFIED"


def extract_block(text=None):
    text = verifier_text() if text is None else text
    start, end = text.find(BEGIN), text.find(END)
    return None if start < 0 or end < 0 or end < start else text[start:end + len(END)]


def run_validator(entries, block=None):
    """Execute the extracted production block; return one result per entry (None = accepted)."""
    block = extract_block() if block is None else block
    if block is None:
        raise AssertionError("supported-variant-validator block not found in the verifier")
    runtime = shutil.which("bun") or shutil.which("node")
    if not runtime:
        raise AssertionError("Bun or Node is required to execute the extracted block")
    program = (block + "\nconst input=JSON.parse(require('fs').readFileSync(0,'utf8'))"
               + "\nprocess.stdout.write(JSON.stringify(input.map((entry)=>{"
               + "const has=Object.prototype.hasOwnProperty.call(entry,'variant');"
               + "return has?supportedVariantFailure(entry.model,entry.variant):supportedVariantFailure(entry.model)})))")
    proc = subprocess.run([runtime, "-e", program], input=json.dumps(entries),
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise AssertionError(f"extracted validator failed to run: {proc.stderr or proc.stdout}")
    return json.loads(proc.stdout)


def live_seats():
    """One {seat, model[, variant]} entry per agent that names a model."""
    agents = json.loads(CONFIG.read_text(encoding="utf-8"))["agent"]
    entries = []
    for name, agent in agents.items():
        model = agent.get("model")
        if isinstance(model, dict):
            model = f"{model.get('providerID')}/{model.get('modelID')}"
        if not isinstance(model, str) or not model:
            continue
        entry = {"seat": name, "model": model}
        if isinstance(agent.get("variant"), str) and agent["variant"]:
            entry["variant"] = agent["variant"]
        entries.append(entry)
    return entries


class LiveSeats(unittest.TestCase):
    def test_every_live_seat_is_classified(self):
        entries = live_seats()
        self.assertGreater(len(entries), 20, "the live config parse produced too few seats")
        failures = [(e["seat"], r) for e, r in zip(entries, run_validator(entries)) if r is not None]
        self.assertEqual(failures, [])

    def test_the_retired_deepseek_pro_entry_is_gone(self):
        self.assertNotIn('"opencode-go/deepseek-v4-pro"', extract_block())

    def test_unknown_model_with_a_variant_is_unclassified(self):
        result = run_validator([{"model": "synthetic/never-listed", "variant": "high"}])[0]
        self.assertTrue(result.startswith(UNCLASSIFIED), result)


if __name__ == "__main__":
    unittest.main()
