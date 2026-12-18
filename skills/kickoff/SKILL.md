---
name: kickoff
description: Turn a product idea, or an existing product to rebuild, into the docs a new repo needs before its first slice - brief, glossary, ADRs, design, backlog, profile and charter.
disable-model-invocation: true
---

A **kickoff** takes a repo from "an idea" to "`/agent-kit:slice` can pick its first item". It writes only what the
other skills read and what is expensive to change later: the product brief, the glossary, an ADR for each
hard-to-reverse decision, a short design, an ordered backlog, the profile and the charter. Everything else is decided
at first use, in a slice's Shape. A kickoff that designs what one slice could decide is overbuilt.

The argument is the idea in the user's words, as long or short as they like. With `from <path>`, the idea is an
existing product to rebuild: see **Rebuild**. With no argument, ask for the idea in one question first.

**Stops.** The user is asked at three points only: the **brief** (step 1), the **decisions** (step 3) and the **plan**
(step 5). Everything else you decide yourself, by the criteria and the Defaults the brief records, and show at the
next stop. At each stop, ask only what the idea and the earlier answers leave open: draft every answer you can, and
mark which are yours.

The **criteria** are as `/slice` defines them (`${CLAUDE_PLUGIN_ROOT}/skills/slice/SKILL.md`). Run the kickoff on the
Shape model and effort in `${CLAUDE_PLUGIN_ROOT}/reference/models.md`.

## Outputs

| File | Written at | Format |
|---|---|---|
| `docs/PRODUCT.md` | step 1 | sections: Product, Actors, Jobs, Not doing, Constraints, Later, Open questions |
| `GLOSSARY.md` | step 2 | `mattpocock-skills:domain-modeling`'s |
| `docs/adr/<nnnn>-<slug>.md` | step 3 | `mattpocock-skills:domain-modeling`'s |
| `docs/DESIGN.md` | step 4 | sections: Modules, Diagram, Jobs through the modules, Decided at first use |
| `docs/ROADMAP.md` | step 5 | the backlog, in build order |
| `docs/agents/workflow.md`, `docs/agents/charter.md` | step 6 | `${CLAUDE_PLUGIN_ROOT}/templates/` |

**Resume**: a rerun starts at the step of the first output missing. A profile already there means the repo is past
kickoff: tell the user `/agent-kit:idea` adds to its backlog, and stop.

## Steps

0. **Start**: at the repo root (`git init` with the user's OK when it isn't a repo), with a clean tree. Read the README
   and every doc already there. Done when you've stated, in one line, the mode (new or rebuild), the step it starts
   at, and the docs found.
1. **Brief**: call the Skill tool with `mattpocock-skills:grilling`, starting from the idea. Draft every part first,
   then ask only what's left open, one question at a time, each with options and a recommendation; this overrides
   grilling's "ask the whole frontier".
   - **Product**: one sentence: for whom, what it does, why it beats what they do now.
   - **Actors**: who uses it, and who runs it.
   - **Jobs**: each one a story an actor would recognise, ending in what they see when it worked. Three to seven.
   - **Not doing**: what someone would reasonably expect that it won't do.
   - **Constraints**: platforms, where it runs, budget, data it keeps and its sensitivity, regulation, languages the
     owner knows, anything already chosen. Only what the user states or the idea implies; never invent one.
   - **v1**: which jobs ship first. The rest go under Later.
   - **For the charter**: the goals in order, how the owner decides between options (Defaults), and what must always
     wait for them (Ask me). Draft these from the answers above.

   A question the user can't answer yet goes under Open questions, marked **[blocking]** when a v1 job depends on it.
   Done when the user approves the brief (stop 1); write `docs/PRODUCT.md`.
2. **Domain**: call the Skill tool with `mattpocock-skills:domain-modeling` and write `GLOSSARY.md` from the brief:
   each actor, thing and action the jobs name, one definition each, and the words to avoid. Done when every noun and
   verb in the Jobs is a glossary term or plain English.
