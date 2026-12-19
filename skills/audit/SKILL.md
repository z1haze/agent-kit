---
name: audit
description: Review what several slices changed together, for what a per-slice review can't see, and fix what's confirmed.
disable-model-invocation: true
argument-hint: "[full]"
---

An **audit** runs as the profile's `## Audit` **Every** says. Each slice was already reviewed on its own, so an audit
doesn't review the code again; it looks for what only shows across slices:

- **consistency**: two slices solving the same kind of thing two ways, or naming one concept two ways;
- **duplication**: logic, helpers or tests repeated across the changes;
- **drift**: docs, ADRs, the glossary or the decisions saying something the code no longer does;
- **dead code**: code, config, tests or decisions lines nothing reaches any more;
- **rules**: a rule broken in code no slice review saw (a shared file several slices edited).

Read the repo's **profile**, `docs/agents/workflow.md`, first. Its gates, smoke runs, actors, tracker and commit style
apply below. With no profile, tell the user to run `/agent-kit:setup`, which drafts one, and stop.
**Green**, the **rules**, the **criteria**, the **decisions** and the **review contract** are as `/slice` defines them
(`${CLAUDE_PLUGIN_ROOT}/skills/slice/SKILL.md`).

The **scope** is `git diff <last audit commit>`, the newest commit with any message line starting with the profile's
Audit commit prefix (`git log <base> -1 -E --grep='^<prefix>'`), since a host's merge or squash may rewrite the subject.
With no audit commit yet, it is the last three slices, counted as the profile's Slices since the last audit says. The
whole codebase only with the argument `full`, and only when the user asks: a whole-codebase review keeps finding one
more thing, which is why the default is the scope.

## Auto mode

`/agent-kit:audit auto` is how `/agent-kit:auto` runs an audit unattended; `full` never runs this way. Every step
holds, but the decider (`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`) stands in for the user at Settle, at any stuck
review, and at Merge, which asks no permission. Its answers are recorded in the notes and the decisions. A
`needs owner` finding is deferred to a backlog item holding the question, not parked: the audit still merges. End
with one line, `PHASE: <done audit | failed: <why>> audit/<date> — <one line>`.

## Steps

1. **Branch**: on the base branch with a clean tree, `git checkout -b audit/<yyyy-mm-dd>`. On an existing `audit/`
   branch, resume from its notes in `.audit-notes.md` (untracked, deleted at Merge).
2. **Setup**: state the scope and its commit range in one line.
3. **Areas**: use the areas in `docs/agents/audit-areas.md`, limited to those holding scoped files. When it's missing,
   split the codebase into three to six areas, each small enough for one agent to read whole, and write them there; a
   new path outside every area joins the closest one in that file. Docs, ADRs and the glossary belong to the area
   whose code they describe, never an area of their own: drift only shows with the doc and its code in one review.
4. **Review**: group the scoped areas into as few reviews as one reviewer can read whole, diff plus the callers it
   touches (roughly 1,500 changed lines per review); merge areas that share files or concepts first, since
   consistency and duplication only show inside one review. A scope under that is a single review. Run the review
   contract once per group, at most three groups at a time (a group starts when another finishes), with the target the
   scope's diff limited to the group's paths, and as the intent the five things this skill looks for (listed above), so
   it reviews only those. Keep its ledger in the notes. Done when every group's contract stops at agreed or stuck.
5. **Nits**: collect the scope's declined nits (`git log <last audit commit>..<base> --format=%B | grep -E
   '^(Declined-nit|declined nit):'`, the second the form older commits used) and the findings its slices rejected
   (the decisions lines added in the scope), and group them by class: one kind of defect, such as a comment that
   went stale, a name unlike its neighbours' or a missing edge test. A class
   with two or more lines that no decisions line already rules on gets a proposed outcome: a lint or type check, as a
   backlog item done when the check fails on one of those lines' code as it was; a numbered rule, when no tool can
   check it and it should be fixed; or, when it shouldn't, a class line in the decisions' `general.md`, `<class>: not a
   finding — <reason>`, which review then applies to every later one. Done when every such class has a proposed
   outcome.
6. **Settle** with the user every nit class from step 5, every confirmed finding an actor would notice, every drift
   where it's unclear whether the code or the doc is right, every one too big for this branch (it needs its own grill,
   or reshapes a module), and whatever the contract left stuck: as a table with one row each, an example (state and
   actions → what the actor sees) and the proposed outcome, chosen by the criteria. An outcome is a fix, no change, or
   **deferred**: a backlog item written the way `/idea` writes one, its decisions line reading `deferred to <item>`.
   Record each outcome in the decisions. When the code is right and an ADR is what drifted, replace the ADR as
   `mattpocock-skills:domain-modeling`'s ADR format says: a new ADR for the decision the code now holds, the old
   approach under its Considered Options, the old ADR deleted. Proceed on the rest without asking. Done when every such
   finding has an agreed outcome.
7. **Prune**: when the repo is still on one `docs/agents/decisions.md`, split it into `docs/agents/decisions/` as
   `/slice` defines them, filing each line by the area it touches (a section named for a slice or a date is no area:
   file its lines one by one), and delete the old file. Remove each decisions line whose code is gone (a class line
   names none and stays), move each line filed in the wrong area to its own, and cut each to the finding and its
   reason. Done when every line but a class line still names live code, and each sits in its area's file.
8. **Smoke**: run every one of the profile's Smoke runs. A failure is a finding; fix it under the contract. Done when
   every run passes.
9. **Merge**: show, and ask permission:
   - every gate and smoke run with its result;
   - each group's review contract report; every deferred item and every unverified risk;
   - every line added to the rules and decisions, and every nit class with its outcome;
   - the proposed commit message, an audit commit in the profile's Commits style.

   On yes: commit, `git checkout <base>`, `git merge --ff-only audit/<yyyy-mm-dd>`. A change to the kit itself (its
   skills, criteria or probes) is never edited in the plugin's install folder: list it in the report as a proposal for
   the kit's repo.
10. **Tokens**, outside Auto mode, once the audit merges or stops: run `python3 -I
    ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - audit` and end your reply with what it prints, word for word as
    Markdown tables, not in a code block: the audit's tokens and estimated cost, its subagents and seats included.
    Done when that table is shown.

A rule broken in more than one audit is a gap: propose making it a lint or type check in the gates, done when it fails
on the code an earlier audit fixed, as it was; or, when no tool can check it, a clearer rule. When the user overrules
a proposal for a reason that would apply again, propose it as a rule or a criterion, as the criteria's **Recording**
says.
