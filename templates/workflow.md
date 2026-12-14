# Workflow

The profile `/slice`, `/idea`, `/audit` and `/architecture` read (the agent-kit plugin). Each section heading below is one they refer to by
name; keep the headings.

- **Base branch**: `main`
- **Actors**: who uses what this repo ships, as reviewers name them in "noticed by" (e.g. customers, admins).
- **Packs**: the path of each rule pack this repo follows (a folder of rules shared by a family of repos, outside
  the kit), or none.

## Read

Docs every builder and reviewer reads first, in order: e.g. `CLAUDE.md`, `GLOSSARY.md`, `docs/DESIGN.md`.

## Gates

The commands that must all pass, exactly as run (e.g. `npm test`).

- **Not read**: paths no gate reads (e.g. `*.md`), or none, the default.

## Smoke

Each run with its command and the condition that triggers it in `/slice`, and where a new scenario goes. `/audit` runs
them all. "None" if the repo has none.

- **Try it**: how the user runs the app to see a change by hand (the command, and where to look), or none. `/slice`
  gives it when it hands a slice back before shipping.

## Stack

What a checkout needs running for the gates and smoke runs, so `/agent-kit:auto` can build slices side by side, each
in its own worktree. Each worktree's must be its own: two running at once share no database, port or data. "None"
only when a fresh clone passes every gate with no setup at all; installing dependencies is setup.

- **Start**: the command that sets it up and starts it in a fresh worktree, installs included.
- **Health**: a command that exits 0 only when it answers.
- **Stop**: the command that stops it and deletes its data, run before its worktree is removed.
- **Shared**: the gitignored paths every worktree uses from the main checkout (specs, notes), or none.
- **Idle**: optional, a command that frees the main checkout's own, keeping its data, while worktrees run.

## Backlog

- **Where**: the file or tracker query holding the items.
- **Pick**: the rule `/slice` uses to propose the next item.
- **Item format**: how `/idea` writes one, and where detail that doesn't fit goes.
- **Never on the backlog**: what `/idea` refuses or splits off, if anything.

## Tracker

- **Spec**: where a spec lives, how to publish it, and how to find a branch's spec (first line `Branch: slice/<slug>`).
- **Close**: what closes a spec after the merge.
- **Slices since the last audit**: how to count them.

## Spec contents

What a spec here must also cover, beyond the template: actors to separate in User Stories, Implementation Decisions
items, what Assumptions and Out of Scope always name. "None" if the template is enough.

## Review

How every review in this repo stops, whoever reviews (agent-kit's `reference/review-contract.md`). Leave a line out
for its default.

- **Max rounds**: 3
- **Pass score**: none, or a score out of 10 every reviewer must reach before review stops.
- **Also required**: none, or conditions that must hold before review stops (e.g. "smoke passes").
- **Paid seats**: none, or the most one review may spend on paid council seats (e.g. `up to $3`).

## Audit

Leave a line out for its default.

- **Every**: 6 slices or 1,500 changed lines since the last audit, whichever comes first (recorded and generated
  files aside; `/slice` asks for `/agent-kit:audit` at this count)

## Architecture

Optional: leave the section out and `/slice` never asks for an architecture scan.

- **Every**: 6 (slices between scans, twice that after a scan that adds no item; `/slice` asks for
  `/agent-kit:architecture` at this count)
- **Max items**: 2 (most backlog items one scan adds)
- **Pass score**: 7 (lowest council score out of 10 a candidate needs)

## Docs

Every doc `/slice`'s Docs step checks against the diff, with when each applies.

## Commits

- **Style**: subject and body conventions, any trailer.
- **Audit commit**: the prefix an audit commit's subject starts with (e.g. `audit:`). The kit finds the last one
  with `git log <base> -1 -E --grep='^<prefix>'`, which matches any line of the message, so a host that rewrites the
  merge or squash subject (Bitbucket's `Merged in audit/... (pull request #N)`) doesn't hide it.
- **Architecture commit**: the prefix an architecture scan commit's subject starts with, found the same way.
