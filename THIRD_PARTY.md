# Third-party content

Everything vendored into this repository. Update this file in the same commit
that adds, moves or edits vendored content; `tools/check.py` refuses a vendored
skill without a section here that records a 40-character commit sha.

As in the agentbox profile repos, every entry carries the same fields: **name**,
**source URL**, **path**, **commit**, **license**, **local changes**. Entries
vendored here also record the date, the verbatim statement, the skill's
`disable-model-invocation` setting, and notes on what matters for use under
agentbox (cross-references, tools it needs, how it triggers).

## Vendoring policy

- A vendored skill is a copy of the upstream skill **directory** at a pinned
  commit: `SKILL.md` and every file beside it. No file is renamed, and none is
  dropped except where a skill's "Local changes" records it (show-me's
  `agents/openai.yaml`). An upstream bug that bites under agentbox is patched
  in place (see docs/decisions.md, "Vendored skills are patched in place"), and
  every such edit is listed under that skill's "Local changes": what, why, and
  whether it is worth sending upstream.
- The upstream licence file travels with the directory. Where upstream keeps it
  in the skill directory (`LICENSE.txt` in anthropics/skills) that file is the
  copy; otherwise the repository-root `LICENSE` at the same commit is copied in
  as `LICENSE`.
- Downloaded content is untrusted data: nothing was run to vendor it, and
  `tools/check.py` never executes skill code. The scripts patched in place
  (listed under each skill's local changes) are the exception: they were read
  in full, then run in a scratch directory, unpatched and patched, to reproduce
  the bugs they fix, and `tests/test_scripts.py` (run by `tests/run.sh`) runs
  them in temporary directories to keep those fixes tested (see
  docs/decisions.md, "Tests run the patched skill scripts").
- Upstream was fetched on 2026-11-19 with `git clone --depth 1` (insecure-defaults:
  a blobless full clone, see its entry) and `git rev-parse HEAD` is the commit
  recorded below. "Commit date" is upstream's committer date for that sha.

## skills/systematic-debugging

| Field | Value |
| --- | --- |
| Name | `systematic-debugging` |
| Source URL | <https://github.com/obra/superpowers> |
| Path | `skills/systematic-debugging` |
| Commit | `22f0b463e7a5e579904dd6211a520321035526f7` (commit date 2026-11-03) |
| License | MIT — `skills/systematic-debugging/LICENSE` (repository-root `LICENSE` at that commit, Copyright (c) 2025 Jesse Vincent) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

Every file except `find-polluter.sh` is byte-identical to upstream; `LICENSE`
is added from the repository root, since upstream has none in the skill
directory. Patched on 2026-11-30:

1. **`find-polluter.sh` no longer reports "all tests clean" when it checked
   nothing.** Upstream skipped every test when the pollution already existed,
   and hid a broken `npm test` behind `>/dev/null 2>&1 || true`; both ended in
   "No polluter found - all tests clean!" and exit 0. Now it exits 2 when no
   test file matches, when the pollution exists before the first test, or when
   no `npm test <file>` succeeded; a failing test's last lines are printed, and
   a run with some failures says its result is weak. Exit 1 (polluter found)
   and 0 (clean) are unchanged. A stdlib reproduction with a fake `npm`
   failed the three new cases before and passed after. Worth sending upstream: yes.
2. **`find-polluter.sh` never tells the agent to delete a path that already
   exists.** The refusal said "remove it and run again", while the script's own
   example target was `'.git'`, which run from a repository root is the
   repository itself. The refusal now says to check what the path is first, and
   the example target is `'packages/core/.git'` (the case `root-cause-tracing.md`
   describes). Worth sending upstream: yes.

`tests/test_scripts.py` (`FindPolluter`) covers both changes with a stub `npm`.

**Notes**

- **Cross-references that will not resolve:** Phase 4 says "Use the
  `superpowers:test-driven-development` skill" and "Use the
  `superpowers:verification-before-completion` skill". Here those are
  `test-driven-development` and `verification-before-completion` (in Claude
  Code `agentbox:test-driven-development` and
  `agentbox:verification-before-completion`). A model usually finds them by the
  bare name; there is no `superpowers` namespace in any agentbox session.
- **Tools:** `find-polluter.sh` (bisects a test suite for a test that leaves a
  file behind) runs `npm test <file>`, so it is for JavaScript projects only.
  `root-cause-tracing.md` tells the model to run it as `bash ./find-polluter.sh`,
  a path relative to the working directory; it lives in the skill directory,
  which is read-only in a session. `condition-based-waiting-example.ts` is
  reference code, not something to run.
- **Triggering:** the description ("Use when encountering any bug, test
  failure, or unexpected behavior, before proposing fixes") matches most
  debugging turns, so the model will load it often. That is the intent. It
  does not try to take over the session beyond that; superpowers' own
  session-start hook and `using-superpowers` skill are **not** vendored.

## skills/verification-before-completion

| Field | Value |
| --- | --- |
| Name | `verification-before-completion` |
| Source URL | <https://github.com/obra/superpowers> |
| Path | `skills/verification-before-completion` |
| Commit | `22f0b463e7a5e579904dd6211a520321035526f7` (commit date 2026-11-03) |
| License | MIT — `skills/verification-before-completion/LICENSE` (repository-root `LICENSE` at that commit, Copyright (c) 2025 Jesse Vincent) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

None. `SKILL.md` is byte-identical to upstream; `LICENSE` is added from the
repository root.

**Notes**

- **Cross-references:** none to other skills.
- **Tools:** none. It tells the agent to run the project's own verification
  commands.
- **Triggering:** the description ("Use when about to claim work is complete,
  fixed, or passing, before committing or creating PRs") and the body's "ALWAYS
  before ANY variation of success/completion claims" make it apply to nearly
  every turn that ends a task. That matches the working rules ("Run the tests
  yourself and read the output"), so it is left model-invocable.

## skills/test-driven-development

| Field | Value |
| --- | --- |
| Name | `test-driven-development` |
| Source URL | <https://github.com/obra/superpowers> |
| Path | `skills/test-driven-development` |
| Commit | `22f0b463e7a5e579904dd6211a520321035526f7` (commit date 2026-11-03) |
| License | MIT — `skills/test-driven-development/LICENSE` (repository-root `LICENSE` at that commit, Copyright (c) 2025 Jesse Vincent) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

None. `SKILL.md` and `writing-good-tests.md` are byte-identical to upstream;
`LICENSE` is added from the repository root.

**Notes**

- **Cross-references that will not resolve:** `writing-good-tests.md` mentions
  `superpowers:writing-skills`, which is not vendored (it is a pointer for
  testing skills, not a step in this one).
- **Tools:** none beyond the project's test runner.
- **Triggering:** the description ("Use when implementing any feature or
  bugfix, before writing implementation code") matches almost every coding
  turn, and the body is absolute: "Write code before the test? Delete it.
  Start over." That collides with work on existing untested code (pin the
  current behaviour first, which is what the `characterization-tests`
  skill is for) and with the rule that changes you did not make are never
  reverted: "delete" must only ever mean the agent's own fresh code. If it
  proves too eager, hide it per profile rather than editing it here (OMP has
  `skills.ignoredSkills`; for Claude Code and Pi, check the current settings
  for an equivalent before relying on one).

## skills/webapp-testing

| Field | Value |
| --- | --- |
| Name | `webapp-testing` |
| Source URL | <https://github.com/anthropics/skills> |
| Path | `skills/webapp-testing` |
| Commit | `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` (commit date 2026-11-16) |
| License | Apache-2.0 — `skills/webapp-testing/LICENSE.txt` (upstream's own file in the skill directory; frontmatter says "Complete terms in LICENSE.txt") |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

`LICENSE.txt` and `SKILL.md` are byte-identical to upstream. The three modified
files carry a notice saying so and pointing here (Apache-2.0 §4(b)). Patched on
2026-11-30 (1 to 4) and 2026-12-09 (5 to 7):

1. **`scripts/with_server.py`: the server's whole process group is stopped.**
   Upstream starts each server with `shell=True` and terminates only the shell;
   with dash as `/bin/sh` (the agentbox images), `cd x && npm run dev` leaves the
   real server running after cleanup, holding the port. Now each server starts
   with `start_new_session=True`, stdin from `/dev/null` (in its own session a
   server reading the terminal would stop, and `esbuild --watch` exits on EOF of
   a closed pipe instead of waiting), and cleanup sends SIGTERM to the group,
   then SIGKILL to what is left after 5 s. Worth sending upstream: yes.
2. **`scripts/with_server.py`: readiness is the started server's.** Upstream
   accepted any listener on the port and kept waiting after the server had
   exited. Now a port already in use before start is refused, and an exited
   server fails the wait at once with its exit status. Worth sending upstream: yes.
3. **`scripts/with_server.py`: server output goes to a log file.** Upstream
   piped stdout/stderr and never read them, so a chatty server blocked once the
   pipe filled (about 64 KiB) and crash text was lost. Now each server logs to
   `with_server-<port>-*.log` in the temp directory (path printed at start), and
   the last 20 lines are printed when it fails to come up. Worth sending upstream: yes.
4. **`examples/console_logging.py`, `examples/static_html_automation.py`:
   outputs go to `$OUTPUT_DIR` or a fresh `tempfile.mkdtemp()` directory**
   instead of `/mnt/user-data/outputs`, which exists only in Anthropic's hosted
   environment. Worth sending upstream: yes (the path is environment-specific).
5. **`scripts/with_server.py`: SIGTERM and SIGHUP stop the servers too.** With
   the servers in their own session (change 1), killing `with_server.py` (a
   `timeout`, a closed terminal) skipped its cleanup and left the whole server
   group running on the port. Both signals now run the same cleanup as a normal
   end, and a second signal cannot cut it short. Worth sending upstream: yes,
   with change 1.
6. **`scripts/with_server.py`: a server must stay in the foreground.** A server
   whose shell exits before its port is ready fails the run even with status 0
   (one that daemonizes, like a default `nginx`), and the message now says why:
   a daemon outside the process group could not be stopped at cleanup. See
   docs/decisions.md, "with_server.py refuses daemonizing servers". Worth
   sending upstream: yes, with change 2.
7. **`scripts/with_server.py`: the docstring and `--help` state the contract**:
   the busy-port refusal, the process group, stdin, the log files left in the
   temp directory, and the foreground rule. Worth sending upstream: yes.

`tests/test_scripts.py` (`WithServer`) covers changes 1, 2, 3, 5, 6 and 7: a
compound server command stopped after the command and after SIGTERM/SIGHUP to
`with_server.py`, a busy port, a server exiting non-zero and zero, more than
64 KiB of output, and `--help`.

**Notes**

- **Cross-references:** none.
- **Tools:** needs Python Playwright, an opt-in part of agentbox-base (`image_playwright = true` in
  agentbox.toml, then rebuild the base and agent images; agentbox decisions.md, 19 Nov). There it is
  1.65.2 with headless Chromium only, already installed in `/opt/ms-playwright`, so `playwright install`
  is neither needed nor possible in a session (and the CDN is outside `packages` egress anyway). Without
  it the skill cannot run. `python` exists in every agent image (in agentbox-base since 19 Nov), so its
  `python ...` commands work. `scripts/with_server.py` starts the
  server commands it is given with a shell, each in its own process group.
- **Triggering:** on requests to test a local web UI. No take-over instruction.

## skills/differential-review

| Field | Value |
| --- | --- |
| Name | `differential-review` |
| Source URL | <https://github.com/trailofbits/skills> |
| Path | `plugins/differential-review/skills/differential-review` |
| Commit | `149d7b21f4067765b82e67029730b42d228ef4b4` (commit date 2026-11-12) |
| License | CC-BY-SA-4.0 — `skills/differential-review/LICENSE` (repository-root `LICENSE` at that commit; upstream README: "licensed under a Creative Commons Attribution-ShareAlike 4.0 International License") |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

None. Every file is byte-identical to upstream; `LICENSE` is added from the
repository root. ShareAlike: a modified version of this directory must be
shared under CC-BY-SA-4.0 too, with attribution to Trail of Bits.

**Notes**

- **Cross-references that will not resolve:**
  - the `differential-review:adversarial-modeler` sub-agent ("passing that full
    namespaced name as `subagent_type`"). That agent lives in upstream's
    plugin-level `agents/`, which is **not** vendored (only the skill directory
    is). The dispatch fails in every agent here; `adversarial.md`, which *is*
    vendored, holds the same Phase 5 method for the model to follow itself.
  - the `audit-context-building` and `issue-writer` skills (other Trail of Bits
    plugins), offered as optional; the methodology says what to do when
    `audit-context-building` is absent.
- **Tools:** `git` (log, blame, diff) and optionally `gh pr view`; no `gh` is
  installed in the agent images. `agents/openai.yaml` is Codex UI metadata
  and is ignored by Claude Code, OMP and Pi.
- **Behaviour to know about:** `methodology.md`'s pre-analysis step says
  `git checkout <baseline_commit>` in the working tree, which would move the
  user's checkout; do baseline reads with `git show`/`git worktree` instead.
  `reporting.md` lists `~/.claude/skills/differential-review/output/` as a
  fallback output location, which is read-only or absent here; the working
  directory comes first and is the one to use. `allowed-tools: Read Write Grep
  Glob Bash` pre-approves those tools while the skill is active in Claude Code.
- **Triggering:** on review requests for a PR, commit or diff. No take-over
  instruction.

## skills/insecure-defaults

| Field | Value |
| --- | --- |
| Name | `insecure-defaults` |
| Source URL | <https://github.com/trailofbits/skills> |
| Path | `plugins/insecure-defaults/skills/insecure-defaults` |
| Commit | `9ea55c598763f7cb87ab56933d773d7dc34344a0` (commit date 2026-08-03) — **not upstream HEAD** |
| License | CC-BY-SA-4.0 — `skills/insecure-defaults/LICENSE` (repository-root `LICENSE` at that commit; identical to the file at `149d7b21`) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Why this commit.** At upstream HEAD (`149d7b21f4067765b82e67029730b42d228ef4b4`)
insecure-defaults is **no longer a skill**: commit
`82e8e0ad7791805662aa5570230c64c8b8b9ee16` (2026-08-05, "insecure-defaults:
convert the skill to a dynamic workflow (#224)") replaced
`skills/insecure-defaults/` with a `/insecure-defaults:audit` command that runs
a `workflows/audit.js` pipeline through Claude Code's `Workflow` tool and reads
`${CLAUDE_PLUGIN_ROOT}/references`. That is Claude-Code-only and plugin-shaped,
so it cannot be a skill directory loaded by all three agents. What is vendored
is the last skill version: the skill directory at `9ea55c59`, the parent of
`82e8e0ad` (its last change to the skill itself was `d5fe2e6a`, 2026-06-05).
Upstream does not maintain this version any more; a fix upstream makes to the
workflow will not reach it.

**Local changes**

Every file except `SKILL.md` is byte-identical to upstream at that commit;
`LICENSE` is added from the repository root. ShareAlike as for
differential-review: this modified copy stays CC-BY-SA-4.0, attributed to Trail
of Bits. Patched on 2026-11-30:

1. **`SKILL.md` step 1: env files are searched for names only.** One sentence
   after the search list tells the model to search env files with `grep -l`
   (file names, never matching lines) and not to open or print them, since a
   matching line is the secret itself. Worth sending upstream: yes, as general
   hygiene (a report or transcript should not carry live secret values).

**Notes**

- **Cross-references:** `references/examples.md` only.
- **Tools:** none beyond search and read. `agents/openai.yaml` is Codex UI
  metadata, ignored here.
- **Behaviour to know about:** step 1 says to search "env files" for fallback
  secrets. Under agentbox, `.env` and other secret files usually read as empty
  (masked), but **not** in a project with `data_env = "on"`: there the project
  root's real env files are visible, and a pattern search that prints matching
  lines prints the secret values into the transcript. Local change 1 limits that
  search to file names; the code paths that *consume* the variables are where
  the findings are.
- **Triggering:** on security-audit and configuration-review requests. No
  take-over instruction.

## skills/supply-chain-risk-auditor

| Field | Value |
| --- | --- |
| Name | `supply-chain-risk-auditor` |
| Source URL | <https://github.com/trailofbits/skills> |
| Path | `plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor` |
| Commit | `149d7b21f4067765b82e67029730b42d228ef4b4` (commit date 2026-11-12) |
| License | CC-BY-SA-4.0 — `skills/supply-chain-risk-auditor/LICENSE` (repository-root `LICENSE` at that commit) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

`LICENSE` is added from the repository root. Upstream's plugin-level `evals/`
(fixtures and `evals.json`) is outside the skill directory and not vendored;
the skill does not reference it. Patched on 2026-11-30 (ShareAlike: this
modified copy stays CC-BY-SA-4.0, attributed to Trail of Bits):

1. **`scripts/collect.py`: private-registry packages are non-registry.** A
   direct npm dependency with a plain range ignored the lockfile's `resolved`
   URL, and every uv.lock `registry` source was treated as PyPI, so a package
   from a private registry or index was looked up publicly by name (a
   same-named public package's advisories and publishers attributed to it).
   Now a top-level lockfile entry resolved from anywhere but
   `https://registry.npmjs.org/`, and a uv registry whose host is not
   `pypi.org`, are non-registry in both the direct and the lockfile readers.
   That includes a public registry's mirror or proxy (Artifactory, Verdaccio,
   npmmirror): a URL cannot tell it from a private registry, so its packages
   are unassessable, and a project that installs everything through one gets
   the "measured nothing" refusal. See docs/decisions.md, "Mirrors count as
   private registries in the auditor". Worth sending upstream: yes.
2. **`scripts/render.py`: `_safe_text` escapes HTML and defuses autolinks.**
   It passed raw HTML and `<https://...>`/bare-URL/e-mail autolinks through, so
   registry-controlled text could hide report content, embed images or plant
   live links. Now `&`, `<`, `>` are entity-escaped, URLs and e-mail
   addresses (including domains with `_`) go in code spans, and backslashes and
   backticks are escaped, so a value cannot cancel an escape (`\[` forging a
   link) or pair with one of those code spans' backticks and leave a URL live.
   A scheme or e-mail match starts only at the start of its character run, so
   a long value is scanned in linear time (an unanchored pattern took seconds
   on 16,000 letters). Worth sending upstream: yes.
3. **`scripts/sources.py`: more transport failures read as unavailable, and
   deps.dev paths are percent-encoded.** `_open` let `http.client.HTTPException`
   (a truncated body, a garbled status line) and `ValueError` (a bad URL) escape
   as a traceback; `depsdev_repo` escaped only `/` in the name and nothing in the
   version. Worth sending upstream: yes.
4. **`SKILL.md` step 3: the `python3 -B` invocation beside `uv run`, and
   outputs in a gitignored directory in the project** (not `/tmp`, which an
   agentbox session discards). Local only: it is about agentbox's images.

Tests for 1 to 3 were added to `scripts/test_collect.py`, `test_render.py` and
`test_sources.py`. pytest is not installed in agentbox, so they have **not run
under pytest**; they ran (with the upstream suites, 112 cases) under a small
stdlib stand-in for the pytest API, failing before the change and passing after.
The backslash, backtick, `_`-domain and linear-time cases of 2 are stdlib tests
in this repository's `tests/test_scripts.py` (`RenderSafeText`), run by
`tests/run.sh`.

**Notes**

- **Cross-references:** `report-writing:writing-style`, "if available"; not
  vendored, and the skill carries its own summary of that style.
- **Tools:**
  - The workflow runs `uv run {baseDir}/scripts/collect.py ...` and
    `uv run {baseDir}/scripts/render.py ...`. **`uv` is not in any agentbox
    image.** The scripts are standard library only (`pyproject.toml`:
    `dependencies = []`, Python >= 3.11), so `python3 -B <skill dir>/scripts/collect.py`
    with the same arguments is equivalent; the images have Python 3.11. `SKILL.md`
    now gives that invocation (local change 4).
    `{baseDir}` is a placeholder for the skill directory; none of the three
    agents is documented (in the references the profiles vendor) to substitute
    it, so the model has to fill it in from the skill's location.
  - Step 2 checks `gh auth status`; `gh` is not in the images, and the
    collector falls back to unauthenticated GitHub (60 requests/hour), marking
    repository criteria unassessable.
  - **Network:** the collector queries `api.osv.dev`, `api.deps.dev`,
    `api.npmjs.org`, `registry.npmjs.org`, `pypi.org`, `proxy.golang.org`,
    `api.scorecard.dev` and the GitHub API. agentbox's `packages` egress allows
    `registry.npmjs.org`, `pypi.org` and `*.github.com` only, so advisory (OSV),
    deps.dev, npm download counts, OpenSSF Scorecard and Go data come back
    unassessable unless the project's egress allows those hosts. The script refuses (exits non-zero) when it
    measured nothing, which the skill says to relay rather than work around.
  - `scripts/test_*.py` are upstream's unit tests for the scripts (plus the
    local changes' cases); they need pytest, which agentbox does not have, so
    nothing here runs them under pytest.
- **Triggering:** on dependency/supply-chain audit requests. No take-over
  instruction.

## skills/show-me

Carried over from the agentbox profile repos, where it was vendored on
2026-11-03 (this entry is theirs, unchanged in substance). The copy here was
byte-identical to `skills/show-me` in `agentbox-profile-omp` at commit
`734c8e59ee07df58cb72fc0d7d1b7d49725008f1`, the last one that held it (the profiles dropped their copies on
2026-11-19).

| Field | Value |
| --- | --- |
| Name | `show-me` |
| Source URL | <https://github.com/humanlayer/skills> |
| Path | `plugins/show-me/skills/show-me` |
| Commit | `4d69d20f6e9b57b4fcf0d501ccfb1be961f0f329` |
| License | MIT — `skills/show-me/LICENSE` (Copyright (c) 2026 HumanLayer) |
| `disable-model-invocation` | `true` |

**Local changes**

1. **The HTML artifact is saved, not opened.** Upstream ends the "For a visual
   UI" bullet with a `Bash(open path/to/show-me-{description}.html)` block.
   `open` is macOS-only and fails in an agentbox sandbox. Replaced with an
   instruction to save the file as `.dev/show-me/show-me-{description}.html`
   and hand the user that path. Since 2026-11-30 the model first runs
   `git check-ignore -q .dev/` and asks where to write when `.dev/` is not
   gitignored (the text used to assert that it always is). The trailing slash
   matters: without it the check fails while `.dev` does not exist yet, even
   under a `/.dev/` pattern. Local only.
2. **A terminal note under `### guidance`**: Mermaid is source text in a
   terminal, so the plain-text views are preferred and a diagram that must be
   seen rendered belongs in the HTML file.
3. **`LICENSE` added**: a verbatim copy of upstream's repository-root `LICENSE`
   at the pinned commit.
4. **`agents/openai.yaml` dropped.** Upstream's skill directory has it at the
   pinned commit (Codex UI metadata, ignored by Claude Code, OMP and Pi); it was
   not carried over. This was not recorded before 2026-11-30.

`disable-model-invocation: true` is **not** a local change: upstream's
frontmatter already sets it at `4d69d20f` (an earlier version of this entry
listed it as one).

## skills/ub-mode

Carried over from the agentbox profile repos; byte-identical to `skills/ub-mode`
in `agentbox-profile-omp` at commit `734c8e59ee07df58cb72fc0d7d1b7d49725008f1`, the last one that held it.

| Field | Value |
| --- | --- |
| Name | `ub-mode` |
| Source URL | <https://github.com/unclebob/ub-mode> |
| Path | repository root (`SKILL.md`, `LICENSE`) |
| Commit | `3da62bf3fcfd2034de41f30d920d2739e566171f` |
| License | MIT — `skills/ub-mode/LICENSE` (Copyright (c) 2026 Robert C. Martin) |
| `disable-model-invocation` | `true` |

**Local changes**

1. **`disable-model-invocation: true`** added to the frontmatter. Upstream sets
   none, and its description ("Follow the reduced principles when writing or
   changing code") would invite the model to load it on any code change. The
   body and `LICENSE` are byte-identical to upstream.

## skills/mags-manifest-design

Carried over from the agentbox profile repos; byte-identical to
`skills/mags-manifest-design` in `agentbox-profile-omp` at commit
`734c8e59ee07df58cb72fc0d7d1b7d49725008f1`, the last one that held it.

| Field | Value |
| --- | --- |
| Name | `mags-manifest-design` |
| Source URL | <https://github.com/TimothyStephens/MAGS-CodeDev> |
| Path | `skills/mags-manifest-design/SKILL.md` |
| Commit | `d44fea8c5bf4021e3103ee9671a06940fc7f713c` |
| License | none published upstream; the repository belongs to this repository's maintainer |
| `disable-model-invocation` | not set |

**Local changes**

None.
