#!/usr/bin/env python3
"""Derive the OpenCode V2 config root from global-config/ (queue Q46).

  derive-v2-config.py --source global-config --sandbox-repo ~/agent-sandbox-integration --out DIR
  derive-v2-config.py --source global-config --sandbox-repo ... --target ~/.local/share/opencode-v2/config/opencode [--apply]

global-config/ stays the single source of truth. The V2 root differs only where V2 requires it:
  * `plugin` becomes `plugins`; registry pins stay EXACT (`name@x.y.z`). OpenCode 2.5.1 refreshes every `~`/`^`/`@latest`
    spec by itself, outside the guarded timer, so a range would bypass it; only the maintenance sessions move a pin. The
    rate-limit fork becomes a DIRECTORY entry (V2 does not load a single-file path) pointing at a copy under
    <root>/vendor/; the auto-update fork and V1-only packages are dropped and reported; anything else needs a decision.
  * tui.json is not carried over (V2 reads cli.json; tui.jsonc is never migrated).
Permissions are NOT rewritten: the V1 policy denies the sandbox and host tools globally and grants them per agent, and the
V2 fragment (global allow/ask) would weaken that. Instead the V2 rule "a tool with no rule is silently allowed" is checked:
every tool of the sandbox tool table needs an explicit rule, and an agent that allows an approval tool is reported.

--out writes a staging tree. --target compares against a live V2 root and, with --apply, copies it in: a differing file gets
a timestamped .bak first and nothing is deleted. --out/--target may not overlap a V1 config root or the reviewer root,
in either direction and symlinks included; a main run still accepts its own derived root. Without --apply it only reports.

Publication model (one preflight, then publish). A run first derives the WHOLE content into staging - never into a
destination - and only then publishes. `publish()` builds one plan across every destination tree of that run (the primary
root, the computed Systematic HOME, and the legacy --out subtree): each destination and each of its `<name>.bak-<stamp>`
backup paths is validated there for protected-root overlap, symlinks anywhere on the path, non-file destinations and
hardlinked inodes, and the whole plan shares ONE stamp. Every destination and every planned backup must be claimed by
exactly ONE plan of the run: a repeated destination, or a destination that is another plan's backup, is refused there too
(a `--target` ending in `home` makes the computed Systematic HOME destination a path inside the primary tree), and the
frozen plan - never the publish step - names each backup. A refusal anywhere in that plan is raised before the first byte
is published in any tree, so a later overlay-or-backup refusal can never leave an earlier tree updated. Each file is then
staged inside its own destination parent (`os.replace` needs the same filesystem, so there is no shared temp dir across
trees) and installed by one atomic replace that preserves the replaced file's mode; each directory this run creates takes
its staging counterpart's mode once every file is in place, installed through a descriptor bound to the inode recorded at
its `mkdir` (a directory swapped at the same path is refused, never chmod'd) - a directory that already existed is NEVER
chmod'd, in either tree (the round-7 `copytree`-fidelity rule is superseded: a deliberately restricted destination must not
be loosened) - and a fresh reviewer file is written 0600.

Residual risk (B3c; stated, not closed). A root this run CREATES takes its identity from a lookup AFTER `mkdir`, and a
work directory's identity is likewise taken after its `mkdir`, so neither created directory's provenance can be proven;
the pin can only prove that the path still names the inode that was recorded. The rename and cleanup compare-and-swap
windows remain on POSIX: the checks narrow them, they do not close them. Rename ordering is guaranteed against process
interruption only - there is no directory `fsync`, so power loss can lose or reorder a rename - and a crash that leaves
a mismatched pair (a new sidecar with a config it does not describe, or the reverse) is a REFUSAL on the next run, never
a recovery. A same-UID process mutating HOME or the runtime is outside derive and needs owner-controlled quiescent
publication; derive does not attest the launcher or runtime discovery. The safe refusal for an unreadable directory is
kept and is never weakened by a path `chmod`.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HOME = Path.home()
V1_ROOTS = (HOME / ".config" / "opencode", HOME / ".opencode")
DEFAULT_ROOT = HOME / ".local" / "share" / "opencode-v2" / "config" / "opencode"
NAME = r"(?:@[A-Za-z0-9][\w.-]*/)?[A-Za-z0-9][\w.-]*"
EXACT = re.compile(rf"^(?P<name>{NAME})@(?P<version>\d+\.\d+\.\d+)$")
FORK_NAME = "opencode-rate-limit-fallback-mapped"
# Fallback copy sources, defaulted to today's values so a run without the flags behaves as before. NEITHER is --root-path,
# which is where the V2 root will LIVE (Q184 S0a). GENTLE_AI_SKILLS_DIR is the root whose skills/ dir gentle-ai owns; the fork
# source holds the fork's real bytes, which the spec URI only has to name.
GENTLE_AI_SKILLS_DIR = V1_ROOTS[0]
RATE_LIMIT_FORK_SOURCE = HOME / ".local" / "share" / "opencode-v2" / "plugin-sources" / FORK_NAME
COPY_FILES = ("cli.json", "AGENTS.md", "systematic.jsonc", "rate-limit-fallback.json")
COPY_DIRS = ("prompts", "skills", "plugins", "mcp")
# gentle-ai owns these under the V1 root; the repo intentionally does not carry their bytes.
GENTLE_AI_SKILLS = ("work-unit-commits", "chained-pr")
# Environment a local MCP server needs under V2: its own credential and log paths, never the V1 data directory.
# `{data}` is the V2 data root (<opencode-v2>/data).
MCP_ENV = {
    "vision-bridge": {
        "VISION_BRIDGE_LEG_LOG": "{data}/vision-bridge/leg.log",
    }
}
FORK_IGNORE = shutil.ignore_patterns(".git", ".gitignore", ".atl", "node_modules", "odd", "tests", "CLAUDE.md", "tsconfig.json", "bunfig.toml", "bun.lock", "*.bak*", ".backup*")


class DeriveError(Exception):
    pass


# V2 carries the SAME exact pin as the shared source; there is no override table. OpenCode 2.5.1 applies updates by itself to
# every `~`/`^`/`@latest` spec, outside the guarded timer, so the pins are exact everywhere and only the maintenance sessions
# move them. AFT 0.66.0 was checked under nono with a copy of the V2 profile on 2026-11-18; 0.63.5 remains the rollback
# (docs/upgrades/opencode-v2-operations.md).

# Reviewer projection (Q178): a separate config root carrying ONLY the six provider-materialized review identities.
# The path the reviewer service is expected to read; the runtime honours either the tilde or the absolute form, unverified (R5).
REVIEWER_ROOT = HOME / ".local" / "share" / "opencode-v2-reviewer"
REVIEWER_TARGET = REVIEWER_ROOT / "config" / "opencode"
# Entries the SANDBOX INSTALLER writes into the reviewer config dir (Q190). The derive never writes, deletes or changes
# them; it only recognises them, and only when every property holds (see `_installer_entry_offences`).
REVIEWER_RECORDS_NAME = "derive-records"  # beside config/, under the reviewer root: the record and every backup live here
REVIEWER_ANCHOR_NAME = ".q178-projection-anchor"
REVIEWER_ANCHOR_BYTES = b"q178-reviewer-projection/v1\n"
REVIEWER_MANIFEST_PATH = REVIEWER_ROOT / "control" / "q178-reviewer-manifest-v1.json"  # tests patch this attribute
REVIEWER_INSTALLED_PLUGINS = ("reviewer-server-isolation.ts", "lib/reviewer-isolation-policy.ts")
REVIEWER_IDENTITIES = (
    "asi-review-risk",
    "asi-review-resilience",
    "asi-review-readability",
    "asi-review-reliability",
    "asi-review-refuter",
    "asi-review-validator",
)
# Built-in agents the reviewer projection must neutralize (owner brief, unit B2a, Q178 S2w: exactly these seven).
# AUTHORITY: the owner brief, NOT a machine enumeration - no in-repo roster proves the set complete, so completeness is
# UNPROVEN and this is an owner-declared pin. Fail-closed: a canonical agent outside REVIEWER_IDENTITIES | REVIEWER_BUILTINS
# is DROPPED with a derivation note (the sandbox installer accepts exactly the 13 rows), an unneutralized built-in
# refuses, and an eighth runtime built-in is not covered by any row (no "*" row: the sandbox refuses it; R3 text).
# Providers whose credentials are system-wide, not carried in the canonical provider map (owner decision 10/12/26).
# A reviewer identity may name one of these without a canonical provider object; nothing is copied for it. One fixed
# constant: any other provider missing from the canonical map still refuses.
REVIEWER_SYSTEM_CREDENTIAL_PROVIDERS = ("google",)
REVIEWER_BUILTINS = ("build", "general", "explore", "plan", "compaction", "title", "summary")
# Deny the reviewer root itself and its secrets tree in both forms the runtime may resolve (R5).
REVIEWER_DENY_PATTERNS = tuple(dict.fromkeys(
    pattern
    for base in ("~/.local/share/opencode-v2-reviewer", str(REVIEWER_ROOT))
    for pattern in (f"{base}/**", f"{base}/secrets/**")
))
# The ONE canonical inventory of file-access tools (S2w). Main mode gives every tool here the secret-file denies (grep
# excepted, see SECRET_DENY_KEYS), and reviewer mode denies every one of them; tests pin the tuple and check both
# against it, so a tool added here without a deny fails them. `read` keeps its own rule shape and its own pass.
FILE_ACCESS_TOOLS = (
    "read",
    "grep",
    "glob",
    "list",
    "aft_zoom",
    "aft_outline",
    "ast_grep_search",
    "codegraph_codegraph_explore",
    "external_directory",
)
# Tool keys whose rule shape is a path map, so a reviewer-root path can be denied last. `grep` is handled separately:
# the static checker mandates a global `deny` string and the orchestrator `allow` (R1, verify/checkers/v2-runtime-config.py:38-43).
REVIEWER_DENY_KEYS = tuple(tool for tool in FILE_ACCESS_TOOLS if tool != "read")
# Tools that take the global secret-file denies in main mode besides `read`. `grep` is deliberately LEFT OUT: the static
# checker requires it to stay a plain global `deny` string and the orchestrator a plain `allow`, so a path map would fail
# the check. That content-read channel stays open to the orchestrator (known risk R1) and is not path-scoped.
SECRET_DENY_KEYS = tuple(tool for tool in REVIEWER_DENY_KEYS if tool != "grep")
# Credential-named fields (normalized: lowercase, `_`/`-` stripped) that may only hold an `{env:...}`/`{file:...}` reference.
CREDENTIAL_FIELDS = {"apikey", "token", "secret", "password", "authorization", "credentials"}
REVIEWER_DISCOVERY = ("plugins", "mcp", "prompts", "skills")
# The ownership record published BESIDE `opencode.json` in the reviewer projection, in the SAME atomic publish plan: the
# sha256 of the exact config bytes. It is NOT a config source: V2 discovers opencode.json/opencode.jsonc, `.opencode`,
# `.claude`, `.agents` and AGENTS.md (docs/opencode-v2-discovery.md:47), and this name matches none of them - it is
# dot-prefixed (hidden on POSIX) and carries a non-JSON `.sha256` suffix, so a `.json`/`.jsonc` lookup cannot match it.
# Reviewer mode only: main mode and its legacy --out publish no sidecar (the live V2 config root gains no file).
REVIEWER_SIDECAR_NAME = ".reviewer-config.sha256"
# The only backup names a previous write leaves beside a reviewer config: `sync` AND `publish` copy a replaced destination
# to <name>.bak-<stamp>, so the sidecar's own backup carries the same fully-anchored stamp. Any other name is a refused stray.
REVIEWER_BACKUP_NAME = re.compile(r"^(?:%s|%s)\.bak-\d{8}T\d{6}\.\d+$"
                                  % (re.escape("opencode.json"), re.escape(REVIEWER_SIDECAR_NAME)))
# A run's own work dir is `.derive-v2-<16 hex>` (see `_commit_group`). A leftover one is NEVER allowlisted: its name, mode
# and emptiness do not prove ownership, so discovery still refuses it; only the refusal text names it as manual cleanup.
DERIVE_WORK_DIR = re.compile(r"^\.derive-v2-[0-9a-f]{16}$")
# Agent fields a reviewer identity may carry into the projection. Anything else in the canonical entry is dropped and counted,
# so a canonical field V2 would honour cannot reach the reviewer root unreviewed.
REVIEWER_AGENT_FIELDS = ("description", "model", "variant", "prompt", "tools", "permission", "mode")
# Flags that would enable an identity in the reviewer root even with every tool denied.
REVIEWER_ENABLE_FLAGS = ("disable", "disabled", "enabled")
# Unique marker for an absent agent `variant`. A literal string would collide with a canonical identity that really carries
# that variant, so absence is a sentinel and only the diagnostic renders "<missing>" through _render_variant().
_MISSING = object()


def _linked_ancestor(path):
    """-> the first symlink encountered on `path` itself or any EXISTING parent, or None.

    `lstat` is used throughout: `resolve()` would follow the link, and `exists()` reads a dangling link as absent, so a
    write through either would land where the link points. A link anywhere on the path is therefore reported by name
    before any content sniff or write."""
    current = Path(path)
    parts = [current, *current.parents]
    for candidate in parts:
        try:
            if stat.S_ISLNK(candidate.lstat().st_mode):
                return candidate
        except (FileNotFoundError, NotADirectoryError):
            continue  # absent ancestor: nothing to follow (the OS stops at the first missing component)
        except OSError as err:  # unverifiable is not "no link": fail closed rather than write through an unchecked path
            raise DeriveError(f"cannot check {candidate} for a symlink ({err.strerror or err}); nothing was published")
    return None


def _unsafe_destination_reason(path):
    """-> why writing to `path` is not provably a plain file write at that exact location, or None.

    A symlink on the path (self or any existing parent) would redirect the write; a destination that exists and is not a
    regular file (directory, device, fifo, socket) is not a file write; and `st_nlink > 1` means the inode is shared, so an
    in-place write would also mutate a hardlinked alias elsewhere."""
    linked = _linked_ancestor(path)
    if linked is not None:
        return (f"refusing to write through a symlink at {linked} "
                "(the projection owns real files at real paths)")
    destination = Path(path)
    try:
        info = destination.lstat()
    except FileNotFoundError:
        return None
    except OSError as err:
        return f"cannot stat the destination {destination}: {err}"
    if not stat.S_ISREG(info.st_mode):
        return f"refusing to write to {destination}: it exists and is not a regular file"
    if info.st_nlink > 1:
        return (f"refusing to write to {destination}: the file is hardlinked "
                f"({info.st_nlink} links), so a write would also mutate another path")
    return None


def refuse_unsafe_destination(path):
    """Raise unless writing to `path` is provably a plain file write at that exact location (see _unsafe_destination_reason)."""
    reason = _unsafe_destination_reason(path)
    if reason is not None:
        raise DeriveError(reason)


def _unsafe_root_reason(staging):
    """-> why the staging/out ROOT is not a real directory (or absent), or None. A link or a non-directory is refused."""
    linked = _linked_ancestor(staging)
    if linked is not None:
        return f"refusing to stage into {staging}: {linked} is a symlink (the projection owns real directories)"
    root = Path(staging)
    try:
        info = root.lstat()
    except FileNotFoundError:
        return None
    except OSError as err:
        return f"cannot stat the staging root {root}: {err}"
    if not stat.S_ISDIR(info.st_mode):
        return f"refusing to stage into {root}: it exists and is not a directory"
    return None


def _refuse_unsafe_root(staging):
    """Raise unless the staging/out ROOT is a real directory or absent (see _unsafe_root_reason)."""
    reason = _unsafe_root_reason(staging)
    if reason is not None:
        raise DeriveError(reason)


def derive_plugins(plugins, fork_dir=None, fork_ref=None):
    """-> (V2 plugin list, notes). `fork_dir` is where the fork copy is checked for `exports`; `fork_ref` is the final path."""
    out, notes = [], []
    for spec in plugins:
        if "opencode-plugin-auto-update" in spec:
            notes.append(f"dropped {spec}: auto-update is retired on V2 (guarded updates use scripts/v2-plugin-autoupdate.py)")
        elif re.match(r"^opencode-usage-total@", spec):
            notes.append(f"dropped {spec}: V1-only (peer @opencode-ai/plugin <2); retired on V2 (owner decision 2026-10-29)")
        elif spec.startswith("file://") and spec.endswith(f"/{FORK_NAME}/index.ts"):
            if fork_dir is None:
                fork_dir = Path(spec[len("file://"):-len("/index.ts")])
            package = Path(fork_dir) / "package.json"
            if not package.is_file() or "exports" not in json.loads(package.read_text()):
                raise DeriveError(f"the rate-limit fork at {fork_dir} must declare `exports` in package.json to load on V2")
            out.append(f"file://{fork_ref or fork_dir}")
        else:
            m = EXACT.match(spec)
            if not m:
                raise DeriveError(f"plugin entry needs a decision (not an exact registry pin, the fork or a known drop): {spec}")
            out.append(f"{m.group('name')}@{m.group('version')}")
    return out, notes


def scan_tools(sandbox_repo):
    """The sandbox tool table: {tool: asks for approval in code}."""
    tools = {}
    paths = sorted((Path(sandbox_repo) / "opencode/plugins/lib").glob("tool-specs-*.ts"))
    if not paths:  # no table means no check of any sandbox tool
        raise DeriveError(f"no sandbox tools found: {sandbox_repo} has no opencode/plugins/lib/tool-specs-*.ts; check --sandbox-repo")
    for path in paths:
        parts = re.split(r"\n  ([a-z_]+): defineTool\(\{", path.read_text(encoding="utf-8"))
        for i in range(1, len(parts), 2):
            tools[parts[i]] = bool(re.search(r"ask\(", parts[i + 1]))
    return tools


# (agent, approval tool) pairs the owner decided should be allowed outright even though V2 will not prompt for them:
# the acknowledgement of an approved review (Q135, 2026-11-10) and the five review captures (2026-11-17).
# host_review_start is NOT here: the owner reversed that allow on 2026-11-22 (Q173 S3 requires "ask" for every agent
# that can call it). Any other allow of an approval tool is reported, and the verifier fails on it.
INTENDED_APPROVAL_ALLOWS = {("gentle-orchestrator", tool) for tool in (
    "host_review_acknowledge_approved", "host_review_capture_result", "host_review_capture_refuter",
    "host_review_capture_validation", "host_review_capture_correction_plan", "host_review_capture_unachievable")}


def check_rules(config, tools, intended=None):
    """Raise if a tool has no explicit rule; return warnings for agents that allow an approval tool."""
    intended = INTENDED_APPROVAL_ALLOWS if intended is None else intended
    permission = config.get("permission") or {}
    missing = sorted(t for t in tools if t not in permission)
    if missing:
        raise DeriveError("tools without an explicit permission rule (V2 would allow them silently): " + ", ".join(missing))
    warnings = []
    for name, agent in (config.get("agent") or {}).items():
        rules = agent.get("permission") or {}
        for tool, asks in tools.items():
            if not asks:
                continue
            # V2 takes the last matching rule: the global rules come first, then the agent's own rules.
            effect = [value for key, value in (*permission.items(), *rules.items()) if fnmatch.fnmatchcase(tool, key)][-1]
            if isinstance(effect, dict):
                effect = effect.get("*")
            if effect not in ("ask", "deny") and (name, tool) not in intended:
                warnings.append(f"agent {name}: approval tool {tool} is '{effect}', so V2 will not prompt for it")
    return warnings


def check_v1_paths(config):
    v1 = str(HOME / ".config" / "opencode")
    warnings = []
    for name, server in (config.get("mcp") or {}).items():
        command = server.get("command") or []
        if any(isinstance(part, str) and part.startswith(v1) for part in command):
            warnings.append(f"mcp {name}: command uses a path under {v1}, which the V2 nono profile does not grant")
    return warnings


def carry_gentle_ai_skills(source_dir, gentle_ai_skills_dir, staging, names=GENTLE_AI_SKILLS, target_root=None):
    """-> notes, carrying each required skill from the first place that has it.

    Materialize symlinks because preserved V1 links can dangle under the V2 profile,
    and the verifier removes only its known Systematic symlinks.

    Fallback order, first hit wins: the repo (the source of truth), then the gentle-ai-owned dir, then - only when deriving
    against a live V2 root - that root itself. The V2 root is a place a skill already lives, never a place to invent one from,
    and it is the LAST resort so a skill the repo or gentle-ai owns is never shadowed by an older staged copy.
    """
    source_dir, gentle_ai_skills_dir, staging = Path(source_dir), Path(gentle_ai_skills_dir), Path(staging)
    notes = []
    for name in names:
        repo_skill = source_dir / "skills" / name / "SKILL.md"
        gentle_skill = gentle_ai_skills_dir / "skills" / name
        target_skill = Path(target_root) / "skills" / name if target_root is not None else None
        if repo_skill.is_file():  # the repo is the source of truth: its bytes win and nothing is noted
            continue
        if (gentle_skill / "SKILL.md").is_file():
            copy, note = gentle_skill, (
                f"skill {name}: copied from the live V1 root ({gentle_ai_skills_dir}); gentle-ai owns it and the repo does not carry it"
            )
        elif target_skill is not None and (target_skill / "SKILL.md").is_file():
            # Materializing a V1-directed link would stage V1 bytes under a "kept from the V2 root" note: drift the repo cannot see.
            for link in [target_skill, *sorted(target_skill.rglob("*"))]:
                if link.is_symlink():
                    resolved = link.resolve()
                    if any(resolved.is_relative_to(Path(root).resolve()) for root in V1_ROOTS):
                        raise DeriveError(
                            f"skill {name}: symlink {link} in existing V2 root {target_root} resolves to {resolved}; "
                            "refusing to copy V1 bytes into V2; put the skill under global-config/skills"
                        )
            copy, note = target_skill, (
                f"kept skill {name} from the existing V2 root {target_root}; not in the gentle-ai skills dir, not vendored"
            )
        else:
            tried = [str(repo_skill), str(gentle_skill / "SKILL.md")]
            if target_skill is not None:
                tried.append(str(target_skill / "SKILL.md"))
            listed = "both " + " and ".join(tried) if len(tried) == 2 else ", ".join(tried[:-1]) + f" and {tried[-1]}"
            raise DeriveError(
                f"required skill {name} is missing from {listed}; "
                "install gentle-ai, or add the skill under global-config/skills"
            )
        shutil.copytree(
            copy,
            staging / "skills" / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.bak*"),
            symlinks=False,
            dirs_exist_ok=True,
        )
        notes.append(note)
    return notes


def resolve_file_refs(config_text, source_dir, staging):
    """Every `{file:./x}` in the config must resolve inside global-config/, so it lands inside the V2 root. There is no
    fallback copy source any more (Q184 S0a): a reference the repo does not carry is an error, not something to take from
    another root - a copy from a live tree is drift the repo cannot see."""
    notes = []
    for ref in sorted(set(re.findall(r"\{file:(\./[^}]+)\}", config_text))):
        rel = Path(ref)
        if ".." in rel.parts:
            raise DeriveError(f"file reference escapes the config root: {ref}")
        if (Path(source_dir) / rel).is_file():
            # V2 gives an empty prompt with no warning for an unusable include (Q90-D1).
            if not (Path(source_dir) / rel).read_bytes().strip():
                raise DeriveError(f"file reference {ref} is empty in {source_dir}")
            continue
        raise DeriveError(f"file reference {ref} does not resolve in {source_dir}; add it to global-config/ to keep it in the repo")
    return notes


def rewrite_mcp(config, source_dir, root_path, env_by_server):
    """Local MCP commands under the V1 root that the repo holds move into the V2 root, with V2-owned environment."""
    v1 = str(HOME / ".config" / "opencode")
    root = Path(root_path)
    data = root.parents[1] / "data"
    notes = []
    for name, server in (config.get("mcp") or {}).items():
        command = server.get("command") or []
        changed = False
        for index, part in enumerate(command):
            if isinstance(part, str) and part.startswith(v1 + "/"):
                rel = part[len(v1) + 1:]
                if (Path(source_dir) / rel).is_file():
                    command[index] = str(root / rel)
                    changed = True
        if changed:
            env = {k: v.format(data=data) for k, v in (env_by_server.get(name) or {}).items()}
            if env:
                server["environment"] = {**(server.get("environment") or {}), **env}
            notes.append(f"mcp {name}: command moved into the V2 root" + (" with V2-owned environment (" + ", ".join(env) + ")" if env else ""))
    return notes


def expose_mcp_directly(config):
    """V2 hides an MCP server's tools behind its single `execute` (Code Mode) tool unless the server sets `codemode: false`.
    The V1 agent prompts and permission rules name the tools directly (codegraph_codegraph_explore, github_ro_*), so keep them
    direct; an explicit `codemode` in the source is the owner's choice and stays."""
    exposed = []
    for name, server in (config.get("mcp") or {}).items():
        if "codemode" not in server:
            server["codemode"] = False
            exposed.append(name)
    return [f"mcp {', '.join(exposed)}: codemode=false so the tools stay directly callable (V2 default routes them through `execute`)"] if exposed else []