3. **Decisions**: list each decision the v1 jobs force that a slice couldn't cheaply reverse: language and framework,
   the data store, where it runs and how it deploys, identity and auth, tenancy, the platforms clients run on, which
   work is synchronous and which isn't, the outside services it depends on. Leave out every one the v1 jobs don't
   force. A decision the constraints settle has one option: record it, don't rank it.
   - For each of the rest, draft two or three options. A fact you'd otherwise guess (a limit, a price, a version, what
     a service supports) goes to `mattpocock-skills:research`; a question only running something answers (does this
     library do X, how does this feel) goes to `mattpocock-skills:prototype`.
   - Score each option, in this order: **fits** the constraints and the Not doing; **agent-friendly** (mainstream and
     typed, with tests that run locally, fast and deterministic, so slices stay green on their own); **simplest
     wins**, as the criteria say: fewest services, moving parts and dependencies; **reversible**, at the lowest cost.
   - Rank them: invoke `agent-kit:council` with the **decide brief** below. On `council unavailable`, spawn two
     `agent-kit:reviewer` agents in parallel with the brief and the lens `ranking`, on the model and effort
     models.md gives a first-round reviewer. Check every claim a seat makes before using it.
   - Show a table (decision, options with scores, each seat's pick, your recommendation, what it costs to reverse),
     with the seats' splits first. Done when the user settles each one (stop 2); write one ADR each, in
     domain-modeling's format.
4. **Design**: call the Skill tool with `mattpocock-skills:codebase-design`. Write `docs/DESIGN.md`:
   - **Modules**: as few as the v1 jobs need, each deep: what it owns, its interface in one line, what it depends on,
     and the seam its tests reach it through. A module no v1 job passes through is cut.
   - **Diagram**: one mermaid diagram of the modules and which way they depend.
   - **Jobs through the modules**: each v1 job, as the modules it passes through, in order.
   - **Decided at first use**: each design question left for a slice's Shape, one line each, so nobody decides it now.

   Then have it checked: invoke `agent-kit:council` with the **design brief** below (fallback as in step 3, lens
   `intent`), and fix each `GAP` that holds, in the design or in a missing ADR. Done when every seat replies `FITS` for
   every job, or each remaining gap is on the plan as a question.
5. **Backlog**: write `docs/ROADMAP.md`, one item per slice: a bold name, then a few lines saying what it does, what it
   builds on and any open question it waits on, in glossary terms, each fitting one slice as `/agent-kit:idea` sizes
   them.
   - **First, the skeleton**: scaffold the repo in the ADRs' stack; the profile's gates, CI running them, and its
     Stack commands; a `CLAUDE.md` with only the conventions the ADRs imply that the code won't show, as
     `/agent-kit:prune` keeps them; one thin path through every module in the design, end to end, deployed where the
     ADRs say it runs. It corrects the profile wherever the real commands differ from the planned ones.
   - **Then the v1 jobs**: the job that tests the most uncertain ADR first, then the rest so earlier items unblock later
     ones. An item that waits on a **[blocking]** open question names it.

   Show the plan (stop 3): the diagram, the glossary terms, the roadmap in order, and any gap from step 4. Done when the
   user agrees the order.
6. **Profile and charter**: write `docs/agents/workflow.md` from the template, with every section filled from the
   ADRs and the roadmap: the Read list (`CLAUDE.md`, `GLOSSARY.md`, `docs/PRODUCT.md`, `docs/DESIGN.md`); Gates and
   Stack as the skeleton will make them, each line marked `(planned)`; Backlog with Where `docs/ROADMAP.md`, Pick
   "the first item not yet merged whose dependencies are merged and whose open questions are settled", and step 5's
   item format, with detail going in `docs/PRODUCT.md`; Review, Audit
   and Architecture at the template's defaults. Write `docs/agents/charter.md` from the brief's charter answers, with
   Run at the template's defaults. Done when both files have every template heading.
7. **Commit** on the base branch, subject `Kickoff: <the product sentence>`. Tell the user, in one line each: the
   files written, that `/agent-kit:slice` builds the skeleton next (or `/agent-kit:auto` runs the roadmap), and that
   `/agent-kit:setup` sets up council if they want it.
8. **Tokens**: run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - kickoff` and end your reply with what
   it prints, word for word as Markdown tables, not in a code block. Done when that table is shown.

## Rebuild

`/agent-kit:kickoff from <path>` rebuilds an existing product, usually on a new stack. The source is the spec: its
behaviour is what v1 must match, and its tests and running system are what decide whether it does. Every step holds,
with these changes:

- **Brief**: draft every part from the source (its docs, routes, screens, commands, schema, tests and `git log`),
  each job citing where the source does it. Ask only: what the rebuild is for, the target constraints, which jobs are
  v1 (default: all), and each behaviour that changes on purpose, listed under Not doing as `differs from source:`.
- **Decisions**: a source decision the rebuild keeps (the data store, a wire format, a URL scheme) is recorded as an
  ADR `kept from source` without ranking. The data migration is always a decision when the source holds data.
- **Backlog**: between the skeleton and the jobs, one **characterization** item per v1 job's area: tests that drive
  the source from its outermost seam (HTTP, CLI, UI) and assert what an actor sees, written so the same tests run
  against the rebuild. Each job's item then names the characterization tests it must pass. A behaviour the
  characterization can't reach is a question at stop 3.
- **Profile**: a Smoke run that runs the characterization tests against the rebuild, triggered by any change to a
  module a job passes through.

## Decide brief

Fill in the `<…>` and send it word for word to every seat.

```
Advise only. Do not edit, commit, push, comment on PRs, or start subagents.
Read first: <abs path>/docs/PRODUCT.md, <abs path>/GLOSSARY.md, <each research note or prototype result>
Decisions:
<D1..Dn: the decision, the v1 jobs that force it, each option with its scores and evidence>

For each decision, check each option's claims you can check. Then pick one, scoring in this order: fits the
constraints and Not doing; agent-friendly (mainstream, typed, fast deterministic local tests); fewest services,
moving parts and dependencies; cheapest to reverse. Pick 0 when no option fits the constraints.

Reply, one line per decision:
D<n> PICK: <option> SCORE: <n>/10 REASON: <one line> RISK: <what would make you wrong>
```

## Design brief

```
Advise only. Do not edit, commit, push, comment on PRs, or start subagents.
Read first: <abs path>/docs/PRODUCT.md, <abs path>/GLOSSARY.md, <abs path>/docs/DESIGN.md, <abs path>/docs/adr/

Walk each v1 job through the modules as DESIGN.md says. A gap is a step of the job no module owns, a module that
needs a decision no ADR records, or a dependency against the diagram's direction. A module or seam the v1 jobs don't
need is a gap too.

Reply, one line per job:
J<n> FITS
or
J<n> GAP: <the step, and what's missing>
```
