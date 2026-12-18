---
name: auto
description: Run slices and audits with nobody watching, up to the charter's Parallel slices at once, each in its own worktree and each phase in a fresh agent, the decider answering in the user's place.
disable-model-invocation: true
argument-hint: "[max slices]"
---

`/agent-kit:auto` is a thin **driver**: it runs `/agent-kit:slice` and `/agent-kit:audit`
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
write appends one line with `>>`, never rewrites it, and starts it with the time (`date +%H:%M`), so two drivers
writing at once (see **Hand off**) lose nothing and the file shows where the run's time went. Its lines, read in order
and after the time, are the run's state:

- `start <YYYY-MM-DD HH:MM>` each time a run starts without the argument `hand-off`: the slices landed and `max`
  count only from the last one, while open `parked` lines and lanes carry over; `driver <thread link or id>` for each
  driver: written by whoever launched it (a driver handing off, or the **Watch**) with the link `t3_thread_launch`
  returned, or by the run's first driver for itself at **Start**, the last one current;
- `watch <scheduled task id>`, the run's **Watch** task, and `end` when the run ends;
- `kit <path>`, this skill's `${CLAUDE_PLUGIN_ROOT}`, after each `start`: the run's kit, so a plugin update partway
  through changes nothing until the next run;
- `max <n>` when the user gives a number; the last one is the run's Max slices, over the charter's;
- `lane <n> <path> <phase> <model> <effort>` when a phase starts, and `lane <n> PHASE: …` with its result;
- `landed <slug> <sha>`, and `removed lane <n>`;
- `parked <item> lane <n> <lane path> spec <spec path> — <the question>`, the spec path absolute (`-` when the item
  has no spec), closed by a later `unparked <item>`;
- `problem <slug, or -> <what got in the way, and what was done about it>`, whenever a phase or a driver works around a
  tool, a gate or the environment failing it.

Create it on the first run.

## Models

Every model and effort below comes from `${CLAUDE_PLUGIN_ROOT}/reference/models.md`, with the repo's own overrides it
names.

## Titles

Every thread the run makes is named for its work and numbered by slices landed, never by drivers, so the thread list
reads as the run's story. `n` counts the `landed` lines since the run file's last `start`, and `max` is the run's Max
slices.

- A phase's thread, set by `delegate_task`'s `title`: `<slug> · <phase>`, e.g. `csv-export · build`. Shape, whose Pick
  has named no slug yet, starts as `lane <k> · shape`; on its `done shape` result, `t3_thread_update` renames it
  `<slug> · shape`, using the thread id `delegate_task` returned. An audit: `audit`.
- A driver at launch: `auto: <repo> · <n>/<max> landed`.
- A driver once its event is done: on landing, `slice <n>/<max> · <name>`, `name` a few plain words for what the slice
  worked on, from the slug and the Merge result's line, e.g. `slice 3/10 · CSV export for reports`; on `done audit`,
  `audit after slice <n>`.

A driver also hosts the phases of other lanes that were running when it handed off, and T3 counts their cost on its
thread, so its closing table is the thread's cost, split by slug and phase, and not a slice's: a slice's phases can
run under several drivers. The landing driver shows the slice's own cost from the token log (see **Land**).

## Notify