# Plugin-owned agents whose sandbox access must match a reviewed agent. On V2 the Systematic category rules come AFTER an agent
# overlay in the rule list and V2 takes the last match, so the overlay's `sandbox_*` allows lose to the category denies. A
# permission block in opencode.json is applied last, so mirror the reference agent's sandbox/host rules there (V2 only).
ACCESS_MIRRORS = {
    "systematic-implementer": "gentle-ai-worker",
    "bug-reproduction-validator": "gentle-ai-worker",
    "pr-comment-resolver": "gentle-ai-worker",
    "design-iterator": "gentle-ai-worker",
}
MIRRORED_PREFIXES = ("sandbox_", "host_")
# Guarded writers an access mirror must deny on V2; one constant, not a second list.
GUARDED_WRITERS = ("gentle-ai-worker", "frontend-apply", "frontend-apply-local")


def mirror_agent_access(config, mirrors=None):
    notes = []
    agents = config.setdefault("agent", {})
    for target, reference in (ACCESS_MIRRORS if mirrors is None else mirrors).items():
        ref = agents.get(reference)
        if ref is None:
            notes.append(f"agent {target}: access mirror skipped, reference agent {reference} is not in the source config")
            continue
        entry = agents.setdefault(target, {})
        copied = []
        for field in ("permission", "tools"):
            rules = {k: v for k, v in (ref.get(field) or {}).items() if k.startswith(MIRRORED_PREFIXES)}
            if rules:
                entry[field] = {**(entry.get(field) or {}), **rules}
                copied.append(f"{len(rules)} {field}")
        permission = entry.setdefault("permission", {})
        if "task" not in permission:
            task = {}
            permission["task"] = task
        else:
            task = permission["task"]
            if isinstance(task, str):
                # A scalar rule still applies to every target; widen it before the
                # guarded writer denies are appended last.
                task = {"*": task}
                permission["task"] = task
            elif not isinstance(task, dict):
                notes.append(f"agent {target}: scalar task {task!r} is neither a string nor a map; replaced with a '*' deny in the access mirror")
                task = {"*": "deny"}
                permission["task"] = task
        for writer in GUARDED_WRITERS:
            previous = task.get(writer)
            if previous is not None and previous != "deny":
                notes.append(f"agent {target}: task rule {writer}={previous} replaced with deny in the access mirror")
            if writer in task:
                del task[writer]
            task[writer] = "deny"  # re-add last so an earlier wildcard cannot re-open it
        # Every configured agent must deny the stage-review task target. V2 uses the last matching task rule, so re-add
        # it after any wildcard and after the guarded writer rules.
        task.pop("stage-review", None)
        task["stage-review"] = "deny"
        notes.append(f"agent {target}: sandbox/host access mirrored from {reference} ({', '.join(copied)}) so the V2 category denies do not win")
    return notes


V2_DEAD_MODEL_FLAGS = ("temperature", "reasoning", "attachment")


def apply_v2_grep_policy(config, orchestrator="gentle-orchestrator"):
    """Native grep is allowed for the orchestrator alone; everyone else uses the sandbox tools.
    V1 expresses that as a global `grep: ask` with `deny` on each agent, because an agent rule beats the global one. V2 uses the
    last matching rule and puts plugin-owned agents (the Systematic ones, which have no entry here) under the global rule only, so
    a global allow would expose native grep to them. On V2 the global rule is therefore `deny` and the orchestrator carries the allow."""
    permission = config.get("permission")
    if not isinstance(permission, dict) or permission.get("grep") != "ask":
        return []
    agent = (config.get("agent") or {}).get(orchestrator)
    # Refuse rather than leave the global ask: on V2 that would hand native grep to every plugin-owned agent, and a note nobody reads
    # is not a safeguard.
    if not isinstance(agent, dict):
        raise DeriveError(f"native grep policy: there is no {orchestrator} agent to carry the allow, and the global rule would expose grep to plugin-owned agents")
    agent_permission = agent.get("permission")
    if agent_permission is None:
        agent_permission = agent["permission"] = {}
    if not isinstance(agent_permission, dict):
        raise DeriveError(f"native grep policy: {orchestrator}.permission is not an object, so it cannot carry the allow")
    grep = agent_permission.get("grep")
    if "deny" in (grep.values() if isinstance(grep, dict) else (grep,)):  # the allow below would remove it
        raise DeriveError(f"native grep policy: the source denies grep for {orchestrator}, but the global rule is ask; "
                          "set the global rule to deny to remove native grep on V2")
    permission["grep"] = "deny"
    agent_permission["grep"] = "allow"
    return [f"native grep: global policy deny and {orchestrator} allow on V2 (V2 uses the last matching rule, so a global allow would expose it to plugin-owned agents)"]


def apply_v2_secret_read_policy(config):
    """Secret files (.env, keys, cloud and git credentials, auth.json) stay unreadable for every agent.
    The global `permission.read` map allows everything and then denies those paths, but 16 agents carry `read: "allow"`, and V2 uses
    the last matching rule, so their allow came after the denies and won (an orchestrator could read `.env`). Each such agent gets
    a map made of a wildcard allow followed by the global denies, and an agent-level read map has the global denies re-appended after
    its own entries. (Only the denies matter: the global map's allows are subsumed by the wildcard.)"""
    glob = (config.get("permission") or {}).get("read")
    if not isinstance(glob, dict):
        return []
    denies = {pattern: "deny" for pattern, effect in glob.items() if effect == "deny"}
    if not denies:
        return []
    fixed = []
    other_tools = _deny_other_file_tools(config, denies)
    for name, agent in (config.get("agent") or {}).items():
        permission = agent.get("permission") if isinstance(agent, dict) else None
        if not isinstance(permission, dict) or "read" not in permission:
            continue
        current = permission["read"]
        if current == "allow":
            current = {"*": "allow"}
        elif current == "deny" or not isinstance(current, dict):
            continue
        updated = {pattern: effect for pattern, effect in current.items() if pattern not in denies}
        updated.update(denies)  # last, so a wildcard allow in the same map cannot override them
        if list(updated.items()) != list(permission["read"].items() if isinstance(permission["read"], dict) else ()):  # ordered: V2 is last-match
            permission["read"] = updated
            fixed.append(_render_path([name]))
    notes = [f"secret-file read denies re-applied after the agent-level read rule for {len(fixed)} agent(s): {', '.join(sorted(fixed))}"] if fixed else []
    if other_tools:
        notes.append(f"secret-file denies applied last on {len(other_tools)} other file-tool rule(s): {', '.join(sorted(other_tools))}; "
                     "grep stays a plain checker-mandated rule (R1)")
    return notes


def _deny_other_file_tools(config, denies):
    """Give every SECRET_DENY_KEYS tool the same secret-file `denies` as `read`, globally and in each agent override.

    Same shape rules as the reviewer-root pass: the denies go last (V2 uses the last matching rule), a scalar effect is
    widened to a wildcard map first, an outright `deny` is left alone, and a key with no global rule gets the denies ONLY
    (never an invented wildcard allow). An agent with no rule of its own for a tool inherits the global map. -> the
    `scope.tool` names that changed, so a second run reports nothing."""
    changed = []
    # The top-level map is told apart STRUCTURALLY (a flag, not a name), so an agent literally named "global" is an ordinary
    # agent. Its label is unquoted; every agent label is a quoted `_render_path` repr, so the two can never render alike.
    scopes = [(True, None, config["permission"])] + [(False, name, agent["permission"]) for name, agent in (config.get("agent") or {}).items()
                                                      if isinstance(agent, dict) and isinstance(agent.get("permission"), dict)]
    for top_level, name, rules in scopes:
        for key in SECRET_DENY_KEYS:
            if key not in rules and not top_level:
                continue
            updated = dict(denies) if key not in rules else _deny_last(rules[key], denies) if rules[key] != "deny" else None
            old = rules.get(key)
            # Ordered comparison: dict equality ignores order, and V2 uses the last matching rule, so an order-only
            # difference (an allow after the deny) is a real change that must be rewritten.
            if updated is not None and (not isinstance(old, dict) or list(updated.items()) != list(old.items())):
                rules[key] = updated
                changed.append(f"<top-level>.{key}" if top_level else _render_path([name, key]))
    return changed


def _deny_last(rule, denies):
    """Return `rule` with the reviewer denies appended last.

    V2 applies the last matching rule, so a bare scalar effect ("allow", "ask") is widened to a wildcard map first:
    appended after a scalar, a deny entry would be ignored, and dropping the scalar instead would silently flip an
    `ask` to whatever the next rule says. -> None when there is no rule to widen (the caller keeps the key alone)."""
    if isinstance(rule, str):
        rule = {"*": rule}
    elif not isinstance(rule, dict):
        return None
    updated = {key: effect for key, effect in rule.items() if key not in denies}
    updated.update(denies)  # last, so an agent-level allow cannot override them (V2 last matching rule)
    return updated


def apply_v2_reviewer_read_denies(config):
    """Deny the reviewer config root for the main agents on read and on every path-taking tool key.
    An agent-level `read: allow` (16 agents) or a global `glob`/`aft_*` allow would otherwise let a main agent read the
    reviewer root. Every rule ends with the denies; `grep` is left to apply_v2_grep_policy because the checker mandates a
    global `deny` string and the orchestrator `allow`, which keeps that content-read channel OPEN as R1.

    A key with NO global rule gets the denies ONLY. It must never be synthesized as `{"*": "allow", ...denies}`: that
    invented a wildcard allow the canonical config never expressed, so the derived root granted a capability opencode.json
    does not. A rule that IS present keeps its meaning (a scalar is widened to `{"*": effect}` by `_deny_last`)."""
    permission = config.get("permission")
    if not isinstance(permission, dict):
        return []
    denies = {pattern: "deny" for pattern in REVIEWER_DENY_PATTERNS}
    if "read" in permission and permission["read"] != "deny":
        updated = _deny_last(permission["read"], denies)
        if updated is not None:
            permission["read"] = updated
    for key in REVIEWER_DENY_KEYS:
        if key == "grep" or permission.get(key) == "deny":
            continue
        if key in permission:  # a real rule: keep it, deny last
            updated = _deny_last(permission[key], denies)
            if updated is not None:
                permission[key] = updated
        else:  # nothing to widen: deny-only, never an invented wildcard allow
            permission[key] = dict(denies)
    enumerated = []
    for name, agent in (config.get("agent") or {}).items():
        if not isinstance(agent, dict) or not isinstance(agent.get("permission"), dict):
            continue
        rules = agent["permission"]
        for key in ("read",) + tuple(k for k in REVIEWER_DENY_KEYS if k != "grep"):
            if key not in rules or rules[key] == "deny":
                continue
            updated = _deny_last(rules[key], denies)
            if updated is not None:
                rules[key] = updated
            enumerated.append((name, key))
        if "grep" in rules and rules["grep"] == "allow":
            enumerated.append((name, "grep (preserved: checker-mandated, R1)"))
    incomplete = []
    for name, key in enumerated:
        if key.startswith("grep"):
            continue
        value = config["agent"][name]["permission"][key]
        if not isinstance(value, dict) or list(value)[-len(denies):] != list(denies):
            incomplete.append(f"{name}.{key}")
    if incomplete:
        raise DeriveError("reviewer deny-last enumeration incomplete: " + ", ".join(incomplete))
    unscoped = [name for name, key in enumerated if key.startswith("grep")]
    return [f"reviewer-root read denies: {len(denies)} path patterns on read and {len(REVIEWER_DENY_KEYS) - 1} tool keys; "
            f"{len(enumerated) - len(unscoped)} agent override(s) enumerated and re-denied last; grep stays checker-mandated "
            f"(global deny, allow without a path limit for: {', '.join(unscoped) or 'no agent'}) so that content-read channel is R1 OPEN, not path-scoped"]


# Mirrors global-config/plugins/astra-sol-upgrade.ts (tests/test_derive_v2_config.py pins the two together).
ASTRA_SOL_MODEL = "openai/gpt-6.2-sol"
ASTRA_MODEL = "openai/gpt-6.2-astra"
ASTRA_VARIANT = "xhigh"
ASTRA_SUFFIX = "-astra"
ASTRA_IMPLEMENTATION_NAMES = ("general", "jd-fix-agent", "design-iterator", "bug-reproduction-validator", "pr-comment-resolver", "systematic-implementer")
ASTRA_IMPLEMENTATION_PATTERNS = (r"(^|-)apply($|-)", r"(^|-)implement(er|ation)?($|-)")
ASTRA_REVIEW_ACTOR = r"^(asi-)?review-(risk|resilience|readability|reliability|refuter|validator)$"


def astra_alias_wanted(name, agent):
    model = agent.get("model")
    if isinstance(model, dict):
        model = f"{model.get('providerID') or model.get('providerId')}/{model.get('modelID') or model.get('modelId') or model.get('id')}"
    return (not name.endswith(ASTRA_SUFFIX) and agent.get("mode") != "primary" and model == ASTRA_SOL_MODEL
            and name not in ASTRA_IMPLEMENTATION_NAMES
            and not any(re.search(p, name) for p in ASTRA_IMPLEMENTATION_PATTERNS) and not re.match(ASTRA_REVIEW_ACTOR, name))


def add_v2_astra_aliases(config):
    """Write the Astra aliases of config-defined agents into the config, as the plugin's V1 half does.
    On V2 the plugin creates an alias with the base's resolved rules and the host then appends the global rules after them, so
    the alias of an agent whose own rules grant a tool (the sandbox writers, ctx_memory) lost that grant. A config-defined alias
    is composed like its base and keeps it. The plugin still creates the aliases of plugin-owned agents, which have no entry here;
    it skips any alias that already exists on the Astra model."""
    agents = config.get("agent")
    if not isinstance(agents, dict):
        return []
    added = []
    for name, agent in list(agents.items()):
        alias = f"{name}{ASTRA_SUFFIX}"
        if not isinstance(agent, dict) or alias in agents or not astra_alias_wanted(name, agent):
            continue
        copy = json.loads(json.dumps(agent))
        copy.update({"description": f"{agent.get('description') or name} — selectable Astra upgrade", "hidden": True, "model": ASTRA_MODEL, "variant": ASTRA_VARIANT})
        agents[alias] = copy
        added.append(alias)
    return [f"added {len(added)} Astra alias(es) for config-defined agents so they keep their base agent's rules on V2: {', '.join(sorted(added))}"] if added else []


