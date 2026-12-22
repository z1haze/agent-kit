# Models

Which model and effort each agent the kit starts runs on. A
repo's `docs/agents/models.md` overrides these row by row, with the same table. A phase can be raised, never lowered,
by what it reports.

| Agent | Model | Effort |
|---|---|---|
| Driver | `claude-sonnet-5-6` | medium |
| Shape (Pick, Grill, Test plan, Spec) | `claude-opus-5-6` | max |
| Build (TDD, Tidy, Smoke, Docs) | `claude-sonnet-5-6`; `claude-opus-5-6` at `xhigh` or `max` | the spec ledger's `Build effort`, default medium |
| Review and Merge | `claude-sonnet-5-6` | high |
| Audit | `claude-opus-5-6` | high |
| Reviewer, first round (and ranking) | `claude-sonnet-5-6` | high |
| Reviewer, later rounds | `claude-sonnet-5-6` | medium |
| Decider seat, without council | `claude-sonnet-5-6` | high |
| Tiebreak | `claude-fable-5-2` | max |

The native Agent tool takes the short name (`sonnet`, `opus`, `fable`) as `model`, and the effort as `effort`: pass
both every time. `delegate_task` and `t3_thread_launch` take the full id.

Council seats are not here: each runs as the user's `council.md` says.

The `/slice` driver is the session the user runs it in, so its model is theirs to pick.
