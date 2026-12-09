---
name: full-review
description: >
  Runs a comprehensive, read-only code review of a branch, a commit range, a PR or patch, or the whole
  repository: runs the repo's own linters, type checker and tests, reviews correctness, security,
  tests, types, design, docs, performance, operability and dependencies (in parallel sub-agents where
  the harness allows), tries to disprove every finding before reporting it, and returns one table
  sorted by severity with confidence scores and a coverage note. Meant for a fresh session, not the
  one that wrote the code. Use when the user runs /full-review (or /skill:full-review), optionally with
  a scope such as a branch, `main..HEAD`, a PR number, a patch file or `whole`, or asks for a "full
  review", "thorough code review" or "review this branch/PR before merge".
disable-model-invocation: true
---

# full-review

This skill comes from the `agentbox` plugin, which a session with approvals on (`lockdown` or
any other such preset) does not load, nor one started with `--no-profile` or `profile = "off"`. When you suggest running it again, or set up
the fresh review session for it, say that the session must not be one of those, or the skill will not be there.

You are reviewing code you did not write, from a session that does not know how its author thought
about it. Judge what the code does against the repo's own rules and against what correct code would
do, not against the author's account of it.

**This skill reads. It does not change anything.** No edits, no commits, no formatters that rewrite
files, no installs that change lock files. Fixes happen only if the user asks after the report.

## 1. Scope

Take the scope from the argument, or use the default:

| Argument | Scope |
| --- | --- |
| none | current branch vs its base: `git merge-base HEAD <upstream>` if an upstream is set, else `main`, else `master`; plus uncommitted changes (`git status`, `git diff`, `git diff --cached`) |
| `A..B` or a commit | that range or that single commit |
| PR number or URL | the PR's diff (`gh pr diff <n>` or the host's equivalent); if you cannot fetch it, say so and stop |
| path to a `.patch`/`.diff` | that patch, read against the current tree |
| `whole` | every tracked file (`git ls-files`), minus generated, vendored and lock files |

State the scope before anything else: the base commit, the range, the number of files and lines
changed (`git diff --stat`), and whether uncommitted work is included. If the base is ambiguous (no
upstream, no `main`/`master`), ask.

## 2. Context: the repo's rules, not the author's story

Read what defines "correct" for this repo:

- instruction files: `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING*`, `.github/copilot-*`, style guides;
- tool config: linter, formatter and type-checker settings (`pyproject.toml`, `.eslintrc*`,
  `tsconfig.json`, `ruff.toml`, `.golangci.yml`, `clippy.toml`, `.editorconfig`, ...);
- CI workflows (`.github/workflows/`, `.gitlab-ci.yml`, ...): the most honest list of what must pass;
- design docs or decision logs only where they state a rule the changed code must follow.

Do not read the author's session notes, transcripts or handoff notes, and treat commit messages,
PR descriptions and comments in the scope as claims to check, not as evidence.

Write a short **context brief** (under ~40 lines): language and framework, the rules and conventions
that apply to the changed files, and the commands for lint, type check and tests. Every reviewer
gets this brief.

Running `/learn-repo` first is optional. It pays off for `whole` or a large diff in an unfamiliar
repo; skip it for small diffs.

## 3. Tools first

Mechanical findings come from tools, not from reading. Run the repo's own checks as CI or the build
files define them, scoped to the changed files where the tool supports it:

- linters and formatters in **check mode only** (`ruff check`, `eslint`, `prettier --check`,
  `cargo fmt --check`, `gofmt -l`, ...);
- the type checker (`mypy`, `pyright`, `tsc --noEmit`, `cargo check`, `go vet`, ...);
- the test suite, or the part of it covering the changed code if the full suite is long.

Do not run anything that deploys, publishes, migrates a real database, needs credentials or network
you do not have, or deletes data. If a target's effect is unclear, read it before running it. If a
check cannot run, record why; that is a coverage gap, not a pass.

For `whole` or a branch, compare against the base if a check fails: a failure that already exists on
the base is reported as pre-existing, not as a finding against the change. Run the base in a
separate worktree, `git worktree add <tmp-dir> <base>` (a new directory outside the repo, e.g. from
`mktemp -d`), and `git worktree remove <tmp-dir>` afterwards. Never `git stash`, `git checkout` or
`git reset` in the live tree: this review is read-only, and the tree may hold the user's
uncommitted work.

Record for each tool: the exact command, pass/fail, and the count of errors or failures. Tool
findings on changed lines go into the candidate list with confidence 100 (they need no disproof,
only deduplication); tool findings elsewhere go to Coverage as pre-existing.

## 4. Review by dimension

Each reviewer gets **only** the context brief, the diff, and the changed files with minimal
surrounding context (the enclosing function or class, and the callers or callees it needs). Not your
notes, not the author's reasoning, not other reviewers' results. The prompt template and the
checklist for each dimension are in [references/reviewers.md](references/reviewers.md).

The dimensions:

1. **Correctness & logic** - edge cases, off-by-one, error handling, concurrency, resource leaks.
2. **Security** - injection, authn/authz, secrets, path traversal, unsafe deserialization, SSRF,
   insecure defaults.
3. **Tests** - missing tests for changed behaviour, tests that would pass if the code broke, flaky
   tests, coverage of the changed paths.