def drop_v2_unsupported(config):
    """Remove keys OpenCode V2 reports on every config load as 'omitted unsupported legacy ...'. Each one is dead on V2:
    - top-level subagent_depth: V2 reads experimental.subagent_depth (the V1 config sets both, so nothing is lost; if only the
      legacy one is set it moves, so the nesting limit never disappears);
    - compaction.prune: no V2 equivalent (compaction is Magic Context's; compaction.auto stays);
    - per-model temperature/reasoning/attachment flags: V2 takes capabilities from its own model catalog;
    - an empty-string agent variant, which already meant 'no variant'."""
    dropped = {"duplicate subagent_depth": 0, "compaction.prune": 0, "model flags": 0, "empty agent variants": 0}
    notes = []
    if "subagent_depth" in config:
        experimental = config.get("experimental")
        if experimental is None:  # an explicit null means 'unset' there too
            experimental = config["experimental"] = {}
        if isinstance(experimental, dict):
            legacy = config.pop("subagent_depth")
            if "subagent_depth" in experimental:
                dropped["duplicate subagent_depth"] += 1
            else:
                experimental["subagent_depth"] = legacy
                notes.append("moved subagent_depth to experimental.subagent_depth, the key V2 reads for the nesting limit")
        else:
            notes.append("kept top-level subagent_depth: experimental is not an object, so there is nowhere to move it")
    compaction = config.get("compaction")
    if isinstance(compaction, dict) and "prune" in compaction:
        del compaction["prune"]
        dropped["compaction.prune"] += 1
    for provider in (config.get("provider") or {}).values():
        for model in ((provider or {}).get("models") or {}).values():
            for flag in V2_DEAD_MODEL_FLAGS:
                if isinstance(model, dict) and flag in model:
                    del model[flag]
                    dropped["model flags"] += 1
    for agent in (config.get("agent") or {}).values():
        # Normal-mode only: `build()` calls this, `build_reviewer()` never does. In the reviewer projection an empty
        # variant is a refusal (see `_reviewer_agent_entry`), not a deletion — the reviewer root must never quietly drop
        # a shape the canonical config stated.
        if isinstance(agent, dict) and agent.get("variant") == "":
            del agent["variant"]
            dropped["empty agent variants"] += 1
    total = sum(dropped.values())
    if total:
        detail = ", ".join(f"{count} {name}" for name, count in dropped.items() if count)
        notes.insert(0, f"dropped {total} legacy {'setting' if total == 1 else 'settings'} that V2 reports as unsupported and ignores ({detail})")
    return notes


def derive_config(source, fork_dir=None, fork_ref=None):
    plugins, notes = derive_plugins(source.get("plugin") or [], fork_dir, fork_ref)
    out = {}
    for key, value in source.items():
        if key == "plugin":
            out["plugins"] = plugins
        else:
            out[key] = value
    return out, notes


def dump(value):
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def refuse_overlapping_copy_sources(staging, candidates):
    """A source inside staging copies a half-written file onto itself; staging inside a source writes into the tree being read."""
    staging_resolved = Path(staging).resolve()
    for candidate in candidates:
        resolved = Path(candidate).resolve()
        if resolved == staging_resolved or resolved.is_relative_to(staging_resolved):
            raise DeriveError(f"the copy source {resolved} is inside the staging tree {staging_resolved}")
        if staging_resolved.is_relative_to(resolved):
            raise DeriveError(f"the staging tree {staging_resolved} is inside the copy source {resolved}")


