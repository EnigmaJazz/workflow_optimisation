# Q90-D1 U0 evidence (2026-11-22)

Owner authorized (verbatim "Yes", twice): U0 probe on a throwaway V2 root; then a one-off,
credential-free `--standalone` private server outside nono for `debug agents` only.

## Method

- Tier 2 on host. `scripts/derive-v2-config.py --out <scratch>/base` (throwaway); prompt taken from it.
- Runtime: real V2 binary `~/.local/share/opencode-v2/prefix/node_modules/.bin/opencode2` (2.2.5),
  `env -i PATH=/usr/bin:/bin HOME=<scratch>/<variant>/home`, `OPENCODE_DISABLE_{AUTOUPDATE,MODELS_FETCH,
  FREE_MODELS,CLAUDE_CODE,FILEWATCHER,PROJECT_CONFIG}=1`, `debug agents --standalone`. `debug paths`
  confirmed every path under the scratch HOME. Without the disables the private server hangs at
  startup (no output in 90 s). No leftover processes.
- Minimal config per variant: only `agent.gentle-orchestrator` (prompt, mode, description, model);
  no plugins loaded. Resolved prompt read from the dump field `system`.
- The master's sandbox could not run this (HOME=/nonexistent, binaries ENOENT): msg_d4fcf8b8ef21.

## Results (item 1: include behaviour)

| Variant | Resolved length | sha256 (16) | Equals assembler |
|---|---|---|---|
| assembler output | 67,524 | 13c73b091846ca57 | — |
| inline (today) | 67,524 | 13c73b091846ca57 | yes |
| `{file:}` include | 67,523 | 613fa03dbf72c51a | no: equals assembler minus its final `\n` |
| include, one byte altered | 67,523 | d5f44a2a08a97610 | no (mismatch detected) |
| include target missing | 0 | e3b0c44298fc1c14 (empty) | no; exit 0, NO stderr |

Findings binding on U1a/U1b:
1. V2 resolves `{file:}` for this agent; bytes are exact except V2 trims trailing whitespace
   (`asm.rstrip() == resolved`). U1b must either pin the include-resolved sha (one-byte change,
   no behaviour change) or compare `resolved == assembler.rstrip()`. A5 equality is amended to that.
2. A missing target silently yields an EMPTY prompt with exit 0 and no warning: fail-open
   confirmed at runtime. A4 resolver refusal and the deployed verifier check that the resolved
   prompt is non-empty and matches the pinned sha are REQUIRED, not optional.
3. A one-byte alteration is caught only by sha comparison; nothing in the runtime notices it.

## Results (item 2: review budget) — from the master, msg_d4fcf8b8ef21

Inline form: one rule edit ≈ 135 KB raw diff in one file, 2.94× the 46,080-byte per-file cap.
Multi-line `assembled.md`: ≈ 941–1,076 bytes per 3-line rule. Per-file bytes binds only for the
inline form. (Measured serialized input, not `review assess`.)

## V1

Owner (2026-11-22): V1 retired for the orchestrator prompt; V2-only. No V1 mirror branch.

## Verdict

U0 PASS with findings 1–3 carried into U1a/U1b. Proceed to U1a.