To **notify** is to run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/auto/notify.py send "<one line>"`, which reaches the
user's phone without Remote Control, and, when it exits non-zero, `PushNotification` the same line instead.

## Watch

A driver thread can vanish, deleted or closed, with no phase left to report to it, and then the run stalls with
nobody told. A scheduled task runs `/agent-kit:auto watch` every 15 minutes. With the argument `watch`, do only this:

1. Read the run file. Its last line is `end`, or it has no `driver` line: reply `watch: nothing to do` and stop.
2. `t3_thread_read` the thread in the last `driver` line (its id, or the last part of its link), with `limit: 1`. It
   reads: reply `watch: driver alive` and stop.
3. It doesn't: launch a new driver as **Hand off** says, append `driver <its link>`, **notify** `auto: <repo> · the
   driver was gone; started <its link>`, and reply with that line.

## Lanes

A lane is a worktree at `<repo>-lanes/<n>` beside the repo, `n` the lowest number no lane uses, holding one slice from
Pick to landing. The driver makes lanes itself, not with `delegate_task`'s `isolation: "worktree"`, because a slice's
phases are separate agents that must share one checkout. With Stack `None`, skip every Stack command below.

Run every Stack command as the profile writes it, with its output redirected to a file and never piped: a reader that
exits early (`| head`) can leave the command running for good.

- **Make**: `git worktree add --detach <path> <base>`, link each Stack **Shared** path from the main checkout into it
  (`ln -s <main>/<p> <path>/<p>`), and run the Stack **Start** there. Done when its **Health** passes.
- **Check**: before every phase, run the Stack **Health** in the checkout the phase runs in: its exit code decides,
  and its output is kept for the report. On a failure, run
  its **Start**, then **Health** again. Still failing: start no more phases, and end the run once the running ones
  report, with the Health output in the report.
- **Remove**: the Stack **Stop** in the lane, `git worktree remove <path>`, then, when the lane has a slice branch,
  `git branch -d slice/<slug>` (`-D` when Ship is `pr`: the branch was squash-merged). Not before: the branch is
  checked out in the lane until it's removed. Append `removed lane <n>`.
- **Idle**: when the Stack has an Idle line, run it in the main checkout at Start and after each audit or scan, so the
  lanes have its resources; **Check** brings it back before the next audit.

## Start

With the argument `hand-off`, when the run file's last `kit` line isn't this skill's `${CLAUDE_PLUGIN_ROOT}` and that
folder still exists, read its `skills/auto/SKILL.md` and follow that instead, with that folder as
`${CLAUDE_PLUGIN_ROOT}`. When the folder is gone, append `kit` with this one and carry on.

1. Check: the `t3-code` tools are listed (load `delegate_task`, `schedule_task` and `delete_scheduled_task` with
   ToolSearch first) and `orchestrator_capabilities` resolves the models above on this session's provider instance.
   Missing: tell the user `/agent-kit:auto` needs T3 Code, and stop. The main checkout is on the base branch with a
   clean tree, apart from the run file.
2. Read the run file. For each open `parked` line, check the spec at its spec path for a ledger line `answer: …` the
   user added: those resume first, in their lanes (Stack **Start** there first), and get `unparked <item>`.
3. A lane whose last line starts a phase with no result: that phase belongs to the driver in the last `driver` line
   above it. With the argument `hand-off`, when that thread still reads (`t3_thread_read`, `limit: 1`), it forwards
   the phase's result (see **Hand off**): wait for it. When it doesn't, or without the argument `hand-off`, the phase
   died with its driver: run it again, saying the last run stopped partway, so it checks what is already done first.
   Lanes whose last line is `done review` are queued, in the order of those lines.
4. A number argument (`/agent-kit:auto 4`) sets Max slices for this run: append `max <n>`.
5. Without the argument `hand-off`: append `driver <this thread's id>`, the `parentThreadId`
   `orchestrator_capabilities` reported. Delete the task the last `watch` line names, if any (`delete_scheduled_task`;
   one already gone is fine), then `schedule_task` a new one: prompt `/agent-kit:auto watch`, `schedule: {type:
   "interval", everyMs: 900000}`, `bindToCurrentThread: false`, `freshSession: true`, title `auto: <repo> · watch`.
   Append `watch <its id>`.
6. State in one line: the slices landed so far against Max slices, the lanes running, the parked count, and the base
   branch. Run **Idle**.

## Loop