def build(source_dir, sandbox_repo, staging, root_path, gentle_ai_skills_dir=None, target_root=None, rate_limit_fork_source=None):
    """`root_path` is where the V2 root will LIVE (it names the fork's file:// entry); it is never a copy source.
    `target_root` is the existing V2 root to fall back on for a skill, and is None when there is none (--out mode)."""
    source_dir, staging = Path(source_dir), Path(staging)
    # H1: the staging root and its opencode.json are checked BEFORE the source config is read, so a symlinked staging tree (or a
    # linked opencode.json inside it) cannot redirect any part of the projection, and a refusal leaves nothing half-built.
    _refuse_unsafe_root(staging)
    refuse_unsafe_destination(staging / "opencode.json")
    # Q199: the orchestrator reads the route recipe from the V2 root, so a root without it is never built.
    recipe = source_dir.resolve().parent / "WORKFLOW.md"
    if _inspect(recipe) != "regular":
        raise DeriveError(f"the route recipe WORKFLOW.md must be a regular file beside the source directory: {recipe}")
    gentle_ai_skills_dir = Path(GENTLE_AI_SKILLS_DIR if gentle_ai_skills_dir is None else gentle_ai_skills_dir)
    fork_source = Path(RATE_LIMIT_FORK_SOURCE if rate_limit_fork_source is None else rate_limit_fork_source)
    candidates = [gentle_ai_skills_dir, fork_source]
    if target_root is not None:
        candidates.append(Path(target_root))
    refuse_overlapping_copy_sources(staging, candidates)
    source = json.loads((source_dir / "opencode.json").read_text(encoding="utf-8"))
    spec_source = None
    for spec in source.get("plugin") or []:
        if spec.startswith("file://") and spec.endswith(f"/{FORK_NAME}/index.ts"):
            spec_source = Path(spec[len("file://"):-len("/index.ts")])
    vendor = staging / "vendor" / FORK_NAME
    # The spec only *recognises* the fork. The copy source is the flag, or its default; never --root-path, never the URI.
    if spec_source is not None:
        if not fork_source.is_dir():
            raise DeriveError(f"the rate-limit fork is not at {fork_source}")
        shutil.copytree(fork_source, vendor, ignore=FORK_IGNORE, dirs_exist_ok=True)
    config, notes = derive_config(source, vendor if spec_source else None, Path(root_path) / "vendor" / FORK_NAME)
    notes += rewrite_mcp(config, source_dir, root_path, MCP_ENV)
    notes += expose_mcp_directly(config)
    notes += mirror_agent_access(config)
    notes += apply_v2_grep_policy(config)
    notes += apply_v2_reviewer_read_denies(config)
    notes += apply_v2_secret_read_policy(config)
    notes += add_v2_astra_aliases(config)
    notes += drop_v2_unsupported(config)
    tools = scan_tools(sandbox_repo)
    warnings = check_rules(config, tools) + check_v1_paths(config)
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "opencode.json").write_text(dump(config), encoding="utf-8")
    for name in COPY_FILES:
        if (source_dir / name).is_file():
            shutil.copy2(source_dir / name, staging / name)
    shutil.copy2(recipe, staging / recipe.name)
    for name in COPY_DIRS:
        if (source_dir / name).is_dir():
            shutil.copytree(source_dir / name, staging / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.bak*", "__pycache__"))
    notes += carry_gentle_ai_skills(source_dir, gentle_ai_skills_dir, staging, target_root=target_root)
    notes += resolve_file_refs((source_dir / "opencode.json").read_text(encoding="utf-8"), source_dir, staging)
    return notes, warnings, len(tools)


def protected_overlap(path, roots=None):
    """-> refusal text when `path` is, contains, or sits inside a protected config root (symlink-aware).

    The candidate itself and its `opencode.json` are both resolved with `strict=False`, so a link that dangles still
    reports where a write would land; a write through it must never reach a protected root."""
    candidate = Path(path).resolve()
    reached = [candidate, (candidate / "opencode.json").resolve()]
    for root in (DEFAULT_ROOT, *V1_ROOTS) if roots is None else roots:
        protected = Path(root).resolve()
        for item in reached:
            if item == protected or protected in item.parents:
                return (f"{item} overlaps the protected config root {protected}; "
                        "the reviewer and main/V1 roots must not be nested or equal")
        if candidate in protected.parents:
            return (f"{candidate} overlaps the protected config root {protected}; "
                    "the reviewer and main/V1 roots must not be nested or equal")
    return None


def _scan_credentials(value, path):
    """Refuse a literal in a credential-named field of the EMITTED provider blocks. `{env:...}`/`{file:...}` stay verbatim."""
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = str(key).lower().replace("_", "").replace("-", "")
            if normalized in CREDENTIAL_FIELDS and isinstance(item, str) and item:
                if not re.fullmatch(r"\{env:[^}]+\}|\{file:[^}]+\}", item):
                    raise DeriveError(f"credential-looking literal in the reviewer provider block at {path}.{key}: "
                                      "only {env:...} references may be emitted")
            _scan_credentials(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _scan_credentials(item, f"{path}[{index}]")


def _occupied(path):
    """-> True when ANYTHING (file, link live or dangling, directory) holds `path`, or when it cannot be inspected.

    `lstat` never follows a link, and only ENOENT means absent: a permission or other error is not "nothing there", so it
    counts as occupied (fail closed)."""
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return True


def _uninspectable(path):
    """-> True when `stat` on `path` fails with anything but ENOENT/ENOTDIR. pathlib raises or reads that as absent by
    version, so the screened paths are probed here first and a failure is an offence (fail closed)."""
    try:
        os.stat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True
    return False


def _inspect(path):
    """-> "absent" (ENOENT/ENOTDIR), "link", "other", "regular" or "error". pathlib's exists()/is_file() read a stat error as
    "absent"; here an error is its own state so the caller can refuse it. A regular file must also survive a followed `stat`."""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return "absent"
    except OSError:
        return "error"
    if stat.S_ISLNK(info.st_mode):
        return "link"
    if not stat.S_ISREG(info.st_mode):
        return "other"
    try:
        os.stat(path)
    except OSError:
        return "error"
    return "regular"


def _read_nofollow(name, dir_fd=None):
    """-> None when `name` is absent, else (st_dev, st_ino, size, mode, st_nlink, bytes) of the REGULAR file read through one
    descriptor opened without following a final-component link. Anything else (a link, a fifo, a directory, an error) raises
    OSError, so the caller refuses rather than reading it as absent. `dir_fd` makes `name` relative to an opened directory."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dir_fd)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise OSError(f"not a regular file: {name!r}")
        return (info.st_dev, info.st_ino, info.st_size, stat.S_IMODE(info.st_mode), info.st_nlink, handle.read())


def _pin_root(target, ident, pin):
    """B3b: pin the reviewer root EXACTLY ONCE per run, at the point its identity is known: `ident` is the inode discovery
    saw, or the inode this run's own mkdir created. Opened O_DIRECTORY|O_NOFOLLOW and fstat-compared; a different directory
    refuses. The pin is never re-acquired by path, and `_verify_approved` never opens anything."""
    try:
        fd = os.open(str(target), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as err:
        raise DeriveError(f"reviewer root {_render_path([target])} cannot be pinned ({err.strerror})") from None
    info = os.fstat(fd)
    if (info.st_dev, info.st_ino) != ident:
        os.close(fd)
        raise DeriveError(f"reviewer root {_render_path([target])} is not the directory this run approved or created")
    pin.update(fd=fd, ident=ident)


def _verify_approved(target, approved, names, pin):
    """B3b: refuse (DeriveError) unless the pin exists (or this is a dry run over an absent root), the named `target` still
    lstats to the pinned inode, and every file in `names` is still EXACTLY its discovery snapshot: `approved` maps a file name
    to None (planned absence) or its `_read_nofollow` tuple. Reads go through the pinned descriptor; a file must be a
    single-link regular file with the same inode, size, mode and bytes. `names=[]` checks the root identity only."""
    dir_fd = pin.get("fd")
    if dir_fd is None and not pin.get("dry"):
        raise DeriveError(f"reviewer root {_render_path([target])} is not pinned")
    if dir_fd is not None:
        try:
            now = os.lstat(target)
            same = stat.S_ISDIR(now.st_mode) and (now.st_dev, now.st_ino) == pin["ident"]
        except OSError:
            same = False
        if not same:
            raise DeriveError(f"reviewer root {_render_path([target])} is no longer the directory pinned for this run")
    for name in names:
        try:
            have = None if dir_fd is None else _read_nofollow(name, dir_fd)
        except OSError:
            have = "unreadable"
        if have != approved[name] or (have is not None and have[4] != 1):
            raise DeriveError(f"{_render_path([Path(target) / name])} changed after discovery (not the approved "
                              "single-link file or planned absence)")


def _config_name_offences(target):
    """B3a (R-M3): the config names the runtime would MERGE from outside the owned `opencode.json`, as RAW path strings (escaped once, in `build_reviewer`).

    Screened: both names at the target's parent, `opencode.jsonc` at the target, a non-regular `opencode.json` at the target,
    and both names in the launcher HOME's config dir. The launcher layout is XDG_CONFIG_HOME=<root>/config and
    HOME=<root>/home (docs/specs/q178-s0-reviewer-probe/env.sh); the production launcher sets HOME=<root>/config/home. A
    target shaped `<root>/config/opencode` implies both `<root>/home/.config/opencode` and `<root>/config/home/.config/opencode`. A target of any other shape implies no HOME and none is guessed; the operator's own HOME
    (os.environ / Path.home()) is never consulted."""
    names = ("opencode.json", "opencode.jsonc")
    shape = Path(os.path.abspath(target))  # lexical only (no symlink resolution): so `opencode`, `./opencode`, `.` and `../x/opencode` agree
    paths = [shape.parent / name for name in names] + [target / "opencode.jsonc"]
    if _inspect(target / "opencode.json") not in ("absent", "regular"):  # a plain file there is the owned config
        paths.append(target / "opencode.json")
    if shape.name == "opencode" and shape.parent.name == "config":  # probe layout <root>/home, production launcher <root>/config/home
        paths += [home / ".config" / "opencode" / name for home in (shape.parent.parent / "home", shape.parent / "home") for name in names]
    return [str(path) for path in paths if _occupied(path)]


def _reviewer_records_dir(target):
    """-> `<reviewer root>/derive-records` when `target` is shaped `<reviewer root>/config/opencode`, else None.

    The sandbox launcher refuses a config dir holding anything beyond opencode.json, plugins and the anchor, so for that
    shape the ownership record and every `*.bak-*` backup are kept OUTSIDE it (Q190). Any other target shape (a scratch
    `--out`, a test directory) has no reviewer root to name and keeps the record beside the config, as before."""
    shape = Path(os.path.abspath(target))
    if shape.name == "opencode" and shape.parent.name == "config":
        return shape.parent.parent / REVIEWER_RECORDS_NAME
    return None


def _records_dir_reason(records):
    """-> why `records` is not a safe records directory, or None: absent is fine (created 0700 on apply); present it must
    be a real directory (no link on the path), owned by the current uid and exactly mode 0700."""
    linked = _linked_ancestor(records)
    if linked is not None:
        return f"{linked} is a symlink"
    try:
        info = os.lstat(records)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as err:
        return f"cannot be inspected ({err.strerror})"
    if not stat.S_ISDIR(info.st_mode):
        return "is not a directory"
    if info.st_uid != os.getuid():
        return "is not owned by the current user"
    if stat.S_IMODE(info.st_mode) != 0o700:
        return f"has mode {stat.S_IMODE(info.st_mode):04o}, not 0700 (derive does not chmod it; fix it by hand)"
    return None


def _records_problem_note(target):
    """-> "; <records dir>: <reason>" when the records dir itself is unsafe (for example mode other than 0700), else ""."""
    records = _reviewer_records_dir(target)
    reason = _records_dir_reason(records) if records is not None else None
    return "" if reason is None else f"; {_render_path([records])} {reason}"


def _legacy_record_names(target):
    """-> the record and backup names still sitting in the config dir from before Q190 (the derive never moves them)."""
    try:
        names = sorted(os.listdir(target))
    except OSError:
        return []
    return [name for name in names if name == REVIEWER_SIDECAR_NAME or REVIEWER_BACKUP_NAME.match(name)]


def _owner_private(info):
    """True when the stat result is owned by the current uid and is neither group- nor other-writable."""
    return info.st_uid == os.getuid() and not (info.st_mode & 0o022)


def _installer_anchor_ok(target):
    """True only when `<target>/.q178-projection-anchor` is a regular, non-link, owner-owned, not group/other-writable
    file holding exactly REVIEWER_ANCHOR_BYTES."""
    path = Path(target) / REVIEWER_ANCHOR_NAME
    try:
        info = os.lstat(path)
        if not stat.S_ISREG(info.st_mode) or not _owner_private(info) or info.st_nlink != 1:
            return False
        held = _read_nofollow(str(path))
    except OSError:
        return False
    return held is not None and held[5] == REVIEWER_ANCHOR_BYTES


def _installer_plugins_problem(target):
    """-> None when `<target>/plugins` is exactly the installer's two files, else a short reason (never file content).

    Two stages, in this order, each with its own wording. STAGE 1, the manifest, must complete BEFORE any digest is
    compared: a regular, non-link, single-link, owner-owned file that is not group- or other-writable, parsing as JSON
    with a "plugins" map of exactly the two plugin keys, each a 64-hex string (no other field is read). STAGE 2, the
    plugins tree: plugins/ and plugins/lib/ are real, owner-owned, not group/other-writable directories holding exactly
    the expected names; each file is a regular, non-link, single-link, owner-owned, not group/other-writable file whose
    sha256 equals the manifest value."""
    try:
        info = os.lstat(REVIEWER_MANIFEST_PATH)
        if not stat.S_ISREG(info.st_mode):
            return "manifest: not a regular, non-link file"
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            return "manifest: not owner-owned or writable by group/other"
        if info.st_nlink != 1:
            return "manifest: more than one hard link"
        raw = _read_nofollow(str(REVIEWER_MANIFEST_PATH))
        doc = json.loads(raw[5].decode("utf-8")) if raw else None
    except (OSError, ValueError, UnicodeDecodeError):
        return "manifest: missing, unreadable or not JSON"
    hashes = doc.get("plugins") if isinstance(doc, dict) else None
    if not isinstance(hashes, dict) or set(hashes) != set(REVIEWER_INSTALLED_PLUGINS):
        return "manifest: the plugins map does not hold exactly the two plugin keys"
    if not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v) for v in hashes.values()):
        return "manifest: a plugin digest is not 64 lowercase hex characters"
    try:
        plugins = Path(target) / "plugins"
        layout = {plugins: {"reviewer-server-isolation.ts", "lib"}, plugins / "lib": {"reviewer-isolation-policy.ts"}}
        for directory, names in layout.items():
            info = os.lstat(directory)
            if not stat.S_ISDIR(info.st_mode) or not _owner_private(info):
                return "plugins: a directory is a link, not a directory, not owner-owned or group/other-writable"
            if set(os.listdir(directory)) != names:
                return "plugins: a directory does not hold exactly the expected entries"
        for relative in REVIEWER_INSTALLED_PLUGINS:
            path = plugins / relative
            info = os.lstat(path)
            if not stat.S_ISREG(info.st_mode) or not _owner_private(info) or info.st_nlink != 1:
                return "plugins: a file is not a single-link, owner-owned, non-writable regular file"
            held = _read_nofollow(str(path))
            if held is None or hashlib.sha256(held[5]).hexdigest() != hashes[relative]:
                return "plugins: a file digest does not match the manifest"
    except (OSError, ValueError):
        return "plugins: the tree cannot be inspected"
    return None


def _installer_plugins_ok(target):
    return _installer_plugins_problem(target) is None


def _installer_problems(target):
    """-> reasons the installer entries present under `target` were NOT accepted, for the refusal message."""
    out = []
    anchor = Path(target) / REVIEWER_ANCHOR_NAME
    if _inspect(anchor) != "absent" and not _installer_anchor_ok(target):
        out.append("anchor: not a single-link, owner-owned, non-writable regular file holding exactly the pinned bytes")
    if _inspect(Path(target) / "plugins") != "absent":
        reason = _installer_plugins_problem(target)
        if reason is not None:
            out.append(reason)
    return out


def _installer_entries(target):
    """-> the names under `target` that are the sandbox installer's own, verified entries (a subset of
    {"plugins", REVIEWER_ANCHOR_NAME}). Anything not proven stays an ordinary offence."""
    found = set()
    if _installer_anchor_ok(target):
        found.add(REVIEWER_ANCHOR_NAME)
    if _installer_plugins_ok(target):
        found.add("plugins")
    return found


def reviewer_discovery_offences(target, legacy=(), snapshot=None):
    """Pre-existing discovery entries the projection never writes would be silently merged by the runtime.

    A symlink counts even when it dangles AND even when it resolves: `.exists()`/`.is_file()` follow it, so a dangling link
    reads as "absent" while a live one reads as the file it points at — and a write follows both. The link is therefore
    checked before any content sniff, so a live link is never accepted because its target happens to look reviewer-shaped.

    The target DIRECTORY is allowlisted rather than merely swept for known names: the only entries the projection may find
    there are its own `opencode.json`, its `REVIEWER_SIDECAR_NAME` ownership record and the timestamped backups `sync`
    leaves beside it. Any other name — a stray file, a directory, a symlink — is refused by name, so a discovery entry the
    runtime would merge cannot hide under a name this check never lists.

    OWNERSHIP IS BY BYTES, never by shape: `opencode.json` is this projection's own only when its sha256 equals the digest
    recorded in the sidecar published with it. A config with NO sidecar is accepted only when it is byte-identical to one
    of `legacy` - the exact bytes B1 (a43fa99) would have written for these inputs - and is then migrated to the current
    shape and gains a sidecar. Everything else is refused with both files left unchanged.

    `snapshot`, when given, is filled with the APPROVED pair-or-absence: `{opencode.json: s, sidecar: s}` where `s` is None
    (absent) or the `_read_nofollow` tuple of the bytes this decision was made on. `publish` binds its writes to it (B3b)."""
    target = Path(target)
    parent = Path(os.path.abspath(target)).parent  # lexical: `--target .` screens the real parent, not `.` again
    snapshot = {} if snapshot is None else snapshot
    snapshot.update({"opencode.json": None, REVIEWER_SIDECAR_NAME: None, "root": None, "records_root": None,
                     "records_dir": _reviewer_records_dir(target)})  # "root": the target's (st_dev, st_ino), None if absent
    bases = [target, parent]
    if target == REVIEWER_ROOT or REVIEWER_ROOT in target.parents:
        bases.append(REVIEWER_ROOT / ".config" / "opencode")  # a reviewer HOME may also discover this dir
    # Probe first: a path whose stat fails must be refused as such, before any pathlib call can raise or call it absent.
    records = _reviewer_records_dir(target)
    record_home = records if records is not None else target
    probes = [target, parent / "opencode.json", target / "opencode.json", record_home / REVIEWER_SIDECAR_NAME]
    if records is not None:
        probes.append(records)
    probes += [Path(base) / name for base in dict.fromkeys(bases) for name in REVIEWER_DISCOVERY]
    blind = [str(path) for path in probes if _uninspectable(path)]
    if blind:
        return list(dict.fromkeys(blind))
    offences = []
    tstate = _inspect(target)
    if tstate == "other":
        try:
            info = os.lstat(target)
            snapshot["root"] = (info.st_dev, info.st_ino) if stat.S_ISDIR(info.st_mode) else None
        except OSError:
            pass
    if tstate in ("link", "error"):  # a link is what a write would follow; an error cannot be shown clean
        offences.append(str(target))
    installed = _installer_entries(target)  # verified installer entries; only ever at the target, never at other bases
    for base in dict.fromkeys(bases):
        for name in REVIEWER_DISCOVERY:
            entry = Path(base) / name
            if Path(base) == target and name in installed:
                continue
            if _inspect(entry) != "absent":  # present in any form, or uninspectable: both refuse
                offences.append(str(entry))
    if records is not None:
        reason = _records_dir_reason(records)
        if reason is not None:
            offences.append(str(records))
        else:
            try:
                for leftover in sorted(os.listdir(records)):
                    if leftover.startswith(_SCRATCH_PREFIX):  # a stale run's scratch: same refusal as in the config dir
                        offences.append(str(records / leftover))
            except (FileNotFoundError, NotADirectoryError):
                pass  # absent: created 0700 on apply
            except OSError:
                offences.append(str(records))
            try:
                info = os.lstat(records)
                snapshot["records_root"] = (info.st_dev, info.st_ino)
            except OSError:
                snapshot["records_root"] = None
    entries = []
    if tstate == "other":  # a directory, or an odd node that iterdir refuses
        try:
            entries = sorted(target.iterdir())
        except OSError:  # a target that cannot be listed cannot be shown clean: refuse it (fail closed)
            offences.append(str(target))
        for entry in entries:
            if entry.name == "opencode.json":
                continue  # the projection's own file: checked below (a link is refused, a shaped file is accepted)
            if records is None and entry.name == REVIEWER_SIDECAR_NAME and _inspect(entry) == "regular":
                continue  # our own ownership record: ONE exact name, never a prefix or a pattern
            if records is None and REVIEWER_BACKUP_NAME.match(entry.name) and _inspect(entry) == "regular":
                continue  # a timestamped backup `sync` wrote on a previous apply
            if entry.name in installed:
                continue  # the sandbox installer's own entry, verified byte for byte above (Q190)
            offences.append(str(entry))
    sibling = parent / "opencode.json"
    if _inspect(sibling) != "absent":
        offences.append(str(sibling))
    existing = target / "opencode.json"
    sidecar = record_home / REVIEWER_SIDECAR_NAME
    states = {"existing": _inspect(existing), "sidecar": _inspect(sidecar)}
    unreadable = [str(path) for path, key in ((existing, "existing"), (sidecar, "sidecar")) if states[key] == "error"]
    if unreadable:  # the ownership decision cannot be made: refuse, never read an error as "absent"
        return list(dict.fromkeys(unreadable))
    record = states["sidecar"] == "regular"  # a link names nothing it owns
    if record and states["existing"] == "absent":
        # An ORPHAN record: the config it recorded is gone, so it owns nothing here. A later write would publish a
        # config that record never matched, so refuse and leave BOTH paths exactly as they are (no config is created).
        offences.append(str(sidecar))
    if states["existing"] == "link":  # a link is what a write would follow, live or dangling: refuse before any content check
        offences.append(str(existing))
    elif states["existing"] == "regular":  # ownership is the recorded hash, or exact B1 bytes when there is no record
        try:
            current = _read_nofollow(str(existing))
        except OSError:
            current = None
        malformed, owned = False, False
        if current is not None:
            if record:  # CANONICAL RECORD: exactly 64 lowercase hex and one newline, compared as BYTES
                try:
                    held = _read_nofollow(str(sidecar))
                except OSError:
                    held = None
                if held is None:
                    malformed = True
                else:
                    raw = held[5]
                    malformed = re.fullmatch(rb"[0-9a-f]{64}\n", raw) is None
                    owned = not malformed and raw[:-1] == hashlib.sha256(current[5]).hexdigest().encode("ascii")
                    snapshot[REVIEWER_SIDECAR_NAME] = held
            elif states["sidecar"] == "absent":
                owned = current[5] in legacy  # EXACT B1 bytes only; any other no-sidecar config is refused
            snapshot["opencode.json"] = current
        if malformed:  # a noncanonical record names no owner: report the ESCAPED path, never its bytes
            offences.append(str(sidecar))
        elif not owned:
            offences.append(str(existing))
    offences += _config_name_offences(target)
    return list(dict.fromkeys(offences))


def _render_variant(variant):
    """Diagnostic text for a variant value: absence and every unusable shape get their own distinct marker.

    Only a real non-empty string is shown as data. The detail this feeds can reach stderr on a refused run, so a
    wrong-type value is reported by TYPE and never quoted back: None reads "<null>", an empty string reads
    "<empty-string>", and any other wrong type reads "<type>" (5 -> "<int>", [] -> "<list>"). The markers stay distinct
    so a diagnostic still says which shape was found without echoing the value that carried it."""
    if variant is _MISSING:
        return "<missing>"
    if isinstance(variant, str):
        return "<empty-string>" if variant == "" else repr(variant)
    if variant is None:
        return "<null>"
    return f"<{type(variant).__name__}>"


def _check_variant(value, owner_label):
    """Refuse a `variant` that is not a non-empty string, naming the identity and the source that carried it.

    One helper serves both places a reviewer identity can state a variant — the agent-level `variant` and the `variant`
    a model OBJECT carries — so the two cannot drift into different rules. `owner_label` is the identity plus the
    canonical field path, so the refusal says which source the operator must reconcile. Only the shape is rendered,
    never a wrong-type value, because this detail is printed to stderr on a refused run."""
    if not (isinstance(value, str) and value != ""):
        raise DeriveError(f"{owner_label}={_render_variant(value)} is not a non-empty string, "
                          "so the reviewer projection refuses it")


def _render_prompt(prompt):
    """Diagnostic text for a prompt: never the text itself, only presence plus length and digest.

    A reviewer prompt is agent-authored content that can be long or sensitive, and a diagnostic can reach stderr on a
    refused run, so it is reported by fingerprint rather than quoted back."""
    if prompt is None:
        return "<absent>"
    text = prompt if isinstance(prompt, str) else json.dumps(prompt, sort_keys=True, ensure_ascii=False)
    return f"<present len={len(text)} sha256={hashlib.sha256(text.encode('utf-8')).hexdigest()}>"


_MODEL_PROVIDER_KEYS = ("providerID", "providerId")
_MODEL_ID_KEYS = ("modelID", "modelId", "id")


def _render_model_shape(model):
    """Diagnostic text for a model OBJECT that names no usable ids: each accepted key with the shape it holds.

    A model object may carry a nested `variant` or any other payload, and this detail reaches stderr on a refused run,
    so the object is never quoted back: only which accepted spellings were looked at and what shape each one holds. An
    absent key reads "<missing>", an empty string reads "<empty-string>", and a wrong type keeps its marker (a nested
    dict reads "<dict>", never its contents). A non-empty STRING on an id alias reads "<str>": this function runs only
    after validation failed, so no id here was validated, and the selection reads aliases in order — a later alias can
    hold a value the refusal never used, so its text must not be echoed back."""
    def shapes(keys):
        def marker(key):
            if key not in model:
                return "<missing>"
            value = model[key]
            # Only a shape is named: an unvalidated id string is never a value the projection resolved.
            if isinstance(value, str) and value:
                return "<str>"
            return _render_variant(value)
        return " ".join(f"{key}={marker(key)}" for key in keys)
    variant = ""
    if "variant" in model:
        # A real non-empty variant STRING is the one shape whose value `_render_variant` echoes; this object never
        # reached variant validation, so only its type is named there. Every other shape has a value-free marker.
        nested = model["variant"]
        variant = "; variant=" + ("<str>" if isinstance(nested, str) and nested else _render_variant(nested))
    return (f"provider keys {'/'.join(_MODEL_PROVIDER_KEYS)}: {shapes(_MODEL_PROVIDER_KEYS)}; "
            f"model keys {'/'.join(_MODEL_ID_KEYS)}: {shapes(_MODEL_ID_KEYS)}{variant}")


def _render_model_ref(provider_id, model_id):
    """The selected provider/model reference, escaped so an id cannot forge a stderr line or emit a terminal escape."""
    return repr(f"{provider_id}/{model_id}")


def _reviewer_model_ref(model, name):
    """-> (provider_id, model_id) for a reviewer identity's `model`, refusing every shape that cannot name one model.

    Accepted: a non-empty "provider/model" string, or an object carrying non-empty provider and model ids. A bare string
    without a provider, an empty string, an empty id, or a non-string/non-object is refused by identity, because the
    projection cannot derive which provider entry to emit and would otherwise silently widen to a partial projection."""
    if isinstance(model, str):
        if not model.strip():
            raise DeriveError(f"reviewer identity {name}: model is an empty string, so no provider/model is named")
        provider_id, _, model_id = model.partition("/")
        if not provider_id or not model_id:
            # A validated string is short and operator-reconcilable, so it may be shown; it carries no payload.
            raise DeriveError(f"reviewer identity {name}: model {_render_path([model])} is not a provider/model reference")
        return provider_id, model_id
    if isinstance(model, dict):
        provider_id = next((model[key] for key in _MODEL_PROVIDER_KEYS if model.get(key)), None)
        model_id = next((model[key] for key in _MODEL_ID_KEYS if model.get(key)), None)
        if not (isinstance(provider_id, str) and provider_id.strip()
                and isinstance(model_id, str) and model_id.strip()):
            raise DeriveError(f"reviewer identity {name}: model object carries no usable provider and model id "
                              f"({_render_model_shape(model)}), so the projection cannot name one model")
        return provider_id, model_id
    raise DeriveError(f"reviewer identity {name}: model is a <{type(model).__name__}>, not a provider/model string "
                      "or a model object")


def _reviewer_agent_entry(name, agent):
    """-> the allowlisted reviewer entry (a deep copy) plus the names of the canonical fields that were dropped.

    The reviewer root is a deny-only projection, so a canonical field the projection does not review must not travel into
    it: only REVIEWER_AGENT_FIELDS survive, and the dropped names are reported so a new canonical field is visible rather
    than silently honoured."""
    entry = {field: json.loads(json.dumps(agent[field])) for field in REVIEWER_AGENT_FIELDS if field in agent}
    dropped = sorted(field for field in agent if field not in REVIEWER_AGENT_FIELDS)
    # A PRESENT variant must be a non-empty string: V2 has no variant to select otherwise, and normal-mode
    # `drop_v2_unsupported` deletes an empty one — in this deny-only projection an empty variant is a refusal, not a
    # deletion. An ABSENT key stays absent (it is simply not in `entry`): no default, null, "" or "<missing>" is invented.
    # The refusal names only the identity, the field and the rendered shape; `str(agent)`/`str(entry)` may never appear,
    # because an agent entry carries the prompt, and this detail is printed to stderr on a refused run.
    if "variant" in agent:
        _check_variant(agent["variant"], f"reviewer identity {name}: variant")
    # A model OBJECT may state its own `variant`; it is the same field for the same identity, so it goes through the SAME
    # helper. Which place V2 honours is unspecified, so two unequal values are refused rather than silently resolved: a
    # precedence picked here would emit a projection whose selected variant the operator never stated.
    model = agent.get("model")
    if isinstance(model, dict) and "variant" in model:
        _check_variant(model["variant"], f"reviewer identity {name}: model.variant")
        if "variant" in agent and agent["variant"] != model["variant"]:
            raise DeriveError(f"reviewer identity {name}: variant conflict - variant={_render_variant(agent['variant'])} "
                              f"and model.variant={_render_variant(model['variant'])} disagree, so the projection refuses "
                              "to pick one of the two sources silently")
        if "variant" in agent:
            # Equal values state one selection twice: it is emitted once, through the agent-level field the projection
            # selects, so the reviewer root cannot carry two spellings of the same choice.
            entry["model"].pop("variant", None)
    mode = entry.get("mode")
    if mode != "subagent":
        # A primary/absent mode would make the identity selectable in the reviewer root, which is not the review relay role.
        raise DeriveError(f"reviewer identity {name}: mode is {_render_path([mode])}, so the projection refuses it (a reviewer identity "
                          "must be mode 'subagent')")
    for flag in REVIEWER_ENABLE_FLAGS:
        if flag not in agent:
            continue
        # `disable`/`disabled` disable when truthy; `enabled` disables when its value is False.
        disabling = (agent[flag] is False) if flag == "enabled" else bool(agent[flag])
        if disabling:
            raise DeriveError(f"reviewer identity {name}: {flag}={_render_path([agent[flag]])} would disable it in the reviewer root; "
                              "the projection refuses a disabled identity by name and flag")
    return entry, dropped


# Safe leaves of a built-in's `tools`/`permission` tree are exactly `False` and `"deny"` (so an all-deny path map is safe);
# "allow", "ask", True, "yes", a list, an unknown string or a non-deny nested map is an effective grant. Case-sensitive;
# unknown shapes fail closed as grants, so an unparsed shape can never be read as neutralized.
def _render_path(parts):
    """A structural key path rendered terminal-safe with the repr escaping B1 uses for an id (raw newline/ESC escaped)."""
    return repr(".".join(str(part) for part in parts))


def _render_effect(value):
    """The normalized effect of an unsafe leaf: type/shape only, never the value and never a long payload echoed back.
    This reaches stderr on a refused run. Escaping answers terminal injection, NOT disclosure, so a short string is
    redacted to its type marker: the key path (reported separately) already locates the site. A longer string is not a
    valid effect and is reported by length and digest like `_render_prompt`; a non-string is named by type or keyword."""
    if isinstance(value, str):
        if len(value) <= 32:
            return "<str>"
        return f"<str len={len(value)} sha256={hashlib.sha256(value.encode('utf-8', 'replace')).hexdigest()}>"
    if value is True:
        return "<true>"
    if value is None:
        return "<null>"
    return f"<{type(value).__name__}>"


def _grant_leaves(value, path):
    """-> [(escaped key path, effect)] for every effective grant under a `tools`/`permission` value, at any depth.

    TOTAL: a dict is walked key by key and the ONLY safe leaves are exactly `False` and `"deny"`; every other leaf (a
    case-sensitively compared string, a list, a non-deny nested map, `True`, `None`) is reported rather than skipped."""
    if isinstance(value, dict):
        grants = []
        for key, item in value.items():
            grants.extend(_grant_leaves(item, [*path, key]))
        return grants
    if value is False or value == "deny":
        return []
    return [(_render_path(path), _render_effect(value))]


def _b1_reviewer_bytes(config):
    """-> the two byte strings B1 (a43fa99) wrote for these inputs: its six-reviewer config, and the pre-prompt variant.

    B1 emitted only REVIEWER_IDENTITIES and copied `prompt` only when canonical carried it, so both variants are genuine
    B1 output. Both are derived from the SAME serialized `config` the projection is about to publish, minus the seven
    neutralized built-ins, through `dump` - ordering, separators, trailing newline and field set are
    therefore pinned by the one serializer. If `dump` or the emission order drifts, a genuine B1 file stops matching and
    is REFUSED: the comparison fails closed instead of degrading into a shape test."""
    b1 = json.loads(json.dumps(config))
    b1["agent"] = {name: b1["agent"][name] for name in REVIEWER_IDENTITIES}
    with_prompts = dump(b1)
    for entry in b1["agent"].values():
        entry.pop("prompt", None)
    return with_prompts.encode("utf-8"), dump(b1).encode("utf-8")


def _builtin_has_grant(agent):
    """-> True when a present built-in object carries an effective allow/ask leaf in `tools` or `permission`."""
    return any(isinstance(agent.get(field), dict) and _grant_leaves(agent[field], [field])
               for field in ("tools", "permission"))


def _reviewer_builtin_refusal(name, agent):
    """-> the refusal text for a canonical built-in that is not provably neutralized, or None when it is.

    Neutralization evidence is exactly two shapes: the B1 disable vocabulary (`disable`/`disabled` truthy, or `enabled` is
    False), OR both `tools` and `permission` maps recursively deny-only. `hidden: true` is NOT disable, and neither is `{}`,
    a mode-only entry, a non-object entry or a list. An effective grant refuses on its own, whatever else the entry states.
    Messages name only the built-in plus a structural shape or the escaped key path and effect - never the entry's payload
    (it can carry prompt text)."""
    if not isinstance(agent, dict):
        return (f"reviewer projection: built-in agent {name} cannot be shown neutralized: the entry is not an object "
                f"(<{type(agent).__name__}>); every built-in must carry the disable vocabulary or deny-only "
                "tools and permission maps")
    grants, defects = [], []
    for field in ("tools", "permission"):
        if field not in agent:
            continue
        value = agent[field]
        if not isinstance(value, dict):
            defects.append(f"{field} is not an object (<{type(value).__name__}>)")
            continue
        grants.extend(_grant_leaves(value, [field]))
    if grants:
        return None  # owner decision 10/12/26: emitted neutralized with no canonical field, so the grant cannot survive
    if defects:
        return f"reviewer projection: built-in agent {name} cannot be shown neutralized: " + "; ".join(defects)
    disabling = [flag for flag in REVIEWER_ENABLE_FLAGS if flag in agent and
                 ((agent[flag] is False) if flag == "enabled" else bool(agent[flag]))]
    if disabling:
        return None
    if all(isinstance(agent.get(field), dict) and agent.get(field) for field in ("tools", "permission")):
        return None  # both maps present and non-empty; `_grant_leaves` already proved them deny-only
    if agent.get("hidden"):
        return (f"reviewer projection: built-in agent {name} is not disabled: hidden is not disabled "
                "(a built-in must carry disable/disabled truthy, enabled false, or deny-only tools and permission maps)")
    return (f"reviewer projection: built-in agent {name} cannot be shown neutralized: it carries neither a disable "
            "flag nor deny-only tools and permission maps, so an empty or mode-only entry does not disable it")


def _require_prompt(owner, agent):
    """-> the entry's non-empty prompt string, or a refusal when the required prompt bytes are absent.

    Launcher rule (relayed prose, TWO readings) refuses a config that "omits prompt bytes": (A) a neutralized built-in
    whose prompt is stripped may fall back to a runtime DEFAULT prompt, i.e. an auxiliary model call; (B) the six
    reviewers must keep their provider-materialised prompt. Both are satisfied by REQUIRING canonical prompt bytes:
    a missing, empty or non-string prompt refuses, and nothing is ever invented, defaulted or synthesized. The detail is
    presence plus length/digest (or a type marker), never the text, because a refusal reaches stderr."""
    prompt = agent.get("prompt") if isinstance(agent, dict) else None
    if isinstance(prompt, str) and prompt:
        return prompt
    detail = _render_prompt(prompt) if isinstance(prompt, str) or prompt is None else f"<{type(prompt).__name__}>"
    raise DeriveError(f"{owner}: prompt is {detail}, not required non-empty prompt bytes; the projection invents, "
                      "defaults and synthesizes none")


def _leftover_scratch_reason(path):
    """B3c: manual-remediation text for a REAL directory with the exact `.derive-v2-<16 hex>` work-dir name, or None.

    This is NEVER an allowlist: the entry stays an offence and the run still refuses, because name, mode and emptiness
    do not prove ownership and emptiness can change between the check and the use. Only the message is targeted, and
    derive never deletes the directory."""
    try:
        info = os.lstat(path)
    except OSError:
        return None
    if not (stat.S_ISDIR(info.st_mode) and re.fullmatch(DERIVE_WORK_DIR, Path(path).name)):
        return None
    return (f"{_render_path([path])} may be a leftover scratch directory from an interrupted derive run; its origin is "
            "not proven, so derive never deletes it - the owner may remove it when derive is not running")


def build_reviewer(source_dir, staging, target=None, approved=None):
    """Derive ONLY the six asi-review-* identities and the provider/model entries they reference into a reviewer root.
    Deliberately not build(): no plugin fork/vendor, no COPY_FILES/COPY_DIRS, no fallback/Astra aliases, no MCP, no skills.
    Every refusal runs before the first write, so a poisoned canonical config leaves no tree.
    `approved`, when a dict, receives the discovery snapshot `publish` is then bound to (B3b)."""
    source_dir, staging = Path(source_dir), Path(staging)
    target = Path(target or staging)
    source = json.loads((source_dir / "opencode.json").read_text(encoding="utf-8"))
    agents = source.get("agent")
    if not isinstance(agents, dict):
        raise DeriveError("canonical config has no agent map")
    present = {name for name in agents if name.startswith("asi-review-")}
    missing, extra = sorted(set(REVIEWER_IDENTITIES) - present), sorted(present - set(REVIEWER_IDENTITIES))
    if missing or extra:
        raise DeriveError("reviewer identity set does not match the six asi-review-* identities"
                          + (f"; missing: {', '.join(missing)}" if missing else "")
                          + (f"; extra: {', '.join(_render_path([name]) for name in extra)}" if extra else ""))
    picked = {name: agents[name] for name in REVIEWER_IDENTITIES}
    for name, agent in picked.items():
        if not isinstance(agent, dict):
            raise DeriveError(f"reviewer identity {name} is not an object")
    # TOTAL pre-emit gate, after the six-set/non-object checks and BEFORE model resolution, the text guard and the first
    # write: an unneutralized built-in must block activation before anything else runs.
    # (a) every canonical agent name outside the six plus the seven is "other inventory" (Q178 O1, owner option 1): it is
    # not refused, it is emitted below as a neutralized entry that copies nothing from canonical. A non-object entry is
    # still refused, because no neutral shape can be proven for it.
    others = sorted(name for name in agents if name not in REVIEWER_IDENTITIES and name not in REVIEWER_BUILTINS)
    for name in others:
        if not isinstance(agents[name], dict):
            raise DeriveError(f"reviewer projection: canonical agent {_render_path([name])} is not an object, so it "
                              "cannot be neutralized")
    # (b)+(c) every canonical built-in must PROVE neutralization: no effective allow/ask leaf at any depth, and either
    # the disable vocabulary or deny-only tools+permission maps. A totality defect or an unknown leaf refuses rather
    # than being skipped, and the refusal names only the built-in plus a structural shape or an escaped key path.
    # An ABSENT built-in, or a present one that carries an allow/ask grant, is emitted neutralized with no canonical
    # field (owner decision 10/12/26). A present built-in without a grant keeps the proof rule and its required prompt.
    plain_builtins = set()
    for name in REVIEWER_BUILTINS:
        if name not in agents:  # only a MISSING key is neutral; a present null or non-object falls to the refusal below
            plain_builtins.add(name)
            continue
        agent = agents[name]
        reason = _reviewer_builtin_refusal(name, agent)
        if reason is not None:
            raise DeriveError(reason)
        if _builtin_has_grant(agent):
            plain_builtins.add(name)
            continue
        _require_prompt(f"reviewer projection: built-in agent {name}", agent)
    providers = source.get("provider") or {}
    if not isinstance(providers, dict):
        raise DeriveError("canonical config provider map is not an object, so no model reference can be resolved")
    refs = []
    for name in REVIEWER_IDENTITIES:
        provider_id, model_id = _reviewer_model_ref(picked[name].get("model"), name)
        provider = providers.get(provider_id)
        if provider_id in REVIEWER_SYSTEM_CREDENTIAL_PROVIDERS and provider_id not in providers:
            # Strictest choice: only a plain "provider/model" string is accepted here. A model OBJECT would be copied
            # verbatim into the identity entry and could carry apiKey, headers, options or baseURL past the provider scan.
            if not isinstance(picked[name].get("model"), str):
                raise DeriveError(f"reviewer identity {name}: model for provider {provider_id!r} (system credentials) "
                                  "must be a provider/model string; a model object could carry credential fields")
            continue  # system-wide credentials: no provider object, option or credential is copied for it
        if not isinstance(provider, dict):
            raise DeriveError(f"reviewer identity {name}: model {_render_model_ref(provider_id, model_id)} names "
                              f"provider {provider_id!r}, which is not a provider object in the canonical provider map")
        models = provider.get("models")
        if not isinstance(models, dict):
            raise DeriveError(f"reviewer identity {name}: model {_render_model_ref(provider_id, model_id)} names "
                              f"provider {provider_id!r}, which has no models object in the canonical provider map")
        model_entry = models.get(model_id)
        if not isinstance(model_entry, dict):
            raise DeriveError(f"reviewer identity {name}: model {_render_model_ref(provider_id, model_id)} is not "
                              "defined in the canonical provider map")
        if (provider_id, model_id) not in refs:
            refs.append((provider_id, model_id))
    for name in REVIEWER_IDENTITIES:
        prompt = _require_prompt(f"reviewer prompt for {name}", picked[name])
        if "{file:" in prompt:
            raise DeriveError(f"reviewer prompt for {name} carries a {{file:...}} reference; the reviewer root copies no files")
    emitted_providers = {}
    for provider_id, model_id in refs:
        provider = providers[provider_id]
        entry = emitted_providers.setdefault(
            provider_id, {key: json.loads(json.dumps(value)) for key, value in provider.items() if key != "models"})
        entry.setdefault("models", {})[model_id] = json.loads(json.dumps(provider["models"][model_id]))
    for provider_id, entry in emitted_providers.items():
        _scan_credentials(entry, f"provider.{provider_id}")
    union = set((source.get("permission") or {}).keys())
    for agent in agents.values():
        if isinstance(agent, dict) and isinstance(agent.get("permission"), dict):
            union |= set(agent["permission"])
    # Deny-only by construction: the reviewer agents carry no rule copied from canonical, so an inherited `allow` or
    # `ask` cannot survive into a root that must never grant anything. `task` is denied in map form as well.
    union.add("task")
    deny_keys = sorted(union)
    emitted_agents = {}
    dropped_fields = {}
    for name in REVIEWER_IDENTITIES:
        entry, dropped = _reviewer_agent_entry(name, picked[name])
        if dropped:
            dropped_fields[name] = dropped
        entry["tools"] = {"*": False, "task": False}
        entry["permission"] = {key: ({"*": "deny"} if key == "task" else "deny") for key in deny_keys}
        emitted_agents[name] = entry
    # Fresh neutralized entries for the seven built-ins. There is NO "*" row and no row for any other canonical agent:
    # the sandbox installer accepts exactly the six identities and the seven built-ins. ASYMMETRY (deliberate - do NOT "unify" these paths): the SIX reviewer
    # identities keep `_reviewer_agent_entry` and its disable/disabled/enabled REFUSAL (REVIEWER_AGENT_FIELDS has no
    # disable key and :875-882 refuses a canonical disabling flag), while the SEVEN built-ins carry disable:true BY
    # CONSTRUCTION here, on a path that never calls `_reviewer_agent_entry` (it would copy canonical rules and refuse the
    # flag). Each built-in carries disable+disabled true AND deny-only tools/permission - both, never either - and
    # disable is never substituted by `hidden`. Its canonical prompt bytes are carried verbatim and are REQUIRED (see
    # `_require_prompt`); no model/variant/description/mode/hidden key is emitted. SHAPE ONLY: the emitted deny shape is
    # asserted; runtime honoring (no tool / no aux call) is UNPROVEN here and is an S2a activation-checklist item.
    neutralized = {}
    for name in REVIEWER_BUILTINS:
        entry = {"disable": True, "disabled": True,
                 "tools": {"*": False, "task": False},
                 "permission": {key: ({"*": "deny"} if key == "task" else "deny") for key in deny_keys}}
        if name not in plain_builtins:
            # Required bytes carried verbatim; the gate above refused any missing or empty canonical prompt.
            entry["prompt"] = agents[name]["prompt"]
        neutralized[name] = entry
    emitted_agents.update(neutralized)
    config = {"$schema": source.get("$schema", "https://opencode.ai/config.json"),
              "agent": emitted_agents, "provider": emitted_providers,
              "permission": {key: "deny" for key in deny_keys},
              "plugins": [], "mcp": {}, "share": "disabled", "compaction": {"auto": False}}
    text = dump(config)
    if "{file:" in text:  # refuse-all: nothing is copied into the reviewer root, so a file reference cannot resolve
        raise DeriveError("{file:...} reference in the reviewer projection; the reviewer root copies no files, so it cannot resolve from the canonical source dir")
    # H1: the staging root and the file about to be written are both checked BEFORE any other inspection, so a symlinked
    # root (or a linked opencode.json) is diagnosed as the redirect it is rather than as a stale discovery entry.
    _refuse_unsafe_root(staging)
    refuse_unsafe_destination(staging / "opencode.json")
    refuse_unsafe_destination(staging / REVIEWER_SIDECAR_NAME)
    records = _reviewer_records_dir(target)
    if records is not None:
        legacy_names = _legacy_record_names(target)
        if legacy_names:
            raise DeriveError("the reviewer config dir holds ownership record or backup files from before the records move; "
                              "the sandbox launcher refuses any such entry there. Move them by hand to "
                              f"{_render_path([records])} (derive moves and deletes nothing): "
                              + ", ".join(_render_path([Path(target) / name]) for name in legacy_names))
    offences = reviewer_discovery_offences(target, _b1_reviewer_bytes(config), approved)
    if offences:
        detail = []
        for offence in offences:
            leftover = _leftover_scratch_reason(offence)  # never an allowlist: the entry is still refused
            detail.append(leftover if leftover is not None else _render_path([offence]))
        raise DeriveError("unexpected pre-existing config discovery entries in the reviewer root (remove them; "
                          "the projection owns only opencode.json and its ownership record): " + ", ".join(detail)
                          + "".join("; " + reason for reason in _installer_problems(target))
                          + _records_problem_note(target))
    staging.mkdir(parents=True, exist_ok=True)
    (staging / "opencode.json").write_text(text, encoding="utf-8")
    # The sidecar is written after the config INTO STAGING, then both are planned by ONE `publish` preflight and
    # installed by two atomic replaces. A crash between them leaves a mismatch (new config + stale or missing digest,
    # or old config + new digest), which the next run REFUSES: either execution order fails closed.
    (staging / REVIEWER_SIDECAR_NAME).write_text(hashlib.sha256(text.encode("utf-8")).hexdigest() + "\n",
                                                encoding="utf-8")
    notes = [f"reviewer projection: {len(REVIEWER_IDENTITIES)} asi-review-* identities and {len(refs)} referenced "
             f"model(s); only opencode.json and its {REVIEWER_SIDECAR_NAME} ownership record (no plugins, mcp, prompts, "
             "skills or vendor files)",
             f"reviewer projection: neutralized {len(REVIEWER_BUILTINS)} built-in agent(s) "
             f"({', '.join(REVIEWER_BUILTINS)}) (disable+disabled, all tools false, "
             "deny-only permission); no model, variant, description, mode or hidden key is emitted for them"]
    if others:
        notes.append(f"reviewer projection: dropped {len(others)} other canonical agent(s), none written to the "
                     "reviewer root (the sandbox accepts exactly the six identities and the seven built-ins): "
                     + ", ".join(_render_path([name]) for name in others))
    if dropped_fields:
        count = sum(len(fields) for fields in dropped_fields.values())
        detail = ", ".join(f"{name}: {', '.join(fields)}" for name, fields in sorted(dropped_fields.items()))
        notes.append(f"reviewer projection: dropped {count} canonical agent field(s) outside the allowlist "
                     f"({', '.join(REVIEWER_AGENT_FIELDS)}) ({detail})")
    return notes


def files(root):
    """-> the staged regular files (a link to one counts), relative to `root`. A stat error is a refusal, never a skip:
    `Path.is_file()` reads it as "not a file" and would drop the staged file from the publish plan silently."""
    found = []
    for path in Path(root).rglob("*"):
        try:
            info = os.stat(path)
        except (FileNotFoundError, NotADirectoryError):
            continue  # nothing there (a dangling link): not a staged file
        except OSError:
            raise DeriveError(f"cannot inspect a staged path: {_render_path([path])}") from None
        if stat.S_ISREG(info.st_mode):
            found.append(path.relative_to(root))
    return sorted(found)


def _staged_dirs(root):
    """-> every SUBdirectory of `root` (a link is not one), relative to it, sorted so a parent precedes its children."""
    return sorted(p.relative_to(root) for p in Path(root).rglob("*") if p.is_dir() and not p.is_symlink())


_SCRATCH_PREFIX = ".derive-v2-"  # the work-dir prefix this run creates, and the prefix a preflight refuses as leftover scratch


def _pin_parent(parent):
    """Open and pin `parent` as a descriptor -> (fd, (st_dev, st_ino)); the caller closes it.

    `O_DIRECTORY|O_NOFOLLOW` refuses a link and a non-directory, so the descriptor can only name a real directory. Every
    later operation of one publish is expressed relative to it (`dir_fd`), so a path swapped after the pin can redirect
    neither a read nor a rename nor a cleanup."""
    try:
        fd = os.open(str(parent), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError as err:
        raise DeriveError(f"refusing to publish into {_render_path([parent])}: the parent is not a real directory "
                          f"({err.strerror or err})") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode):
            raise DeriveError(f"refusing to publish into {_render_path([parent])}: the parent is not a directory")
    except BaseException:
        os.close(fd)
        raise
    return fd, (info.st_dev, info.st_ino)


def _parent_attached(parent, identity):
    """-> True when `parent` still lstat-resolves to the pinned directory inode (a link is never followed)."""
    try:
        info = os.lstat(parent)
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode) and (info.st_dev, info.st_ino) == identity


def _xattr_reason(fd, subject):
    """-> why the inode behind `fd` cannot be shown xattr-free, or None.

    An EMPTY list is the only clean answer. A `user.*` name on the destination, and a `system.posix_acl_access` a staged
    leaf inherits from its parent's default ACL, are both refused. A check that cannot run is a refusal too: an unchecked
    inode is not an xattr-free one, and the projection never writes extended attributes."""
    try:
        names = os.listxattr(fd)
    except (OSError, TypeError) as err:
        return (f"{subject} cannot be checked for extended attributes "
                f"({getattr(err, 'strerror', None) or err}); an unchecked file is refused")
    if names:
        rendered = ", ".join(repr(name) for name in sorted(names)[:4])
        return f"{subject} carries extended attribute(s) {rendered}, which the projection never writes; it is refused"
    return None


def _read_pinned_live(parent_fd, name, path):
    """-> None when `name` is absent under `parent_fd`, else its descriptor-known snapshot.

    The snapshot is `(st_dev, st_ino, size, mode, st_nlink, bytes, atime_ns, mtime_ns)`. The file is opened
    `O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC` relative to the PINNED parent and `fstat`ed BEFORE any read, so a link, a
    fifo, a directory or a shared inode is refused instead of read; both ns timestamps are captured before the `pread`
    that would bump `atime`, and the xattr check runs here so every read boundary re-checks it. Anything that cannot be
    read as one single-link, xattr-free regular file raises DeriveError naming `path`."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent_fd)
    except FileNotFoundError:
        return None
    except OSError as err:
        raise DeriveError(f"{_render_path([path])} cannot be read as a plain file ({err.strerror or err}): a link, a "
                          "directory or a special file is refused") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise DeriveError(f"{_render_path([path])} is not a regular file, so it is refused")
        if info.st_nlink != 1:
            raise DeriveError(f"{_render_path([path])} has {info.st_nlink} links, so it is not the single-link file this "
                              "publish replaces")
        reason = _xattr_reason(fd, _render_path([path]))
        if reason is not None:
            raise DeriveError(reason)
        atime_ns, mtime_ns = info.st_atime_ns, info.st_mtime_ns  # captured BEFORE the read below
        size, data, done = info.st_size, b"", 0
        while done < size:
            chunk = os.pread(fd, min(1 << 20, size - done), done)
            if not chunk:
                break
            data += chunk
            done += len(chunk)
        if len(data) != size:  # it shrank (or was truncated) while being read: the snapshot is not the file
            raise DeriveError(f"{_render_path([path])} changed while it was read; nothing was published")
        after = os.fstat(fd)  # the same inode must still describe the bytes just read (atime is not in the fingerprint)
        if _fingerprint(after) != _fingerprint(info):
            raise DeriveError(f"{_render_path([path])} changed while it was read; nothing was published")
    finally:
        os.close(fd)
    return (info.st_dev, info.st_ino, size, stat.S_IMODE(info.st_mode), info.st_nlink, data, atime_ns, mtime_ns,
            _fingerprint(info))


_ABSENT = object()  # `_bind_live` expectation: the name must not exist


def _fingerprint(info):
    """-> the whole-inode identity of an `lstat`/`fstat` result. `ctime` is included because chmod, link, xattr/ACL and
    content writes all bump it, and the same user cannot set it (a filtered field list misses each of those).
    RESIDUAL: a write inside the filesystem's coarse clock tick leaves `ctime_ns` unchanged, so it is documented, not
    closed here."""
    return (info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode), stat.S_IMODE(info.st_mode), info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _bind_live(parent, parent_fd, parent_ident, name, expected):
    """Bind `name` under the PINNED parent to `expected` (`_ABSENT` or a `_fingerprint`), or refuse.

    The stat never follows a link, so a swap, chmod, hardlink, xattr/ACL change or same-size rewrite since validation is
    a refusal. RESIDUAL (documented, not fixed): the microsecond gap between this bind and the rename is not closable with
    POSIX `rename`, and a process already holding a descriptor can still write through it; a `renameat2(RENAME_EXCHANGE)`
    binding via ctypes is a later item."""
    if not _parent_attached(parent, parent_ident):
        raise DeriveError(f"{_render_path([parent])} is no longer the directory this run pinned")
    if expected is None:  # a direct call with no plan: the parent check above is all the caller asked for
        return
    try:
        info = os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
    except FileNotFoundError:
        if expected is _ABSENT:
            return
        raise DeriveError(f"{_render_path([Path(parent) / name])} disappeared after it was validated") from None
    except OSError as err:
        raise DeriveError(f"{_render_path([Path(parent) / name])} cannot be bound to its validated state "
                          f"({err.strerror or err}); nothing further was published") from None
    if expected is _ABSENT:
        raise DeriveError(f"{_render_path([Path(parent) / name])} appeared after it was validated")
    if _fingerprint(info) != expected:
        raise DeriveError(f"{_render_path([Path(parent) / name])} changed after it was validated; nothing further was "
                          "published")


def _bind_staged(fd, ident, xattrs):
    """Bind a staged leaf: identity, a single link, and - MAIN MODE ONLY - an xattr-free inode.

    `xattrs` is False for the B3c reviewer publish, which is never newly refused for an inherited default ACL."""
    info = os.fstat(fd)
    if (info.st_dev, info.st_ino) != ident or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise DeriveError("a staged file is no longer the single-link inode this run wrote; nothing further was published")
    if xattrs:
        reason = _xattr_reason(fd, "the staged file")
        if reason is not None:
            raise DeriveError(reason)


def _refuse_scratch(parents):
    """Refuse when a destination parent ALREADY holds a derive scratch entry (prefix `.derive-v2-`).

    Both spellings are covered by the prefix: this run's `-<16 hex>` work dir and the legacy `mkdtemp` names. A parent
    that is genuinely MISSING is skipped - this preflight never creates it - and every other error fails closed, because a
    parent that cannot be listed cannot be shown scratch-free. The scope is EVERY destination parent of the run: `--target`,
    the computed Systematic HOME overlay and `--out` all publish with no approved snapshot, so none of them is exempt.
    Every scanned descriptor is closed in a `finally`."""
    for parent in sorted({Path(item) for item in parents}, key=str):
        try:
            fd = os.open(str(parent), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        except FileNotFoundError:
            continue  # absent: skipped, never created here
        except OSError as err:
            raise DeriveError(f"cannot scan {_render_path([parent])} for derive scratch entries "
                              f"({err.strerror or err}); nothing was published") from None
        try:
            entries = os.listdir(fd)
        except OSError as err:
            raise DeriveError(f"cannot list {_render_path([parent])} while scanning for derive scratch entries "
                              f"({err.strerror or err}); nothing was published") from None
        finally:
            os.close(fd)
        for entry in sorted(entries):
            if entry.startswith(_SCRATCH_PREFIX):
                raise DeriveError(f"{_render_path([parent / entry])} is a derive scratch entry left in the destination "
                                  "parent; remove it when derive is not running, then re-run")


def _staging_dir_mode(directory, staging_root, target_root):
    """-> the mode a directory this run creates takes: its STAGING counterpart's, or 0700 (owner-only) when there is none."""
    try:
        rel = Path(directory).relative_to(Path(target_root))
    except ValueError:
        return 0o700  # above the target root: no staged directory to mirror
    try:
        info = (Path(staging_root) / rel).lstat()
    except OSError:
        return 0o700
    return stat.S_IMODE(info.st_mode) if stat.S_ISDIR(info.st_mode) else 0o700


def _dir_identity(directory, mode):
    """-> (directory, (st_dev, st_ino), mode), recorded IMMEDIATELY after this run created that directory.

    The path alone is not the directory: between its `mkdir` and the final mode pass the path can be renamed aside and a
    fresh directory put in its place, and a path-based `chmod` would hand the staged mode to that substitute. The inode is
    therefore captured here, at creation, and the finalisation is bound to it."""
    info = Path(directory).lstat()
    return (directory, (info.st_dev, info.st_ino), mode)


def _finalise_dir(record):
    """Install the recorded mode on the directory this run created, through a descriptor bound to that inode.

    The directory is opened with O_DIRECTORY|O_NOFOLLOW and the open descriptor is `fstat`-checked against the recorded
    (st_dev, st_ino). A path that now names a link (`ELOOP`), has vanished (`ENOENT`) or holds another inode is a refusal
    and is NEVER chmod'd: the mode belongs to the directory this run made. The descriptor is closed on every path,
    refusals included."""
    directory, identity, mode = record
    try:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError as err:
        raise DeriveError(f"refusing to set the mode of {directory}: it is not the directory this run created "
                          f"({err.strerror or err})") from err
    try:
        info = os.fstat(fd)
        if not stat.S_ISDIR(info.st_mode) or (info.st_dev, info.st_ino) != identity:
            raise DeriveError(f"refusing to set the mode of {directory}: the path now names a different inode, "
                              "so it is not the directory this run created")
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def _create_missing_parent_dirs(dest_parent, staging_root, target_root):
    """Create the ancestors of `dest_parent` this run has to create, OWNER-WRITABLE, and return their final modes.

    `files()` yields files only, so the target's directory structure arrives through these `mkdir` calls alone: a plain
    `mkdir(parents=True)` installs 0755 under umask 022 even where the staged tree keeps 0700. Only MISSING directories are
    created - an existing one keeps its own mode and is never chmod'd - and a directory without a staged counterpart is
    created owner-only rather than world-readable. Each created directory stays owner-writable for now: a staged 0555 mode
    must not block the files still to be written into it, so `publish` installs the staged modes afterwards, deepest-first.
    -> [(directory, (st_dev, st_ino), final_mode)] identity records, captured at each `mkdir`, for this run to finalise
    once every file is in place."""
    if staging_root is None or target_root is None:
        Path(dest_parent).mkdir(parents=True, exist_ok=True)
        return []
    missing, current = [], Path(dest_parent)
    while True:
        try:
            current.lstat()
            break
        except FileNotFoundError:
            missing.append(current)
        if current.parent == current:
            break
        current = current.parent
    created = []
    for directory in reversed(missing):
        mode = _staging_dir_mode(directory, staging_root, target_root)
        directory.mkdir(mode=0o700)  # owner-writable until `publish` installs `mode`
        created.append(_dir_identity(directory, mode))  # bound to this inode, never to the path alone
    return created


def _unsafe_staged_dir_reason(path):
    """-> why `path` cannot receive a staged directory, or None. Absent and a real directory are the only safe states.

    A link is refused rather than replaced: installing a directory over it would have to delete, and `publish` never
    deletes. A non-directory is refused because the staged tree needs a directory there, not a file to overwrite."""
    linked = _linked_ancestor(path)
    if linked is not None:
        return (f"refusing to write through a symlink at {linked} "
                "(the projection owns real files at real paths)")
    try:
        info = Path(path).lstat()
    except FileNotFoundError:
        return None
    except OSError as err:
        return f"cannot stat the destination {path}: {err}"
    if not stat.S_ISDIR(info.st_mode):
        return f"refusing to publish a directory at {path}: it exists and is not a directory"
    return None


_UNAPPROVED = object()  # `_publish_file` default: no discovery snapshot, the destination is read from disk as before


def _publish_file(src, dest, fresh_mode=None, backup=None, staging_root=None, target_root=None, old=_UNAPPROVED,
                  verify=None, published=None, pin=None, planned=None, pending_dirs=None):
    """Publish `src` at `dest`.

    `old` (B3b) is the approved snapshot of `dest` (None = planned absence, else its `_read_nofollow` tuple): the publish
    is then one `_commit_group` step, descriptors only, inside the pinned parent from `pin`, and each path renamed into
    place is appended to `published`.

    Without a snapshot (main mode, B3d) the same descriptor contract applies, but the plan is the caller's `planned`
    `(kind, identity)` and the live name is validated here, in this order: the destination is re-validated, the parent
    this run `mkdir`ed still holds the recorded inode, the parent is PINNED, the live file is read through that pin
    (regular, single-link, xattr-free, both ns times captured before the read), and only then is the no-op decided. So a
    file that changed after the plan is refused instead of being skipped, and a skip prints `unchanged` - never a
    replacement. The replacement itself is one `_commit_group`: every leaf is staged and `fsync`ed (and xattr-checked)
    before the first rename, the LIVE bytes are re-checked immediately before the backup rename and again before the live
    rename, and both renames are descriptor-bound.
    -> the (directory, (st_dev, st_ino), final_mode) records created here, for `publish` to finalise once every file is in
    place."""
    # Validate BEFORE creating anything: `mkdir(parents=True)` would itself follow a link on any existing ancestor.
    refuse_unsafe_destination(dest)
    created = _create_missing_parent_dirs(dest.parent, staging_root, target_root) if old is _UNAPPROVED else []
    # Re-check NOW, after the mkdir: a parent created just above, or a link that appeared between the two calls, must be
    # refused here instead of being followed by the rename.
    refuse_unsafe_destination(dest)
    if old is not _UNAPPROVED:  # B3b: the approved snapshot, not the disk, decides what exists and what to back up
        kind = "absent" if old is None else "file"
        snapshot = old if isinstance(old, tuple) else None  # the snapshot, read ONCE into typed locals below
        snap_mode = snapshot[3] if snapshot is not None else None
        snap_bytes = snapshot[5] if snapshot is not None else None
        if kind == "file":
            mode = snap_mode if snap_mode is not None else stat.S_IMODE(dest.lstat().st_mode)
        elif fresh_mode is not None:
            mode = fresh_mode
        else:
            mode = stat.S_IMODE(Path(src).lstat().st_mode)
        leaves, steps = {dest.name: (Path(src).read_bytes(), mode)}, []
        if backup is not None and kind == "file":
            if snap_mode is None or snap_bytes is None:  # unreachable: a planned file carries its full snapshot
                raise DeriveError(f"no approved snapshot for {_render_path([dest])}; nothing was published")
            leaves[dest.name + ".old"] = (snap_bytes, snap_mode & 0o700)
            steps.append((dest.name + ".old", backup.name, None, True))
        steps.append((dest.name, dest.name, None, False))
        _commit_group(leaves, steps, dest, target_root, pin, verify or (lambda: None),
                      published if published is not None else [])
        return created

    # ---- main mode (B3d): the descriptor contract, one file at a time ----
    src, dest = Path(src), Path(dest)
    parent = dest.parent
    parent_fd, parent_ident = _pin_parent(parent)
    try:
        # 3. Parent identity: a directory THIS RUN created must still be the inode recorded at its `mkdir`. `pending_dirs`
        # is the run-wide accumulator, so a directory created for an earlier file is honoured too.
        for directory, identity, _mode in [*(pending_dirs or ()), *created]:
            if Path(directory) == parent and identity != parent_ident:
                raise DeriveError(f"refusing to publish into {_render_path([parent])}: it is not the directory this run "
                                  "created")
        # 4. Parent attachment: the path must still name the pinned inode before any read.
        if not _parent_attached(parent, parent_ident):
            raise DeriveError(f"refusing to publish into {_render_path([parent])}: the path no longer names the directory "
                              "this run pinned")
        # 5. The live name, read through the pin: regular, single-link, xattr-free; both ns times captured before the read.
        live = _read_pinned_live(parent_fd, dest.name, dest)
        planned_kind, planned_fp = planned if planned is not None else (None, None)
        if planned is None:  # no plan (a direct call): bind to the inode just read, or only check the parent
            expected = None if live is None else live[8]
        else:
            expected = _ABSENT if planned_fp is None else planned_fp
        # 6. Planned-state binding: the plan and the disk must agree, or no backup is invented and no fresh write happens.
        if planned_kind == "absent" and live is not None:
            raise DeriveError(f"{_render_path([dest])} is present now, though it was absent when the plan was made; "
                              "nothing was published")
        if planned_kind == "file" and live is None:
            raise DeriveError(f"{_render_path([dest])} is absent now, though it was a file when the plan was made; "
                              "nothing was published")
        src_info = os.stat(src)  # captured BEFORE any read of the source: a read bumps atime
        src_times = (src_info.st_atime_ns, src_info.st_mtime_ns)
        data = src.read_bytes()
        # 7. No-op ONLY after the validation above: identical bytes and the unchanged inode is a genuine no-op (no backup,
        # no write, no replacement announcement). Identical bytes under a DIFFERENT inode is a refusal.
        if live is not None and live[5] == data:
            _bind_live(parent, parent_fd, parent_ident, dest.name, expected)  # still the inode the plan validated
            print(f"[derive-v2] unchanged {dest}")
            return created
        if live is not None:
            mode = live[3]  # the destination's own mode, exactly as today (no mask: that is reviewer-only)
        elif fresh_mode is not None:
            mode = fresh_mode
        else:
            mode = stat.S_IMODE(src_info.st_mode)
        # 8. Rename path, backup-first: the live check runs before the FIRST rename (the backup) and again before the LIVE
        # rename, because the file can change in between. The staged NEW leaf carries the SOURCE's pre-read ns times (the
        # copy2 fidelity the previous model had, minus the atime the copy itself used to bump); the backup leaf carries the
        # LIVE file's pre-read times, so neither installed inode gets the timestamp of derive's own read.
        leaves = {dest.name: (data, mode, src_times)}
        steps = []
        if backup is not None and live is not None:
            leaves[dest.name + ".old"] = (live[5], live[3], (live[6], live[7]))  # the LIVE full mode, never masked
            steps.append((dest.name + ".old", backup.name, None, True))
        steps.append((dest.name, dest.name, None, False))
        tracked = published if published is not None else []

        def verify_live(names=None):
            """Before each rename: the parent is still pinned and the live name still binds to the validated state.
            `names == []` is the post-rename root-only check (the live name now holds the leaf this run renamed in)."""
            if names == []:
                if not _parent_attached(parent, parent_ident):
                    raise DeriveError(f"{_render_path([parent])} is no longer the directory this run pinned; nothing "
                                      "further was published")
                return
            _bind_live(parent, parent_fd, parent_ident, dest.name, expected)

        _bind_live(parent, parent_fd, parent_ident, dest.name, expected)  # the name still binds to the planned inode
        print(f"[derive-v2] {'replace' if live is not None else 'write'} {dest}")
        _commit_group(leaves, steps, dest, parent, {"fd": parent_fd, "ident": parent_ident}, verify_live, tracked,
                      xattrs=True)
        return created
    finally:
        os.close(parent_fd)


def _commit_group(leaves, steps, dest, target_root, pin, verify, published, xattrs=False, idents=None, before_steps=None):
    """B3c: prepare EVERY leaf of one group first, then commit its steps in order, inside the pinned root (`pin["fd"]`).

    `leaves` maps a staged leaf name to (bytes, mode) and, for a main-mode file, an optional third element
    `(atime_ns, mtime_ns)` applied to that leaf AFTER its last staged pread, then `fsync`ed, then renamed - so a bumped
    atime never reaches the installed file. `steps` lists (leaf, final name, revalidate, is_backup) in commit
    order. NOTHING is renamed until every leaf is staged, so a staging failure renames NOTHING and leaves the live files
    untouched. The work dir is created inside the pinned inode (`mkdir` with dir_fd), each leaf is staged through the work
    dir's descriptor and kept open. Before each rename `check_staged` (work dir, leaf identity, link count and bytes) and
    `_bind_staged` (identity, single link, and in MAIN mode an xattr-free inode: a parent's default ACL is inherited at
    CREATION, so an xattr-free live file proves nothing about the staged leaves) must hold, then `verify()`. Before the
    config rename, `revalidate` names the
    just-published sidecar and its staged leaf: `check()` stops covering a file once it is published, so
    `_revalidate_published` closes that gap. The rename is `os.replace(leaf, name, src_dir_fd=work_fd,
    dst_dir_fd=root_fd)`: both operands are descriptors, so a replacement tree can supply neither the content nor the place
    it lands. The backup leaves hold the SNAPSHOT bytes (owner-only: the snapshot cannot carry the original's
    ACL/xattrs, so group and other bits are never granted). Interruption outcomes: a CAUGHT error reports exactly what
    landed (the completed backups, or the file already published); an abrupt death (a signal, so no cleanup) leaves the
    work dir behind, which the next run REFUSES by name even when the live pair is valid - the P2 remediation message is
    then what the owner sees; a prepare failure renames nothing, so the live pair is unchanged; a backup-only failure
    leaves the live pair unchanged and a later run succeeds; a stop between the two live renames leaves a mismatched pair
    the next run REFUSES; after the config's rename the pair is valid and a rerun is a no-op."""
    if Path(dest.parent) != Path(target_root):  # a basename rename is only valid against the named root's own pin
        raise DeriveError(f"{_render_path([dest])} is not directly under the pinned root")
    root_fd = pin.get("fd")
    if root_fd is None:  # a bare basename with no descriptor would resolve against the caller's cwd
        raise DeriveError(f"no pinned directory for {_render_path([dest])}; nothing was published")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    work_name, work_fd, work_id = "", None, None
    staged = {}  # leaf -> (fd, (st_dev, st_ino), expected bytes)
    leaf_times = {}  # leaf -> (atime_ns, mtime_ns) or None; applied after that leaf's last staged pread

    def ident(info):
        return (info.st_dev, info.st_ino)

    def check_staged(leaf):
        work = work_fd
        if work is None:  # nothing was staged: without the work descriptor no leaf can exist
            raise DeriveError(f"nothing was staged for {_render_path([dest])}; nothing was published")
        fd, leaf_id, data = staged[leaf]
        try:
            fine = (ident(os.lstat(work_name, dir_fd=root_fd)) == work_id and ident(os.lstat(leaf, dir_fd=work)) == leaf_id
                    and os.fstat(fd).st_nlink == 1 and os.pread(fd, len(data) + 1, 0) == data)
        except OSError:
            fine = False
        if not fine:
            raise DeriveError(f"staged file for {_render_path([dest])} changed before publish; nothing further was published")
    try:
        for _ in range(16):
            work_name = ".derive-v2-" + secrets.token_hex(8)
            try:
                os.mkdir(work_name, 0o700, dir_fd=root_fd)
                break
            except FileExistsError:
                work_name = ""
        if not work_name:
            raise DeriveError("could not create a work directory inside the reviewer root")
        work_fd = os.open(work_name, flags, dir_fd=root_fd)
        work_id = ident(os.fstat(work_fd))
        for leaf, record in leaves.items():
            data, leaf_mode = record[0], record[1]
            times = record[2] if len(record) > 2 else None
            fd = os.open(leaf, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, leaf_mode, dir_fd=work_fd)
            staged[leaf] = (fd, ident(os.fstat(fd)), data)
            leaf_times[leaf] = times
            os.fchmod(fd, leaf_mode)  # the umask must not change it
            view, done = memoryview(data), 0
            while done < len(data):
                done += os.write(fd, view[done:])
            os.fsync(fd)
        if before_steps is not None:  # every leaf of THIS group is staged: run the dependent group now (Q190)
            before_steps()
        completed_backups = []
        for leaf, final, revalidate, is_backup in steps:
            if not xattrs:  # the B3c reviewer keeps its historic order: verify() then check_staged
                verify()
            check_staged(leaf)
            if callable(revalidate):
                revalidate()
            elif revalidate is not None:  # the sidecar is already published, so `check()` no longer covers it
                name, source_leaf = revalidate
                _revalidate_published(root_fd, name, staged[source_leaf][1], leaves[source_leaf][0])
            times = leaf_times.get(leaf)
            if times is not None:  # after this leaf's LAST staged pread, so the run's own read cannot install a bumped atime
                os.utime(staged[leaf][0], ns=times)
                os.fsync(staged[leaf][0])
            if xattrs:  # MAIN MODE ONLY: the B3c reviewer path keeps its previous shape byte-for-byte
                _bind_staged(staged[leaf][0], staged[leaf][1], True)  # inode identity/nlink, xattr-free
                verify()  # the live bind is the last check before the rename
            # The intended behaviour: a root detached just BEFORE this rename and one detached just AFTER it leave the same
            # end state (the approved bytes in the approved inode), and the after-case can never be prevented, so the
            # before-case is REPORTED after the fact below, not refused. Every path-resolved operand would let a
            # replacement tree supply the content or the place it lands (522a7fe published a decoy into the named root);
            # only fd/fd keeps unverified content out of every tree. RESIDUAL: POSIX has no compare-and-swap rename, so a
            # same-UID process can still change `dest` between the checks and the rename; outside derive's control (B3c).
            try:
                os.replace(leaf, final, src_dir_fd=work_fd, dst_dir_fd=root_fd)
            except OSError as err:
                verify([])  # a detached or replaced root is reported as such, with what was already published
                if is_backup:  # the live pair is untouched: only the backup path in this plan was attempted
                    done = ", ".join(_render_path([path]) for path in completed_backups) or "none"
                    raise DeriveError(f"renaming the backup {_render_path([Path(target_root) / final])} failed "
                                      f"({err.strerror}); backups completed: {done}; the live files are unchanged") from None
                landed = ", ".join(_render_path([path]) for path in published)
                if landed:  # an earlier rename landed: never report a zero publish
                    raise DeriveError(f"renaming {_render_path([Path(target_root) / final])} failed ({err.strerror}); "
                                      f"already published: {landed}; nothing further was published") from None
                raise DeriveError(f"renaming {_render_path([Path(target_root) / final])} failed ({err.strerror}); "
                                  "nothing was published") from None
            published.append(Path(target_root) / final)
            if idents is not None:
                idents[final] = staged[leaf][1]  # the inode this run renamed in, for a later revalidation
            if is_backup:
                completed_backups.append(Path(target_root) / final)
            try:
                verify([])  # the root must still be the pinned directory
            except DeriveError:
                raise DeriveError(f"{_render_path([Path(target_root) / final])} was already published into the pinned root, "
                                  f"which was moved away from {_render_path([target_root])} during publish; the pair may be "
                                  "inconsistent") from None
    except OSError as err:  # a PREPARE failure (for instance the root vanished): refuse and rename NOTHING
        verify()
        landed = ", ".join(_render_path([path]) for path in published)
        if landed:  # a LATE fault must not claim a zero publish
            raise DeriveError(f"staging for {_render_path([dest])} failed ({err.strerror}); already published: {landed}") from None
        raise DeriveError(f"staging for {_render_path([dest])} failed ({err.strerror}); nothing was published") from None
    finally:
        # Cleanup deletes only what this run PROVABLY created, with every descriptor held open until the end. Straight
        # before EACH mutation (a leaf unlink, the rmdir) the work name under the pinned root must still lstat to `work_id`
        # and the named root must still lstat to the pin; the leaf must still be its staged inode. Once an attachment check
        # fails nothing more is mutated and the rest is reported as left behind. The gap between a check and its syscall
        # remains: POSIX has no compare-and-swap unlink (B3c, non-CAS).
        left = []

        def attached():
            try:
                return (ident(os.lstat(work_name, dir_fd=root_fd)) == work_id and ident(os.lstat(target_root)) == pin["ident"])
            except (OSError, KeyError, TypeError):
                return False
        leaf_ids = {leaf: record[1] for leaf, record in staged.items()}
        work = work_fd  # one narrowed local for every descriptor use below
        mutating = work is not None
        if work is not None:
            for leaf in leaves:
                try:
                    here = ident(os.stat(leaf, dir_fd=work, follow_symlinks=False))
                except OSError:
                    continue  # already gone (renamed into place)
                mutating = mutating and attached()
                if mutating and here == leaf_ids.get(leaf):
                    try:
                        os.unlink(leaf, dir_fd=work)
                        continue
                    except OSError:
                        pass
                left.append(leaf)
        removed, rmdir_refused = False, False
        if mutating and attached():
            try:
                os.rmdir(work_name, dir_fd=root_fd)
                removed = True
            except OSError:
                rmdir_refused = True
        still_attached = work_id is not None and attached()
        for fd, _ident, _data in staged.values():  # closed last: the identity comparisons above need them held
            os.close(fd)
        if work_fd is not None:
            os.close(work_fd)
        failing = sys.exc_info()[1]
        if work_id is not None and not removed and isinstance(failing, DeriveError):
            if still_attached:
                where = ", ".join(_render_path([Path(target_root) / work_name / leaf]) for leaf in left) or _render_path([Path(target_root) / work_name])
                failing.args = (f"{failing}; left in place: {where}",)
            else:  # the work dir no longer sits where it was made: its old path is not where anything is
                failing.args = (f"{failing}; left in place in a work directory moved during publish (location unknown)",)
        elif failing is None and rmdir_refused and work_id is not None:  # published, but the scratch cleanup failed
            landed = ", ".join(_render_path([path]) for path in published) or "none"
            raise DeriveError(f"{_render_path([Path(target_root) / work_name])} could not be removed after publish; "
                              f"the files were published: {landed}; remove it when derive is not running")


def _revalidate_published(root_fd, name, staged_ident, staged_bytes):
    """B3c: re-check a leaf that was just renamed into the pinned root, before the NEXT live rename.

    `check()` verifies only approved files this run has NOT published, so after the sidecar's rename the sidecar is no
    longer covered by it. Immediately before the config rename this opens `name` under `root_fd` (`O_NOFOLLOW`, and
    `O_NONBLOCK` so a fifo planted at the name cannot block the open), `fstat`s it, and requires a REGULAR file before any
    read, the staged leaf's inode, `st_nlink == 1`, and the staged bytes; it then re-lstats the name and requires that
    same inode. Any mismatch refuses, so a sidecar replaced between its rename and the config's rename leaves the old
    config in place. The interval between the re-lstat and the config's rename is still non-CAS (POSIX has no
    compare-and-swap rename): narrowed, never closed."""
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=root_fd)
    except OSError as err:
        raise DeriveError(f"the published {_render_path([name])} cannot be revalidated ({err.strerror}); "
                          "the config was not published") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):  # opened without blocking, and never read: a fifo is refused right here
            raise DeriveError(f"the published {_render_path([name])} is not a regular file; the config was not published")
        fine = ((info.st_dev, info.st_ino) == staged_ident and info.st_nlink == 1
                and os.pread(fd, len(staged_bytes) + 1, 0) == staged_bytes)
        # The descriptor proves what was READ, so the name must still resolve to that inode; otherwise the bytes read
        # belong to a file the config no longer sits beside.
        try:
            now = os.lstat(name, dir_fd=root_fd)
            fine = fine and (now.st_dev, now.st_ino) == (info.st_dev, info.st_ino)
        except OSError:
            fine = False
    except OSError:
        fine = False
    finally:
        os.close(fd)
    if not fine:
        raise DeriveError(f"the published {_render_path([name])} changed after it was renamed into place; "
                          "the config was not published")


