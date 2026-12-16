---
name: architecture
description: Scan the code changed since the last scan for deepening opportunities with evidence, rank them by council, and add the top ones to the backlog.
disable-model-invocation: true
---

An **architecture scan** finds where the code that recent slices kept changing would be easier to change as a deeper
module, and turns the best of those into backlog items that `/slice` builds. It runs `mattpocock-skills`'
`improve-codebase-architecture` method without its interactive ends: candidates are ranked by council instead of picked
by the user, and they become backlog items instead of a grilling session. A scan that finds nothing with evidence says
so and stops.

Read the repo's **profile**, `docs/agents/workflow.md`, first. With no profile, tell the user to run `/agent-kit:setup`
and stop. Its `## Architecture` section gives **Max items** (default 2) and **Pass score** (default 7); its Commits
section gives the **Architecture commit**. The **decisions** are as `/slice` defines them
(`${CLAUDE_PLUGIN_ROOT}/skills/slice/SKILL.md`).

The **log** is `docs/agents/architecture.md`: a `## Scans` list (date, commit range, result, one line each) and a
`## Parked` list (each candidate that didn't make the backlog: its files, its score, why, and its evidence). Create it
with those headings the first time.

The **method** is Matt's skill folder: find it with
`find "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins" -path '*improve-codebase-architecture/SKILL.md'`, newest version.
Missing: tell the user to install `mattpocock-skills` (`/agent-kit:setup` step 2) and stop.

## Auto mode

`/agent-kit:architecture auto` is how `/agent-kit:auto` runs a scan unattended. Every step holds, except: skip the
HTML report, and at Approve the passing candidates up to Max items are approved without asking, since council already
ranked them; the decider (`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`) settles only a candidate the seats split on,
and one it can't is parked in the log. End with one line,
`PHASE: <done architecture | failed: <why>> - — <the items added, or nothing>`.

## Evidence

A candidate is **real** only with evidence of friction in the scope, each item cited by commit, file:line or path:

- **churn**: its files changed in three or more slices across this scope and the two before it (the log's Scans
  ranges), at least one of them in this scope;
- **spread**: one slice in the scope had to change several of its modules for one concept (`git log --stat`);
- **untestable**: a spec's test plan row marked can't produce, or a Shape design change, that it would remove;
- **found**: a review finding, an audit finding deferred as too big, or a decisions line (an unverified risk, a
  rejection) that points at it.

"It could be deeper" with none of these is imagined: drop it, however good the design looks. A parked candidate comes
back only with evidence newer than its parking.

## Steps

1. **Scope**: on the base branch with a clean tree. The scope is `<last architecture commit>..HEAD` (the newest commit
   with any message line starting with the Architecture commit prefix: `git log <base> -1 -E --grep='^<prefix>'`), or
   the last 50 commits when there is none. State the range and the number of slices in it in one line.
2. **Explore**: read the method's `SKILL.md`, then call the Skill tool with `mattpocock-skills:codebase-design`. Run
   the method's **1. Explore** yourself in the scope's hot spots, after reading the glossary, the ADRs, the decisions
   and the log's Parked list. This replaces the subagent the method spawns: you check each candidate against the code
   anyway, so a subagent has most of the same files read twice. Use one when the hot spots are too large to read in this
   session, giving it those docs and the Evidence section above. Note each candidate as: files, problem, solution,
   benefits (locality, leverage, what tests improve), strength (`Strong`, `Worth exploring`, `Speculative`), the
   evidence, and any ADR it contradicts. Drop each candidate without evidence, and each one the decisions or a parked
   line already settles. A candidate the backlog already holds is not new: drop it, add its evidence to that item's
   detail, and name it in the scan's line as `confirmed`. None left: go to step 6 with the result `nothing with
   evidence`.
3. **Rank**: invoke `agent-kit:council` with the ranking brief below and the profile's Paid seats cap. On `council
   unavailable`, spawn two `agent-kit:reviewer` agents in parallel with the brief and the lens `ranking`, on the model
   and effort `${CLAUDE_PLUGIN_ROOT}/reference/models.md` gives them. Act on each reply as it arrives: check every claim
   about the code before using it. A candidate's **score** is its lowest seat score; the seats **split** on it when
   their scores are 3 or more apart. It **passes** at the Pass score or above, with no split and evidence every seat
   verified. Done when every seat has replied or is `no reply`; with fewer than two replies, nothing passes.
4. **Report**: write a self-contained HTML report to `${TMPDIR:-/tmp}/architecture-scan-<timestamp>.html`, built as the
   method's `HTML-REPORT.md` says, open it, and give the absolute path. Passing candidates come first, by score, each
   card adding its evidence and each seat's score and reason; the rest follow, collapsed, marked parked or split. Its
   last section is the proposal: the passing candidates up to Max items, or "no change". With nothing passing, skip the
   report.
5. **Approve**: show the proposal as a table (rank, candidate in glossary terms, score, seats agree or split, strength)
   and, under it, each item as `/idea` would write it: the backlog's format, marked `architecture`, placed where the
   profile's Pick rule puts it, with its card (files, problem, solution, benefits, evidence, seat scores) where the
   Backlog section says detail goes. Ask for one of: approve, pick some, edit one, or reject one with a reason.
   A rejection whose reason a later scan would need goes to the decisions; offer an ADR when the reason is a design
   decision, as `mattpocock-skills:domain-modeling`'s format says. Done when every proposed item is approved or
   rejected.
6. **Record**: write the approved items and their detail, every candidate that didn't pass (or was cut by Max items)
   to Parked, and the scan's line to Scans, ending `next scan after <n> slices`: the profile's **Every**, or twice it
   when this scan added no item, since a scan that finds nothing worth building says the code is keeping its depth.
   `/slice` reads that line to know when the next scan is due. Remove each Parked line whose files are gone. Commit on
   the base branch with the Architecture commit's subject, so `/slice` counts slices from it. Tell the user the result
   in one line: the items added; or, when candidates had evidence but none passed, `None passed: <each candidate, its
   seat scores>; next scan after <n> more slices.`; or `No candidates with evidence; next scan after <n> more slices.`
7. **Tokens**, outside Auto mode: run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - architecture`
   and end your reply with what it prints, word for word as Markdown tables, not in a code block: the scan's tokens and
   estimated cost, its subagents and seats included. Done when that table is shown.

## Ranking brief

Fill in the `<…>` and send it word for word to every seat.

```
Advise only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <abs path>  Scope: <commit range>
Read first: <the profile's Read list>, <the decisions for the candidates>, docs/agents/architecture.md, the ADRs under docs/adr/
Candidates:
<C1..Cn: files, problem, solution, benefits, evidence>

For each candidate, first check its evidence in the code and git history. Then score it 0-10: how much easier the
next changes to these files get (the churn and spread its evidence shows), against what it costs (files and modules
touched, new names, tests to move), on this scale: 9-10, the friction shows in most slices of the scope and the
backlog's next items land in these files; 7-8, the evidence shows the next change here would touch fewer modules or
tests than it does today; 4-6, real friction but small, one-off, or off the backlog's path; 1-3, the depth is already
there or the gain is cosmetic. Score 0 when its evidence doesn't hold, when it contradicts an ADR or a decisions line
without naming what changed since, or when it adds a module, seam or adapter with one caller today.

Reply, one line per candidate:
C<n> SCORE: <n>/10 EVIDENCE: verified | not found: <what> REASON: <one line, in the codebase-design vocabulary>
```