1. **Fill**, only when no lane has a phase ready to start, so a finished phase's next phase starts before a new lane
   is made: while fewer lanes exist than Parallel (parked lanes aside), no lane is in Shape, and nothing below has
   stopped new slices, **Make** a lane and run Shape in it. One Shape at a time keeps two Picks from taking the same
   item: Pick skips each item an unmerged `slice/` branch holds, which covers every running lane past Pick. New
   slices stop once the slices landed plus the lanes running reach Max slices.
2. **Run** a phase: **Check**, append `lane <n> <path> <phase> <model> <effort>`, then `delegate_task` with
   `mode: "async"`, `isolation: "shared"`, the `title` from **Titles**, the phase's model and `options: {effort}` from
   **Models**, `role: "implementation"`, a new `clientRequestId`, and this task, filled in:

   ```
   In <abs path of the lane, or of the main checkout for an audit>, read <kit path>/skills/<slice|audit>/SKILL.md
   and follow it with the argument `auto`. Work only in that folder. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is
   <kit path> and `${CLAUDE_SKILL_DIR}` is that skill's folder under it.
   You run unattended: nobody will answer a question. Where the skill would ask the user, follow its Auto mode and
   <kit path>/reference/decider.md; you may start the subagents and delegates they name, nothing else.
   Parked items, skip them: <list or none>
   Other lanes run the same commands at the same time: stop only processes you started, by their task id or PID, never
   by a name pattern (`pkill -f`, `killall`).
   When a tool, a gate or the environment gets in your way and you work around it, append one line with `>>` to <abs path
   of the run file>: `<HH:MM> problem <slug, or -> <what got in the way, and what you did>`, with no secret in it. Nobody
   answers it during the run; the final report shows it to the user.
   Just before your last line, run `python3 -I <kit path>/skills/slice/tokens.py log <slug> <phase>`, the slug being
   the slice's once Pick has named one, else `-`.
   End your reply with the `Logged as` line it prints, then the one PHASE: line the skill defines.
   ```

   `<kit path>` is this skill's `${CLAUDE_PLUGIN_ROOT}`, written out as an absolute path. Don't poll. On each finished
   notice, read only its result's `Logged as <id>` line and last `PHASE:` line. With the first, run `python3 -I
   <kit path>/skills/slice/tokens.py show <id>` in the main checkout and show what it prints, word for word as
   Markdown tables, not in a code block: the phase is over, so its last reply is counted. Append the second as `lane <n>
   PHASE: …`, and act on it. A message from an earlier driver holding a `lane <n> PHASE: …` line (see **Hand off**) is
   already in the run file: act on it without appending it, and with no `Logged as` line there is nothing to show. A
   missing `PHASE:` line is `failed`, or `limit — resets <time>` when the notice says the run stopped on the usage limit
   (`Claude API rate limit reached`, `You've hit your 5-hour limit · resets 9:30pm`).
