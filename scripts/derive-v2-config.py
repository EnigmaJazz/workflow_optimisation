#!/usr/bin/env python3
"""Derive the OpenCode V2 config root from global-config/ (queue Q46).

  derive-v2-config.py --source global-config --sandbox-repo ~/agent-sandbox-integration --out DIR
  derive-v2-config.py --source global-config --sandbox-repo ... --target ~/.local/share/opencode-v2/config/opencode [--apply]

global-config/ stays the single source of truth. The V2 root differs only where V2 requires it:
  * `plugin` becomes `plugins`; registry pins become `~x.y.z` patch ranges (the guarded auto-update job moves them);
    the rate-limit fork becomes a DIRECTORY entry (V2 does not load a single-file path) pointing at a copy under
    <root>/vendor/; the auto-update fork and V1-only packages are dropped and reported; anything else needs a decision.
  * tui.json is not carried over (V2 reads cli.json; tui.jsonc is never migrated).
Permissions are NOT rewritten: the V1 policy denies the sandbox and host tools globally and grants them per agent, and the
V2 fragment (global allow/ask) would weaken that. Instead the V2 rule "a tool with no rule is silently allowed" is checked:
every tool of the sandbox tool table needs an explicit rule, and an agent that allows an approval tool is reported.

--out writes a staging tree. --target compares against a live V2 root and, with --apply, copies it in: a differing file gets
a timestamped .bak first, nothing is deleted, and the V1 config directories are refused. Without --apply it only reports.
"""
import argparse
import json
import re
import shutil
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


# Plugin versions that V2 runs ahead of the shared (V1-compatible) source pin, so V1 stays untouched as the rollback path.
# V2 may run a newer plugin than the shared source pins (V1, the rollback path, keeps the source pin). AFT 0.63.x is needed on OpenCode
# 2.2.1+ (0.62.0 registers no tools there: 'a.ref', cortexkit/aft#1141; fixed upstream, so scripts/patch-aft-v2-schema.py is not needed).
# 0.63.4 could not start inside the V2 nono profile (its storage lease opened "/", docs/upstream/aft-storage-lease-root-open.md);
# 0.63.5 fixes that (cortexkit/aft#1245) and starts under the profile (checked 2026-11-01; 0.63.4 fails the same probe).
# 0.66.0 checked 2026-11-18 under nono with a copy of the V2 profile (aft_outline, aft_inspect outside the project); 0.64 rebuilds the index store and 0.66 the call graph once; per the release notes (untested) the pre-0.64 index folders stay until `aft cache prune-legacy`, so a rollback to 0.63.5 reuses them (docs/upgrades/opencode-v2-operations.md rollback row).
V2_PLUGIN_VERSIONS = {"@cortexkit/aft-opencode": "0.66.0"}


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
            version = V2_PLUGIN_VERSIONS.get(m.group("name"), m.group("version"))
            if version != m.group("version"):
                notes.append(f"{m.group('name')}: V2 runs {version} (the shared source pins {m.group('version')} for V1)")
            out.append(f"{m.group('name')}@~{version}")
    return out, notes


def scan_tools(sandbox_repo):
    """The sandbox tool table: {tool: asks for approval in code}."""
    tools = {}
    for path in sorted((Path(sandbox_repo) / "opencode/plugins/lib").glob("tool-specs-*.ts")):
        parts = re.split(r"\n  ([a-z_]+): defineTool\(\{", path.read_text(encoding="utf-8"))
        for i in range(1, len(parts), 2):
            tools[parts[i]] = bool(re.search(r"ask\(", parts[i + 1]))
    return tools


# (agent, approval tool) pairs the owner decided should be allowed outright even though V2 will not prompt for them.
# Empty: the owner reversed the 2026-10-30 orchestrator host_review_start allow on 2026-11-22 (Q173 S3 requires "ask"
# for every agent that can call it). Anything that allows an approval tool is reported.
INTENDED_APPROVAL_ALLOWS = set()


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
            effect = rules.get(tool, permission.get(tool))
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
        if updated != permission["read"]:
            permission["read"] = updated
            fixed.append(name)
    return [f"secret-file read denies re-applied after the agent-level read rule for {len(fixed)} agent(s): {', '.join(sorted(fixed))}"] if fixed else []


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


