"""Check the deployed V2 nono profile still grants the worktree .codegraph path (queue Q126, section 9c).

usage: v2-codegraph-grant-check.py <profile.json>
Prints one line: clean|error <TAB> detail. Exit 0 for clean, 1 for error. Read-only.

CodeGraph in a worktree session needs write access to <worktree>/.codegraph. An accidental profile edit that drops the
grant makes it read-only without notice. Exact string membership in filesystem.allow; the literal $HOME spelling only."""
import json
import sys

GRANT = "$HOME/ai-workspace/worktrees/*/*/.codegraph"


def reject(name):
    raise ValueError(f"non-standard JSON constant {name}")


def problem(path):
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.loads(handle.read(), parse_constant=reject)
    except (OSError, ValueError) as exc:
        return f"cannot read the nono profile {path}: {exc}"
    fs = data.get("filesystem") if isinstance(data, dict) else None
    allow = fs.get("allow") if isinstance(fs, dict) else None
    if not isinstance(allow, list):
        return f"{path} has no filesystem.allow list"
    if GRANT not in allow:
        return f"{path} filesystem.allow lacks {GRANT}"
    return None


def main(argv):
    if len(argv) != 2:
        print("error\tusage: v2-codegraph-grant-check.py <profile.json>")
        return 1
    err = problem(argv[1])
    if err:
        print(f"error\t{err}")
        return 1
    print(f"clean\tfilesystem.allow grants {GRANT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
