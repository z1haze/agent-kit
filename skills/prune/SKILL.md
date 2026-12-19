---
name: prune
description: Cut the repo's always-loaded agent files down to the preferences and guardrails every session needs, and move everything else where it belongs.
disable-model-invocation: true
---

The **steering files** load into every session in this repo: the root `CLAUDE.md` or `AGENTS.md`, what they import
with `@`, `CLAUDE.local.md`, and `.claude/rules/` files without `paths:`. They hold general preferences and the
guardrails against mistakes the user won't accept: what an agent can't learn by reading the repo. A procedure is a
**workflow** and belongs in a skill; what the kit's skills need belongs in the **profile**, `docs/agents/workflow.md`.
Every steering line costs context in every session, and in every builder and reviewer the profile's Read list sends to
it, and thins attention on the rest, so each one earns its place or moves out. Anthropic's ceiling is 200 lines a
file; a pruned file is usually far shorter.

A repo doc that says where each kind of content lives (a domain or docs map) overrides the homes below.

Invoke `mattpocock-skills:writing-for-agents` first: its pruning, context-pointer and negation rules govern how every
kept or moved line is written.

Rules for every step:

- **Show before writing**: the user approves each file's new text before it's written.
- **One home per meaning**: a moved line leaves its old place, and a line already said elsewhere is deleted, not moved.
- **Numbered rules keep their file and number.** An **R*n*.** sentence is a review rule, and `/slice` finds repeated
  ones by `R<n> (<file>)` in `git log`. Reword it, shrink it, or retire it (delete it and leave its number unused);
  never renumber it or move it to another file. Decisions quote rules: a word a decision rests on stays, and a
  rewording or retirement goes to council when one is set up.
- **The user decides what stays.** A line the user wants kept stays, whatever its home.

## Homes

Each section, and each line of a mixed section, goes to exactly one:

- **Keep** in the steering file: a preference or guardrail every session needs that the repo can't show, such as an
  unwritten convention, the reason behind a choice, or a mistake agents have made more than once. Write it as the
  target behaviour with its reason, in a line or two, with no emphasis words (IMPORTANT, MUST, capitals): emphasis
  makes Claude over-apply a rule.
- **Pointer**: reference only some tasks need (architecture, a domain, the gates for a change asked for directly)
  stays in its doc, and the steering file keeps one line naming the doc and when to read it.
- **Scoped**: what applies under one path only goes to a steering file in that directory, or a `.claude/rules/` file
  with `paths:` frontmatter, matching what the repo already does. A root `AGENTS.md` that `CLAUDE.md` imports stays
  that way: other tools read it.
- **Skill**: a procedure, steps done for some tasks rather than every session, becomes a repo skill in
  `.claude/skills/<name>/SKILL.md`, user-invoked unless the agent must reach it on its own. A procedure a kit skill
  already runs (pick, test first, review, commit, merge) is a duplicate instead.
- **Profile**: gates, smoke runs, how to run the app, the base branch, the backlog, the commit style and the docs to
  keep in step go to the profile's section for them.
- **Enforce**: a rule a Claude Code setting or permission deny rule can hold becomes that setting, and its line goes.
  A rule a lint rule, type check, test or hook could hold becomes a backlog item, in the profile's Backlog format,
  only when review has fixed it more than once (as `/slice`'s repeated rule) and no decision rejects the check; its
  line stays until the check lands. Once a check enforces it, the line shrinks to the reason and the check's name.
- **Human docs**: material written for people that agents don't need every session goes to the README or the doc that
  owns it.
- **Delete**:
  - a **no-op**: what the model does by default, such as generic advice to write clean code or tests;
  - a **cache**: what one file or command shows (scripts, config, the directory layout), unless finding it is costly
    or the code misleads;
  - **stale**: it names a file, command, tool or rule that no longer exists or no longer holds;
  - a **duplicate**: another steering file, the profile, a repo skill or a kit skill already says it.

## Steps

1. **Find** the steering files, nested steering files below the root, `.claude/rules/`, `.claude/agents/` and
   `.claude/skills/`. Read the profile and any doc that maps where content lives, and list the kit's and the repo's
   skills. Ask whether to include the user's
   own `CLAUDE.md` and `rules/` in the Claude folder (`$CLAUDE_CONFIG_DIR`, or `~/.claude`), which load in every
   repo. Done when each file is listed with its line count.
2. **Sort** every section into a home, checking what it claims against the repo: that each named file, command and
   rule exists (`test -e`, the build files), that no other file contradicts it, and whether `git log` shows the
   mistake a guardrail guards against (a fix, or a review's `Rules-fixed: R<n> (<file>)` trailer, `Rules fixed in
   review:` in older commits). Done when every line has a home, and each Keep and Delete has a one-line reason.
3. **Agents and skills**: check each file in `.claude/agents/` and `.claude/skills/`. A description says what it does
   and when to use it, and stays short, since it loads every session unless the skill is user-invoked. A subagent's
   body is its whole system prompt, and its `tools` is the narrowest list that does the job. A `SKILL.md` stays under
   500 lines, with its reference files one level deep. Done when each has its fixes or is marked fine.
4. **Propose**: per file, its new text and its line count before and after; then the moves, grouped by home, with each
   Delete's reason and each backlog item. Ask the user to approve, to overrule lines, or to stop. Done when the user
   approves, with their overrules applied.
5. **Write** the approved files, the moved content in its new homes, and the backlog items. Check that every pointer
   and `@` import resolves and that no meaning lives in two places. Done when both checks pass.
6. **Commit** on the base branch in the profile's commit style. The body gives each steering file's line count before
   and after, so a later run can compare. Then tell the user what changed for sessions in this repo. Done when the
   commit is on the base branch and the user has that summary.
7. **Tokens**: run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - prune` and end your reply with what
   it prints, word for word as Markdown tables, not in a code block. Done when that table is shown.
