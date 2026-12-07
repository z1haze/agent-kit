---
name: auto
description: Run slices, audits and architecture scans with nobody watching, up to the charter's Parallel slices at once, each in its own worktree and each phase in a fresh agent, the decider answering in the user's place.
disable-model-invocation: true
argument-hint: "[max slices]"
---

`/agent-kit:auto` is a thin **driver**: it runs `/agent-kit:slice`, `/agent-kit:audit` and `/agent-kit:architecture`
with the argument `auto`, each phase in a fresh T3 Code agent with its own model and effort. Up to the charter's
**Parallel** slices (2 when it has no such line) run at once, each in its own worktree, a **lane**, and they land on
the base branch one at a time through the **queue**. Questions the user would answer go to the **decider**
(`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`). The driver never reads code, specs or diffs: it reads each phase's
one-line result, so it stays small for a whole run.

Read the repo's **profile**, `docs/agents/workflow.md`, and its **charter**, `docs/agents/charter.md`. With no
profile, tell the user to run `/agent-kit:setup` and stop. With no charter, draft one with the user from
`${CLAUDE_PLUGIN_ROOT}/templates/charter.md`, the README, the backlog and the decisions, show it, and on approval commit
it on the base branch: it is the one thing the run asks before it starts. The profile's `## Stack` section says how a
lane gets its own environment, installs included; without one, tell the user to add it with `/agent-kit:setup` and
stop, since a lane is a fresh checkout and its gates fail without it.

The **run file** is `.git/agent-kit-auto.md`: untracked, outside every diff, and the same file from every lane. Every
write appends one line with `>>`, never rewrites it, so two drivers writing at once (see **Hand off**) lose nothing.
Its lines, read in order, are the run's state:

- `start <time>` each time a run starts without the argument `hand-off`: the slices landed and `max` count only from
  the last one, while open `parked` lines and lanes carry over; `driver <thread link>` for each driver, the last one
  current;
- `max <n>` when the user gives a number; the last one is the run's Max slices, over the charter's;
- `lane <n> <path> <phase>` when a phase starts, and `lane <n> AUTO: …` with its result;
- `landed <slug> <sha>`, and `removed lane <n>`;
- `parked <item> lane <n> <path> — <the question>`, closed by a later `unparked <item>`.

Create it on the first run.

## Models

The charter's Models line overrides each of these; a phase can be raised, never lowered, by what it reports.

| Phase | Model | Effort |
|---|---|---|
| Driver (each hand-off thread) | `claude-sonnet-5-5` | medium |
| Shape (Pick, Grill, Test plan, Spec) | `claude-opus-5-5` | high |
| Build (TDD, Smoke, Docs) | `claude-opus-5-5` | the spec ledger's `Build effort`, default medium |
| Review and Merge | `claude-opus-5-5` | high |
| Audit | `claude-opus-5-5` | high |
| Architecture | `claude-opus-5-5` | high |
| Decider | council, else `claude-fable-5-2` xhigh ×2, tiebreak `claude-fable-5-2` max | as the decider says |

## Lanes

A lane is a worktree at `<repo>-lanes/<n>` beside the repo, `n` the lowest number no lane uses, holding one slice from
Pick to landing. The driver makes lanes itself, not with `delegate_task`'s `isolation: "worktree"`, because a slice's
phases are separate agents that must share one checkout. With Stack `None`, skip every Stack command below.

- **Make**: `git worktree add --detach <path> <base>`, link each Stack **Shared** path from the main checkout into it
  (`ln -s <main>/<p> <path>/<p>`), and run the Stack **Start** there. Done when its **Health** passes.
- **Check**: before every phase, run the Stack **Health** in the checkout the phase runs in, as written and never
  piped: its exit code decides, and its output is kept (e.g. redirected to a file) for the report. On a failure, run
  its **Start**, then **Health** again. Still failing: start no more phases, and end the run once the running ones
  report, with the Health output in the report.
- **Remove**: the Stack **Stop** in the lane, `git worktree remove <path>`, then, when the lane has a slice branch,
  `git branch -d slice/<slug>` (`-D` when Ship is `pr`: the branch was squash-merged). Not before: the branch is
  checked out in the lane until it's removed. Append `removed lane <n>`.
- **Idle**: when the Stack has an Idle line, run it in the main checkout at Start and after each audit or scan, so the
  lanes have its resources; **Check** brings it back before the next audit.

## Start

1. Check: the `t3-code` tools are listed (load `delegate_task` with ToolSearch first) and `orchestrator_capabilities`
   resolves the models above on this session's provider instance. Missing: tell the user `/agent-kit:auto` needs T3
   Code, and stop. The main checkout is on the base branch with a clean tree, apart from the run file.
2. Read the run file. For each open `parked` line, check its spec's ledger in its lane for a line `answer: …` the user
   added: those resume first, in their lanes (Stack **Start** there first), and get `unparked <item>`.
