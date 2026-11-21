# Q173 Codex D1 spec: agent-originated consent grant

Dispatch ctx_c67460309680, message msg_d716807f2a16 (seq 768).

Traced the agent grant from the plugin schema through broker passthrough to provider START and acknowledgement, and prepared the requested specification in the final response for Tier 2 to save. The chosen mechanism is a broker-held single-use owner-answer request authenticated through the existing owner-only sandboxctl credential, alongside unchanged broker-resolved Q162 pre-approvals; current host permission prompts do not supply broker-verifiable owner evidence. No files changed and no tests or builds ran; implementation, SECURITY review, owner deployment and broker restart remain, with an estimated two sub-400-line slices.
