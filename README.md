# agent-kit

A Claude Code plugin for building software in small, reviewed slices, for use in T3 Code. It owns the process; each
repo describes itself in a few files under `docs/agents/`.

## Commands

| Command | What it does |
|---|---|
| `/agent-kit:setup` | Checks this machine and repo, drafts the repo's profile (and, for `/agent-kit:auto`, its charter) if it has none, points an empty repo to `/agent-kit:kickoff`, and optionally sets up council |
| `/agent-kit:kickoff [idea \| from <path>]` | Starts a new repo from an idea, or a rebuild of an existing product: brief, glossary, ADRs for the hard-to-reverse choices, a short design, a roadmap that opens with a walking skeleton, the profile and the charter. It stops for you three times: the brief, the decisions, the plan |
| `/agent-kit:idea` | Adds an idea to the backlog as one slice-ready item |
| `/agent-kit:prune` | Cuts the repo's `CLAUDE.md`/`AGENTS.md` down to the preferences and guardrails every session needs: procedures become skills, repo facts go to the profile, rules a tool could check go to the backlog, and the rest is deleted. Shows every change before writing |
| `/agent-kit:prune-tests [path]` | Cuts the test suite down to the tests that guard its critical paths and Severe failures: agrees the critical paths with you, proves each "covered elsewhere" cut by breaking the code and watching the covering test go red, lifts low-seam tests to the right seam, and deletes the rest with the code only they used. Shows every cut before deleting |
| `/agent-kit:slice` | Walks the next slice: pick, grill, test plan, spec, read-back, build, review, merge, in one session. Run it on Sonnet: it hands each segment to an agent on the model and effort in `reference/models.md` and relays their questions to you. A rerun resumes where the last stopped |
| `/agent-kit:audit [full]` | When `/slice` asks for it, at the profile's Audit Every (default 6 slices or 1,500 changed lines): reviews what the slices changed together, for what a per-slice review can't see, and fixes what's confirmed. `full` reviews the whole codebase instead |
| `/agent-kit:auto [max slices]` | Runs slices and audits unattended (needs the profile's Stack section): two slices at once by default, each in its own thread, worktree and environment, landing one at a time. Your thread coordinates; a slice's thread holds its phases, its questions to you and its cost. Each phase runs in a fresh agent with its own model and effort, questions answered from the repo's charter, by the phase's agent or, for the harder ones, by council or stronger models, stopping only for what only you can answer |
| `/agent-kit:architecture` | Only when you start it, e.g. after a big feature lands or when changes keep feeling harder than they should (no schedule: 9 scheduled scans on one repo added nothing): finds deepening opportunities with evidence in recently changed code, has council rank them, and adds the top ones to the backlog. `/slice` then builds them with council settling the design |

## Install

The kit runs in [T3 Code](https://github.com/pingdotgg/t3code), on a Claude provider instance. Install it from Claude
Code, in the Claude folder that instance uses:

```
/plugin marketplace add mattpocock/skills
/plugin marketplace add z1haze/agent-kit
/plugin install agent-kit@agent-kit
```

Run these once per machine. A repo that lists the plugin in its `.claude/settings.json` registers the marketplace
for you, so only the install is needed, but it doesn't install the plugin by itself. Installing agent-kit also
installs the `mattpocock-skills` plugin it depends on, from Matt Pocock's own marketplace, which must be added first.
For a private copy of this repo, your git needs to reach it without a prompt (`gh auth login`, then `gh auth
setup-git`).

Then run `/agent-kit:setup` inside the repo.

## What lives where

| | Where | Shared with |
|---|---|---|
| The process: skills, review contract, decider, models, criteria, probes, templates | this plugin | everyone who installs it |
| The repo's facts: gates, backlog, docs to keep in step, review rules (rounds, pass score, paid-seat cap) | the repo's `docs/agents/workflow.md` (the **profile**), plus optional `criteria.md`, `break-it.md`, `audit-areas.md`, `decisions/`, and `models.md` (its own models, efforts and Build effort criteria, over the kit's) | everyone working in the repo |
| What you want when you're not there to ask (goals, defaults, topics that always wait for you, run limits), for `/agent-kit:auto` | the repo's `docs/agents/charter.md` | everyone working in the repo |
| Who reviews for you: council seats (models, where they run, effort) and your own spend cap | `council.md` in your Claude folder (`$CLAUDE_CONFIG_DIR`, or `~/.claude`) | only you |

Only the profile is required. Without `council.md`, every review uses the kit's own reviewers, which need no setup.

## Specs

A spec isn't done when it's written. The agent that shaped it records its answers to a set of questions about it, then
two fresh agents answer the same questions from the spec, the docs and the code alone. Where an answer differs from the
recorded one, or a reader had to guess, the spec is fixed and two new readers get every question again. Readers also
call out what the questions missed: the shaping agent checks each callout, drops the ones that don't hold, and either
updates the spec or brings it to you when it needs a decision. Build starts only after a round in which every answer
matches; after three without one, you're asked, or in `/agent-kit:auto` the decider is. See
`skills/slice/read-back.md`.

## Reviews

Every review, in `/agent-kit:slice` and `/agent-kit:audit`, runs under `reference/review-contract.md`: one brief,
findings only with evidence (a source and a test that would fail), blocker/should/nit severities, a ledger across
rounds, and a stop rule the repo's profile tunes. A slice Shape rates `low` or `medium` gets one reviewer; `high`,
`xhigh` and `max` get every seat. Council, when you've configured it, runs that brief past the seats
in your `council.md`, which can be T3 Code agent threads or one-shot OpenRouter requests. Saying "council" yourself
runs that review on the change at hand, or, for a plan or a question, asks each seat once and reports where they
agree and disagree.
