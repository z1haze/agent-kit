---
name: auto
description: Run slices and audits with nobody watching, up to the charter's Parallel slices at once, each slice in its own thread and worktree and each phase in a fresh agent, the decider answering in the user's place.
disable-model-invocation: true
argument-hint: "[max slices]"
---

`/agent-kit:auto` runs `/agent-kit:slice` and `/agent-kit:audit` with the argument `auto`, in three kinds of T3 Code
thread:

- The **coordinator** is the thread the user runs it in, for the whole run. It makes the lanes, starts a slice thread
  in each, gives out the merge turn, lands the branches, runs the audits and reports. Follow **Coordinator**.
- A **slice thread** takes one slice from Pick to merge and holds everything about it: its phases, its questions to
  the user and its cost. A message from the coordinator starts it. Follow **Slice thread**.
- A **phase** is a fresh agent with its own model and effort, a child of the thread that starts it (see **Phases**).

Up to the charter's **Parallel** slices (2 when it has no such line) run at once, each in its own worktree, a **lane**.
One is in Shape at a time, so two Picks can't take the same item, and one merges at a time, so the base branch moves
only by landings. Questions the user would answer go to the **decider**
(`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`). The coordinator and the slice threads never read code, specs or diffs:
they read each phase's one-line result, and a parked phase's question, so they stay small.

The repo's **profile** is `docs/agents/workflow.md`, its `## Stack` section saying how a lane gets its own environment.
Its **charter** is `docs/agents/charter.md`. Read both. Every model and effort comes from
`${CLAUDE_PLUGIN_ROOT}/reference/models.md`, with the repo's own overrides it names.

## Run file

The **run file** is `.git/agent-kit-auto.md` in the main checkout: untracked, outside every diff, the same file for
every thread, and the run's only state. Append a line to it first, then message the thread that needs it: a message is
only a wake-up, and whoever gets one reads the file and acts on that. Every write appends one line with `>>`, never
rewrites the file, and starts it with the time (`date +%H:%M`), so threads writing at once lose nothing. Its lines,
after the time:

| Line | Written by | When |
|---|---|---|
| `start <YYYY-MM-DD HH:MM>` | coordinator | a run starts; landings, `max` and `stop` count only from the last one, while open lanes carry over |
| `kit <path>` | coordinator | after `start`: this skill's `${CLAUDE_PLUGIN_ROOT}`, the kit for the whole run, so a plugin update partway changes nothing |
| `coordinator <thread id>` | coordinator | after `kit`; the last one is the run's |
| `max <n>` | coordinator | the user gives a number: the run's Max slices, over the charter's |
| `lane <n> made <path>` | coordinator | a lane is made; a lane's lines are those from its last `made` on that name it or its item |
| `lane <n> thread <link>` | coordinator | its slice thread is launched; the last one is the lane's |
| `lane <n> <phase> <model> <effort> thread <link>` | slice thread | a phase starts (an audit: `audit <model> <effort> thread <link>`, by the coordinator) |
| `lane <n> PHASE: …` | slice thread | that phase's result (an audit: `audit PHASE: …`, by the coordinator) |
| `lane <n> queued`, `lane <n> turn` | slice thread, coordinator | the slice is ready to merge; it may merge now |
| `landed <slug> <sha>`, `removed lane <n>` | coordinator | the slice is on the base branch; its lane is gone |
| `parked <item> lane <n> spec <absolute path, or -> — <question>` | slice thread | the slice waits for the user |
| `unparked <item> — <answer>` | slice thread | the user answered |
| `stop <why>` | either | the whole run must stop |
| `problem <slug, or -> <what got in the way, and what was done about it>` | any, phases too | a tool, a gate or the environment failed and was worked around |
| `end` | coordinator | the run ended |

A lane's **last line** is the last of its lines other than `thread` and `problem`. A lane is **open** until its `removed
lane`, and **parked** while its `parked` line has no `unparked` after it. The run is **stopped** when a `stop` or `end`
line follows the last `start`, or, with the charter's On park `stop`, when an open `parked` line does. In a stopped run
no phase starts, nobody gets the merge turn and no lane is made; phases already running finish, and a finished merge
still lands.

After your context is compacted, read this file again at the `kit` path.

## Titles

`n` counts the run's `landed` lines, and `max` is its Max slices.

- The coordinator: `auto: <repo> · <n>/<max> landed`, set at Start and after each landing.
- A slice thread: `lane <k> · shape` at launch, `<slug>` once Shape names one, and once landed `slice <n>/<max> ·
  <name>`, `name` a few plain words for what the slice worked on, from the slug and the Merge result's line, e.g.
  `slice 3/10 · CSV export for reports`. One whose Pick found nothing: `no slice · <audit due | nothing to pick>`.
- A phase: its name, e.g. `build`. An audit: `audit after slice <n>`.

## Notify

To **notify** is to run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/auto/notify.py send "<one line>"`, which reaches the
user's phone without Remote Control, and, when it exits non-zero, `PushNotification` the same line instead.