3. **Act** on the status:
   - `done shape`: rename its thread (see **Titles**), then run Build next in that lane, at the effort the spec's
     `Build effort:` ledger line names first (`grep` it; don't read the spec).
   - `done build`: run Review next.
   - `done review`: join the **queue**: run Merge in that lane when no other lane is in Merge, first come first
     served. Only one lane merges at a time and audits run with no lane open, so the base branch moves only by
     landings, and the fast-forward below always applies.
   - `done merge`: **Land**: in the main checkout, `git merge --ff-only slice/<slug>` (Ship `pr`: `git pull
     --ff-only`, the PR already merged), push the base branch when the charter's Push line says yes, append
     `landed <slug> <sha>`, rename your thread with `t3_thread_update` (see **Titles**), **Remove** the lane, and start
     the next queued Merge. Then show the slice's cost: every phase logged under its slug, whichever driver ran it.
     Run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total <slug>` and show what it prints, headed
     `Slice <n>/<max> · <slug>, all phases:`, word for word as Markdown tables, not in a code block. A hand-off is due.
   - `conflict`: the rebase onto the base branch conflicted. Run Build next in that lane; it leaves the queue.
   - `done audit`: rename your thread (see **Titles**), then run **Idle**. A hand-off is due.
   - `due audit`: **Remove** the lane (its Pick made no branch) and start no new slices. Once no
     lane is open (parked lanes aside), run the audit in the main checkout, on the base branch, alone.
   - `parked`: append `parked <item> lane <n> <lane path> spec <spec path> — <question>`, the spec path being the
     lane path joined with the one the `PHASE:` line names, then run the Stack **Stop** in the lane but keep it for
     the answer, **notify** the question in one line, and say it in your thread in the **Question** form under
     End. With the charter's On park `stop`, start no new
     phases and end the run once the running ones report.
   - `limit`: once the limit resets, run the same phase again at the same effort, saying the last run stopped partway
     on the usage limit, so it checks what is already done first. It doesn't count as a `failed`.
   - `failed`: run the same phase once more one effort level higher (max stays max), saying why the last run failed. A
     second `failed`: park the item as `failed: <why>`, as above, with spec path `-`.
   - `empty`: **Remove** the lane and start no new slices.
4. **Hand off** when one is due and step 5 doesn't end the run, so no driver thread outlives one slice:
   `t3_thread_launch` a new top-level thread with `workspaceStrategy: {type: "root"}`, the Driver's model and effort
   from **Models** on this session's provider instance, its title from **Titles**, and the message
   `/agent-kit:auto hand-off`. Append `driver <its link>`, say its link in one line, and start no more phases. A phase
   this thread started still reports here: append its `lane <n> PHASE: …` line and `t3_thread_send` that line to the
   current driver (the run file's last `driver` line), nothing else. When that send fails because the thread is
   gone, read the last `driver` line again and send there if it changed; if not, launch a new driver as above, append
   its `driver` line, **notify** its link in one line, and send the line to it. Once every phase this thread
   started has reported, log this thread's own tokens:
   `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - driver --alone`, then count it with the phases it
   started: `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total <the id in its Logged as line>`. End your
   reply with what the second prints, headed `This thread, with every phase it started, any slice:`, word for word as
   Markdown tables, not in a code block. Done when that table is shown.
5. Done when no lane is open (parked lanes aside), no phase is running, and new slices have stopped.

## End

Delete the task the last `watch` line names (`delete_scheduled_task`) and append `end`. **Notify** one line, then
report, saying so in one line when that or an earlier notice of the run reached the user by neither route.
With parked items, the report opens with how many questions need the user,
then each as a **Question**, written from the spec's `parked:` ledger entry (`sed -n` from the spec's last line
starting `- parked:` to the end of the file at the `parked` line's spec path, as the entry wraps), with its options
and recommendation as the entry gives them, none added; with no spec or no entry, say the item has no recorded
options:

- what is set aside, and that none of it has landed;
- the question as a story an actor would recognise, each option on its own line with what the user would see change,
  the recommendation, and why it is theirs to answer;
- how to answer: add the line `answer: <option>` to the spec, linked by the `parked` line's spec path, and run
  `/agent-kit:auto` again.

Write it for someone who has never read the kit: no "parked", "lane", "ledger", "decider" or test names.

After them, all taken from the run file's lines after its last `start`, not from what this thread saw: why new slices
stopped (Max slices, or the `PHASE:` line that stopped them, word for word), the slices landed (each `landed` line's
slug and commit), the run's tokens and estimated cost (log this thread and show its table as **Hand off**
does, headed `This thread:`, then `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py total "<the date and time
after the word start in the last start line, e.g. 2026-12-08 17:45>"`, headed `Whole run:`; show its tables and its
closing lines as printed, as Markdown tables, not in a code block), each audit with its result,
each problem the run worked around (the `problem` lines, one for each cause) with what would fix it, and how many
questions the landed slices settled without the user, by who settled them (`git show -s --format=%b <each landed sha> |
grep -o '^decided by [a-z]*' | sort | uniq -c`; Merge puts them in each slice's commit body).