def _claim_path(path):
    """-> `path` normalised (absolute, `.`/`..` collapsed) for path-COMPONENT comparison, never following a link.

    `abspath` collapses `.`/`..` lexically and leaves a link visible as itself; the per-destination preflight has already
    refused every link on the path, so this only normalises the same location for comparison."""
    return Path(os.path.abspath(str(path)))


def _overlapping_publish_paths(planned):
    """-> refusal text when two plans of ONE run claim the same path or one claim contains the other, or None.

    Two plans can name one path with no symlink anywhere: a `--target` ending in `home` makes the computed Systematic
    HOME destination equal to the primary tree's own `<target>/.config/opencode/systematic.jsonc`, and one tree's
    destination can be another's planned backup. This preflight is the last point at which nothing has been written: at
    publish time the first entry would already have created the path and the second would replace it.

    An ANCESTOR/DESCENDANT relation between two claims is refused as well, across every pairing of destination and
    backup: a file at `<root>/x` leaves the plan for `<root>/x/y` without a directory to create, and the other write
    order lands `os.replace` on a directory. The test is `Path.parents` membership, so `<root>/foo` and `<root>/foobar`
    are siblings, not an overlap."""
    claims, refusals = [], []
    for src, dest, _staging, _target, _kind, backup in planned:
        for path, role in ((dest, "destination"), (backup, "backup")):
            if path is None:
                continue
            claim = f"the {role} staged from {src}"
            normalized = _claim_path(path)
            earlier = next((entry for entry in claims if entry[0] == normalized), None)
            if earlier is not None:
                refusals.append(f"{path} is claimed twice: {earlier[2]} and {claim}")
                continue
            for other_normalized, other_path, other_claim in claims:
                if normalized in other_normalized.parents or other_normalized in normalized.parents:
                    refusals.append(f"{path} ({claim}) and {other_path} ({other_claim}) overlap: one is a path "
                                    "component of the other, so publishing it leaves the other without a directory "
                                    "to land in")
            claims.append((normalized, path, claim))
    return "; ".join(refusals) or None


