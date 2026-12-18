---
name: prune-tests
description: Cut the repo's test suite down to the tests that guard its critical paths and Severe failures, and delete the rest along with the code only they use.
disable-model-invocation: true
argument-hint: "[path]"
---

The **criteria** are `${CLAUDE_PLUGIN_ROOT}/reference/criteria.md`, each pack's `criteria.md` (the profile's Packs
line gives each one's path) and the repo's `docs/agents/criteria.md`, where they exist. The suite keeps a test only
where their **Worth guarding** keeps one. Every other test costs run time and upkeep and makes refactors break for no
reason, so it goes. A path argument limits the run to the tests under it; without one, the whole suite.

Invoke `mattpocock-skills:tdd` first: its seams and anti-patterns define a test tied to the implementation or that
passes whatever the code does.

Rules for every step:

- **Show before deleting**: the user approves the cut list before any test is touched.
- **Evidence for every cut**: a test is deleted for a reason this repo shows, never because it looks minor. A test
  cut as covered elsewhere names the test that covers it.
- **Named tests are the user's call.** A test that a spec's test plan, an ADR, a decision, a numbered rule or the
  profile's Smoke runs names is shown with its source and kept unless the user cuts it.
- **The user decides what stays.** A test the user wants kept stays, whatever its class.

## Classes

Each test goes in exactly one:

- **Keep**: the criteria keep a test for its scenario, it sits at the highest seam that reaches it, and it asserts
  only that scenario's outcome. Its reason names the critical path or the Severe class.
- **Lift**: the criteria keep a test for its scenario, but it sits at a lower seam than one that reaches it, or
  through internals (mocked collaborators, private methods, querying the store instead of the interface). It is
  rewritten once at the right seam, and every test it replaces goes.
- **Delete**:
  - **fix-only**: its scenario is real, but the criteria keep no test for it;
  - **imagined**: no source makes its scenario real (criteria, **Worth guarding**);
  - **covered**: a kept test at a higher seam goes red on the same break;
  - **tautological**: it computes its expected value the way the code does, or asserts a constant, a mock's own
    return or a snapshot no one checks, so it can't fail;
  - **dead**: it tests code, a flag or an option that's gone, or that something removed stays removed;
  - **overreaching**: it asserts more than its scenario's outcome, and its scenario already has a kept test.

## Steps

1. **Paths**: read the profile (`docs/agents/workflow.md`), every doc in its Read list, the criteria, the open specs,
   the decisions, the ADRs and the rules. Use the critical paths the criteria name, and draft any they miss from the
   docs and the routes, screens or commands an actor uses, one line each (sign in, check out, save a draft), with the
   Severe classes the criteria add. Done when the user agrees the list.
2. **Inventory**: start on the base branch with a clean tree. Run the profile's test gate once with timing, and list
   every test file under the path with its test count. Done when the count, the run time and the result are recorded;
   a test already failing on the base branch goes to the user before anything else.
3. **Sort** every test into a class, with a one-line reason. For **covered**, prove it: break the line the test
   guards, run the covering test, see it go red, and restore the line. A test in no clear class is a Keep. Done when
   every test has a class and a reason, every covered claim has its red run, and `git status` shows no change.
4. **Test-only code**: list the production code that only Delete and Lift tests reach (an export, a helper, a flag, a
   constructor parameter, a fixture, a mock), checked with a search for every caller. A seam a kept test uses stays.
   Done when each item has its callers listed.
5. **Propose**: per file, the tests in each class with their reasons, and the counts before and after; then the
   test-only code; then the paths step 1 drafted, as an addition to `docs/agents/criteria.md`, so `/agent-kit:slice`
   plans by the same paths. Ask the user to approve, to overrule tests, or to stop. Done when the user approves, with
   their overrules applied.
6. **Cut**: write each Lift test and see it go red on the break that step 3 would use, then restore the line. Then
   delete the Delete tests, the tests each Lift replaces, the test-only code, and any fixture, mock or helper nothing
   reaches any more. Write the paths step 1 drafted to `docs/agents/criteria.md`, and each test the user kept against
   its class as a line in the decisions (`docs/agents/decisions/`), so a later run leaves it. Run the profile's gates,
   the test gate with timing, and every Smoke run. One that goes red names a test cut wrongly or code still in use:
   restore it and tell the user. Done when every Lift test has its red run and the gates and Smoke runs pass.
7. **Commit** on the base branch in the profile's commit style. The body gives the test count and the suite's run time
   before and after, and the critical paths kept. Then tell the user what the suite now guards. Done when the commit
   is on the base branch and the user has that summary.
8. **Tokens**: run `python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/slice/tokens.py log - prune-tests` and end your reply with
   what it prints, word for word as Markdown tables, not in a code block. Done when that table is shown.