## Lanes

A lane is a worktree at `<repo>-lanes/<n>` beside the repo, `n` the lowest number no open lane uses. The coordinator
makes it itself, not with T3's own worktree options, because a slice's phases are separate agents that must share one
checkout, which it removes after landing. With Stack `None`, skip every Stack command below.

Run every Stack command as the profile writes it, with its output redirected to a file and never piped: a reader that
exits early (`| head`) can leave the command running for good.

- **Make**: `git worktree add --detach <path> <base>`, append `lane <n> made <path>`, link each Stack **Shared** path
  from the main checkout into it (`ln -s <main>/<p> <path>/<p>`), and run the Stack **Start** there. Done when
  **Check** passes in it.
- **Check**: run the Stack **Health** in the checkout a phase is about to run in: its exit code decides. On a failure,
  run its **Start**, then **Health** again. Still failing: append `stop Health failed in <path>: <the output's file>`.
- **Remove**: the Stack **Stop** in the lane, `git worktree remove <path>`, then, when the lane has a slice branch,
  `git branch -d slice/<slug>` (`-D` when Ship is `pr`: the branch was squash-merged). Not before: the branch is
  checked out in the lane until it's removed. Append `removed lane <n>`.
- **Idle**: when the Stack has an Idle line, run it in the main checkout, so the lanes have its resources; **Check**
  brings it back before an audit.

## Phases

How a slice thread runs Shape, Build, Review and Merge, and the coordinator an audit.

1. **Run**: read the run file. When the run is stopped, or a **Check** now stops it, don't start the phase: a slice
   thread wakes the coordinator and ends its turn. Otherwise `delegate_task` with `mode: "async"`, `isolation:
   "shared"`, the `title` from **Titles**, the phase's model and `options: {effort}`, `role: "implementation"`, a new
   `clientRequestId`, and this task, filled in:

   ```
   In <abs path of the lane, or of the main checkout for an audit>, read <kit path>/skills/<slice|audit>/SKILL.md
   and follow it with the argument `auto`. Work only in that folder. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is
   <kit path> and `${CLAUDE_SKILL_DIR}` is that skill's folder under it.
   <on a rerun: The last run of this phase <stopped partway | failed: <why> | parked, and the user answered: <answer>>.
   Check what is already done first.>
   You run unattended: nobody will answer a question. Where the skill would ask the user, follow its Auto mode and
   <kit path>/reference/decider.md; you may start the subagents and delegates they name, nothing else.
   Parked items, skip them: <list or none>
   Other lanes run the same commands at the same time: stop only processes you started, by their task id or PID, never
   by a name pattern (`pkill -f`, `killall`).
   When a tool, a gate or the environment gets in your way and you work around it, append one line with `>>` to <abs path
   of the run file>: `<HH:MM> problem <slug, or -> <what got in the way, and what you did>`, with no secret in it. Nobody
   answers it during the run; the final report shows it to the user.
   Just before your last line, run `python3 -I <kit path>/skills/slice/tokens.py log <slug> <phase>`, the slug being
   the slice's once Pick has named one, else `-`, and leave what it prints out of your reply.
   End your reply with the one PHASE: line the skill defines.
   ```

   Append the phase's start line with the link `delegate_task` returned, and end your turn: its finished notice wakes
   you. Done when that line is in the run file.
2. **Result**, on its finished notice: append the last `PHASE:` line of its reply, and act on it. A missing one is `failed`, or `limit —
   resets <time>` when the notice says the run stopped on the usage limit (`Claude API rate limit reached`, `You've hit
   your 5-hour limit · resets 9:30pm`).
   - `limit`: run the phase again at the same effort, as stopped partway, once the limit has reset. When that is still
     ahead, `schedule_task` one message to this thread for then (`schedule: {type: "once", runAt}`,
     `bindToCurrentThread: true`), saying to carry on, and end your turn. It doesn't count as a `failed`.
   - `failed`: run the phase once more, one effort level higher (max stays max). A second `failed` in a row, counted
     since the last `start` or `unparked`, parks the slice (see **Park**). For an audit, or a Shape that named no slug,
     whose item the next Pick would only take again, append `stop <phase> failed twice: <why>` instead; a slice thread
     then wakes the coordinator.
3. **Pick up** a phase whose start line has no result, on any other wake-up, such as a rerun's: `t3_thread_wait` on its thread with
   `untilDelegatedWorkSettled: true`. Still running: leave it to finish. When you started it, end your turn, since its
   notice will come; otherwise keep waiting as that tool's reply says. Finished: its last `PHASE:` line is the
   **Result**. Finished without one, or the thread is gone: it died, so **Run** it again as stopped partway.

