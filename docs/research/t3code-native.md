# A T3 Code-native agent-kit

Should the kit stop being written to work with or without T3 Code, and rely on T3's tools instead? Researched
2026-12-21, in a T3 Code thread on the Claude Personal instance, from the kit at `2dd68c3`, T3's tool descriptions as
this session lists them, one `orchestrator_capabilities` call, and T3 Code's public repo (`pingdotgg/t3code`). No
thread, task, pull request or worktree was created.

## Recommendation

**Go all-in on T3 Code, narrowly**: require it, delete the routes kept for running outside it, and move a flow onto a
T3 tool only where a live trial shows the tool removes a workaround the kit carries today. Don't port flows that work
(the `/slice` driver's Agent tool, `tokens.py`, the run file) just because a T3 tool could do the same job.

Scored by `reference/criteria.md` and `docs/agents/criteria.md`:

| | All-in, narrowly | T3 as an optional layer | Stay agnostic |
|---|---|---|---|
| **Correct** | Same behaviour in T3, where the kit runs. | Same. | Same. |
| **Easy to follow** | One route per job: every "without T3" branch goes. | Two routes per job, as today. | Two routes per job, and new T3 gains need a second route each. |
| **Consistent** | Council, decider and auto all start seats the same way. | As today: `delegate_task` in T3, `agent-kit:reviewer` outside. | As today. |
| **Small** | Deletes the branches listed below; adds one setup check. | Adds nothing, deletes nothing. | Adds a fallback for every T3 tool adopted. |

The options tie on **Correct**, so **Easy to follow** decides, and all-in wins it. The repo's criteria take away the
only reason for the other two: "Keeping a skill working outside T3 Code is no reason for or against an option"
(`docs/agents/criteria.md`). "Narrowly" follows from **Simplest wins**: a T3 tool that replaces something already
working adds coupling (see **Cost**) without removing a part.

Which T3 tools each skill would use, once the follow-ups land:

| Skill | T3 tools |
|---|---|
| auto | `delegate_task`, `t3_thread_launch`, `t3_thread_send`, `t3_thread_read`, `t3_thread_update`, `orchestrator_capabilities` (as today); T3's own mobile notifications in place of `notify.py`, if slice 4 confirms them |
| council | `delegate_task` for every Claude seat, no local-reviewer route; `oneshot.py` stays for paid seats |
| slice | `t3_thread_update` (always, not "in T3 Code only"); `delegate_task` for phases in place of Agent + SendMessage, if slice 3 confirms it |
| setup | `orchestrator_capabilities`, as a required check |
| decider | `delegate_task` for its own seats, no `agent-kit:reviewer` route |
| audit, architecture, idea, kickoff, prune, prune-tests | none: nothing to gain |

## Baseline

The kit as it is at `2dd68c3`:

- `/agent-kit:auto` needs T3: "Missing: tell the user `/agent-kit:auto` needs T3 Code, and stop"
  (`skills/auto/SKILL.md` Start step 1). Each phase is a `delegate_task` with `mode: "async"`, `isolation: "shared"`;
  hand-offs are `t3_thread_launch`; forwards are `t3_thread_send`.
- Council runs Claude seats as T3 threads in T3 and as local reviewers outside it: "No T3 tools, and the model is a
  Claude model: the seat runs as a local `agent-kit:reviewer` subagent instead" (`skills/council/SKILL.md`, Seat
  check). Paid seats are one-shot OpenRouter calls (`skills/council/oneshot.py`), with or without T3.
- Every other skill runs without T3. `/agent-kit:slice` uses T3 only to title its thread ("in T3 Code only (load
  `t3_thread_update` with ToolSearch; without it, skip)", Driver step 3) and, in auto mode, to send or launch on a
  parked answer (**Answered here**). Its driver runs segments with the native Agent tool and relays questions with
  SendMessage.

## Inventory

Each T3 tool this session lists, against what the kit does today.

