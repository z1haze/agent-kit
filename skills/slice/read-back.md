# Read-back

How Shape proves a spec is clear before Build gets it. **Readers**, fresh agents who weren't in the conversation, answer
questions about the spec, and their answers must match the ones you recorded before they started. Build has only the
spec, the docs and the code too, so what a reader gets wrong, Build would have built wrong.

## 1. Record the key

The **key** is the file `git rev-parse --git-path agent-kit-read-back-<slug>.md` names: each question with your answer,
then what each round found (step 4). Write it before the spec is published, since a rerun has no conversation to answer
from: a rerun that finds the spec written carries on with the key there, its round count included. When that key is
missing (another clone), write it from the spec and have the user confirm its answers before the first round. Nothing a
reader is given mentions the key.

Q1 is always: "What would you build, what will each actor see that they don't see today, and what would you leave as it
is?" Then write a question for each of these, one question covering several where they meet in one case:

- each thing settled in Grill, Test plan and Size, whoever settled it, cuts included;
- each user story path;
- each item under Implementation Decisions;
- each line under Out of Scope.

Ask what happens in one concrete case ("Dana removes the last seat while an invoice is open: what do they see, and what
is stored?"), in words that don't hint at the answer; a yes or no question gives it away.

Answer from what was agreed, not from the spec's wording: something agreed and never written down is the gap most worth
finding. For a decision you made alone while writing the spec, your own answer stands, unless an actor would notice it
or it changes what is stored: then ask the user before the first round. Done when every item above has a question, and
every question its answer in the key.

## 2. Ask the readers

Start two `agent-kit:reviewer` agents at once with the brief below, on the **Spec reader** row of
`${CLAUDE_PLUGIN_ROOT}/reference/models.md`. Every round gets two new ones, told nothing of earlier rounds. Leave the
spec unedited until both have replied. One that fails or skips a question is replaced, in the same round.

Fill in the `<…>` and send it word for word:

```
Read only. Do not edit, commit, push, comment on PRs, or start subagents.
Lens: read-back
Repo: <abs path>  Spec: <its path, or the command that prints it>
Read first: the spec, <the profile's Read list>, <the ADRs the spec touches>, <the rules files covering its modules>

You are about to build this spec and there is nobody to ask. Answer each question with what you would build, from the
spec, those docs and the code. Where no line settles it, say GUESS: a guess that sounds sure hides the gap.

Questions:
Q1 <question>

Reply:
Q<n> ANSWER: <what happens, specifically> FROM: "<the line that settles it, quoted>" (<file>) | GUESS
Then report what the questions didn't ask about, only where it would change what you build: a line that reads two ways,
a case the spec leaves out, something it gets wrong about the code or a doc. One line each, or `CALLOUT: none`:
CALLOUT: <the point> EVIDENCE: "<the line, quoted>" (<file>), or how the case comes about CHANGES: <what you'd build
differently>
```

## 3. Compare the answers

Set each reader's answer beside the key's, question by question. They **match** when Build would make the same thing
from both: the same outcome for the actor, and the same stored data, limits, scope and interfaces between modules. Each
of these is a **mismatch**:

- an answer that differs from the key, leaves out part of it or adds to it;
- a `GUESS`, right or not, and a quoted line that doesn't say what the answer does: the next agent may guess otherwise.

These never are, even as a `GUESS`:

- how a reader phrases an answer;
- a choice only a module's insides show (a helper's name);
- anything the key leaves to Build, such as the exact text of a message.

One reader's mismatch is enough; the other's match doesn't outvote it.

## 4. Judge the callouts

A **callout** is something a reader noticed that no question asked about. It is a claim until you have checked it
yourself against the spec, the docs, the code and what was agreed. Give each one a verdict:

- **Not valid**: its evidence is wrong, a line you can quote already settles it, its scenario isn't real or guarded
  (criteria, **Worth guarding**), or only a module's insides show it. Drop it, with that evidence; one that is real but
  not guarded gets its **unverified risk** line in the decisions. One that a later round raises again gets a line in the
  spec saying so, since Build would wonder too.
- **Valid and settled**: what was agreed, a doc or the code answers it, or it's a decision step 1 leaves to you. Update
  the spec yourself, by step 5.
- **Valid and open**: it needs a decision nobody made, or shows that one the user made won't work. Take it to the user,
  as Grill asks: what was noticed, what goes wrong if it's left, the options and your recommendation. Then update the
  spec with their answer. A case they choose to leave goes under Out of Scope.
- **Not this slice's**: a defect that is there today, in something the slice doesn't change. Offer it to the user as a
  backlog item; the spec stays as it is, and it never counts against the round.

Each valid callout also becomes a question in the key, with its answer.

Before changing the spec, add the round to the key, a line for each mismatch and callout:
`round <n> <Q<m> or callout>: <what the reader said>`. Once it's dealt with, end its line with ` → <the fix>`,
` → user: <their answer>`, ` → not valid: <evidence>` or ` → backlog: <added or declined>`. When the round is clean
(step 6), add `round <n>: clean` last. A rerun first deals with each mismatch or callout still without an ending; one
that finds `clean` goes straight to step 7.

## 5. Fix

A mismatch is the spec's fault, not the reader's.

- **The spec misled them** (silent, vague, or at odds with itself or another doc): rewrite the line Build will read, or
  the doc that is wrong, so it says what the key says. Fix the line itself; never paste the key in. Behaviour this adds
  to the spec gets its user story and test plan row too, since Build writes no test, guard or handler without a row, and
  an ADR where Shape's step 5 asks for one. Before the next round, or step 7 when there is none, show the user the row
  if Shape's step 3 would, and check the slice's size and `Build effort` again, by its steps 4 and 5.
- **An ADR or a rule says otherwise**: change it only when the user already agreed to depart from it. Otherwise ask
  them.
- **Nobody settled it**, or a reader's answer makes you doubt the key's: ask the user, as Grill asks. Their answer goes
  in the key and the spec.
- **The question itself read two ways**: reword it and keep its answer.

The key's answer changes only when the user changes it, or when their words or a doc show you recorded it wrong. In an
architecture slice, council answers whatever this file asks the user, and the user only what council leaves open, as in
Grill.

## 6. Repeat

A round is **clean** when every answer of both readers matches and no callout counts against it. In rounds 1 and 2 every
valid callout counts. From round 3 only a valid and open one does, because it brought a new decision no reader has read
yet; readers can always find one more small thing, and the rest are fixed without another round.

After a round that isn't clean, go back to **Ask the readers** with every question in the key, since a fix to one line
can muddy another. Only a clean round ends the read-back.

When round 3 isn't clean, the decision is unclear, not the wording: before fixing anything, show the user what still
mismatches or is open, each as a story with your answer and the readers', and settle it with them (a simpler decision or
a smaller slice are both options), then carry on. Do the same at every third round after it. In Auto mode the decider
settles it at round 3, and at a later one (6, 9) the slice parks.

## 7. Record

Add to the ledger:

- `read-back: <n> questions, <r> rounds, clean`;
- for each thing it cleared up, `read-back fixed: <what was unclear> → <what the spec says now>`;
- for each callout dropped, `read-back dropped: <callout> — <evidence>`;
- `Shape: done`, last.

Done when they are there and the published spec holds every fix.