## Coordinator

### Start

With no profile, tell the user to run `/agent-kit:setup` and stop. With no `## Stack` section, tell them to add it with
`/agent-kit:setup` and stop, since a lane is a fresh checkout and its gates fail without it. With no charter, draft one
with the user from `${CLAUDE_PLUGIN_ROOT}/templates/charter.md`, the README, the backlog and the decisions, show it,
and on approval commit it on the base branch: it is the one thing the run asks before it starts.

1. Check: the `t3-code` tools are listed (load `delegate_task` with ToolSearch first) and `orchestrator_capabilities`
   resolves every model on this session's provider instance. Missing: tell the user `/agent-kit:auto` needs T3 Code,
   and stop. The main checkout is on the base branch with a clean tree, unless an audit is partway: an `audit` line in
   the run file with no `done audit` after it.
2. Create the run file on the first run. Append `start`, `kit`, `coordinator <this thread's id>` (the `parentThreadId`
   `orchestrator_capabilities` reported) and, for a number argument (`/agent-kit:auto 4`), `max <n>`. Set your title.
3. Carry over what the last run left, ended or died partway:
   - an audit partway: act on its last line as **Phases** says, a start line by **Pick up**;
   - each open lane: **Wake** its slice thread, which finds its own place, except where the lane waits on you (its last
     line is `queued`, or a result **Loop** acts on).
4. Run **Idle**, unless an audit is partway. State in one line: the slices landed so far against Max slices, the lanes
   open, the parked count, and the base branch. Then run **Loop**.