def publish(pairs, apply, stamp=None, fresh_mode=None, mirror_dirs=False, approved=None):
    """See `_publish`. Owns the pinned-parent descriptor of a reviewer run (B3b) and closes it on every exit."""
    pin = {}
    try:
        return _publish(pairs, apply, stamp, fresh_mode, mirror_dirs, approved, pin)
    finally:
        if pin.get("fd") is not None:
            os.close(pin["fd"])
        if pin.get("records", {}).get("fd") is not None:
            os.close(pin["records"]["fd"])


def _publish(pairs, apply, stamp, fresh_mode, mirror_dirs, approved, pin):
    """Plan EVERY destination of the run in one preflight, then publish it: one stamp, one refusal point.

    `pairs` is [(staging_root, target_root)] for every tree the run publishes into (the primary V2 root, the computed
    Systematic HOME, and the legacy --out subtree). Each destination and, for a file that will be replaced, its
    `<name>.bak-<stamp>` backup is validated HERE, across all trees and with the single stamp the whole run uses, before
    the first byte is published anywhere. Validating per tree would let a refusal in a later tree (an overlay or a backup
    path) arrive after an earlier tree had already been updated; this is the ordering the run promises instead.

    ONE PATH, ONE PLAN: every destination and every planned backup is claimed by exactly one plan of the run, so a
    destination repeated across trees, a destination that is another plan's backup, and a backup that is another plan's
    destination are all refused here, naming both paths and sources; so is a claim that CONTAINS another claim or sits
    inside it (see `_overlapping_publish_paths`).

    `mirror_dirs` is the LEGACY --out POLICY, scoped to that publication: its staged SUBdirectories are created if absent,
    empty ones included, and take their staged mode - but ONLY when this run creates them. A destination directory that
    already existed keeps its own mode and is never chmod'd: the round-7 `copystat`/`copytree`-fidelity rule is superseded
    because it loosened a deliberately restricted directory. `--target` never had that semantics - it has always been this
    file-only sync - so it stays at `mirror_dirs=False` and is unchanged. A link or a non-directory in a directory's place
    is refused, never written through or deleted. The staged ROOT is not mirrored: its mode is `mkdtemp`'s 0700, a
    staging artifact rather than a source mode, so an existing `--out` root keeps its own mode.

    Validation is `_unsafe_destination_reason` in lstat grade, so a link anywhere on the path, a non-file destination and
    a hardlinked inode are all refused rather than written through.
    Nothing is deleted: a destination the staging tree does not carry is left alone. Each publish is executed by
    `_publish_file`, which stages inside its own destination parent because `os.replace` requires the same filesystem -
    one shared temp dir would break across trees or mounts - and which takes its backup path FROZEN from this plan.

    `approved` (B3b, reviewer only, one pair) is the discovery snapshot of the two owned files. It is re-verified through
    `_verify_approved` before planning, before the no-op decisions, and before each write; the no-op test and the backup use
    its CAPTURED bytes and modes, so a pair that matches only now is never an approved replacement.
    """
    stamp = stamp or datetime.now().strftime("%Y%m%dT%H%M%S.%f")
    written = []  # paths already renamed into place by this run (the reviewer pair), escaped in a late refusal

    records = approved.get("records_dir") if approved is not None else None  # Q190: where the record and backups live
    rpin = {}
    if records is not None:
        pin["records"] = rpin
    owned = ([name for name in approved if name not in ("root", "records_root", "records_dir")]
             if approved is not None else [])

    def check(names=None):
        """Verify `names`, by default EVERY approved file this run has not yet published (skipped ones included)."""
        if approved is None:
            return
        if names is None:
            done = {path.name for path in written}
            names = [name for name in owned if name not in done]
        try:
            if records is None:
                _verify_approved(pairs[0][1], approved, names, pin)
            else:
                _verify_approved(pairs[0][1], approved, [n for n in names if n != REVIEWER_SIDECAR_NAME], pin)
                _verify_approved(records, approved, [n for n in names if n == REVIEWER_SIDECAR_NAME], rpin)
        except DeriveError as err:
            if written:
                raise DeriveError(f"{err}; already published: {', '.join(_render_path([path]) for path in written)}; the "
                                  "pair may be inconsistent until the next derive run, which fails closed") from None
            raise DeriveError(f"{err}; nothing was published") from None

    def with_landed(err):
        """-> `err`, naming the paths this run already renamed into place; never a zero-publish claim once one landed."""
        if not written:
            return err
        return DeriveError(f"{str(err).replace('; nothing was published', '')}; already published: "
                           f"{', '.join(_render_path([path]) for path in written)}; the tree may be inconsistent: "
                           "check the named paths and re-run derive")
    if approved is not None:
        if approved["root"] is not None:
            _pin_root(pairs[0][1], approved["root"], pin)  # the one pin: the inode discovery saw
        elif not apply:
            pin["dry"] = True  # nothing exists and nothing is written
        if records is not None:
            if approved["records_root"] is not None:
                _pin_root(records, approved["records_root"], rpin)
            else:
                rpin["dry"] = True  # absent at discovery: created 0700 below on apply, then pinned
        if "fd" in pin or pin.get("dry"):  # an absent root is pinned after this run's own mkdir, below
            check()
    planned, refusals, directories, fingerprints = [], [], [], {}
    if records is not None:  # the records dir gets the same lstat-grade root check as the config dir
        root_reason = _unsafe_root_reason(records)
        if root_reason is not None:
            refusals.append(root_reason)
    for staging, target in pairs:
        for rel in files(staging):
            src, dest = Path(staging) / rel, Path(target) / rel
            if records is not None and Path(rel).name == REVIEWER_SIDECAR_NAME:
                dest = records / rel  # the record lives beside config/, never inside it
            reason = _unsafe_destination_reason(dest)
            if reason is not None:
                refusals.append(reason)
                continue
            if approved is not None:  # B3b: the APPROVED snapshot plans the backup, never a transient live state
                kind = "absent" if approved[dest.name] is None else "file"
            else:  # ONE observation yields both the kind and the fingerprint the publish binds to
                try:
                    info = os.lstat(dest)
                except FileNotFoundError:
                    kind = "absent"
                except OSError as err:  # a state this run cannot see is refused, never swallowed into "no identity"
                    refusals.append(f"cannot stat the destination {dest}: {err}")
                    continue
                else:
                    kind = "file" if stat.S_ISREG(info.st_mode) else "other"
                    fingerprints[dest] = _fingerprint(info)
            backup = None
            if kind == "file":  # only a replaced file gets a backup beside it, and only the PLAN may name it
                backup = dest.with_name(dest.name + ".bak-" + stamp)
                if records is not None:
                    backup = records / backup.name  # every reviewer backup lives in derive-records, never beside the config
                backup_reason = _unsafe_destination_reason(backup)
                if backup_reason is not None:
                    refusals.append(backup_reason)
                    continue
            planned.append((src, dest, Path(staging), Path(target), kind, backup))
        if mirror_dirs:
            # Same tree only, so these cannot collide with a file claim: one path is a file or a directory in a tree,
            # never both. A refusal here precedes every write, like the file refusals above.
            for rel in _staged_dirs(staging):
                directory = Path(target) / rel
                reason = _unsafe_staged_dir_reason(directory)
                if reason is not None:
                    refusals.append(reason)
                    continue
                directories.append((directory, None, stat.S_IMODE((Path(staging) / rel).lstat().st_mode)))
    if refusals:
        raise DeriveError("refusing to write into the target tree: " + "; ".join(refusals))
    overlap = _overlapping_publish_paths(planned)
    if overlap:
        raise DeriveError("refusing to publish: " + overlap)
    # B3d: a leftover scratch entry means an earlier run of THIS tool died inside this destination parent, so the parent's
    # contents are not the plan's. Scoped to every destination parent of the run - the primary tree, the computed
    # Systematic HOME and --out all publish with no approved snapshot - and run before any publish work and before the
    # no-op decisions. It never creates a missing parent and it deletes nothing.
    if approved is None:  # MAIN MODE ONLY: the reviewer path keeps its fbdabae behaviour (its discovery screen covers it)
        _refuse_scratch([entry[1].parent for entry in planned])
    pending_dirs = []  # (directory, (st_dev, st_ino), staged mode) created by this run; identity captured at its mkdir
    if apply:
        # Every refusal is behind us. Directories first, OWNER-WRITABLE and NOT yet at their staged mode: a staged
        # directory may be read-only (0555) and the files below must still be writable into it, so each staged mode is
        # installed in one last pass, deepest-first. Only directories this run CREATES are finalised; one that already
        # existed keeps its own mode whatever it is (see the docstring above).
        for staging, target in pairs:
            if approved is not None and approved["root"] is not None:
                continue  # a pinned root is never re-created
            created = _create_missing_parent_dirs(Path(target), Path(staging), Path(target))
            pending_dirs += created
            if approved is not None:  # the one pin for a root absent at discovery: the inode this run's mkdir created
                mine = [record for record in created if Path(record[0]) == Path(target)]
                if not mine:
                    raise DeriveError(f"reviewer root {_render_path([target])} was not created by this run (it appeared after discovery)")
                _pin_root(target, mine[0][1], pin)
        for directory, _planned, mode in directories:
            reason = _unsafe_staged_dir_reason(directory)  # lstat-grade: re-checked next to the write
            if reason is not None:
                raise DeriveError(reason)
            if not os.path.lexists(directory):  # existence decided BEFORE the mkdir: never chmod another run's directory
                directory.mkdir(mode=0o700)
                pending_dirs.append(_dir_identity(directory, mode))
        if records is not None and approved["records_root"] is None:
            try:
                records.mkdir(mode=0o700)
                info = os.lstat(records)
            except OSError as err:
                raise DeriveError(f"cannot create the records directory {_render_path([records])} ({err.strerror}); "
                                  "nothing was published") from None
            if not stat.S_ISDIR(info.st_mode):
                raise DeriveError(f"{_render_path([records])} is not a directory; nothing was published")
            if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
                raise DeriveError(f"the records directory {_render_path([records])} was not created 0700 and owner-owned; "
                                  "nothing was published")
            rpin.pop("dry", None)
            _pin_root(records, (info.st_dev, info.st_ino), rpin)
    check()
    entries = []
    for entry in planned:
        src, dest, _staging, _target, kind, _backup = entry
        if approved is not None:
            kind = "absent" if approved[dest.name] is None else "file"
            if kind == "file" and approved[dest.name][5] == src.read_bytes():
                continue  # identical to the APPROVED bytes: no write, no backup
        entries.append(entry)
    group = []
    for index, (src, dest, staging, target, kind, backup) in enumerate(entries):
        if approved is None:  # main mode decides the no-op INSIDE `_publish_file`, after the pinned live read
            if not apply:
                if kind == "file" and dest.read_bytes() == src.read_bytes():
                    print(f"[derive-v2] unchanged {dest}")  # a dry run never announces a no-op as a replacement
                    continue
                print(f"[derive-v2] would {'replace' if kind == 'file' else 'write'} {dest}")
                continue
            try:
                pending_dirs += _publish_file(src, dest, fresh_mode=fresh_mode, backup=backup, staging_root=staging,
                                              target_root=target, old=_UNAPPROVED, verify=check, published=written,
                                              pin=pin, planned=(kind, fingerprints.get(dest)),
                                              pending_dirs=pending_dirs)
            except (DeriveError, OSError) as err:  # never report "nothing published" once something landed
                if not written:
                    raise
                raise with_landed(err) from None
            continue
        print(f"[derive-v2] {'would ' if not apply else ''}{'replace' if kind == 'file' else 'write'} "
              f"{_render_path([dest])}")
        if not apply:
            continue
        group.append((src, dest, staging, target, kind, backup))
    if apply and group:  # B3c: the reviewer pair is ONE prepare-all / commit-in-order group
        if approved is None:  # unreachable: group is only appended-to when approved is not None
            raise DeriveError("publish group reached without an approved snapshot; nothing was published")
        check()  # the decision-to-staging check for the WHOLE pair, before any leaf is staged
        if records is not None:
            _commit_with_records(group, approved, records, pin, rpin, fresh_mode, check, written, with_landed)
        else:
            leaves, steps, sidecar_leaf = {}, [], None
            for src, dest, _staging, _target, kind, backup in group:
                old = approved[dest.name]
                if backup is not None and kind == "file":  # the old generation comes from the snapshot, never from disk
                    if not isinstance(old, tuple):  # a planned file always carries its discovery snapshot
                        raise DeriveError(f"no approved snapshot for {_render_path([dest])}; nothing was published")
                    snap_mode, snap_bytes = old[3], old[5]
                    leaves[dest.name + ".old"] = (snap_bytes, snap_mode & 0o700)
                    steps.append((dest.name + ".old", backup.name, None, True))
                if dest.name == REVIEWER_SIDECAR_NAME:
                    sidecar_leaf = dest.name
            for src, dest, _staging, _target, kind, _backup in group:
                old = approved[dest.name]
                if kind == "file" and not isinstance(old, tuple):  # a planned file carries its discovery snapshot
                    raise DeriveError(f"no approved snapshot for {_render_path([dest])}; nothing was published")
                mode = old[3] if kind == "file" else (fresh_mode if fresh_mode is not None
                                                      else stat.S_IMODE(Path(src).lstat().st_mode))
                leaves[dest.name] = (Path(src).read_bytes(), mode)
            for src, dest, _staging, _target, kind, backup in group:
                revalidate = ((REVIEWER_SIDECAR_NAME, sidecar_leaf)
                              if dest.name == "opencode.json" and sidecar_leaf is not None else None)
                steps.append((dest.name, dest.name, revalidate, False))
            try:
                _commit_group(leaves, steps, group[0][1], group[0][3], pin, check, written)
            except (DeriveError, OSError) as err:  # a rename inside already landed: never a zero-publish claim
                if not written:
                    raise
                raise with_landed(err) from None
    if apply:
        # Only now: every directory this run CREATED takes its staged mode, DEEPEST-FIRST (children before parents) so a
        # directory its own mode leaves read-only has already received its files and its own finalisation. The mode is
        # installed through a descriptor bound to the inode recorded at creation (`_finalise_dir`), never by path.
        for record in sorted(pending_dirs, key=lambda item: len(Path(item[0]).parts), reverse=True):
            try:
                _finalise_dir(record)
            except (DeriveError, OSError) as err:  # the files already landed: the refusal must name them
                if not written:
                    raise
                raise with_landed(err) from None
    if not apply:
        print("[derive-v2] dry-run - nothing was written. Re-run with --apply to write.")


