# Subagent models (Q197, owner 22/12/26)

The main agent selects the model for each subagent whose definition has no `model` (for example
`general-purpose`, `claude`, `Plan`). Set the `model` parameter of the Agent tool on each such call.
If you do not set it, the subagent uses the default model of the session.

| Task | `model` |
|---|---|
| Find, read, list or collect facts; run a given command and report | `haiku` |
| Write code or documents from a clear spec; add tests; routine checks | `sonnet` |
| Plan, judge or compare designs; high-risk logic; a fault that a first fix did not clear | `opus` |

1. This rule is the owner's permission to select `opus` from a Sonnet main session for the last row.
2. Select `fable` only when the owner asks for it.
3. Do not override an agent definition that has a `model`. If a task needs a different model, use an
   agent without one.
4. A `fork` always uses the model of the main agent.
5. This rule selects a model only. It does not permit more subagents than the task needs.
