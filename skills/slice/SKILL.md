---
name: slice
description: Walk the next slice from pick to merge, resuming wherever it left off.
disable-model-invocation: true
---

A **slice** is one backlog item, built on its own branch `slice/<slug>` off the base branch and specced in one spec.
Running `/slice` walks the slice from wherever it is to merge: your session is the **driver** (see **Driver**), and each
segment runs in its own agent. Shape is the one segment that needs the user throughout; the others come back to the
user only where a step below says to. With the argument `phase` you are one of those agents: see **Phase agents**.
With `auto`, nobody is watching: see **Auto mode**.

Read the repo's **profile**, `docs/agents/workflow.md`, first. It names the base branch, the actors, the packs, the
backlog, where specs live, the gates, the smoke runs and the docs to keep in step; every command, path and noun below
that it defines comes from it. With no profile, tell the user to run `/agent-kit:setup`, which drafts one, and stop.

- **Green** means every one of the profile's gates passes, run exactly as written there. A pass holds until the tree
  changes: note each gate and smoke run that passes in the ledger (an audit's notes) as `passed <command> <tree>`
  (the tree is `git add -A && git write-tree`), and skip a run whose last pass was on the current tree. A gate's pass
  also holds while `git diff --name-only <passed tree> <current tree>` lists only paths the profile's Gates
  **Not read** line covers, and a smoke run's while nothing changed since it meets the run's condition. A change to
  comments alone runs nothing, so every test's and smoke run's pass holds across it, and only the gates that read source
  text (lint, format, type checks) run again; a comment a tool runs or obeys (a doc test's example, a lint or type
  directive) is code. Report a skipped run with the pass it relies on.
- The **kit** is this plugin, at `${CLAUDE_PLUGIN_ROOT}`. A **pack** is a folder of rules shared by a family of repos,
  outside the kit; the profile's Packs line gives each one's path. A pack may hold numbered rules, a `criteria.md` and
  a `break-it.md`.
- The **criteria** are `${CLAUDE_PLUGIN_ROOT}/reference/criteria.md`, each pack's `criteria.md` and the repo's
  `docs/agents/criteria.md`, where they exist. **Real**, **guarded**, **unverified risk** and **overbuilt** are as its
  **Worth guarding** defines them.
- The **probes** are `${CLAUDE_PLUGIN_ROOT}/reference/probes.md`, each pack's `break-it.md` and the repo's
  `docs/agents/break-it.md`.
- The **review contract** is `${CLAUDE_PLUGIN_ROOT}/reference/review-contract.md`.
- The **decisions** are the files in `docs/agents/decisions/`: settled findings, one line each with its reason, in the
  file of the audit area it touches (the area's name from `docs/agents/audit-areas.md`, in kebab case), or in
  `general.md` when it touches several areas or none. Create a file the first time it gets a line. The decisions **for**
  a change, a question or a candidate are `general.md` plus the file of each area it touches; read only those, so
  nobody reads what other areas settled. A repo still on one `docs/agents/decisions.md` keeps writing to it, under
  the area's heading, and reads it whole until an audit splits it.
- The **rules** are the sentences marked **R*n*.** in the repo's `CLAUDE.md` and `AGENTS.md` files, plus the numbered
  rules of each pack the profile lists.
- The **ledger** is the spec's `## Progress` section: one line per finished step below, and one per review finding as
  the review contract writes it. Update it as each step finishes. It is how a run after `/clear` knows where it is.

## Driver

Without an argument, run **Detect the phase** and start agents for what it finds. Do none of the segments' work
yourself, and don't read code or diffs: you carry messages between the agents and the user.

1. **Start** the segment with the native Agent tool, `subagent_type: "general-purpose"`, with the model and effort
   `${CLAUDE_PLUGIN_ROOT}/reference/models.md` gives it (Build's effort: the first word after `Build effort:` in the
   spec, by `grep`; don't read it), and this task, filled in:

   ```
   In <abs path of the repo>, read <kit path>/skills/slice/SKILL.md and follow it with the argument `phase`.
   Segment: <Shape | Build | Review and Merge>. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is <kit path> and
   `${CLAUDE_SKILL_DIR}` is <kit path>/skills/slice.
   The user said, for this run: <their words, e.g. a review setting or "full send", or nothing>
   ```

2. **Log** when a segment finishes (any line but `ask` and `waiting`): run `python3 -I ${CLAUDE_SKILL_DIR}/tokens.py
   log <slug, or -> <segment> --agent <the agentId its Agent result gives> --effort <its effort>`. It appends the
   segment's tokens by model and kind, its T3 seats included, to `agent-kit-tokens.md` in the git dir, untracked and
   kept across runs so segment sizes can be compared. Leave what it prints out of your reply, except where step 3 shows it.
3. **Act** on the agent's last `PHASE:` line:
   - `ask`: show the user everything above that line, word for word, and end your turn. Send their reply, word for
     word, to the same agent with SendMessage. Never answer for them.
   - `waiting`: end your turn. Forward each finished notice for the tasks it names to that agent.
   - `done shape`: start Build. `done build`: start Review and Merge. Say each in one line; the user doesn't
     `/clear` or rerun.
   - `done merge`: **Title** the thread, report the agent's line, then the slice's estimated cost (log your own
     session with `python3 -I ${CLAUDE_SKILL_DIR}/tokens.py log <slug> slice --alone`, then show the table
     `python3 -I ${CLAUDE_SKILL_DIR}/tokens.py total <slug>` prints, as Markdown, not in a code block; asked for the breakdown, run it with `--full` and show
     its tables), and stop. To title it, in T3 Code only (load `t3_thread_update` with ToolSearch; without it, skip):
     rename this thread to a short, plain name for what the slice
     worked on, a few words taken from the slug and the agent's line, e.g. `CSV export for reports`.
   - `due audit`, `empty`: tell the user what it says, then log your own session with `python3 -I
     ${CLAUDE_SKILL_DIR}/tokens.py log - slice --alone`, show the line it prints and the one step 2's printed for the
     segment, and stop.
   - `failed`, or no line: tell the user why, and stop. Rerunning `/slice` resumes from the ledger.

## Segments

The **segments** are Shape (from Pick), Build (steps 1–5), Review (step 6) and Merge (step 7). An agent started with
`phase` or `auto` runs only the ones its task or the phase detection names, then returns, ending with one line,
`PHASE: <status> <slug> — <one line>`. Status is `done shape`, `done build`, `done review`, `done merge`, `conflict`,
`due audit`, `empty` (nothing pickable), `failed: <why>`, or one the mode below adds. Each "tell
the user … Stop" returns the matching line instead.

## Phase agents

`phase` is how the driver runs a segment while the user is there. Every step holds, with these changes:

- **You can't reach the user directly.** Wherever a step asks, shows or proposes something to them, or waits for them,
  reply with it as they should read it, end with `PHASE: ask`, and stop. Their answer arrives as your next message.
  This holds inside the skills you call, grilling included.
- **T3 delegates** report to the driver, not to you: end with `PHASE: waiting <slug> — <task ids>` and stop; the driver
  forwards each notice.
- **Review and Merge** run in one agent: after `done review`, carry straight on.

## Auto mode

`/agent-kit:slice auto` is how `/agent-kit:auto` runs a slice unattended: its **slice thread** starts a fresh agent
like you for each segment. Every step holds, with these changes:

- **The decider stands in for the user** (`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`) at every point below, in
  read-back.md or in the review contract that asks them something, or waits for them to agree, confirm, pick or settle.
  Its steps say which questions you answer yourself and which go to council.
- **One segment per run**: the one the phase detection finds (see **Segments**).
- **T3 delegates** you start (council seats) report to you, not the slice thread: wait for their notices. Ending your
  turn while one runs doesn't finish the segment, so write no `PHASE:` line until it is done.
- **Lanes**: each slice runs in its own worktree, a lane, made detached at the base branch's tip with its
  own environment (the profile's Stack). There, Detect treats the detached HEAD as the base branch, and Pick doesn't
  pull: it branches `slice/<slug>` from HEAD. Never check out the base branch in a lane; the run lands the slice.
- **Return**: one more status, `parked`.
- **Pick** takes the item the Backlog rule ranks first, skipping each item your task names as parked and each with
  an unmerged `slice/` branch, and states the pick in one line. When no item is pickable by the Backlog rule, it
  returns `empty`, naming what each remaining item waits on. The backlog's order and the charter's order are never a
  decider question.
- **Grill**: don't call the grilling skill, which waits on the user. Take the questions it would ask
  through the decider's steps, those that reach council still as stories. Done when every question has an answer.
- **Merge** skips the hand-back, its feedback question and the permission to ship, none of them going to the
  decider, and runs when the slice has the merge turn. Merge's backlog items for defects and repeated
  rules (below) are written without asking. Then squash the slice into one commit
  (`git reset --soft $(git merge-base HEAD <base>)`, then commit), rebase it onto the base branch's tip (Ship `pr`:
  fetch first, and onto the remote's), and stay green with step 4's smoke runs passing on the rebased tree. On a
  rebase conflict, decide from the conflicted paths (`git diff --name-only --diff-filter=U`), not from what the
  resolution touches. When the profile's Gates **Not read** line covers every one, resolve each as the spec intends,
  keeping both sides' changes, add the ledger line `rebase conflict resolved: <paths>`, `git rebase --continue`, and
  carry on. Otherwise `git rebase --abort`, add the ledger line
  `rebase conflict: squash <sha> on <old base sha>, with <base> <sha>`, and return `conflict`: Build resumes at that
  line, rebases, resolves each conflict as the spec intends, and runs steps 2–5 again. When the resolution changed
  more than docs (`git range-diff` of the reviewed squash against the rebased commit), it goes to one review round
  under the review contract: the first council seat at `high` (fallback: the **intent** reviewer), with the range-diff
  as the target, and its confirmed findings fixed. Then it returns `done review`, back in the queue. Ship as the
  charter's Ship line says: `local` closes the spec and returns `done merge`, and the run fast-forwards the base
  branch; `pr` uses the PR route below, merged once its checks pass.
- **Park** on the decider's `needs owner`, a gate still red after three fix attempts, or a read-back that read-back.md
  says to park: commit the tree as `wip: parked`, add `parked: <the question as a story, the options, the
  recommendation, the decider's reasons>` to the ledger, and return `parked`, its `PHASE:` line ending `spec <the spec's
  path from the checkout's root>`. Above that line, put the question, which the slice thread shows the user word for
  word, written for someone who has never read the kit: the question as a story an actor would recognise, each option on
  its own line with what the user would see change, the recommendation, and why it is theirs to answer. End it with:
  reply here to answer. A ledger line `answer: …` after the `parked:` line is the user's answer: resume from the parked
  step with it.

## Detect the phase

1. On the base branch: **Pick**.
2. On `audit/<date>`: tell the user to run `/agent-kit:audit`. Stop.
3. On `slice/<slug>`: find its spec as the profile's Tracker says.
   - No spec: **Shape**.
   - Its ledger says `Shape: done`: **Build**, resuming at the first step the ledger doesn't record as done.
   - It doesn't, but has the `Build effort:` line, so the spec is written: **Shape**, from its step 6.
   - It has neither, as when Shape parked before writing the spec: **Shape**, from the step it parked at.
4. On any other branch: tell the user `/agent-kit:slice` runs from the base branch or a `slice/` branch. Stop.

State the phase, the branch, the spec (if any) and the last ledger line in one line, then run the phase.

## Pick

1. Read the backlog, `git log --oneline <base>`, `git branch --no-merged <base>` and the open specs.
2. Count the slices merged since the last audit commit, and the lines they changed, as the profile's Tracker says. The
   last audit commit is the newest with any message line starting with the profile's Audit commit prefix (`git log
   <base> -1 -E --grep='^<prefix>'`), since a host's merge or squash may rewrite the subject.
   When either reaches the profile's `## Audit` **Every** (without one: 6 slices or 1,500 changed lines, recorded and
   generated files aside), tell the user to run `/agent-kit:audit` first. Stop.
3. Propose the next slice by the profile's Backlog rule. Offer up to two alternatives, one line each.
4. Once the user agrees: `git pull` on the base branch, then `git checkout -b slice/<slug>`.
5. Continue straight into **Shape**.

## Shape

Name the slice's kind in one line: **feature**, **bug**, **architecture** (a backlog item `/agent-kit:architecture`
marked so), or **no-code** (docs, config, tooling only).

An **architecture** slice changes no behaviour an actor would notice, so council stands in for the user in Grill, Test
plan and Read-back, below. The user is asked only what council leaves open: options the seats split on, an ADR the
design would contradict, a can't-produce row no design change reaches. When the design turns out to change what an actor
sees, it is a feature: say so, and shape it with the user.

The rules are settled too. A spec line, or a test plan row's **Test lives in**, that departs from one is a question,
asked with the rule quoted, with `amend R<n> in <file>` as one option.

1. **Diagnose**, for a bug whose cause isn't known: call the Skill tool with `mattpocock-skills:diagnosing-bugs`. Done
   when a reproduction confirms the root cause; that reproduction is the test plan's first row.
2. **Grill**: call the Skill tool with `mattpocock-skills:grilling` and `mattpocock-skills:domain-modeling`, starting
   from the backlog item and any notes it links. What the profile's Read list, the ADRs, the decisions and the rules
   already say is settled; ask only what they leave open. Where a question has more than one reasonable answer,
   present the options scored by the criteria, with a recommendation. Ask each question through a concrete story an
   actor would recognise (a named member, what happened, what they see on which page, what they click next), not
   through status values, function names or row labels. Ask only about real scenarios: check one you're unsure of
   yourself first, and ask with the evidence or with what you tried. This overrides domain-modeling's "invent
   scenarios" and grilling's "ask the whole frontier". Done when the user confirms shared understanding.

   For **architecture**: instead of grilling, call the Skill tool with `mattpocock-skills:codebase-design` and design
   the deepened module's interface twice, as its design-it-twice pattern says, starting from the item's card. Then
   invoke `agent-kit:council` (on `council unavailable`, two `agent-kit:reviewer` agents with the lens `ranking`, on the
   model and effort `${CLAUDE_PLUGIN_ROOT}/reference/models.md` gives them) with the request: the item, its card, each
   interface option, `Advise only. Do not edit, commit, push, comment on PRs, or start subagents.`, and "Pick one option
   by the criteria at `${CLAUDE_PLUGIN_ROOT}/reference/criteria.md`, and name which tests move to the new interface and
   which are deleted as covered there. Reply: OPTION: <n> REASON: <one line>." Take the option every seat picks; name
   new terms in the glossary as `mattpocock-skills:domain-modeling` says. Done when the seats agree, or the user picks
   between the options they split on.
3. **Test plan**, except for no-code: write the spec template's Test plan table yourself, from the user stories and
   every probe the slice touches; a probe that isn't guarded is dropped in one line. For each row, find the
   existing test file and the closest existing test it goes beside, how a test makes it happen, and its **Test** as
   the criteria's **Worth guarding** says. Show the user only:
   - the rows that keep a test, one line each with their **Test** reason, to keep, cut or make fix-only; a critical
     path the criteria don't name yet is proposed with them and, once agreed, added to `docs/agents/criteria.md`;
   - rows marked **can't produce**, each with the design change that would let a test reach it, or the option to drop
     it. When any row is marked, first call the Skill tool with `mattpocock-skills:codebase-design` and propose each
     change in its terms (a deeper module or a new seam a test reaches; inject the clock, randomness or dependency);
   - rows whose source is weak, to keep or cut;
   - the probes you dropped, one line each.

   Done when every row that keeps a test has one that can produce it, and the user agrees the changes and cuts.

   For **architecture**: the rows are the behaviours the existing tests of the touched modules cover, each now tested
   at the new interface, as the option council picked says. Tests of the modules the deepening absorbs are moved or
   deleted, never kept beside their replacement, and an overbuilt one (criteria) is deleted, not moved. Show the user
   only rows no design change reaches.
4. **Size**: propose a split when the agreed work splits into parts that each deliver value alone and differ in kind
   or risk (a migration and the page built on it), or when its diff would pass the size limit the rules set, counted
   as they say; without one, roughly 1,500 changed lines, recorded and generated files aside (what one reviewer reads
   whole). One kind of change repeated across many files or audit areas stays one slice: each split pays a whole
   slice's fixed cost again. This slice keeps the first part; the rest go to the backlog the way `/idea` writes items.
   Done when the user agrees the scope.
5. **Spec**: write it from the conversation with [spec-template.md](spec-template.md) and what the profile's Spec
   contents add to it, without re-interviewing. Its first line is `Branch: slice/<slug>`, and its ledger opens with the
   line `Build effort: <effort>`. When the repo's `docs/agents/models.md` has a `## Build effort` section, its criteria
   decide, applied as it says. Otherwise: `medium`; `high` when the slice changes behaviour in more than two audit areas
   (counted by their names in `docs/agents/audit-areas.md`), touches security, auth or permission logic, or changes SQL
   functions, policies or grants without a schema change; `max` for concurrency, a schema change (a table, column or
   constraint added, changed or dropped), a change to what stored data means, or when Shape found it harder than its
   item suggested. Above the default, the line ends with ` — ` and the reason, in one clause, naming the criterion that
   decided it (and the areas, when they are the reason). Write an ADR for each hard-to-reverse decision, as the criteria
   define it. A rule that will hold beyond this slice goes in the doc that owns it, not only in the spec. Write the
   read-back's key ([read-back.md](read-back.md), step 1), then publish the spec as the profile's Tracker says.
6. **Read-back**, for every kind of slice: follow read-back.md. You record your answers to questions about the spec, two
   fresh agents answer the same questions from the spec, and the spec is fixed until their answers match yours. You
   judge whatever else they call out: a valid callout goes into the spec, or to the user when nobody has decided it.
   Done when a round is clean, as it defines, and the ledger says `Shape: done`.
7. Return `done shape`, its line saying how many rounds the read-back took and what it cleared up.

## Build

1. **Read** the spec, every doc in the profile's Read list, the ADRs the spec touches, and the rules.
2. **TDD**: call the Skill tool with `mattpocock-skills:tdd`, one test per test plan row, in the file the row names; a
   fix-only row's test is the criteria's throwaway, deleted once green. The rows' **Test lives in** column holds tdd's
   pre-agreed seams, confirmed with the user in Shape, so tdd's seam question is already answered. Write no test,
   guard or handler without a row. A real scenario found while building gets a row first, with its source, and is
   guarded only when the criteria say so. Done when every row's test passes and the tree is green.
3. **Tidy**: read `git diff <base>` and the untracked files beside the code around them, as someone who didn't write
   them, and cut what the repo's own code wouldn't have: a comment that restates its line, narrates the change or
   names the slice; a guard, fallback or `try`/`catch` for a scenario that isn't guarded (criteria, **Worth
   guarding**); a cast or checker directive that only quiets a type or lint error, in place of the right type; nesting
   an early return removes; a name, helper or pattern unlike the one the code around it uses for the same job. It comes
   before Review because review fixes no nit but a comment's or a doc's, so this is the only step that fixes the rest.
   Behaviour stays the same: a bug this turns up gets a test plan row first, as in step 2. Done when every hunk is read
   and the tree is green.
4. **Smoke**: run each of the profile's Smoke runs whose condition the slice meets, first adding or extending a scenario
   that covers the change where the profile says to. Done when every one passes.
5. **Docs**: check every decision and every change an actor would notice against each doc in the profile's Docs list,
   and against every open backlog item and spec that mentions what changed; check each path the slice adds against
   the profile's Smoke conditions too, adding it to each condition that should name it. Done when each one already
   matches or is updated in this slice. It comes before Review so the reviewers read finished docs. Then return
   `done build`.
6. **Review**: commit the working tree as `wip: review round <n>` (squashed at Merge), so each round can diff against
   the last. Run the review contract with the target `git diff <base>` plus untracked files and the spec as the intent.
   Before each later round, and after the review's last fix, commit the fixes as the next `wip:` commit. After every
   fix, stay green, keep step 4's smoke runs passing, and keep the docs matching what the fix changed. Append each
   rejection with a reason that would apply again, each unverified risk (`unverified risk: <scenario>`) and each
   user-settled outcome to the decisions. Done when the contract's stop rule says agreed, or the user settles what it
   leaves stuck.
7. **Merge**: first **hand back** the slice, so the user sees it in their own checkout as local changes: squash the
   `wip:` commits into the working tree, uncommitted (`git reset --mixed $(git merge-base HEAD <base>)`), and add the
   ledger line `handed back on <that sha>`. When the ledger already has it, the tree holds the slice: skip the reset.
   Then show:
   - how to try it: the profile's Smoke **Try it** line, with the pages or screens the slice changed; without one,
     the files to open;
   - every gate and smoke run with its result, and any not run with the reason;
   - the review contract's report;
   - every line added to the rules, the criteria or the decisions;
   - every backlog item this slice writes, or `none`: one item
     per defect found outside the slice's scope (a test already failing on the base branch, a file a doc names that
     doesn't exist, output that changes between identical runs), so it is fixed rather than only reported; and one
     per repeated rule, below;
   - the proposed commit message, in the profile's Commits style. The ledger goes in its last paragraph as one-line
     git trailers, never in the prose above, with the Commits style's own trailers (such as `Slice:`): a
     `Declined-nit: <file>:<line> <claim>` for each declined nit; a
     `Decided-by: <decider>: <question> → <answer>` for each `decided by` line in the spec's Assumptions, its reason
     left out; and, when review fixed a rule finding, `Rules-fixed: R<n> (<file>), …`, each file from the repo root (a
     pack's rule: the pack's path), e.g. `Rules-fixed: R1 (apps/db/AGENTS.md)`. The spec is deleted at close, so the
     trailers are where `/audit` finds the kinds that repeat.

   A **repeated rule** is one this review fixed that `git log <base> -F --grep "R<n> (<file>)"` shows an earlier
   slice's review fixed too (a bare `R1`, or `<file> R1`, would also match `R12` and nested `AGENTS.md` paths): its
   item makes the rule a lint or type check in the gates, done when the check fails on the code an earlier fix
   corrected, as it was before that fix; or, when no tool can check it, a clearer rule. Write no
   backlog item, of this kind or another, that the decisions for the change already reject; the report names the
   decision instead.

   Ask the user to try it and reply with feedback, or to go ahead. Each point of feedback is a finding they raised:
   fix it as Review's fixes are (green, smoke runs, docs), leaving it uncommitted, and add the ledger line
   `user feedback: <claim> → <fixed | backlog item | declined: why>`; a point outside the spec's scope is offered as a
   backlog item instead. Then show what each fix changed and the report's lines it moved, and ask again. Done when
   the user approves shipping, in any words: that is permission to ship.

   Then commit the tree (`git add -A`, then the commit message) and ship, one of two ways:
   - **Through a PR**, when the user asked for full send or full stop and that skill is available: hand it the
     branch. Tell it this review stands in for its own feedback step, and that the review contract's `## Review`
     block goes in the PR description, followed by the spec's `decided by` lines word for word. Close the spec as the
     profile's Tracker says once the PR is merged.
   - **Locally** otherwise: `git checkout <base>`, `git merge --ff-only slice/<slug>`, close the spec as the
     profile's Tracker says, then `git branch -d slice/<slug>`.

   A change to the kit itself (its skills, criteria or probes) is never edited in the plugin's install folder: list it
   in the report as a proposal for the kit's repo.

When the user overrules a recommendation for a reason that would apply again, propose that reason as a rule or a
criterion, as the criteria's **Recording** says.
