# Decisions

Choices with alternatives, newest last. Each entry: date, what, why, and what
was rejected. Code that follows one points here with
`See docs/decisions.md, "<heading>"`.

## Vendored skills are patched in place

- **Date:** 30 Nov 2026 (recorded 9 Dec 2026; the policy text in README.md and
  THIRD_PARTY.md changed in commit `397f061`).
- **What:** an upstream bug in a vendored skill that bites under agentbox is
  fixed in the vendored copy, and every edit is listed under that skill's
  "Local changes" in THIRD_PARTY.md (what, why, worth sending upstream). The
  copy is no longer verbatim.
- **Why:** the bugs found in November (with_server.py orphaning servers,
  find-polluter.sh reporting "clean" after checking nothing, the auditor
  looking up private packages publicly and passing live HTML/links into its
  report) make the skills give wrong answers or leave processes behind in a
  session. Documenting them beside an unchanged copy leaves every agent to
  rediscover the workaround.
- **Rejected:** the earlier policy, "no vendored file is edited": either live
  with the bug and note it in THIRD_PARTY.md, or rewrite the skill as our own.
  Rewriting loses the upstream tracking and the licence's simple attribution
  story; noting it does not stop the bug.

## Tests run the patched skill scripts

- **Date:** 9 Dec 2026.
- **What:** `tests/test_scripts.py` (stdlib unittest, run by `tests/run.sh`)
  executes the vendored scripts this repository patches (`with_server.py`,
  `find-polluter.sh`, the auditor's `render.py`) in temporary directories, with
  servers on 127.0.0.1 and a stub `npm`. `tools/check.py` still never runs
  skill code.
- **Why:** the patches are behavioural fixes; a reproduction kept outside the
  repository cannot catch a regression. The scripts run are ones we read in
  full and modified, not fresh downloads.
- **Rejected:** keeping "tests never execute skill code" and recording the
  reproductions in THIRD_PARTY.md only (the fixes stayed untested); running the
  auditor's upstream pytest suites (pytest is not installed in agentbox, and
  they need network-shaped fixtures the stdlib cases do not).

## with_server.py refuses daemonizing servers

- **Date:** 9 Dec 2026.
- **What:** a server whose shell exits before its port is ready fails the run,
  even with status 0, and the message says the server must stay in the
  foreground (for example `nginx -g 'daemon off;'`).
- **Why:** a daemon that double-forks leaves the process group, so cleanup
  could not stop it: it would hold the port after the run, which is the bug the
  group stop exists to prevent.
- **Rejected:** treating exit 0 as "may have daemonized" and waiting for the
  port anyway (would report ready and then orphan the daemon; a stale listener
  could also pass for the server).

## Mirrors count as private registries in the auditor

- **Date:** 9 Dec 2026.
- **What:** supply-chain-risk-auditor's collector treats a dependency locked
  from any host but `registry.npmjs.org` (npm) or `pypi.org` (uv) as
  non-registry, mirrors and proxies (Artifactory, Verdaccio, npmmirror)
  included. SKILL.md and THIRD_PARTY.md say so.
- **Why:** a lockfile URL cannot tell a mirror of the public registry from a
  private registry, and looking a private package up publicly by name
  attributes a same-named public package's advisories and publishers to it.
  Unassessable is honest; a wrong attribution is not.
- **Rejected:** an allowlist of known mirror hosts (incomplete, and a corporate
  proxy can serve private packages beside mirrored ones); a flag to treat a
  given host as public (more surface for a case nobody has hit yet; can be
  added if one does).

## check.py skips git-ignored paths; SSH key names only

- **Date:** 9 Dec 2026.
- **What:** `tools/check.py`'s hygiene walk skips what `git ls-files --others
  --ignored --exclude-standard` lists, and checks everything when the
  directory is not a git work tree. The `id_*` secret pattern is narrowed to
  `id_rsa*`, `id_dsa*`, `id_ecdsa*` and `id_ed25519*`. `tests/run.sh` copies
  only tracked and unignored files into its fixtures.
- **Why:** only committed files reach a session; a local `.venv` (symlinks) or
  a large scratch file under the ignored `.dev/` made the check fail for no
  reason. `id_*` refused ordinary names such as `id_generation.md`.
- **Rejected:** a hard-coded skip list (`.dev`, `__pycache__`), which drifts
  from `.gitignore`; walking `git ls-files` output only, which would miss an
  untracked file about to be committed.
