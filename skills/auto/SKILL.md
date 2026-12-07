---
name: auto
description: Run slices, audits and architecture scans back to back with nobody watching, each phase in a fresh agent, the decider answering in the user's place.
disable-model-invocation: true
---

`/agent-kit:auto` is a thin **driver**: it runs `/agent-kit:slice`, `/agent-kit:audit` and `/agent-kit:architecture`
with the argument `auto`, one phase at a time, each in a fresh T3 Code agent with its own model and effort. Questions
the user would answer go to the **decider** (`${CLAUDE_PLUGIN_ROOT}/reference/decider.md`). The driver never reads
code, specs or diffs: it reads each phase's one-line result, so it stays small for a whole run.

Read the repo's **profile**, `docs/agents/workflow.md`, and its **charter**, `docs/agents/charter.md`. With no
profile, tell the user to run `/agent-kit:setup` and stop. With no charter, draft one with the user from
`${CLAUDE_PLUGIN_ROOT}/templates/charter.md`, the README, the backlog and the decisions, show it, and on approval commit
it on the base branch: it is the one thing the run asks before it starts.

The **run file** is `.git/agent-kit-auto.md`: untracked and outside every diff. It holds the run's start, the slices
merged, the **Parked** list (item, branch, the question) and one line per phase result. Create it on the first run.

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

## Start

1. Check: the `t3-code` tools are listed (load `delegate_task` with ToolSearch first) and `orchestrator_capabilities`
   resolves the models above on this session's provider instance. Missing: tell the user `/agent-kit:auto` needs T3
   Code, and stop. The tree is clean apart from the run file.
2. Read the run file. For each Parked entry, check its spec ledger for a line `answer: …` the user added: those come
   first, before any new pick, and leave Parked.
3. State in one line: the run's slices so far against Max slices, the parked count, and the branch.

## Loop

1. **Next**: from the branch, as `/slice`'s Detect the phase says: a `slice/` branch resumes that slice; an `audit/`
   branch resumes the audit; the base branch picks (or resumes an answered parked slice by checking out its branch).
2. **Run** the phase in one fresh agent: `delegate_task` with `mode: "async"`, `isolation: "shared"`, the phase's
   model and `options: {effort}` from **Models**, `role: "implementation"`, a new `clientRequestId`, and this task,
   filled in:

   ```
   In <abs repo path>, read <kit path>/skills/<slice|audit|architecture>/SKILL.md and follow it with the argument
   `auto`. In every kit file, `${CLAUDE_PLUGIN_ROOT}` is <kit path> and `${CLAUDE_SKILL_DIR}` is that skill's folder
   under it.
   You run unattended: nobody will answer a question. Where the skill would ask the user, follow its Auto mode and
   <kit path>/reference/decider.md; you may start the subagents and delegates they name, nothing else.
   Parked items, skip them: <list or none>
   Keep your context under 100k tokens. End with the one AUTO: line the skill's Auto mode defines.
   ```

   `<kit path>` is this skill's `${CLAUDE_PLUGIN_ROOT}`, written out as an absolute path. Wait for its finished notice; don't poll. Read only its result's last `AUTO:` line (a missing line is `failed`).
   Append it to the run file.
3. **Act** on the status:
   - `done shape`: run Build next, at the effort in the spec's `Build effort:` ledger line (`grep` it; don't read the
     spec).
   - `done build`: run Review and Merge next.
   - `done merge`: count the slice; the audit and architecture counts in `/slice`'s Pick decide what runs next.
   - `done audit`, `done architecture`: back to step 1.
   - `continue`: the same phase again in a fresh agent. A phase on its third `continue` is parked as `stalled`.
   - `due audit`, `due architecture`: run that skill as the next phase, on the base branch.
   - `parked`: add the item, branch and question to Parked, and `PushNotification` the question in one line. With the
     charter's On park `stop`, end the run; otherwise step 1.
   - `failed`: run the same phase once more one effort level higher, saying why the last run failed. A second
     `failed`: park the item as `failed: <why>`, `git checkout <base>` when the tree is clean, and continue.
   - `empty`: end the run.
4. **Hand off** after each `done merge`, `done audit` or `done architecture`, unless step 5 ends the run, so no
   driver thread outlives one slice. Write the run file, then `t3_thread_launch` a new
   top-level thread with `workspaceStrategy: {type: "root"}`, the Driver's model and effort from **Models** on this
   session's provider instance, the title
   `auto: <repo> (<n>)`, and the message `/agent-kit:auto`. Say its link in one line, and stop: the new driver reads
   the run file and carries on.
5. Done when Max slices have merged in this run (counted across hand-offs), or `empty`, or a stop above.

## End

`PushNotification` one line, then report: the slices merged (slug and commit), each audit and architecture scan with
its result, each Parked item with its question as a story with the options and the decider's reasons, and how many
decider answers were taken (they're in each spec's Assumptions; `grep -r "decided by" <specs>` finds them). To unpark
one, the user writes `answer: …` in its spec's ledger and runs `/agent-kit:auto` again.