| T3 tool | What its description says | The kit today | Use? |
|---|---|---|---|
| `delegate_task` | "Start one child agent with only `task`. No parent history." `isolation`: `shared` or `worktree`; `mode`: `async` or `wait` ("At most 45 s") | auto's phases, council's `t3` seats, decider seats | Already used. Candidate for `/slice` phases (slice 3). |
| `task_status`, `task_cancel`, `t3_thread_interrupt` | Read or stop one delegated task, or interrupt a thread's turn; cancel "Stops its running and queued turns, its delegates, and its PR watches" | auto reads results from completion notices; never cancels | Already enough. |
| `t3_thread_launch` | "Top-level thread"; `workspaceStrategy` root/worktree/existing_worktree; `notifyOnCompletion`; `outputSchema` | auto's hand-off drivers | Already used. |
| `t3_thread_send`, `t3_thread_wait`, `t3_thread_read` | Send (auto/queue/steer/restart), wait ("max 45000" ms), read any thread | auto's forwards and hand-off liveness check | Already used. |
| `outputSchema` on launch/send, `t3_submit_output` | "JSON Schema for a result the turn must return as data, read back as `output`" | Phases end with a `PHASE:` line the driver reads | No: `delegate_task` takes no `outputSchema`, and the one-line result already works. |
| `create_threads` | "Create new top-level threads in this checkout. Not delegation." Up to 20 (`maxBatchThreads: 20`) | auto makes at most Parallel lanes, one Shape at a time | No use. |
| `t3_thread_update`, `t3_thread_organize`, `t3_thread_list` | Rename; pin/snooze/settle/archive; list | slice and auto rename threads | Already used (rename). Settle/archive: no use found. |
| `schedule_task`, `list_scheduled_tasks` | Prompt on interval, fixed time, once or webhook | Nothing: 38a5a3a dropped auto's 15-minute watch because "the 15-minute check left a thread behind each time"; architecture scans are manual-only | No use. |
| `t3_worktree_handoff`, `t3_worktree_list`, `t3_worktree_status` | Move this thread to a new worktree; list refs | auto's lanes are `git worktree add --detach`, "because a slice's phases are separate agents that must share one checkout" (`skills/auto/SKILL.md`, Lanes) | No: a lane outlives each phase's thread. |
| Pull requests and CI (`pull_request_create`/`read`/`merge`/`review`/`respond`, `watch_pull_request`, `ci_logs`, `ci_rerun`) | Push and open a PR, merge with `auto` "when required checks pass", wake on checks and comments | Ship `pr` hands the branch to the full send skill; auto merges "once its checks pass" | No: "Subagents cannot watch pull requests—the parent thread watches PRs instead" (t3code `docs/user/subagents.md`), and auto's Merge runs in a delegate. |
| Issues (`create_issue`, `list_issues`, `link_issue`, ...) | "File an issue in a project's tracker" | Backlog is a file (`BACKLOG.md` here) | No use. |
| `t3_workflow_stop` | "Stop a running Claude workflow in a thread" | The kit starts no Claude workflows | No use. |
| `t3_pending_request` | List, read or answer "Pending user questions in a thread" | The `/slice` driver relays `PHASE: ask` replies with SendMessage | Only with slice 3, if phases become delegates. |
| `send_to_user` | "Show the user a Markdown message in this thread ... before your turn ends" | Phase agents return text to their driver | No use: a phase's text goes to the driver, not the user. |
| `request_secret` | "Ask for secrets in a private card" | setup has the user run `security add-generic-password` themselves for the OpenRouter key and notify URL | Possible, small: setup could take the key in a card. Not a follow-up: setup runs once per machine. |
| Preview and devices (`preview_*`, `device_*`, `html_preview`) | The shared browser; simulators and emulators | Smoke runs are each repo's own commands | No use in the kit; a repo's Smoke line may name them. |
| `t3_environment_*`, `t3_project_*`, `t3_thread_handoff`, `t3_thread_transfer`, `t3_thread_configure`, `t3_thread_search`, `t3_queue`, `t3_attachment_*`, `t3_mcp_server_update`, `t3_mcp_servers_read`, `t3_theme_*`, `t3_background_wait`, `t3_feedback` | Environments, projects, moving or configuring threads, search, queue, attachments, MCP servers, theme, background shells, feedback | Nothing | No use. |
| Workflows (Labs; no tool beyond `t3_workflow_stop` in this session) | "Durable TypeScript scripts that chain agents, code steps, schedules, webhooks, issue/PR triggers, and human approvals into multi-stage runs that survive server restarts" (t3code `docs/user/workflows.md`) | auto's driver keeps its state in the append-only run file and hands off to a new thread each slice | Open question; see slice 5. |

