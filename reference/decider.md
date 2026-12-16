# Decider

Who answers in the user's place when a skill runs with the argument `auto`. Every point in `/slice`, `/audit`,
`/architecture` or the review contract that asks the user, waits for them to agree, confirm, pick or settle, comes
here instead. The aim is that a run stops only for what no doc, no code and no stronger model can settle.

The **charter** is the repo's `docs/agents/charter.md` (format: `${CLAUDE_PLUGIN_ROOT}/templates/charter.md`): what
the owner wants, how they usually decide, and the topics they always decide themselves.

## Steps

1. **Settle it yourself first.** Answer each question the profile's Read list, the ADRs, the decisions, the charter or
   the code settles, citing which. A point that only shows the user something (dropped probes, a slice that needs no
   split) asks nothing: note it in the spec and carry on. Done when only open questions are left.
2. **Ask the owner list.** A question on the charter's **Ask me** list is `needs owner` at once; nobody else answers
   it.
3. **Decide what you can.** Take your own recommendation when it clearly wins on the criteria, you checked the
   evidence it rests on, and a later slice could cheaply reverse it. You have read more of the code around the question
   than a seat will, and seats nearly always confirm such a recommendation, each at the cost of reading that code
   again. Council settles the rest:
   - a decision the criteria's **Recording** gives an ADR, or one about money, stored data or who sees what;
   - one that adds, changes or departs from a rule or an ADR, or departs from a decisions line already there
     (recording this answer as a new one doesn't count);
   - options that tie on the criteria, or a recommendation resting on something you couldn't check;
   - a disagreement: a review left stuck, a candidate the seats split on.
4. **Council**: invoke `agent-kit:council` with the decide brief below, every question left for it in the step in one
   request. On `council unavailable`, start two seats yourself, in parallel: `delegate_task` on this session's
   provider instance (`role: "design"`), or, without T3 tools, two `agent-kit:reviewer` agents with the lens `ranking`,
   each on the **Decider seat** model and effort in `${CLAUDE_PLUGIN_ROOT}/reference/models.md`. Check each claim a
   seat makes about the code before using it.
5. **Settle each question** by the replies:
   - Every seat gives the same answer with `high` confidence: take it.
   - Every seat replies `NEEDS OWNER`: `needs owner`.
   - Otherwise (answers differ, or any `low`): one **tiebreak** seat, started the same way on models.md's **Tiebreak**
     row, with the brief, the question and each seat's reply and reason. Take its answer; its `NEEDS OWNER` is
     `needs owner`.
6. **Record** each answer steps 3 to 5 took, in the spec's Assumptions (an audit's notes; an architecture scan's log) as
   `decided by <agent | council | tiebreak>: <question> → <answer> (<reason>)`. One that would apply again beyond this work
   also goes to the decisions. Done when every question has an answer or is `needs owner`.

`needs owner` parks the work, as the calling skill's Auto mode says. Never guess past it.

## Decide brief

Fill in the `<…>` and send it word for word. Questions keep the calling skill's form: a story an actor would
recognise, the options scored by the criteria, a recommendation and the evidence already checked.

```
Advise only. Do not edit, commit, push, comment on PRs, or start subagents.
Repo: <abs path>  Branch: <branch>  Work: <the spec, backlog item or audit notes path>
Read first: docs/agents/charter.md, <the profile's Read list>, <the decisions for the questions>, the ADRs the questions touch

The owner of this repo is away. Answer each question as they would, from the charter, the docs and the code. Check
the code yourself; don't trust the question's framing. Prefer the option the charter's Defaults and the criteria at
<kit>/reference/criteria.md favour. Reply NEEDS OWNER only when the answer depends on something only the owner
knows (a business fact, a preference no doc states, money, a person) and say exactly what.

Questions:
Q1 <story> Options: <a (score), b (score)> Recommended: <x> Evidence: <what was checked>

Reply, one line per question:
Q<n> ANSWER: <option or text> CONFIDENCE: high|low REASON: <one line>
or
Q<n> NEEDS OWNER: <what only the owner knows, and why nothing in the repo settles it>
```