def build(source_dir, sandbox_repo, staging, root_path, gentle_ai_skills_dir=None, target_root=None, rate_limit_fork_source=None):
    """`root_path` is where the V2 root will LIVE (it names the fork's file:// entry); it is never a copy source.
    `target_root` is the existing V2 root to fall back on for a skill, and is None when there is none (--out mode)."""
    source_dir, staging = Path(source_dir), Path(staging)
    gentle_ai_skills_dir = Path(GENTLE_AI_SKILLS_DIR if gentle_ai_skills_dir is None else gentle_ai_skills_dir)
    fork_source = Path(RATE_LIMIT_FORK_SOURCE if rate_limit_fork_source is None else rate_limit_fork_source)
    # A source inside staging copies a half-written file onto itself; staging inside a source writes into the tree being read.
    staging_resolved = staging.resolve()
    candidates = [gentle_ai_skills_dir, fork_source]
    if target_root is not None:
        candidates.append(Path(target_root))
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved == staging_resolved or resolved.is_relative_to(staging_resolved):
            raise DeriveError(f"the copy source {resolved} is inside the staging tree {staging_resolved}")
        if staging_resolved.is_relative_to(resolved):
            raise DeriveError(f"the staging tree {staging_resolved} is inside the copy source {resolved}")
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
    for name in COPY_DIRS:
        if (source_dir / name).is_dir():
            shutil.copytree(source_dir / name, staging / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.bak*", "__pycache__"))
    notes += carry_gentle_ai_skills(source_dir, gentle_ai_skills_dir, staging, target_root=target_root)
    notes += resolve_file_refs((source_dir / "opencode.json").read_text(encoding="utf-8"), source_dir, staging)
    return notes, warnings, len(tools)


def files(root):
    return sorted(p.relative_to(root) for p in Path(root).rglob("*") if p.is_file())


def sync(staging, target, apply):
    stamp = datetime.now().strftime("%Y%m%dT%H%M%S.%f")
    for rel in files(staging):
        src, dest = Path(staging) / rel, Path(target) / rel
        if dest.is_file() and dest.read_bytes() == src.read_bytes():
            continue
        action = "replace" if dest.is_file() else "write"
        print(f"[derive-v2] {'would ' if not apply else ''}{action} {dest}")
        if apply:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.is_file():
                shutil.copy2(dest, dest.with_name(dest.name + ".bak-" + stamp))
            shutil.copy2(src, dest)
    if not apply:
        print("[derive-v2] dry-run - nothing was written. Re-run with --apply to write.")


def sync_systematic_home(staging, target, apply):
    """Systematic reads its user config from $HOME/.config/opencode, whatever XDG_CONFIG_HOME says, and the V2 sandbox does not
    grant the V1 tree. The V2 launcher therefore runs the server with HOME=<config root>/home; put the overlay there."""
    overlay = Path(staging) / "systematic.jsonc"
    if not overlay.is_file():
        return
    with tempfile.TemporaryDirectory() as home_staging:
        dest = Path(home_staging) / ".config/opencode/systematic.jsonc"
        dest.parent.mkdir(parents=True)
        shutil.copy2(overlay, dest)
        sync(home_staging, target.parent / "home", apply)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", required=True)
    ap.add_argument("--sandbox-repo", required=True)
    ap.add_argument("--out")
    ap.add_argument("--target")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--root-path", help="final location of the V2 config root, used in the fork's file:// entry (default: the --target, or ~/.local/share/opencode-v2/config/opencode)")
    ap.add_argument("--gentle-ai-skills-dir", help="the root whose skills/ dir gentle-ai owns; a fallback copy source only (default: ~/.config/opencode)")
    ap.add_argument("--rate-limit-fork-source", help="the directory the fork's bytes are copied from (default: ~/.local/share/opencode-v2/plugin-sources/opencode-rate-limit-fallback-mapped); the spec URI only names the entry")
    args = ap.parse_args(argv)
    if bool(args.out) == bool(args.target):
        ap.error("give exactly one of --out or --target")
    if args.target:
        target = Path(args.target).resolve()
        for v1 in V1_ROOTS:
            if target == v1 or v1 in target.parents:
                print(f"[derive-v2] refused: {target} is inside the V1 tree", file=sys.stderr)
                return 2
    sources = {
        "gentle_ai_skills_dir": Path(args.gentle_ai_skills_dir) if args.gentle_ai_skills_dir else None,
        "rate_limit_fork_source": Path(args.rate_limit_fork_source) if args.rate_limit_fork_source else None,
    }
    try:
        if args.out:
            # --out has no existing V2 root, so there is no target to fall back on: a skill absent from the repo and the
            # gentle-ai dir refuses. --root-path defaults to the live V2 root here and is NEVER a copy source.
            notes, warnings, count = build(args.source, args.sandbox_repo, args.out, args.root_path or DEFAULT_ROOT, **sources)
        else:
            with tempfile.TemporaryDirectory() as tmp:
                notes, warnings, count = build(args.source, args.sandbox_repo, tmp, args.root_path or args.target, target_root=Path(args.target).resolve(), **sources)
                for line in notes:
                    print(f"[derive-v2] note: {line}")
                for line in warnings:
                    print(f"[derive-v2] WARNING: {line}")
                sync(tmp, args.target, args.apply)
                sync_systematic_home(tmp, Path(args.target), args.apply)
            return 0
    except DeriveError as err:
        print(f"[derive-v2] refused: {err}", file=sys.stderr)
        return 2
    for line in notes:
        print(f"[derive-v2] note: {line}")
    for line in warnings:
        print(f"[derive-v2] WARNING: {line}")
    print(f"[derive-v2] ok: {count} sandbox tools all have an explicit rule; staged in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