Claude Code's own tools the kit uses, for comparison: Agent and SendMessage (the `/slice` driver, every
`agent-kit:reviewer` fallback), PushNotification (auto's notify fallback, which "never reached" the owner with Remote
Control inactive, as the owner recorded in Shape on 2026-12-21), Monitor and Cron (unused since 38a5a3a).

## Per skill and script

- **auto**: already T3-only. Gains: T3's own mobile push "when agents finish, fail, or need your approval or input"
  (t3code `docs/user/mobile-notifications.md`) could replace `notify.py`, its keychain entry and the PushNotification
  fallback, if it fires for a phase that ends its turn parked (slice 4). Workflows might replace the run file and
  hand-off drivers (slice 5). Loses: nothing.
- **council**: gains one route for Claude seats; the local-reviewer branch and the "`instance` pin doesn't hold
  outside T3" caveat go (slice 2). Loses: a Claude seat no longer runs in a plain Claude Code session.
- **slice**: gains an unconditional thread title (slice 2). Bigger, unproven: phases as `delegate_task` children,
  which "Yes—has its own composer" and whose approvals land "In the child thread (and surfaced via parent)" (t3code
  `docs/user/subagents.md`), so the user could answer Shape's grilling in the phase's own thread and the driver's
  `ask` relay, `PHASE: waiting` and the Agent-tool model mapping in `reference/models.md` could go (slice 3). Loses:
  the native Agent tool's `agentId`, which `tokens.py log --agent` counts from; T3 children are counted by matching
  their first prompt, which already works for auto.
- **audit**: nothing to gain; its seats go through council and the review contract.
- **architecture**, **kickoff**: nothing to gain. Their "`council unavailable` → two `agent-kit:reviewer`" fallback is
  for having no `council.md`, not for running outside T3, so it stays.
- **idea**, **prune**, **prune-tests**: nothing to gain; no agents or delegates.
- **setup**: gains a required check: stop, saying the kit is for T3 Code, when the `t3-code` tools aren't listed;
  its council step drops "When they aren't listed, say a Claude seat will run here as a local reviewer" (slice 2).
  `request_secret` could take keys in a card; not worth a slice.
- **decider** (`reference/decider.md`): its "without T3 tools, two `agent-kit:reviewer` agents" branch goes; it only
  runs under auto, which already requires T3 (slice 2).
- **`tokens.py`**: nothing to gain. `t3 usage tokens` and `t3 usage cost` "report daily totals by model" (t3code
  `docs/user/usage.md`), not per thread, so they can't split a slice by segment. Keeps reading Claude Code's session
  files.
- **`notify.py`**: deleted if slice 4 confirms T3's push; otherwise unchanged.
- **`oneshot.py`**: nothing to gain; paid seats stay one-shot (see **Claude-only seats**).

## Cost of dropping agnosticism

Running outside T3 Code carries no weight (`docs/agents/criteria.md`). What the kit itself gains and loses:

- **Routes it deletes**: council's local-reviewer branch (`skills/council/SKILL.md`: two Seat check bullets and Run
  the seats' Local subagent bullet), the decider's `agent-kit:reviewer` branch, slice's "in T3 Code only ... without
  it, skip", setup's "when they aren't listed" sentence, and the council template's "Outside T3, a Claude model
  runs as a local subagent" note. The README's "(needs T3 Code ...)" on auto went in this slice, when the README
  began saying the whole kit is for T3 Code.
