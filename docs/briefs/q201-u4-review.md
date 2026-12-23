# Diff review brief: staged assess and START with a path consent (Q201 U4)

Review the diff `git diff HEAD^ HEAD` in this worktree (tree dd6d546d89aaefc6e378f20b253525e2219e82d9). HEAD^ holds U1, U2 and U3, which are already reviewed. Review only; do not change code and do not run tests.
Spec: `docs/specs/q201-staged-review-spec.md`, S12 to S18, section 5, tests T5, T6, T7 and T10.
Test evidence (affected files, 0 fail): q201-staged-start 40, q174-consent-binding 79, review-consent 118, q173-host-review-consent 51, sandbox-tool-contract 26, and 8 more files.

Interpretations that Tier 2 accepted. Judge each one:
1. A staged assess also needs the `reviewStart` orchestrator guard, because it makes a clone.
2. A START from a clone path without `stage` cannot use a path record. It works with an exact-tree record.
3. A staged assess accepts and ignores `committedOnly`.

Look first at:
1. A START that spends a path record although a changed path is outside the signed list, or was not read.
2. An `await` between the scope check and the `RESERVED` write, or a refusal that writes or spends.
3. A path record that a plain-root start, a direct start or a clone-path start can spend.
4. A chain of another project or worktree, or an attempt that is not the latest one.
5. A request value (label, paths, tree, clone path, base) that becomes an authority.
6. A tool text or document that gives the agent a wrong instruction.

Risk: high (consent guard, protected paths).
Threat model: in scope: a confused agent that starts a review on content outside the approved work, starts more reviews than approved, or uses a consent of another project, worktree or chain label. Out of scope: hostile local users, a compromised broker, races that need a hostile process.

Give for each S#: MET or NOT MET with file and line. Give each finding with a concrete input and the wrong result. Write a SECURITY section. Put findings beyond the threat model under OUT_OF_SCOPE; they do not block. End with PASS or FLAWS_FOUND.