3. A lane whose last line starts a phase with no result: with the argument `hand-off`, that phase still runs under
   the driver before you, which forwards its result (see **Hand off**); wait for it. Without it, the phase died with
   an earlier run: run it again. Lanes whose last line is `done review` are queued, in the order of those lines.
4. A number argument (`/agent-kit:auto 4`) sets Max slices for this run: append `max <n>`.
5. State in one line: the slices landed so far against Max slices, the lanes running, the parked count, and the base
   branch. Run **Idle**.

## Loop

1. **Fill**, only when no lane has a phase ready to start, so a finished phase's next phase starts before a new lane
   is made: while fewer lanes exist than Parallel (parked lanes aside), no lane is in Shape, and nothing below has
   stopped new slices, **Make** a lane and run Shape in it. One Shape at a time keeps two Picks from taking the same
   item: Pick skips each item an unmerged `slice/` branch holds, which covers every running lane past Pick. New
   slices stop once the slices landed plus the lanes running reach Max slices.
2. **Run** a phase: **Check**, append `lane <n> <path> <phase>`, then `delegate_task` with `mode: "async"`,
   `isolation: "shared"`, the phase's model and `options: {effort}` from **Models**, `role: "implementation"`, a new
   `clientRequestId`, and this task, filled in:

   ```
   In <abs path of the lane, or of the main checkout for an audit or scan>, read <kit path>/skills/<slice|audit|architecture>/SKILL.md
   and follow it with the argument `auto`. Work only in that folder. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is
   <kit path> and `${CLAUDE_SKILL_DIR}` is that skill's folder under it.
   You run unattended: nobody will answer a question. Where the skill would ask the user, follow its Auto mode and
   <kit path>/reference/decider.md; you may start the subagents and delegates they name, nothing else.
   Parked items, skip them: <list or none>
   Keep your context under 100k tokens. End with the one AUTO: line the skill's Auto mode defines.
   ```

   `<kit path>` is this skill's `${CLAUDE_PLUGIN_ROOT}`, written out as an absolute path. Don't poll. On each finished
   notice, read only its result's last `AUTO:` line (a missing line is `failed`), append it as `lane <n> AUTO: …`,
   and act on it.
3. **Act** on the status:
   - `done shape`: run Build next in that lane, at the effort in the spec's `Build effort:` ledger line (`grep` it;
     don't read the spec).
   - `done build`: run Review next.
   - `done review`: join the **queue**: run Merge in that lane when no other lane is in Merge, first come first
     served. Only one lane merges at a time and audits run with no lane open, so the base branch moves only by
     landings, and the fast-forward below always applies.
   - `done merge`: **Land**: in the main checkout, `git merge --ff-only slice/<slug>` (Ship `pr`: `git pull
     --ff-only`, the PR already merged), push the base branch when the charter's Push line says yes, append
     `landed <slug> <sha>`, **Remove** the lane, and start the next queued Merge. A hand-off is due.
   - `conflict`: the rebase onto the base branch conflicted. Run Build next in that lane; it leaves the queue.
   - `done audit`, `done architecture`: run **Idle**. A hand-off is due.
   - `continue`: the same phase again in a fresh agent. A phase on its third `continue` is parked as `stalled`.
   - `due audit`, `due architecture`: **Remove** the lane (its Pick made no branch) and start no new slices. Once no
     lane is open (parked lanes aside), run that skill in the main checkout, on the base branch, alone.
   - `parked`: append `parked <item> lane <n> <path> — <question>`, run the Stack **Stop** in the lane but keep it for
     the answer, and `PushNotification` the question in one line. With the charter's On park `stop`, start no new
     phases and end the run once the running ones report.
   - `failed`: run the same phase once more one effort level higher, saying why the last run failed. A second
     `failed`: park the item as `failed: <why>`, as above.
   - `empty`: **Remove** the lane and start no new slices.
4. **Hand off** when one is due and step 5 doesn't end the run, so no driver thread outlives one slice:
   `t3_thread_launch` a new top-level thread with `workspaceStrategy: {type: "root"}`, the Driver's model and effort
   from **Models** on this session's provider instance, the title `auto: <repo> (<n>)`, and the message
   `/agent-kit:auto hand-off`. Append `driver <its link>`, say its link in one line, and start no more phases. A phase
   this thread started still reports here: append its `lane <n> AUTO: …` line and `t3_thread_send` that line to the
   current driver (the run file's last `driver` line), nothing else. A message holding such a line is a finished
   notice for that lane. Done when every phase this thread started has reported.
5. Done when no lane is open (parked lanes aside), no phase is running, and new slices have stopped.

## End

`PushNotification` one line, then report: the slices landed (slug and commit), each audit and architecture scan with
its result, each Parked item with its lane's path and its question as a story with the options and the decider's
reasons, and how many decider answers were taken (they're in each spec's Assumptions; `grep -r "decided by" <specs>`
finds them). To unpark one, the user writes `answer: …` in its spec's ledger and runs `/agent-kit:auto` again.
