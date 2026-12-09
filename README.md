# agentbox-skills

The skills shared by every agentbox agent profile — Claude Code
(`agentbox-profile-claude`), OMP (`agentbox-profile-omp`) and Pi
(`agentbox-profile-pi`) — in one repository, consumed by each profile as a
plugin pinned to a commit sha. Before this repository the same skill
directories were copied byte-identically into all three profiles.

```text
.claude-plugin/marketplace.json   the catalog: marketplace "agentbox-skills", one plugin "agentbox", source "./"
.claude-plugin/plugin.json        the plugin manifest: name "agentbox"
skills/<name>/SKILL.md            one directory per skill (plus any files it references)
THIRD_PARTY.md                    provenance, licence and notes for every vendored skill
docs/decisions.md                 choices with alternatives: what, why, what was rejected
tools/check.py                    offline consistency check (standard library only)
tests/run.sh                      tests for tools/check.py; also runs tests/test_scripts.py
tests/test_scripts.py             stdlib tests for the patched vendored skill scripts
```

The plugin's source is the repository root, the same shape as
`google/elephant-goldfish-model` (EGM), which all three profiles already load.
Nothing else lives at the root that an agent would load: no `agents/`,
`commands/`, `hooks/`, `monitors/` (background scripts, run unsandboxed),
`bin/`, `workflows/`, `output-styles/`, `.mcp.json`, `.lsp.json`,
`.dap.json`/`.dap.yaml`, `settings.json` or root `SKILL.md` (Claude Code and
OMP load those from a plugin root), no `rules/` and no `.ts`/`.js` under
`tools/` (OMP loads rules and custom tools; the checker in `tools/` is
Python), no `extensions/`, `prompts/`, `themes/` or `package.json` (Pi would
load those from a package root), and no root `plugin.json` (OMP would treat
the repo as an Agent Plugins package with a stricter frontmatter schema).
`.claude-plugin/plugin.json` and the marketplace entry carry metadata only
(`name`, `version`, `description`, `author`, `repository`, `keywords`,
`displayName`, `homepage`, `license`, and the entry's `source`), so nothing
can be declared inline there either (`hooks`, `mcpServers`, `lspServers`,
`monitors`, ...). Because the tree reaches every approvals-off session, it
also holds no symlinks, no file over 1 MB and no secret-shaped name (the
launcher's mask patterns, a `secrets/` directory, `id_*`).
`tools/check.py` refuses each of them.

## Skills

| Skill | Origin | Model-invocable |
| --- | --- | --- |
| `learn-repo` | agentbox | no (`disable-model-invocation: true`) |
| `review-drift` | agentbox | no |
| `full-review` | agentbox | no |
| `handoff` | agentbox | no |
| `characterization-tests` | agentbox | no |
| `show-me` | humanlayer/skills, locally changed | no |
| `ub-mode` | unclebob/ub-mode, locally changed | no |
| `mags-manifest-design` | TimothyStephens/MAGS-CodeDev | yes |
| `systematic-debugging` | obra/superpowers (MIT), locally changed | yes |
| `verification-before-completion` | obra/superpowers (MIT) | yes |
| `test-driven-development` | obra/superpowers (MIT) | yes |
| `webapp-testing` | anthropics/skills (Apache-2.0), locally changed | yes |
| `differential-review` | trailofbits/skills (CC-BY-SA-4.0) | yes |
| `insecure-defaults` | trailofbits/skills (CC-BY-SA-4.0), last skill version, locally changed | yes |
| `supply-chain-risk-auditor` | trailofbits/skills (CC-BY-SA-4.0), locally changed | yes |

`full-review`, `handoff` and `characterization-tests` were written for this
repo; the other agentbox skills came from the profiles. Commits, licences and what each
vendored skill needs (tools, network, cross-references that do not resolve
here) are in [THIRD_PARTY.md](THIRD_PARTY.md) — read it before relying on
`webapp-testing` (needs Playwright: `image_playwright = true` in agentbox) or `supply-chain-risk-auditor` (needs `uv`
or `python3`, and hosts outside the `packages` egress).

## How each agent consumes it

Each profile's `plugins.toml` declares this repository; `ab profile install
<agent>` clones it at the pinned sha into the host-owned tree that sessions
mount read-only. `ref` is always a 40-character commit sha of this repository
(never a branch or tag), the same in all three profiles.

**Claude Code** (`agentbox-profile-claude/plugins.toml`) — a marketplace
plugin. agentbox clones the catalog into
`~/.config/agentbox/claude/plugins/agentbox-skills`, checks that
`.claude-plugin/marketplace.json` names itself `agentbox-skills` and lists
`agentbox`, and each session declares it to Claude Code through
`extraKnownMarketplaces` (a `directory` source) and `enabledPlugins`. Claude
Code reads the plugin in place.

```toml
[[plugin]]
id = "agentbox@agentbox-skills"
marketplace = "agentbox-skills"
source = "TimothyStephens/AgentBox-Skills"
ref = "<this repo's commit>"
```

**OMP** (`agentbox-profile-omp/plugins.toml`) — the same marketplace entry.
OMP has no `.omp-plugin/marketplace.json` here and falls back to the
Claude-format catalog; agentbox runs `omp plugin marketplace add <clone>` and
`omp plugin install agentbox@agentbox-skills` against the image's OMP.

```toml
[[plugin]]
id = "agentbox@agentbox-skills"
marketplace = "agentbox-skills"
source = "TimothyStephens/AgentBox-Skills"
ref = "<this repo's commit>"
```

**Pi** (`agentbox-profile-pi/plugins.toml`) — Pi has no marketplaces, so a
git checkout. With no `package.json` the repository is a package of
conventional directories, and Pi loads its root `skills/`; agentbox clones it
to `~/.pi/packages/git/agentbox-skills` and lists that path in the session's
`settings.json` `packages`. Nothing runs (no `npm install` without a
`package.json`).

```toml
[[repo]]
name = "agentbox-skills"
url = "https://github.com/TimothyStephens/AgentBox-Skills.git"
ref = "<this repo's commit>"
extension_dir = "."
```

## Invoking a skill

| Agent | Explicit invocation | Notes |
| --- | --- | --- |
| Claude Code | `/agentbox:<skill>`, e.g. `/agentbox:learn-repo` | plugin skills are namespaced by the plugin name |
| OMP | `/skill:<skill>`, e.g. `/skill:learn-repo` | on a name clash with another skill, the plugin copy is `/skill:agentbox/<skill>` |
| Pi | `/skill:<skill>`, e.g. `/skill:learn-repo` | on a name clash, the first skill found wins and Pi warns |

Skills without `disable-model-invocation: true` are also listed to the model,
which loads them when their description matches the task.

**Only with approvals off.** A session with approvals on (`lockdown`, or any
preset that turns approvals on) loads no plugins, and neither does one started
with `--no-profile` or `profile = "off"`; Pi refuses to start with approvals
on at all. In those sessions none of these skills is there: `/agentbox:<skill>`
and `/skill:<skill>` find nothing. Run them in a session with approvals off.

The profiles' own `skills/` no longer hold copies of the shared skills: they
were removed in the same change that added the `plugins.toml` entries
(2026-11-19; in `agentbox-profile-omp`, commit `4358181`). Only
agent-specific skills live there now (see below).

## Updating

1. Change skills here; run `bash tests/run.sh` (it runs `tools/check.py` and
   `tests/test_scripts.py`);
   commit and push.
2. `ab profile install <agent> --resolve` (for each of `claude`, `omp`, `pi`)
   prints each entry's pin beside this repository's current HEAD. Or
   `git ls-remote https://github.com/TimothyStephens/AgentBox-Skills.git main`.
3. Bump `ref` to that sha in all three profile repos' `plugins.toml`, commit,
   and deploy each profile as usual (`./build.sh deploy`).
4. `ab profile install claude`, `ab profile install omp`, `ab profile install pi`.
   A running session keeps the tree it started with; the next session gets the
   new one.

`.claude-plugin/plugin.json`'s `version` is informational: Claude Code reads a
directory marketplace in place, and `ab profile install` rebuilds OMP's and
Pi's trees from scratch, so the pinned sha — not the version — decides what
loads.

## Vendoring policy

- A vendored skill is a copy of the upstream skill directory at a pinned
  commit, with upstream's licence file in the directory. An upstream bug that
  bites under agentbox is patched in place, and every edit is listed under the
  skill's local changes in THIRD_PARTY.md (what, why, worth sending upstream).
- Every vendored skill has a `## skills/<name>` section in THIRD_PARTY.md:
  source URL, path, 40-character commit, licence and file, date, local
  changes, its `disable-model-invocation` setting, and what matters for use
  under agentbox. `tools/check.py` enforces the licence file and the sha,
  for `show-me` and `ub-mode` too.
- Downloaded content is untrusted: read it, never run its scripts to vendor or
  check it. The one exception is a script we patch in place: once read in
  full, it is run in a scratch directory to reproduce the bug, and
  `tests/test_scripts.py` keeps the fix tested.
- A skill name must not collide with another skill here or in the profiles; a
  vendored file name that would collide is a reason to stop, not to rename.
- ShareAlike: the Trail of Bits skills are CC-BY-SA-4.0; a modified copy must
  carry the same licence and attribution.

## Agent-specific skills

A skill only one agent can use lives in that agent's profile repo (`agentbox-profile-<agent>/skills/`),
not here. `skill-creator` is one: its test-and-tune scripts call `claude -p`, so it moved to
`agentbox-profile-claude` on 2026-11-19.
