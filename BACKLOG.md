# Backlog

## 1. Investigate a T3 Code-native agent-kit

Research spike: should the kit stop being agnostic and rely on T3 Code's tools, so its flows can use them?

- Inventory the T3 tools the kit could call (thread launch/send/wait, delegate_task, schedule_task, worktree and
  pull-request tools, workflow_stop, pending_request, preview) against what auto, council and slice do today through
  the CLI and shell.
- Per skill (auto, council, slice, audit, idea, ...): what a T3-only version gains and loses.
- Cost of dropping agnosticism: non-T3 users, Claude-only seats.
- Recommend one: go all-in, T3 as an optional adapter layer, or stay agnostic.

Depends on: none.

Done when: `docs/research/t3code-native.md` recommends one option with evidence and lists follow-up slices.
