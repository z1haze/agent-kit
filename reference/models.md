# Models

Which model and effort each agent the kit starts runs on. A
repo's `docs/agents/models.md` overrides these row by row, with the same table. A phase can be raised, never lowered,
by what it reports.

| Agent | Model | Effort |
|---|---|---|
| Driver | `claude-sonnet-5-6` | medium |
| Shape (Pick, Grill, Test plan, Spec, Read-back) | `claude-opus-5-6` | max |
| Spec reader | `claude-sonnet-5-6` | medium |
| Build (TDD, Tidy, Smoke, Docs) | `claude-sonnet-5-6`; `claude-opus-5-6` at `xhigh` or `max` | the spec ledger's `Build effort`, default medium |
| Review and Merge | `claude-sonnet-5-6` | high |
| Audit | `claude-opus-5-6` | high |
| Reviewer, first round (and ranking) | `claude-sonnet-5-6` | high |
| Reviewer, later rounds | `claude-sonnet-5-6` | medium |
| Decider seat, without council | `claude-sonnet-5-6` | high |
| Tiebreak | `claude-fable-5-2` | max |

The native Agent tool takes the short name (`sonnet`, `opus`, `fable`) as `model`, and the effort as `effort`: pass
both every time. `delegate_task` and `t3_thread_launch` take the full id.

`Spec reader` is Build's default on purpose: a line only a stronger model reads right is one Build may get wrong.

Council seats are not here: each runs as the user's `council.md` says.

`Driver` is what `/auto`'s slice threads run on, and a coordinator that a late answer starts. The `/slice` driver and
the `/auto` coordinator are otherwise the session the user runs them in, so their model is theirs to pick.
