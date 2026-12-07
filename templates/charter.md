# Charter

What the owner wants when they aren't here to ask. `/agent-kit:auto` and the decider read it
(agent-kit's `reference/decider.md`). Keep the headings.

## Goals

What this repo is for and what matters most right now, in priority order.

## Defaults

How the owner usually decides, one line each: e.g. "the smaller change wins", "match the existing pages' patterns",
"never lose saved data", "admins over customers when they conflict".

## Ask me

Topics that always wait for the owner, whatever the decider thinks: e.g. a new dependency, pricing or money,
deleting stored data, a public API or wire change, reversing an ADR.

## Run

- **Max slices**: 6 (slices merged per `/agent-kit:auto` run, then it stops)
- **Parallel**: 2 (slices built at once, each in its own worktree; 1 builds them one at a time)
- **Ship**: local (`local`: fast-forward into the base branch; `pr`: open a pull request, merge it when checks pass)
- **Push**: no (`yes`: push the base branch after each merge)
- **On park**: next (`next`: carry on with the next item; `stop`: end the run)
- **Models**: leave out for the defaults in agent-kit's `reference/models.md`, or name a model and effort per phase:
  Shape, Build, Review, Audit, Architecture.