4. **Types & interfaces** - type errors, null/None handling, breaking API or back-compat changes.
5. **Design** - modularity, coupling, duplication (including ignoring an existing helper),
   over-engineering, complexity.
6. **Docs, naming, comments** - accuracy against the code, comments that explain why, README and
   CHANGELOG.
7. **Performance** - N+1 queries, unbounded loops or memory, blocking I/O on hot paths.
8. **Operability** - logging, configuration, migrations, deploy and rollback.
9. **Dependencies & supply chain** - new dependencies, pinning, licences.
10. **Accessibility & i18n** - only if UI is touched.

Scale to the size of the change:

- **Small** (roughly under 300 changed lines, few files): about three combined reviewers:
  (1+4) correctness and types; (2+9) security and dependencies; (3+5+6+7+8) tests, design, docs,
  performance, operability.
- **Large** or `whole`: one reviewer per dimension that applies. For `whole`, also split by area
  so that no reviewer gets more than it can read properly; say in Coverage what was only skimmed.

Skip a dimension that cannot apply (no dependencies changed, no UI) and say so in Coverage.

If your harness can run sub-agents, run the reviewers in parallel, each in a fresh context. Otherwise
do one pass per reviewer yourself, in order, and before each pass re-read only its inputs; keep the
candidate findings of earlier passes out of view while you do it.

Every candidate finding uses the fixed format: `file:line`, problem, failure scenario (concrete inputs
or sequence that produce the wrong result), suggested fix, confidence 0-100.

## 5. Verify every finding

Reviewers over-report. Each candidate finding (except tool output) gets an independent check that
tries to **disprove** it against the actual code:

- If your harness can run sub-agents, give each finding (or a small batch from one file) to a fresh
  sub-agent with the verifier prompt in [references/reviewers.md](references/reviewers.md). Otherwise
  do a deliberate second pass yourself, one finding at a time, starting from the code, not from the
  finding's argument.
- The verifier reads the cited lines and their callers, checks whether the failure scenario can
  actually happen (is the input reachable? is it validated upstream? does a test or the type system
  already rule it out? is it the documented, intended behaviour?), and returns: disproved, confirmed,
  or uncertain, with a revised confidence and the evidence.
- Drop disproved findings. Keep the verifier's confidence. Findings at **80 or above** go in the main
  table; below 80 go to "Possible issues (unverified)".
- Deduplicate: the same root cause found by several reviewers becomes one row, in the area where the
  fix belongs, with the highest verified confidence.

## 6. Report

Lead with the most serious finding in one line, or "No blocking issues found" if there are none.
Then:

```
Scope: <range or `whole`>  Base: <commit>  Files: <n>  Lines: +<a> -<d>  Uncommitted: yes/no
```

### Findings

| # | Severity | Area | Location | Problem | How it fails | Fix | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | High | Security | `src/api/files.py:42` | ... | ... | ... | 90 |

Sorted by severity, then confidence. Severities:

- **Critical** - data loss or corruption, security hole exploitable from outside, crash or outage on
  a normal path. Must not merge.
- **High** - wrong behaviour on a realistic path, a security weakness needing some precondition, a
  breaking interface change without migration, a test that hides a real failure. Fix before merge.
- **Medium** - a bug on an edge path, missing tests for changed behaviour, a design problem that
  will cost real effort later, a performance problem on a path that grows. Fix soon.
- **Low** - minor robustness, clarity or maintainability issue with a small cost. Fix when convenient.
- **Nit** - style or naming the tools did not catch. Optional.

Write "How it fails" as a concrete scenario, not a category ("an empty `items` list makes line 57
divide by zero", not "possible division by zero").

### Possible issues (unverified)

Same columns, confidence below 80, or marked uncertain by the verifier. One line each on what would
settle it.

### Coverage

- What was reviewed: files or areas, and which dimensions ran on them.
- Tools: each command, its result, and whether failures are new or pre-existing.
- Not reviewed, and why: dimensions skipped, files skimmed or excluded (generated, vendored, too
  large), checks that could not run (network, credentials, sandbox).

Optionally, one line on what was done well, if something stands out. No more.

Do not pad. A short, true report is the useful one. If the user wants a file, save it where they say
(or in `reviews/<YYYY-MM-DD>-<topic>.md` if a `reviews/` directory exists at the root); otherwise the
report lives in the conversation.

## Gotchas

- Reviewing your own work in the same session finds little; the context that wrote the bug also
  explains it away. If this session wrote the code, say so at the top of the report.
- A reviewer handed a suspicion tends to confirm it. Do not tell reviewers or verifiers what you
  expect to find.
- Pre-existing problems in untouched code are not findings against a branch. Mention a serious one
  under Coverage; do not let them crowd the table.
- "Missing error handling" is often handled one level up. Read the caller before reporting it.
- A test suite that passes says nothing about changed code it does not exercise. Check that the
  tests touch the changed paths before counting them as evidence.
- Lock-file and generated-file diffs are noise for most dimensions but signal for supply chain:
  new packages, changed sources or registries, removed integrity hashes.
- If the tools are not installed or the environment cannot run them, do not install them: record it
  under Coverage and say the review is incomplete there.

## Based on

Anthropic's code-review plugin for Claude Code (parallel reviewers, per-finding validation, a
confidence threshold of 80); Google's engineering practices, "What to look for in a code review";
Trail of Bits' `fp-check` (verifying findings by trying to disprove them).
