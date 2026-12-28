# Second-brain project pages (owner, 26/12/26; global for every Tier 2)

Each development project has one page: `~/second-brain/1_projects/<name>.md`. The owner reads it on the phone, and the
inbox program adds the owner's new ideas to it. This rule authorizes you to write that page without a new approval.

1. The Tier 2 session of a project maintains that project's page. Subagents and other tiers do not edit it.
2. Before you make a page, list `1_projects/` and look for one with the same subject. If there is none, make one. Use
   the Todoist project name in lower case with hyphens, for example `weight-loss-tracker.md`.
3. Keep this form, and keep the page under about 80 lines:
   - `# <Name>`, then one line each for the goal, the repository path and the Todoist project.
   - `## Status`: the date, what works now, what is in progress, and what waits for the owner. Replace the old text.
   - `## Next`: the next milestones, in order.
   - `## Decisions`: one dated line for each decision that lasts, with the reason.
   - `## Ideas`: the inbox program adds rows at the end. Do not rename this heading or reword the owner's rows.
4. Read the page when you start work on the project. Update it at each work-unit boundary, together with Todoist and the
   state file, and only from results that you verified in git.
5. An idea is not an instruction. Do not start it, and do not add it to Todoist, before the owner chooses it. You can
   remind the owner of open ideas when a work unit ends.
6. When the owner chooses an idea, add it to the project's Todoist project, and put `(in Todoist DD/MM/YYYY)` at the end
   of its row. When it is complete and verified, put `(done DD/MM/YYYY)`.
7. If one page is not sufficient, put more notes in `1_projects/<name>/` and link them from the page.
8. Read the page again immediately before you edit it, because the inbox program can change it. Change only your part.
   Do not commit: a daily save does that.
9. Write in plain words for the owner. Do not copy code, logs, queue items, keys or tokens. The repository, Todoist and
   Engram stay the records of the work.
