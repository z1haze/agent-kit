# Backlog

## 2. Require T3 Code

Setup stops without the `t3-code` tools, and the routes kept for running outside T3 go: council's local-reviewer
branch, the decider's `agent-kit:reviewer` branch, slice's "in T3 Code only" title, setup's council note and the
council template's "Outside T3" note. See `docs/research/t3code-native.md`.

Depends on: none.

Done when: `grep -rn -i -E 'outside T3|without T3|No T3 tools|in T3 Code only|aren.t listed|`t3` or local'` over `skills/`, `reference/` and
`templates/` finds nothing, and setup in a session without the `t3-code` tools stops, saying the kit is for T3 Code.

## 3. Slice phases as T3 delegates

The `/slice` driver starts each segment with `delegate_task`, and the user answers a phase's questions in its own
thread, so the `ask` relay and `PHASE: waiting` go. Trial first: `docs/research/t3code-native.md`, Open questions 1
and 2.

Depends on: 2.

Done when: a trial answers those questions, and either `/slice` runs one slice end to end with phases as delegates
and its tokens logged per segment, or the result is recorded in the research doc and this item closed unbuilt.

## 4. T3 push in place of notify.py

Auto's notices reach the phone through T3's own mobile notifications, so `notify.py`, its setup step and the
PushNotification fallback go. Trial first: `docs/research/t3code-native.md`, Open question 3.

Depends on: 2.

Done when: a trial answers that question, and either those parts are gone with auto's notices arriving through T3,
or the result is recorded in the research doc and this item closed unbuilt.

## 5. Investigate T3 Workflows for the auto driver

Research spike, while Workflows are in Labs: could a T3 Workflow replace auto's run file and hand-off drivers?

Depends on: 2.

Done when: `docs/research/t3code-native.md` answers its Open question 4 with a trial's evidence and recommends keeping
or replacing the run file and hand-offs.

## 6. Close a slice before its local merge

`/slice` Merge's local route runs `git merge --ff-only`, then closes the spec as the profile's Tracker says. A Close
that edits a tracked file (a backlog item, an issue list) leaves that edit uncommitted on the base branch, where the
next slice's `git add -A` sweeps it into its own commit.

Depends on: none.

Done when: `skills/slice/SKILL.md` Merge closes the spec before the commit it fast-forwards, and the profile
template's Close line says a tracked edit lands in the slice's commit.