To **Wake** a lane's slice thread, `t3_thread_send` this message to its thread; when the lane has none, or it is gone,
`t3_thread_launch` a new one with it (`workspaceStrategy: {type: "root"}`, models.md's `Driver` model and effort on
this session's provider instance, its title from **Titles**) and append `lane <n> thread <its link>`:

```
Read <kit path>/skills/auto/SKILL.md and follow it as the slice thread of lane <n>: everything above its Coordinator
section, then its Slice thread section. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is <kit path>.
Lane: <abs path of the lane>. Main checkout: <abs path>. Run file: <abs path>.
```

### Loop

Every message from a slice thread and every audit's notice wakes you: read the run file, take the audit's **Result**,
and do each of these that is due, in order, then end your turn. When the run has ended, just end your turn. When the
last `coordinator` line isn't this thread, another thread runs it now: say so and stop.

1. **Land** each lane whose last result is `done merge`: in the main checkout, `git merge --ff-only slice/<slug>` (Ship
   `pr`: `git pull --ff-only`, the PR already merged), push the base branch when the charter's Push line says yes,
   append `landed <slug> <sha>`, title its thread and yours, and **Remove** the lane, skipping each part a run that
   died partway already did. Then run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total <slug>` and
   show the table it prints, as Markdown, not in a code block, after the slice thread's link.
2. **Remove** each lane whose last result is `due audit` or `empty`: its Pick made no branch.
3. **Resume** after an `unparked` that lifted a stop: **Wake** each open lane left waiting by it (its last line is a
   result it acts on itself).
4. **Merge turn**: when no lane holds it and no audit is partway, append `lane <n> turn` for the lane with the oldest
   `queued` line and no `turn` after it, and **Wake** it. A lane holds the turn from its `turn` until it is landed,
   parked or returns `conflict`.
5. **Audit**: one is due from a `due audit` after the last `start` until a `done audit`. Once no lane is open (parked
   lanes aside) and none is running, run it in the main checkout, on the base branch, alone, as **Phases** says. On
   `done audit`, run **Idle**.
6. **Fill**: while fewer lanes are open than Parallel (parked lanes aside), none of them is without its `done shape`, and
   new slices haven't stopped, **Make** a lane and **Wake** its slice thread. New slices stop once the slices landed plus
   the lanes open (parked aside) reach Max slices, or a Pick returned `empty` since the last `start`, and wait while an
   audit is due or partway.
7. **End**, when no phase is running and either the run is stopped, or new slices have stopped with no lane open (parked
   lanes aside) and no audit due or partway. Done when the run has ended, or every open lane and audit has a phase
   running, a question open, a merge turn to wait for or a `limit` to wait out.

### End

Log this thread with `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - coordinator --alone`, append `end`,
**notify** one line, then report, saying so in one line when that or an earlier notice of the run reached the user by
neither route.

With open `parked` lines, the report opens with how many questions need the user, then one line for each: `<item> needs
your input: <its slice thread's link>`, none of it landed, and a reply in that thread carries the run on. Then each
other lane the run stopped partway, with its thread's link: it isn't landed, and running `/agent-kit:auto` again carries
it on. Write these for someone who has never read the kit: no "parked", "lane", "ledger", "decider" or test names.

After them, all taken from the run file's lines after its last `start`, not from memory:

- why new slices stopped: Max slices, or the `stop` or `PHASE:` line that stopped them, word for word;
- the slices landed (each `landed` line's slug and commit), and each audit with its result;
- each problem the run worked around (the `problem` lines, one for each cause) with what would fix it;
- how many questions the landed slices settled without the user, by who settled them (`git show -s
  --format='%(trailers:key=Decided-by,valueonly)' <each landed sha> | cut -d: -f1 | grep . | sort | uniq -c`; Merge
  puts them in each slice's commit as `Decided-by:` trailers);
- last, the run's cost: the one line `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total "<the date and time
  after the word start in the last start line, e.g. 2026-12-08 17:45>"` prints. When the user asks for the breakdown,
  here or after a landing, run that `total` again with `--full` and show its tables.

Done when the report ends with that line.

## Slice thread

You own the slice in one lane. On a phase's finished notice, take its **Result**. On any other wake-up (the
coordinator's message, a scheduled one), read the run file and act on your lane's last line. Once you have acted on your
slice's `done merge`, `due audit` or `empty`, your part is over: on any later wake-up run nothing, since a later slice may
reuse the lane's number.

- no phase yet: **Run** Shape;
- a phase's start line: **Pick up** that phase;
- `queued`: end your turn, since the coordinator wakes you when it's your turn. `turn`: **Run** Merge;
- `parked`: end your turn, with the question as your reply when this thread hasn't shown it (the `parked:` line in the
  spec's ledger, else the run file's). `unparked`: go on at **Answer** step 3;
- a result: act on it, below.

To **wake the coordinator**, `t3_thread_send` `lane <n>: <what changed>` to the thread in the run file's last
`coordinator` line. When that thread is gone, **notify** `the auto run lost its main thread: run /agent-kit:auto again`,
and carry on with whatever doesn't need it.

To **log yourself**, run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log <slug, or -> slice --alone`,
without showing what it prints: the slice's phases log their own.

What each result leads to; `limit` and `failed` are in **Phases**:

- `done shape`: title this thread with the slug, wake the coordinator, which can now start another slice, and **Run**
  Build, at the effort the spec's `Build effort:` ledger line names first (`grep` it; don't read the spec).
- `done build`: **Run** Review.
- `done review`: append `lane <n> queued`, wake the coordinator, and end your turn.
- `conflict`: the rebase onto the base branch conflicted. Wake the coordinator, which gives the turn to the next slice,
  and **Run** Build, which resolves it; Review and the queue follow as before.
- `done merge`: log yourself, wake the coordinator, which lands the slice, and end your reply with the table `python3 -I
  ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total <slug>` prints, as Markdown, not in a code block.
- `due audit`, `empty`: title this thread, log yourself, wake the coordinator, and end your turn.
- `parked`: **Park**.

### Park

1. Append `parked <item> lane <n> spec <path> — <question>`: the item is the slug, and the spec path the lane's joined
   with the one the `PHASE:` line names (`-` when the slice has no spec). For a second `failed`, the question is
   `failed twice: <why>`.
2. Run the Stack **Stop** in the lane but keep it for the answer, log yourself, **notify** `<item> needs your input:
   <this thread's link>`, the link in your lane's `thread` line, and wake the coordinator.
3. End your reply with the question, which the user answers here: everything the phase wrote above its `PHASE:` line,
   word for word. For a second `failed`: what is set aside, that none of it has landed, why it failed, word for word,
   and what they want done, for someone who has never read the kit. Done when the question is in this thread.

### Answer

The user's reply in this thread, not a message T3 marks as another thread's, answers the question. When it asks
something back or leaves the choice open, settle that with them first.

1. Add the line `- answer: <their reply, in their words>` to the end of the spec, its ledger, when there is one.
2. Append `unparked <item> — <their reply, on one line>`.
3. Carry the slice on, by the run file's lines after its last `start`:
   - The run has ended: `t3_thread_launch` a new coordinator with the message `/agent-kit:auto`, `workspaceStrategy:
     {type: "root"}`, and models.md's `Driver` model and effort. Say its link in one line and end your turn: it wakes
     you.
   - The run is stopped but hasn't ended: say in one line that running `/agent-kit:auto` again carries the slice on,
     and end your turn.
   - Otherwise run the Stack **Start** in the lane and wake the coordinator. When the slice parked in Merge, append
     `lane <n> queued` before waking it, and end your turn; else **Run** the phase that parked again, with the answer.

   Done when the phase runs again, or the user knows what will start it.
