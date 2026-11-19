# Reviewer and verifier prompts

Contents: the reviewer prompt template; the checklist for each dimension; the verifier prompt.

Fill the `<...>` parts. Paste the checklists for the dimensions this reviewer covers. Give nothing
else: no notes, no expectations, no author reasoning.

## Reviewer prompt template

```
You are reviewing a code change for <dimensions>. You did not write it.

Context brief (the repo's rules and conventions):
<context brief from step 2>

Scope: <range>. Changed files and the diff follow. You may read other files in the repo when you
need a caller, a callee, a type or a helper to judge a change, but review only the changed code.

<diff>
<changed files, or the relevant parts with surrounding context>

Look for problems in these areas:
<checklists for the assigned dimensions>

Rules:
- Report only problems you can tie to specific lines of the change. No general advice.
- Read the code a problem depends on (callers, validation, types) before reporting it.
- Do not report what a linter, formatter or type checker in the context brief already enforces.
- Do not report pre-existing problems in unchanged lines unless the change makes them worse.
- Do not change any file.

Return a list, one entry per problem, in exactly this format, or "none":

- location: <file:line or file:start-end>
  dimension: <one of the assigned dimensions>
  problem: <one sentence>
  failure scenario: <concrete input or sequence and the wrong result it produces>
  suggested fix: <one or two sentences>
  confidence: <0-100: how sure you are that this is a real problem in this code>
```

## Dimension checklists

**Correctness & logic**
- Boundary values: empty, zero, one, max, negative, None/null, unicode, very long input.
- Off-by-one in ranges, slices, pagination; inverted or incomplete conditions; wrong operator.
- Error handling: swallowed exceptions, errors returned but not checked, partial failure leaving
  inconsistent state, retries without limits, cleanup skipped on the error path.
- Concurrency: shared mutable state, races between check and use, missing locks or awaits,
  deadlock order, non-atomic read-modify-write.
- Resources: files, sockets, connections, locks, temp files not released on every path.
- State and ordering assumptions: initialisation order, idempotency, time zones, float equality.

**Security** (OWASP-minded)
- Injection: SQL, shell, template, LDAP, header, log; string-built queries or commands.
- Authentication and authorisation: missing checks, checks on the wrong object, IDOR, privilege
  changes, trust in client-supplied identity.
- Secrets: hard-coded keys, secrets in logs, errors or URLs; weak or home-made crypto; predictable
  tokens.
- Path traversal and file handling: user input in paths, archive extraction, symlinks, permissions.
- Unsafe deserialization: pickle, YAML load, eval, Java/PHP object deserialization.
- SSRF and outbound requests to user-controlled URLs; open redirects.
- Insecure defaults: debug on, permissive CORS, TLS verification off, world-writable files.
- Input validation at trust boundaries; output encoding (XSS).

**Tests**
- Changed behaviour with no test that would fail if the change were reverted or broken.
- Tests that assert too little (only "no exception", only status code, mocks asserting themselves).
- Tests weakened or deleted in the change; skipped or xfail tests added.
- Flakiness: time, randomness, ordering, sleeps, network, shared state between tests.
- Error paths and edge cases of the changed code not exercised.

**Types & interfaces**
- Type errors the checker misses (Any, casts, ignores); None/null reaching code that assumes a value.
- Public API changes: renamed or removed functions, changed signatures, defaults or return types,
  changed wire or file formats, CLI flags, config keys, without migration or deprecation.
- Back-compat of stored data and messages between old and new versions.

**Design**
- Code that duplicates an existing helper or module in the repo (search for it).
- Responsibilities in the wrong layer; new coupling between modules that were independent.
- Abstractions with one user, configuration nobody sets, speculative generality.
- Functions too long or nested to follow; unclear data flow; hidden global state.
- Deviation from the repo's established patterns without a stated reason.

**Docs, naming, comments**
- Comments, docstrings, README or help text that no longer match the code.
- Comments that restate the code instead of explaining why; misleading names.
- User-visible changes missing from CHANGELOG or docs where the repo keeps them.

**Performance**
- Queries or remote calls inside loops (N+1); missing batching or pagination.
- Unbounded growth: lists, caches, queues, recursion, reading whole files or responses into memory.
- Blocking I/O or CPU-heavy work on an async loop, request path or UI thread.
- Repeated work that could be hoisted out of a loop; quadratic algorithms on growing input.

**Operability**
- Logging: failures without logs, logs without context, sensitive data in logs, noisy logs.
- Configuration: new settings without defaults or docs; values hard-coded that vary per environment.
- Migrations: irreversible, locking large tables, not backward compatible with the running version.
- Deploy and rollback: ordering dependencies between services, feature flags, what happens if
  rolled back after data was written.

**Dependencies & supply chain**
- New dependencies: needed at all? maintained? duplicating something already in use?
- Pinning and lock files consistent with the repo's practice; ranges that admit breaking versions.
- Licence compatible with the project's.
- Changed registries or sources, install scripts, removed integrity hashes, vendored code.

**Accessibility & i18n** (only if UI is touched)
- Labels and alt text, keyboard access, focus handling, colour contrast, ARIA misuse.
- Hard-coded user-facing strings where the repo localises; date, number and plural formatting.

## Verifier prompt

```
A reviewer reported the problem below in a code change. Your job is to try to DISPROVE it by
reading the actual code. Do not assume the reviewer is right. Do not change any file.

Context brief:
<context brief>

Reported problem:
<the finding, all fields>

Check, reading the code yourself:
1. Do the cited lines exist and do what the finding says?
2. Can the failure scenario actually happen? Trace where the inputs come from. Look for upstream
   validation, guards, types, framework guarantees, or callers that rule it out.
3. Is it the intended, documented behaviour of this repo?
4. Is it already covered by a test that would fail?
5. Is it pre-existing in unchanged code rather than caused by the change?

Return:
  verdict: disproved | confirmed | uncertain
  evidence: <file:line references and what they show>
  confidence: <0-100 that this is a real problem caused or worsened by the change>
  severity: <Critical | High | Medium | Low | Nit, if confirmed>
```
