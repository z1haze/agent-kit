---
name: council
description: Run a review brief, or a question, past several models at once, as configured in the user's council.md. Invoked by the review contract's Council mode, or when the user says "council".
---

# Council

A council runs one request past several reviewers (**seats**) and returns each reply. The request is a review brief
from the review contract, an advice request from another kit file (sent word for word, one round, no
verdicts or ledger), or whatever the user said "council" about (see **Asked directly**). It belongs to the kit, but
its seats are personal: which models, where they run, and what they may cost come from the user's **config**, not
from here. Every step below says what to do when something it needs is missing; none of them is a reason to stop
except where it says to reply `council unavailable`.

## Config

The config is the first of these that exists: `$CLAUDE_CONFIG_DIR/council.md`, `~/.claude/council.md`. Its format is
`${CLAUDE_PLUGIN_ROOT}/templates/council.md`.

- **No config**: reply `council unavailable: no council.md` and stop. The review contract then runs its fallback.
- Read `members`, `fallback` and the optional `budget_usd` from it. The **spend limit** for this run is the lower
  of the **Paid seats** cap (the caller's, from the repo's profile, or one the user states for this run) and
  `budget_usd`; with no cap, it is 0 and no `via: api` seat can run.
- Never put a different model, instance or effort in a seat than the one the config names, with one exception: from
  a review's round 2, a seat named above `high` runs at `high`, since that round checks only the ids it names and
  changed lines.

## Seat check

Before anything is sent, check each `members` seat by its `via`, and state in one line which seats run and why.

- **`via: api`** (one OpenRouter request): run `python3 -I ${CLAUDE_SKILL_DIR}/oneshot.py check`.
  - Exit 2 (no key) or 4 (refused): the seat can't run.
  - The spend limit is 0, or `ok` but the credit or the key's remaining limit is under the spend limit: the seat
    can't run.
- **`via: t3`** (a T3 Code agent thread): the `t3-code` MCP tools must be listed, and `orchestrator_capabilities`
  must resolve the seat's model on its `instance`.
  - No T3 tools, and the model is a Claude model: the seat runs as a local `agent-kit:reviewer` subagent instead, with
    the seat's model, on this session's account. Say so: the `instance` pin doesn't hold outside T3.
  - No T3 tools, and the model isn't Claude: the seat can't run.
  - T3 is there but the model doesn't resolve on that instance: the seat can't run.

Then:

- Every `members` seat can run: run **members**.
- Otherwise check the `fallback` seats the same way. Every one can run: run **fallback**, saying which member failed
  and why.
- Neither: reply `council unavailable: <each seat that failed, and why>` and stop.

The list chosen at round 1 holds for every round; in any round the caller may name the seats that run, and the
rest sit the round out. When the caller names a seat at round 1, only the named seats are checked, and one that can't
run makes the reply `council unavailable`, so the caller's own fallback keeps its breadth. If a seat fails in a later
round, retry it once; if it still fails, switch to fallback from that round and say so.

A seat refused for a usage limit (`You've hit your … limit · resets <when>`) can't run until that reset: don't retry
it. In any round, stop the other seats of the list it is in and check the lists again as above, that seat counting as
one that can't run, with the reset as its reason.

## Run the seats

All seats of a round run in parallel. A fallback seat gets the brief plus `Lens: <its lens>` (an advice request:
`Lens: ranking`); a member seat gets the brief word for word.

Hand each reply to the caller the moment it arrives, so its findings get checked against the code while the other
seats run. A `t3` or local seat reads the live checkout: leave the reviewed files unedited until every one of
them has replied. An `api` seat got a copy and holds nothing up.

- **`via: t3`**: `delegate_task` on the seat's instance and model, at its effort (`role: "review"`, `mode: "async"`,
  a new `clientRequestId` each round). Save each `taskId`; each finished seat sends a notice, so there is nothing to
  poll.
- **Local subagent** (a `t3` seat outside T3): spawn an `agent-kit:reviewer` with the seat's model and the brief.
- **`via: api`**: write the brief to a temp file and run, as a background shell command,
  `python3 -I ${CLAUDE_SKILL_DIR}/oneshot.py review --model <model> --effort <effort> --repo <repo> --base <base>
  --brief <file> --max-usd <spend limit left>`. Add `--paths <the target's paths>` when the brief limits the target to
  paths, `--include <each Read-first file>`, and from round 2 `--base <last round's commit>`. Wait for it to exit.
  - Exit 3: the estimate is over the spend limit left. Ask the user before going over; otherwise the seat gets
    `no reply`.
  - It stops with "over the cap": the target is too big for one request. Retry once with `--paths` narrowed to the
    files the brief's target changed most; still too big: `no reply`.
  - Exit 4: OpenRouter refused or failed; retry once, then `no reply`.
  - Add each reply's `cost_usd` to the run's spend.

A seat that times out, errors or returns nothing is not approval: retry it once, then mark it `no reply`.

## Return

Each seat's reply unchanged, labelled with its name, its lens (fallback seats), its model, where it ran, and the effort
it ran with (`effort not exposed` when the route doesn't say). The caller verifies the findings and decides the next
round under its own rules. Seats keep no history: each round starts each seat fresh with the
caller's new brief.

## Asked directly

When the user said "council" themselves, there is no brief yet:

- **About a change** (a diff, a branch, a PR, or the work just done): run
  `${CLAUDE_PLUGIN_ROOT}/reference/review-contract.md` with this council as its reviewers.
- **About anything else** (a plan, a design, a decision, a question): one round, with no verdicts, scores or ledger.
  Write the request once, in the user's words, with the context a seat needs to answer it and the line `Advise only.
  Do not edit, commit, push, comment on PRs, or start subagents.` Each seat gets it word for word: a `t3` or local
  seat also gets the files to read; an `api` seat gets them as `--include`, with no `--base`. Reply to the user with
  what the seats agree on, where they disagree with each side's reason, and the next step you recommend. Check any
  claim a seat makes about the code against the code before repeating it.

Then run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - council` and end your reply with what it prints,
word for word as Markdown tables, not in a code block.

## Report

A table with a row per seat and a column per round: verdict and score, `no score` when a seat gave none (never invent
one), `no reply` when it failed. Then which list ran and why, where each seat ran, each api seat's cost, and the
run's total spend against the spend limit.