def _commit_with_records(group, approved, records, pin, rpin, fresh_mode, check, written, with_landed):
    """Q190: the reviewer pair when the ownership record lives in `derive-records/` beside `config/`.

    Two commits in the legacy order, each inside its own pinned directory: every backup and then the record (records
    dir), then the config (config dir). A stop between them leaves the live
    files unchanged or a mismatched pair, which the next run refuses, exactly as when both lived in one directory. Before
    the config rename the published record is revalidated through the records pin."""
    idents = {}
    config = [item for item in group if item[1].name != REVIEWER_SIDECAR_NAME]
    record = [item for item in group if item[1].name == REVIEWER_SIDECAR_NAME]

    def plan(parts):
        """`parts` is [(items, backups, new)]; the backups and new files of every part are staged together."""
        leaves, steps = {}, []
        for items, backups, new in parts:
            for src, dest, _staging, _target, kind, backup in items:
                old = approved[dest.name]
                if backups and backup is not None and kind == "file":
                    if not isinstance(old, tuple):
                        raise DeriveError(f"no approved snapshot for {_render_path([dest])}; nothing was published")
                    leaves[dest.name + ".old"] = (old[5], old[3] & 0o700)
                    steps.append((dest.name + ".old", backup.name, None, True))
                if new:
                    if kind == "file" and not isinstance(old, tuple):
                        raise DeriveError(f"no approved snapshot for {_render_path([dest])}; nothing was published")
                    mode = old[3] if kind == "file" else (fresh_mode if fresh_mode is not None
                                                          else stat.S_IMODE(Path(src).lstat().st_mode))
                    leaves[dest.name] = (Path(src).read_bytes(), mode)
                    steps.append((dest.name, dest.name, None, False))
        return leaves, steps

    def run(dest, root, part_pin, parts):
        leaves, steps = plan(parts)
        if not steps:
            return
        try:
            _commit_group(leaves, steps, dest, root, part_pin, check, written, idents=idents)
        except (DeriveError, OSError) as err:  # a rename inside already landed: never a zero-publish claim
            if not written:
                raise
            raise with_landed(err) from None

    def commit_records():
        # every backup (config and record) first, then the record; a file this run does not replace has no step
        run(records / REVIEWER_SIDECAR_NAME, records, rpin, [(config, True, False), (record, True, True)])

    def revalidate_record():
        if record and REVIEWER_SIDECAR_NAME in idents:
            _revalidate_published(rpin["fd"], REVIEWER_SIDECAR_NAME, idents[REVIEWER_SIDECAR_NAME],
                                  Path(record[0][0]).read_bytes())
    if not config:
        commit_records()
        return
    # FAIL-CLOSED ORDER: the config leaf is staged FIRST (its group is the outer one); the records group is then staged
    # and committed from inside it, and the config is renamed last. A failure while staging the config, or any record
    # destination, therefore leaves the live record and config exactly as they were.
    leaves, steps = plan([(config, False, True)])
    steps = [(name, final, revalidate_record, False) for name, final, _r, _b in steps]
    try:
        _commit_group(leaves, steps, config[0][1], config[0][3], pin, check, written, idents=idents,
                      before_steps=commit_records)
    except (DeriveError, OSError) as err:
        if not written:
            raise
        raise with_landed(err) from None


