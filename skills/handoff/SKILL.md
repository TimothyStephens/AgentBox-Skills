---
name: handoff
description: >
  Writes a short, dated handoff note at the end of a building session so that a later session (one
  running /learn-repo) starts with what this one knew: what the work was and its status, decisions
  and why, what is half-done, how to build and test and what passed, traps found, next steps and open
  questions. Writes into the repo's existing progress or decisions doc if there is one, otherwise into
  HANDOFF.md at the root. Does not commit unless the user's rules say to. Use when the user runs
  /handoff (or /skill:handoff), or asks to "write a handoff", "leave notes for the next session",
  "wrap up" or "save where we are".
disable-model-invocation: true
---

# handoff

This is the other half of `/learn-repo`. That skill rebuilds, from the repo alone, what the building
session knew. You are the building session: write down what the repo cannot show by itself, so the
next session does not have to infer it. The code, the tests and the history already say what was
done; the note says why, what is unfinished, and what to watch out for.

**The note is for a reader with no memory of this session.** No "as discussed", no "the fix above",
no names of things that exist only in this conversation.

## 1. Collect the facts

Check the state of the repo yourself, now, rather than from memory:

- `git status`, `git diff --stat`, `git stash list`: uncommitted and stashed work.
- `git branch --show-current`, `git log --oneline -n 20` (and against the base branch if this is a
  feature branch): what was committed this session.
- The build, lint and test commands as the repo defines them. Use the results of runs from this
  session if nothing changed since; otherwise run them now if they are safe to run (no deploys, no
  network you lack, nothing destructive). Record what did not run and why.

## 2. Decide where it goes

Use the repo's own convention if it has one. Look for, in this order:

1. what `CLAUDE.md`, `AGENTS.md` or `CONTRIBUTING*` say about progress notes or decision records;
2. an existing progress or status file: `docs/progress.md`, `PROGRESS.md`, `STATUS.md`,
   `HANDOFF.md`, `NOTES.md`, a `docs/` status page;
3. a decision log (`docs/decisions.md`, `docs/adr/`) for the decisions part, kept in its own format;
4. a CHANGELOG with an "Unreleased" section, but only for user-visible changes, not for the whole note.

If one of these exists, write there, in its format, and put decisions in the decision log if the repo
keeps one. If none exists, write `HANDOFF.md` at the repository root and say in your reply that you
created it, so the user can move or ignore it.

`/learn-repo` starts by reading the author's own words: instruction files, `README*`, `docs/`,
`CHANGELOG*`, `TODO*` and similar notes at the root. A note in one of those places, or in
`HANDOFF.md` at the root, is where the next session looks first.

If the file already holds an earlier handoff, put the new one at the top under its date. Delete or
mark done the items of earlier entries that this session resolved; a stale "in progress" line is
worse than none.

## 3. Write the note

Aim for something read in two minutes: usually 30-80 lines. Cite files (`path:line`), commits
(`abc1234`) and commands. Use these headings; write `none` under a heading that has nothing.

```markdown
## Handoff <YYYY-MM-DD> - <topic>

**Work:** <what was asked and what was built, two or three sentences>
**Status:** <done | partly done | blocked | abandoned>. Branch `<name>`, last commit `<sha>`.

### Decisions
- <decision> - why: <reason>. Rejected: <alternative> because <reason>. (<file or commit>)

### In progress
- <what is half-done>, in <files>. Uncommitted: <yes, which files | no>. Stash: <ref | none>.

### Build and test
- `<command>` - <passed | failed: n failures in ... | did not run: why>

### Traps
- <what surprised you or broke, and how to avoid it> (<file:line>)

### Next steps
1. <the next concrete action, in order>

### Open questions for the user
- <a question only the user can answer>
```

Rules for the content:

- **Status is honest.** "Done" means the tests that cover it ran and passed. A test or check that did
  not run is named as not run, not left out. Failing tests are listed with what fails.
- **Decisions carry their reason and the rejected alternative.** That is what the next session cannot
  recover from the code. Skip decisions that are obvious from the code.
- **Traps are specific.** "The config loader caches on import; tests that change env vars must reload
  it (`src/config.py:12`)", not "config is tricky".
- **Next steps are actions,** small enough that the next session can start the first one directly.
- Leave out the session's narrative, dead ends that taught nothing, and anything already in the
  commit messages.

## 4. Finish

- Do not commit, unless the user's or the repo's rules say to commit such notes. If you do commit,
  commit only the note, with a message that says so.
- Never stage, commit or discard other uncommitted changes; list them in the note instead.
- In your reply, give the path of the note and its Status line, and repeat the open questions so the
  user can answer them now.

## Gotchas

- Writing from memory drifts: a test you remember passing may have been broken by a later edit.
  Check the state again in step 1.
- Uncommitted work in a sandbox or temporary checkout can vanish with the session. If important work
  is uncommitted, say so at the top of your reply, not only in the note.
- Do not put secrets, tokens, hostnames of private systems or personal data in the note; it is meant
  to be committed and read by others.
- A handoff is not a design doc. If a decision changes the design, record it where the repo records
  design decisions and link to it from the note.
