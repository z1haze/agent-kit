# Workflow

- **Base branch**: `main`
- **Actors**: the kit's users (Stephen, teammates) and the agents running its skills.
- **Packs**: none

## Read

`README.md`

## Gates

None.

- **Not read**: none

## Smoke

None.

- **Try it**: none

## Stack

None.

## Backlog

- **Where**: `BACKLOG.md`
- **Pick**: first open item whose dependencies are done.
- **Item format**: `## <n>. <title>`, then what it does, `Depends on:`, `Done when:`. Extra detail goes under the item.
- **Never on the backlog**: nothing.

## Tracker

- **Spec**: `handoffs/<slug>.md` (gitignored), whose first line is `Branch: slice/<slug>`. Publishing is writing the
  file.
- **Close**: delete `handoffs/<slug>.md`. The slice's item leaves `BACKLOG.md` in the slice's own commit.
- **Slices since the last audit**: commits on `main` since the last audit commit.
