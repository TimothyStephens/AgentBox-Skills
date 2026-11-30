---
name: characterization-tests
description: >
  Pins the current behaviour of existing, untested code with characterization (golden-master,
  approval) tests before it is changed: finds a seam, picks inputs that exercise the paths about to
  change, records what the code actually does as the expected result (even where it looks wrong),
  makes the tests deterministic, gets them green on the unchanged code, and after the change reports
  exactly which pinned behaviours moved and why. Uses the repo's own test framework. Use when the
  user runs /characterization-tests (or /skill:characterization-tests) before refactoring or changing
  legacy or inherited code, or asks to "pin current behaviour", "add a safety net before refactoring",
  "golden master" or "approval tests" for some code.
disable-model-invocation: true
---

# characterization-tests

A characterization test records what the code **does**, not what it should do. Its job is to make a
change safe: after the change, every test that still passes is behaviour you kept, and every test
that fails is behaviour you changed, which you then explain or undo. (Michael Feathers, *Working
Effectively with Legacy Code*.)

The input is the code about to change (a function, module, endpoint or command) and, ideally, the
change planned for it. If the user did not say what will change, ask: the tests should cover the
paths the change touches, not the whole program.

## 1. Learn the test setup

Find the repo's test framework, layout, naming, fixtures and how tests are run (CI config, `Makefile`,
`package.json`, `pyproject.toml`, ...). Run the existing suite once to know its baseline: which tests
already fail, how long it takes. New tests go where and how the repo puts tests. Do not add a test
framework or a snapshot library if the repo has none suitable; ask first.

## 2. Find the seam

A seam is a place where you can call the code and observe its result without changing it. Prefer, in
order:

1. a public function or method you can call directly with inputs and read the return value;
2. the module's or program's outer interface: a CLI invocation, an HTTP handler through the
   framework's test client, a file in and a file out;
3. a dependency you can substitute without editing the code (dependency injection, a parameter,
   monkeypatching, environment, a fake server or a temporary directory).

If there is no seam without editing the code, make the smallest, mechanical, behaviour-preserving
edit that creates one (extract a function, add a parameter with the old value as default), keep it
separate from the planned change, and say so in the report.

Observe outputs and side effects: return values, raised errors and their messages, files written,
calls made to substituted dependencies, logs if the code's users rely on them.

## 3. Choose inputs

Read the code and list its paths: branches, loops, error handling, early returns. Pick inputs that:

- reach every path the planned change touches, and the paths next to it;
- cover edge cases: empty, zero, one, many, boundaries of each condition, None/null, malformed input,
  unicode, large values, and the inputs that raise errors;
- include real-looking data where the repo has fixtures or samples (anonymised; never live data or
  secrets).

If a coverage tool is available, use it to confirm the changed lines are reached. If it is not, trace
the paths by hand and say so.

## 4. Record actual behaviour

Write each test with a placeholder expectation, run it, and paste the actual output in as the
expected value. Or, for large or structured outputs, store it as an approved/golden file next to the
tests in the repo's style and compare against it.

- **Record what happens, even if it looks wrong.** Do not "fix" an expected value to what the code
  should return; that test would fail on the unchanged code and stop telling you anything.
- **Note suspected bugs separately.** Name the test after the behaviour it pins (for example
  `test_negative_quantity_returns_zero_total_currently`) and add a short comment that the behaviour
  looks wrong, why, and that it is pinned as-is. Collect these for the report.
- Pin errors too: the exception type and the message if callers depend on it.

## 5. Make it deterministic

A characterization test that fails at random is worse than none. Control:

- **time**: freeze or inject the clock; fix the time zone and locale;
- **randomness**: seed it or inject the generator; UUIDs and temp names;
- **ordering**: sets, dict or hash ordering, directory listings, concurrent output; sort or
  normalise before comparing only if order is not part of the behaviour;
- **environment**: environment variables, current directory, home directory, file system state,
  network (substitute it), installed versions;
- **volatile output**: scrub timestamps, ids, absolute paths, memory addresses from golden files with
  a clear, narrow normalisation.

Run the new tests several times (and in random order if the framework supports it) to show they are
stable.

## 6. Green on the unchanged code

All new tests must pass on the code as it is now, before any change. If one fails, the test is wrong,
not the code. If the change is already partly made in the working tree, characterize against the
last commit in a separate worktree: `git worktree add <tmp-dir> HEAD` (a new directory outside the
repo, e.g. from `mktemp -d`), run the tests there, then `git worktree remove <tmp-dir>`. Never
`git stash`, `git checkout` or `git reset` in the live tree: the uncommitted change is the user's,
and moving it is how it gets lost. Say that you used a worktree.

If the user's or repo's rules say to commit after a green step, commit the tests alone, before the
change, so the diff of the change shows the pinned behaviour moving.

## 7. Make the change, then read the failures

After the change (by you or the user), run the characterization tests and the rest of the suite. For
each failing characterization test, decide:

- **intended**: the change was meant to alter this behaviour. Update the expected value, and say in
  the test or commit what changed and why;
- **unintended**: the change broke something it should have kept. Fix the change, not the test.

Never update an expected value without stating which of the two it is.

## 8. Report

End with:

- **Pinned**: the seam, the behaviours now covered (by path or case), and the test files.
- **Not pinned**: paths not reached, side effects not observed, inputs not tried, and why (no seam,
  needs network or a database, too slow, nondeterministic).
- **Suspected bugs**: the behaviours pinned as-is that look wrong, with the test that pins each.
- **Seam edits**: any change made to the code to create a seam.
- **After the change** (if it was made): which characterization tests changed, each marked intended
  or unintended, and the final suite result. Name anything that did not run.

## Gotchas

- Coverage is not characterization: a line can be executed without its result being asserted. Check
  that each test asserts the output it is meant to pin.
- Over-normalising a golden file hides the behaviour you meant to pin. Scrub only what truly varies
  between runs.
- Mocking too deep pins the mock, not the code. Substitute at the edge (network, clock, file system),
  not internal collaborators the change might replace.
- Characterization tests of a large surface are brittle by design. Once the change is done and real
  tests exist, ask whether to keep, trim or replace them.
- A test written after the change is not a characterization test of the old behaviour. If the code
  is already changed, pin the old version from the history.