- **Coupling to T3's tool surface**: T3 ships fast. Its repo published four stable releases in two weeks (v0.1.14
  2026-12-05, v0.1.15 12-08, v0.1.16 12-12, v0.1.17 12-19) and nightlies several times a day; its orchestrator tool
  definitions (`apps/server/src/mcp/toolkits/orchestrator/tools.ts`) changed in 11 commits from 2026-11-21 to
  2026-12-21, among them "fix(mcp): t3_thread_send no longer presents a steer as read" (#53238) and "feat(mcp): find a
  launched thread by request ID without retrying" (#57518). By their titles, the changes add or clarify; none of
  that file's last eight commit titles names a removed tool or parameter. The kit already carries this coupling in
  auto and council; all-in adds `t3_thread_update` as required and, after slices 3–5, more.
- **What can't be checked without T3**: any kit flow that starts a seat. Today a plain Claude Code session can run a
  `/slice` review end to end with local reviewers; after slice 2, a configured council runs only in T3, and with no
  `council.md` the review contract's fallback reviewers still run anywhere.

## Claude-only seats

The capabilities call lists two enabled instances, Claude Personal and Claude Work, each with Opus 5.6, Sonnet 5.6,
Opus 5.5, Sonnet 5.5, Fable 5.2 and Haiku 5.5 (`"canRunCrossProviderChildTask": true`). Codex, Grok Build, OpenCode,
Antigravity, fx, Kiro, Muse Code and Pi are configured but `"Provider instance is disabled."`; the disabled Open Router
instance now lists `openai/gpt-6.1-sol-pro` and `meta/muse-wonder` beside Claude models.

Enabling one of them would give council agentic non-Claude seats, that read the checkout and run commands. That is
the route the 2026-11-06 audit used: paid seats as agentic T3 threads through a Claude Code instance pointed at
OpenRouter cost $20.67 for one audit and added little Opus didn't find (recorded in Shape on 2026-12-21 from the owner's council notes,
which put the one-shot route at about $0.40–0.50 per area per seat). A Codex or other subscription-billed instance
would change the price but not the finding that outside models added little. Recommendation: keep Claude-only `t3`
seats and one-shot paid seats; no follow-up.

## Open questions

Each needs a live T3 trial.

1. Can a `delegate_task` child ask the user a question (grilling, the hand-back's feedback) and get the answer in its
   own thread, with the parent woken only when it finishes? Settled by slice 3.
2. Does `tokens.py log` count a `/slice` phase run as a T3 child as it counts auto's, by matching its first prompt?
   Settled by slice 3.
3. Does T3's mobile push fire on the owner's phone when an auto phase ends its turn parked, and when a run ends, with
   T3 Connect signed in and no notify URL stored? Settled by slice 4.
4. Can a T3 Workflow start Claude phases on a chosen model and effort, hold the queue's one-merge-at-a-time rule, and
   resume after a restart, so auto's run file and hand-off drivers could go? Settled by slice 5.

## Follow-up slices

Also on the backlog, numbered after this item.

2. **Require T3 Code**: setup stops without the `t3-code` tools; council, the decider, slice and the council template
   lose their outside-T3 routes. Depends on: none. Done when
   `grep -rn -i -E 'outside T3|without T3|No T3 tools|in T3 Code only|aren.t listed|`t3` or local'` over `skills/`, `reference/` and
   `templates/` finds nothing, and setup in a session without the `t3-code` tools stops with that message.
3. **Slice phases as T3 delegates**: the `/slice` driver starts each segment with `delegate_task` and the user answers
   questions in the phase's thread, if a trial shows that works. Depends on: 2. Done when a trial answers Open
   questions 1 and 2, and either `/slice` runs one slice end to end with phases as delegates and its tokens logged per
   segment, or the trial's result is recorded in this doc and the item closed unbuilt.
4. **T3 push in place of notify.py**: Depends on: 2. Done when a trial answers Open question 3, and either
   `notify.py`, its setup step and the PushNotification fallback are gone with auto's notices arriving through T3, or
   the result is recorded here and the item closed unbuilt.
5. **Investigate T3 Workflows for the auto driver**: a spike, while Workflows are in Labs. Depends on: 2. Done when
   this doc answers Open question 4 with a trial's evidence and recommends keeping or replacing the run file and
   hand-offs.
