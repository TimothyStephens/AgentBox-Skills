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

- A vendored skill is a verbatim copy of the upstream skill **directory** at a
  pinned commit: `SKILL.md` and every file beside it. No file is edited,
  renamed or dropped. Anything we would change is recorded here instead, and a
  change we cannot live without means the skill moves to "Local changes" with
  every edit listed (as `show-me` and `ub-mode` below).
- The upstream licence file travels with the directory. Where upstream keeps it
  in the skill directory (`LICENSE.txt` in anthropics/skills) that file is the
  copy; otherwise the repository-root `LICENSE` at the same commit is copied in
  as `LICENSE`.
- Downloaded content is untrusted data: it was read, not executed. No upstream
  script was run to vendor, check or test anything here.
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

None. Every file is byte-identical to upstream; `LICENSE` is added from the
repository root, since upstream has none in the skill directory.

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
  current behaviour first, which is what the planned `characterization-tests`
  skill is for) and with the rule that changes you did not make are never
  reverted: "delete" must only ever mean the agent's own fresh code. If it
  proves too eager, hide it per profile rather than editing it here (OMP has
  `skills.ignoredSkills`; for Claude Code and Pi, check the current settings
  for an equivalent before relying on one).

## skills/skill-creator

| Field | Value |
| --- | --- |
| Name | `skill-creator` |
| Source URL | <https://github.com/anthropics/skills> |
| Path | `skills/skill-creator` |
| Commit | `e4bb5d960d87126ff3b3a8af1a104b7db67560ba` (commit date 2026-11-16) |
| License | Apache-2.0 — `skills/skill-creator/LICENSE.txt` (upstream's own file in the skill directory) |
| Vendored | 2026-11-19 |
| `disable-model-invocation` | not set (model-invocable) |

**Local changes**

None. Every file, `LICENSE.txt` included, is byte-identical to upstream.
Upstream's `THIRD_PARTY_NOTICES.md` names neither this skill nor
`webapp-testing`.

**Notes**

- **Cross-references:** its own `agents/grader.md`, `agents/comparator.md` and
  `agents/analyzer.md` are prompts the model reads before spawning a sub-agent;
  they are inside the skill directory, so no agent loads them as sub-agents.
  It names no other skill.
- **Tools:**
  - `scripts/run_eval.py`, `scripts/improve_description.py` and
    `scripts/run_loop.py` (description optimisation) shell out to
    **`claude -p`**: Claude Code only. They do not work in OMP or Pi.
    `run_eval.py` also **writes a command file into the project's
    `.claude/commands/`** so the skill under test is visible; that is a write
    into the user's repository.
  - `scripts/quick_validate.py` imports `yaml` (PyYAML, present in
    agentbox-base); the other scripts are standard library.
  - The body runs scripts as `python -m scripts.<name>` from the skill
    directory. Only the OMP image has a `python` command (`python-is-python3`);
    in the Claude and Pi images it is `python3`. The skill directory is
    read-only in a session.
  - `eval-viewer/generate_review.py` serves an HTML viewer and calls
    `webbrowser.open()`; a session has no display or browser, so the
    `--static <output_path>` mode the skill describes for headless use is the
    one that works. Step "open it: `open /tmp/...html`" is macOS-only.
- **Triggering:** only on skill-authoring requests. No take-over instruction;
  its "go all caps" passage is about generating the eval viewer inside the
  skill's own workflow. It advises making new skills' descriptions "pushy" to
  combat under-triggering; that is a style choice for skills it writes, to be
  weighed against keeping opt-in skills opt-in here.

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

None. Every file, `LICENSE.txt` included, is byte-identical to upstream.

**Notes**

- **Cross-references:** none.
- **Tools:** needs the **Python `playwright` package and a Chromium it can
  drive**. No agentbox image has the package. The OMP image has
  `/usr/bin/chromium` (and the libraries Playwright needs), so
  `pip install playwright` plus `chromium.launch(executable_path="/usr/bin/chromium")`
  can work there; `playwright install chromium` downloads from Playwright's CDN,
  which the `packages` egress mode does not allow. The Claude and Pi images
  have no Chromium. Its commands are written as `python ...`, which only the
  OMP image provides (others: `python3`). `scripts/with_server.py` starts the
  server commands it is given with a shell.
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

None. Every file is byte-identical to upstream at that commit; `LICENSE` is
added from the repository root. ShareAlike as for differential-review.

**Notes**

- **Cross-references:** `references/examples.md` only.
- **Tools:** none beyond search and read. `agents/openai.yaml` is Codex UI
  metadata, ignored here.
- **Behaviour to know about:** step 1 says to search "env files" for fallback
  secrets. Under agentbox, `.env` and other secret files read as empty, and the
  working rules forbid reading them anyway; the code paths that *consume* the
  variables are where the findings are.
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

None. Every file is byte-identical to upstream; `LICENSE` is added from the
repository root. Upstream's plugin-level `evals/` (fixtures and `evals.json`)
is outside the skill directory and not vendored; the skill does not reference
it.

**Notes**

- **Cross-references:** `report-writing:writing-style`, "if available"; not
  vendored, and the skill carries its own summary of that style.
- **Tools:**
  - The workflow runs `uv run {baseDir}/scripts/collect.py ...` and
    `uv run {baseDir}/scripts/render.py ...`. **`uv` is not in any agentbox
    image.** The scripts are standard library only (`pyproject.toml`:
    `dependencies = []`, Python >= 3.11), so `python3 <skill dir>/scripts/collect.py`
    with the same arguments is equivalent; the images have Python 3.11.
    `{baseDir}` is a placeholder for the skill directory; none of the three
    agents is documented (in the references the profiles vendor) to substitute
    it, so the model has to fill it in from the skill's location.
  - Step 2 checks `gh auth status`; `gh` is not in the images, and the
    collector falls back to unauthenticated GitHub (60 requests/hour), marking
    repository criteria unassessable.
  - **Network:** the collector queries `api.osv.dev`, `api.deps.dev`,
    `api.npmjs.org`, `registry.npmjs.org`, `pypi.org`, `proxy.golang.org` and
    the GitHub API. agentbox's `packages` egress allows `registry.npmjs.org`,
    `pypi.org` and `*.github.com` only, so advisory (OSV), deps.dev, npm
    download counts and Go data come back unassessable unless the project's
    egress allows those hosts. The script refuses (exits non-zero) when it
    measured nothing, which the skill says to relay rather than work around.
  - `scripts/test_*.py` are upstream's unit tests for the scripts; nothing
    runs them here.
- **Triggering:** on dependency/supply-chain audit requests. No take-over
  instruction.

## skills/show-me

Carried over from the agentbox profile repos, where it was vendored on
2026-11-03 (this entry is theirs, unchanged in substance). The copy here is
byte-identical to `agentbox-profile-omp/skills/show-me`.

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
   and hand the user that path.
2. **A terminal note under `### guidance`**: Mermaid is source text in a
   terminal, so the plain-text views are preferred and a diagram that must be
   seen rendered belongs in the HTML file.
3. **`LICENSE` added**: a verbatim copy of upstream's repository-root `LICENSE`
   at the pinned commit.
4. **`disable-model-invocation: true`** in the frontmatter (the profiles'
   working rule: "show-me and ub-mode run only when I invoke them").

## skills/ub-mode

Carried over from the agentbox profile repos; byte-identical to
`agentbox-profile-omp/skills/ub-mode`.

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
`agentbox-profile-omp/skills/mags-manifest-design`.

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
