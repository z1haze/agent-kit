# Review contract

The one definition of how a review runs and when it stops, for `/slice`'s review and `/audit` alike. Whoever reviews
(a council, or the fallback reviewers), the brief, the finding format, the verification and the stop
rule below are the same, so every run judges findings the same way.

## Settings

The repo sets these in its profile's `## Review` section; one it leaves out takes the default. A setting the user
states for this run, in their own words (e.g. "until each reviewer scores at least 9/10", "up to 5 rounds", "spend up
to $5"), overrides the profile's for this run only; the rest keep the profile's or the default. State each override
in the first round's mode line and in the report.

| Setting | Default | Used by |
|---|---|---|
| **Max rounds** | 3 | Stop |
| **Pass score** | none | Stop: every reviewer's score must reach it |
| **Also required** | none | Stop: each condition listed (e.g. "smoke passes") must hold |
| **Paid seats** | none | Council: the most a review may spend on paid seats, e.g. `up to $3`; none means no paid seats |

## Who reviews

Check once, at the first round, and state the mode and the breadth in one line:

- **Council**: invoke the kit's `agent-kit:council` skill with the brief below as its request, filled in, and the
  **Paid seats** cap. It returns
  each seat's verdict, score and findings in the format below, or `council unavailable` when the user has no council
  configured or none of its seats can run.
- **Fallback**: when council replies `council unavailable`, spawn agents of type `agent-kit:reviewer` in parallel,
  one per lens, each with the brief below plus its lens, on the model and effort
  `${CLAUDE_PLUGIN_ROOT}/reference/models.md` gives that round's reviewers. For `/slice`, three: **intent**
  (does the change do what the intent says, for every caller), **rules** (the rules, docs and decisions), **simplicity**
  (code, tests or guards the intent doesn't need). For `/audit`, exactly one per group: **cross-slice** (consistency,
  duplication, dead code, rules and drift). Use no other agent type: only this one knows the lenses and this brief's
  reply format.
- **Breadth**, for `/slice`: a slice whose spec's `Build effort:` is low or medium gets one reviewer, since review
  has found behaviour bugs almost only in slices above medium: the council's first `members` seat, named to it as the
  seat to run, or in fallback one reviewer with the lenses intent and rules. A high, xhigh or max slice gets every
  seat, or all three lenses. A user who asks for a full review gets every seat or lens, as a setting for this run.

The mode holds for every round of this review, unless council becomes unavailable partway; then later rounds use
the fallback and the report says from which round. The report names the mode that ran. A fallback run is
never reported as a council.

## Before the first round

Reviewers get finished work. Every gate is green, every issue you already know of is fixed, and, when the change
has a pull request, its open review comments are answered. A fix you already know is made now, before the brief goes
out; a reviewer's round spent rediscovering it is wasted.

## Brief

Fill in the `<…>` and send it word for word. Round 2 onward adds the block below it.

```
Review only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <abs path>  Base: <sha>  Round: <n>
Target: <the one diff command used every round> (and read untracked files)
Intent: <the spec path, or 1-2 sentences>  Out of scope: <…>
Gates: <each gate with its result, run by the caller with no build cache replaying it>
Don't run the gates or any whole package's tests: the caller has, and parallel reviewers running them exhaust memory.
To check a scenario, run one test file.
Read first: <the profile's Read list, the rules files covering the target, the decisions for the target>
After the target, read every caller, route, listener and similar module it touches, and every other place that reads or
shows what it changes: bugs usually live where new code meets old. For text that tells someone to act, check every
state it shows in.

Report a finding only with evidence:
- Behaviour: where the scenario comes from (a test or command you ran, with its output; a line in this repo that
  produces the input; the dependency's own types or docs, quoted; a log or error report), and the test that would go
  red on it (file it belongs in, and what it does). No source, or no test that could reproduce it: do not report it.
- Rule: the rule's file, number and text, quoted, and the offending file and line.
- Doc: the doc and the code, both quoted, with file and line.
- Untestable: an intended behaviour no test can reach; quote the spec line and say what blocks a test.
Anything settled in the decisions stays settled. Style is not a finding unless a rule asks for it.

Severity:
- blocker: an intended case (a spec story or test plan row) is wrong.
- should: damage, however rare (data lost or corrupted, a security hole, money wrong, a destructive command acting on
  the wrong target); a bug a real caller or actor hits on a path that exists today; a broken rule; a doc that says
  otherwise; an untestable intended behaviour; in an audit, any confirmed consistency, duplication, drift or dead-code
  finding.
- nit: everything else.

Reply:
VERDICT: APPROVE or CHANGES
SCORE: <n>/10
F1 [blocker|should|nit] <file>:<line> <claim>. Evidence: <…>. Fix: <smallest fix>.
(ids stay stable across rounds)
```

From round 2 the brief also carries:

```
Recheck: <each id fixed since the last round, as its reviewer first wrote it: claim and file:line>
Answered: <each id the caller rejected or disputes, with the caller's evidence in one line>, or none
Changed since round <n-1>: git diff <last round's commit>
Check only these ids and the changed lines. Mark each Recheck id: resolved, or still open: <reason>. Mark each
Answered id: accepted, or still open: <new evidence>. A new finding counts only on a changed line, or as an omission a
changed line causes.
```

The brief says nothing else about earlier rounds: not what a fix did, nor any score or verdict. A recap of what was
fixed raises reviewers' scores without their finding more.

## Verify

Start on each reply the moment it arrives, while the other reviewers still run: re-rate its findings, check their
quotes against the code and decide each fix. Those steps only read. Hold every edit (a finding's test, a fix) until
every reviewer has replied, so none reads a tree that changes under it; a council's one-shot
seats got a copy of the code and hold nothing up.

Every finding, before acting on it:

1. **Re-rate it yourself**, by damage first: what the brief's should line calls damage is at least a should, however
   rare the case. Otherwise another path, a rare case or a small cost is a nit, whatever label it came with, except an
   audit's own targets, which stay should. A finding without the evidence the brief asks for is rejected, and so is one
   any file in `docs/agents/decisions/` already settles, by the instance or by its class, citing its line.
2. **Behaviour**: write the test it names and run it. Red: confirmed, and the test stays only when the criteria keep
   one for the scenario. Green: rejected, with the output. **Rule, doc**: check the quotes. They match: confirmed.
   **Untestable**: confirmed when the spec line is real and no seam reaches it; the fix is the design change that
   makes it testable, or dropping the line with the user.
3. **Confirmed blocker or should**: the smallest fix. Prefer deleting or narrowing over a new lock, cache, helper or
   option. If the fix changes what an actor sees, or changes a rule instead of the code that broke it, and the spec
   didn't settle it, ask the user first.
4. **Nit**: never starts another round, and is never fixed while rounds run, since that grows the diff the next round
   must re-review. Once the review has stopped, fix each nit that is true and takes only a change to a comment or a
   doc, leaving alone what a rule, an ADR or a decisions line decides: nothing has to re-review it, and `/slice`'s
   **Green** says which few gates run again. Decline the rest in the ledger; the report gives only their
   count, and `/audit` brings back the kinds that repeat.
5. **Disagree**: say why with evidence (file:line, test, output). Never agree just to end the loop.

Rerun the gates `/slice`'s **Green** doesn't let you skip, with no build cache replaying them, one run at a time, then
`git diff --shortstat <base>`. If the review grew the diff beyond what its fixes need, cut first.

## Ledger

One line per finding, kept in the spec's `## Progress` (or the audit's notes): `F<n> <severity> <file>:<line>
<claim> — fixed <sha> | rejected: <evidence> | declined (nit) | disputed: <both sides>`. Rejections with a reason that
would apply again go to the decisions.

## Stop

- **Agreed**: no blocker or should is open after verification (or every reviewer's verdict is APPROVE on the current
  diff), every reviewer's score reaches the **Pass score**, and every **Also required** condition holds. Stop.
- **Next round** only when a blocker or should was fixed in behaviour code, or a reviewer scored under the **Pass
  score**. It goes only to the reviewers with an open id, a score under the **Pass score**, or a finding fixed in
  behaviour code; the others' last verdict and score stand. A comment, doc or format-only fix starts no round by
  itself: after one, only a score under the **Pass score** does.
- **Low score with nothing open**: the next round's brief asks that reviewer for the evidence behind any score under
  the pass score. A reason that verifies as a blocker or should is fixed. Otherwise the score stands: the review is
  stuck on it, and the user decides.
- **Budget**: **Max rounds**. Up to 2 more only for security, auth, data loss or concurrency, while a blocker with
  evidence stays open.
- **Tiebreak**: an id still disputed after two replies goes to one `agent-kit:reviewer` on the **Tiebreak** row of
  `${CLAUDE_PLUGIN_ROOT}/reference/models.md`, with the lens `ranking`, the brief, the finding, both sides and
  `Reply: UPHELD or REJECTED, REASON: <one line, with evidence>.` Check its evidence; its ruling closes the id, and
  the report shows both sides and the ruling.
- **Stuck**: the budget ends with an id open: show both sides in 2-3 lines each and the user decides. Budget end is
  not approval.

## Report

The mode, the rounds, and a table with a row per reviewer and a column per round holding its verdict and score: every
reviewer that ran, in every round, with `no score` when one gave none, `no reply` when one failed and `stands` when
a round wasn't sent to it. A missing row
means the review didn't run as this contract says; say so. Then the findings fixed and rejected, one line each; how
many nits were declined; and the diff size before and after review. When the mode was fallback because council
replied `council unavailable: no council.md`, end with: `No council configured; run /agent-kit:setup to add one.` On
any other `council unavailable`, end with its reason instead (e.g. a seat's usage limit and when it resets), and no
setup line: the council is configured, and rerunning setup changes nothing.

When the change ships through a pull request, the `## Review` block below also goes in the PR's description: edit the
description of an open PR, and keep it out of PR comments. With no PR, it goes in the final reply only.

```markdown
## Review

Mode: council (Claude Opus, GPT Sol, Gemini Pro) · Rounds: 2 · Diff: +412/-38 → +398/-41

| Reviewer | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | CHANGES 7/10 | APPROVE 9/10 |
| GPT Sol | CHANGES 8/10 | APPROVE 9/10 |
| Gemini Pro | APPROVE 9/10 | no reply |
```