def sync(staging, target, apply):
    """Publish one staging tree into one target (a single-tree `publish`, kept as the tests' entry point)."""
    return publish([(staging, target)], apply)


SYSTEMATIC_HOME_REL = Path(".config") / "opencode" / "systematic.jsonc"


def systematic_home_dest(target):
    """-> the file the Systematic overlay is published at inside the server HOME (`HOME=<target parent>/home`)."""
    return Path(target).parent / "home" / SYSTEMATIC_HOME_REL


def refuse_unsafe_systematic_home(staged_overlay, target):
    """Validate the Systematic HOME destination BEFORE the run's first write, on the STAGED content.

    `main` publishes the V2 root and the overlay in ONE preflight, so a refusal raised while planning the overlay would
    arrive after the primary plan was accepted: the command would report failure while the run had written. The overlay's
    destinations are therefore planned here, ahead of every write, and a refusal leaves the primary tree absent/unchanged.

    The test is the STAGED tree, never the source: `resolve_file_refs` can materialise systematic.jsonc into staging from
    the live V1 root even when global-config/ does not carry it, so gating on the source would miss exactly the overlay
    that does get published. `staged_overlay` is the staged `systematic.jsonc` path (or None when staging has none).

    The server HOME root is checked too: the publish would `mkdir` it, so a `home` that exists as a non-directory (or a
    link) fails there - the same partial-write shape, refused here instead."""
    if staged_overlay is None:
        return
    home_root = Path(target).parent / "home"
    overlay = systematic_home_dest(target)
    # These two paths are COMPUTED from --target, never named by the user, so the overlap guard that `main` applies to
    # the named --target/--out does not cover them. A `--target <X>/opencode` whose `<X>/home` IS $HOME (or sits inside a
    # V1/reviewer/derived root) would otherwise publish the overlay into a protected config root - no symlink required.
    # The overlay FILE is checked first because it is the actual write; the HOME ROOT is checked too because the publish
    # creates it, so a protected `home` is the same partial-write shape.
    for computed in (overlay, home_root):
        overlap = protected_overlap(computed, roots=(*V1_ROOTS, REVIEWER_ROOT, DEFAULT_ROOT))
        if overlap:
            raise DeriveError(f"the Systematic HOME overlay is computed at {computed} (derived from --target, never "
                              f"user-named): {overlap}")
    _refuse_unsafe_root(home_root)
    refuse_unsafe_destination(overlay)


def stage_systematic_home(staging, home_staging):
    """Materialise the STAGED overlay into `home_staging` under the relative path the server HOME needs -> bool.

    Returns False when the staged tree carries no `systematic.jsonc`. The bytes come from STAGING, so a `{file:...}` copy
    that `resolve_file_refs` materialised is what gets published, not the source's view of it."""
    overlay = Path(staging) / "systematic.jsonc"
    if not overlay.is_file():
        return False
    dest = Path(home_staging) / SYSTEMATIC_HOME_REL
    dest.parent.mkdir(parents=True)
    shutil.copy2(overlay, dest)
    return True


def sync_systematic_home(staging, target, apply):
    """Systematic reads its user config from $HOME/.config/opencode, whatever XDG_CONFIG_HOME says, and the V2 sandbox does not
    grant the V1 tree. The V2 launcher therefore runs the server with HOME=<config root>/home; put the overlay there.

    Kept as a single-tree entry point for callers that publish only the overlay; `main` does not use it, because the
    overlay must be planned in the SAME preflight as the primary tree (see `publish`)."""
    with tempfile.TemporaryDirectory() as home_staging:
        if not stage_systematic_home(staging, home_staging):
            return
        sync(home_staging, Path(target).parent / "home", apply)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--sandbox-repo", help="the agent-sandbox-integration checkout (required unless --reviewer, which needs no tool table)")
    ap.add_argument("--out")
    ap.add_argument("--target")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--reviewer", action="store_true", help="derive only the six asi-review-* identities into the reviewer root (default ~/.local/share/opencode-v2-reviewer/config/opencode)")
    ap.add_argument("--root-path", help="final location of the V2 config root, used in the fork's file:// entry (default: the --target, or ~/.local/share/opencode-v2/config/opencode); ignored with --reviewer")
    ap.add_argument("--gentle-ai-skills-dir", help="the root whose skills/ dir gentle-ai owns; a fallback copy source only (default: ~/.config/opencode)")
    ap.add_argument("--rate-limit-fork-source", help="the directory the fork's bytes are copied from (default: ~/.local/share/opencode-v2/plugin-sources/opencode-rate-limit-fallback-mapped); the spec URI only names the entry")
    args = ap.parse_args(argv)
    if args.reviewer:
        if args.out and args.target:
            ap.error("give at most one of --out or --target with --reviewer")
        chosen = args.out or args.target or str(REVIEWER_TARGET)
        if "OPENCODE_CONFIG_DIR" in os.environ:  # it would point the reviewer runtime at another config dir; name it, never its value
            print("[derive-v2] refused: OPENCODE_CONFIG_DIR is set in the environment; unset it before deriving the reviewer root", file=sys.stderr)
            return 2
        overlap = protected_overlap(chosen)
        records_path = _reviewer_records_dir(chosen)
        if overlap is None and records_path is not None:
            overlap = protected_overlap(records_path)  # the computed derive-records path is a destination too
        if overlap:
            print(f"[derive-v2] refused: {overlap}", file=sys.stderr)
            return 2
        try:
            with tempfile.TemporaryDirectory() as tmp:
                # R-H1: `--out` stages into a temporary directory and publishes through `publish`/`_publish_file`, exactly
                # like `--target`. Writing in place would truncate the destination and follow a final-component link, so a
                # `--out` onto a symlinked opencode.json could write through it; the publish path refuses the link instead.
                approved = {}
                notes = build_reviewer(args.source, tmp, Path(chosen), approved)
                for line in notes:
                    print(f"[derive-v2] note: {line}")
                # A reviewer config root holds review credentials' shape and is secret-adjacent, so a file created where
                # nothing existed is written 0600 instead of inheriting 0644 from the staging copy under umask 022.
                publish([(tmp, Path(chosen))], True if args.out else args.apply, fresh_mode=0o600, approved=approved)
            print(f"[derive-v2] ok: reviewer projection staged in {chosen} (six identities, seven neutralized built-ins; no plugins, mcp, prompts or skills)")
            return 0
        except DeriveError as err:
            print(f"[derive-v2] refused: {err}", file=sys.stderr)
            return 2
    if not args.sandbox_repo:
        ap.error("the following arguments are required: --sandbox-repo")
    if bool(args.out) == bool(args.target):
        ap.error("give exactly one of --out or --target")
    sources = {
        "gentle_ai_skills_dir": Path(args.gentle_ai_skills_dir) if args.gentle_ai_skills_dir else None,
        "rate_limit_fork_source": Path(args.rate_limit_fork_source) if args.rate_limit_fork_source else None,
    }
    # In --out mode `build` runs in a temp dir, so its own containment check cannot see --out: check the real --out path here,
    # before anything else, against the same copy sources `build` would use.
    if args.out:
        try:
            refuse_overlapping_copy_sources(args.out, [
                Path(GENTLE_AI_SKILLS_DIR if sources["gentle_ai_skills_dir"] is None else sources["gentle_ai_skills_dir"]),
                Path(RATE_LIMIT_FORK_SOURCE if sources["rate_limit_fork_source"] is None else sources["rate_limit_fork_source"]),
            ])
        except DeriveError as err:
            print(f"[derive-v2] refused: {err}", file=sys.stderr)
            return 2
    # The main branch writes its OWN root (default or --root-path), so that root is not a protected root here; the V1
    # trees and the reviewer root are, in either direction, and a link into one of them must not be a way in.
    for candidate in (args.out, args.target):
        if candidate:
            overlap = protected_overlap(candidate, roots=(*V1_ROOTS, REVIEWER_ROOT))
            if overlap:
                print(f"[derive-v2] refused: {overlap}", file=sys.stderr)
                return 2
            chosen, source = Path(candidate).resolve(), Path(args.source).resolve()
            if chosen.is_relative_to(source) or source.is_relative_to(chosen):
                print(f"[derive-v2] refused: the destination {chosen} overlaps the source {source}", file=sys.stderr)
                return 2
    # The Systematic HOME file depends only on the parent folder, so a sibling of the live root would replace the live file.
    if args.target and Path(args.target).resolve() != DEFAULT_ROOT.resolve() and \
            systematic_home_dest(Path(args.target).resolve()) == systematic_home_dest(DEFAULT_ROOT.resolve()):
        print(f"[derive-v2] refused: {args.target} is beside the live config root, so this run would replace the live Systematic overlay; "
              "use a target in another folder", file=sys.stderr)
        return 2
    try:
        if args.out:
            # The legacy --out branch derives into a temporary directory and publishes through the SAME preflight as
            # --target: the out subtree is a real publication target, so its protected-root overlap and every destination /
            # backup path are validated before the first byte is written anywhere. Deriving straight into --out would
            # truncate it in place and write through a link, which is what the staged publish refuses.
            subtree_overlap = protected_overlap(args.out, roots=(*V1_ROOTS, REVIEWER_ROOT, DEFAULT_ROOT))
            if subtree_overlap:
                raise DeriveError(f"the --out staging tree is {args.out}: {subtree_overlap}")
            _refuse_unsafe_root(args.out)
            with tempfile.TemporaryDirectory() as tmp:
                notes, warnings, count = build(args.source, args.sandbox_repo, tmp, args.root_path or DEFAULT_ROOT, **sources)
                for line in notes:
                    print(f"[derive-v2] note: {line}")
                for line in warnings:
                    print(f"[derive-v2] WARNING: {line}")
                publish([(tmp, Path(args.out))], True, mirror_dirs=True)  # copytree-grade directory policy (see publish)
            print(f"[derive-v2] ok: {count} sandbox tools all have an explicit rule; staged in {args.out}")
            return 0
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as home_staging:
            # ONE preflight for the whole run: the primary tree and the computed Systematic HOME are planned together,
            # with one stamp, so a refusal on either (or on any backup path) leaves NO tree written. `build` only ever
            # writes into this temp staging tree, so the gate below still precedes every destination write.
            notes, warnings, count = build(args.source, args.sandbox_repo, tmp, args.root_path or args.target, target_root=Path(args.target).resolve(), **sources)
            for line in notes:
                print(f"[derive-v2] note: {line}")
            for line in warnings:
                print(f"[derive-v2] WARNING: {line}")
            # The gate reads the ACTUAL staged set, so a systematic.jsonc that only arrived through `{file:...}`
            # (materialised by resolve_file_refs) is covered - the source's own contents would not show it.
            staged_overlay = Path(tmp) / "systematic.jsonc"
            refuse_unsafe_systematic_home(staged_overlay if staged_overlay.is_file() else None, args.target)
            pairs = [(tmp, Path(args.target))]
            if stage_systematic_home(tmp, home_staging):
                pairs.append((home_staging, Path(args.target).parent / "home"))
            publish(pairs, args.apply)
        return 0
    except DeriveError as err:
        print(f"[derive-v2] refused: {err}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
