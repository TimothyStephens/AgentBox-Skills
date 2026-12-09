#!/usr/bin/env python3
"""Offline consistency check for the agentbox shared skills repository.

Reads nothing but this repository: no network, no `ab`, no agent (it runs `git
ls-files` to learn what git ignores, when REPO_DIR is a git work tree). Every problem
is printed as `path: problem` on stdout, one per line. Exit status is 1 if there
is at least one problem, 0 otherwise.

    python3 tools/check.py [REPO_DIR]

What it enforces, and why:

* Every `skills/<dir>/` holds a `SKILL.md` whose frontmatter has `name` equal
  to `<dir>` and a non-empty `description` of at most 1024 characters. Pi and
  the Agent Skills spec cap the description at 1024; Claude Code and OMP name
  a skill by its frontmatter `name`, so a mismatch makes the directory lie.
  Names follow the Agent Skills rule (lowercase letters, digits, single
  hyphens, at most 64), which is the strictest of the three agents.
* `.claude-plugin/marketplace.json` names the marketplace `agentbox-skills` and
  lists the plugin `agentbox` with source `./`; `.claude-plugin/plugin.json`
  names the plugin `agentbox`. agentbox's installer refuses a catalog that does
  not name itself as plugins.toml declares (agentbox installer.catalog_check).
* Every skill that is not one of OUR_SKILLS is vendored: it carries the
  upstream licence file and a `## skills/<dir>` section in THIRD_PARTY.md with
  a 40-character commit sha. Our own skills need neither (some have one, which
  is fine). REQUIRED is what must exist; show-me and ub-mode are required but
  vendored (and locally changed), so they get the vendoring checks too.
* Nothing at the repository root would be auto-loaded as something other than
  skills. Claude Code and OMP load a plugin root's agents/, commands/, hooks/,
  monitors/ (background scripts, unsandboxed), bin/, workflows/,
  output-styles/, .mcp.json, .lsp.json, .dap.json/.yaml, settings.json and a
  root SKILL.md; OMP also loads rules/ and custom tools from tools/ (so tools/
  may hold no .ts/.js files: the checker itself is Python); Pi loads a package
  root's extensions/, prompts/, themes/ and a package.json's `pi` manifest; OMP
  treats a root plugin.json as an Agent Plugins package with a stricter, closed
  frontmatter schema. The same parts can be declared inline in
  .claude-plugin/plugin.json or in the marketplace entry (hooks, mcpServers,
  lspServers, monitors, ...), so both may carry metadata keys only
  (MANIFEST_KEYS).
* Hygiene, because the tree reaches every approvals-off session: no symlinks,
  no file over 1 MB, and no secret-shaped name (agentbox's mask patterns, a
  `secrets/` directory, SSH key files such as `id_rsa`). Paths git ignores
  (`.dev/`, `__pycache__/`) are skipped, since they are never committed; without
  git, or outside a work tree, everything is checked.

Frontmatter is parsed by the small parser below rather than PyYAML, so the
check needs no dependencies. It accepts the subset these skills use: top-level
`key: value`, quoted scalars, `>` / `|` block scalars, and plain or quoted
scalars continued on indented lines (joined with spaces, as YAML folds them).
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

MARKETPLACE = "agentbox-skills"
PLUGIN = "agentbox"

# The shared agentbox skills: every one must exist.
REQUIRED = {"learn-repo", "show-me", "ub-mode", "review-drift", "mags-manifest-design",
            "full-review", "handoff", "characterization-tests"}
# Not vendored, so exempt from the licence and THIRD_PARTY.md checks; show-me and ub-mode are vendored.
OUR_SKILLS = REQUIRED - {"show-me", "ub-mode"}

LICENSE_NAMES = ("LICENSE", "LICENSE.txt", "LICENSE.md")
DESCRIPTION_MAX = 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NAME_MAX = 64
SHA_RE = re.compile(r"\b[0-9a-f]{40}\b")

# Root entries an agent would load as more than skills (see the module docstring).
FORBIDDEN_ROOT = ("agents", "commands", "hooks", "monitors", "bin", "workflows", "output-styles",
                  "rules", ".mcp.json", ".lsp.json", ".dap.json", ".dap.yaml", ".dap.yml",
                  "settings.json", "SKILL.md", "extensions", "prompts", "themes", "package.json",
                  "plugin.json", ".omp-plugin")
# OMP loads custom tools from a plugin root's tools/: no script it would run may live there.
TOOL_SCRIPT_SUFFIXES = (".ts", ".js", ".mjs", ".cjs", ".mts", ".cts", ".tsx", ".jsx")
# Metadata only: any other key (hooks, mcpServers, monitors, ...) declares something loaded or run.
MANIFEST_KEYS = {"name", "version", "description", "author", "repository", "keywords",
                 "displayName", "homepage", "license"}
ENTRY_KEYS = MANIFEST_KEYS | {"source"}

# Keep in step with agentbox/agentbox/mounts.py MASK_FILES, MASK_EXEMPT and MASK_DIRS; SSH key names are added.
SECRET_FILES = (".env", ".env.*", "*.env", ".netrc", ".pgpass", "*.pem", "*.key", "*.p12",
                "*.pfx", "*.jks", "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*")
SECRET_EXEMPT = (".env.example", ".env.sample", ".env.template", ".env.dev")
SECRET_DIRS = ("secrets",)
FILE_MAX = 1024 * 1024


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Top-level keys of the leading `---` block, or None when there is none."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        return None
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].rstrip() == "---")
    except StopIteration:
        return None
    body = lines[1:end]
    out: dict[str, str] = {}
    i = 0
    while i < len(body):
        line = body[i]
        m = re.match(r"^([A-Za-z0-9_-]+):(.*)$", line)
        if not m:
            i += 1
            continue
        key, rest = m.group(1), m.group(2).strip()
        i += 1
        if rest[:1] in (">", "|"):
            block = []
            while i < len(body) and (body[i].startswith((" ", "\t")) or not body[i].strip()):
                block.append(body[i].strip())
                i += 1
            joiner = " " if rest[0] == ">" else "\n"
            out[key] = joiner.join(b for b in block if b).strip()
            continue
        # A plain or quoted scalar may continue on indented lines; YAML folds them with spaces.
        parts = [rest]
        while i < len(body) and (body[i].startswith((" ", "\t")) or not body[i].strip()):
            parts.append(body[i].strip())
            i += 1
        value = " ".join(p for p in parts if p).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        out[key] = value
    return out


def third_party_sections(path: Path) -> dict[str, str]:
    """`## skills/<name>` heading -> section text."""
    if not path.is_file():
        return {}
    sections: dict[str, str] = {}
    current = None
    for line in path.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^## skills/([^\s/]+)\s*$", line)
        if m:
            current = m.group(1)
            sections[current] = ""
        elif line.startswith("## "):
            current = None
        elif current is not None:
            sections[current] += line + "\n"
    return sections


def load_json(path: Path, problems: list[str]):
    """Parsed JSON at `path`, or None after appending a 'missing' or 'not valid JSON' problem."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{path}: missing")
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        problems.append(f"{path}: not valid JSON ({e})")
    return None


def check_catalog(repo: Path, problems: list[str]) -> None:
    """Append problems with .claude-plugin/marketplace.json and plugin.json (names, source, keys)."""
    mp = repo / ".claude-plugin" / "marketplace.json"
    doc = load_json(mp, problems)
    if isinstance(doc, dict):
        if doc.get("name") != MARKETPLACE:
            problems.append(f"{mp}: name is {doc.get('name')!r}, expected {MARKETPLACE!r}")
        owner = doc.get("owner")
        if not isinstance(owner, dict) or not owner.get("name"):
            problems.append(f"{mp}: owner.name is required")
        plugins = [p for p in doc.get("plugins") or [] if isinstance(p, dict)]
        for p in plugins:
            for k in sorted(set(p) - ENTRY_KEYS):
                problems.append(f"{mp}: plugin {p.get('name')!r} has key {k!r}; "
                                f"an entry may carry only {', '.join(sorted(ENTRY_KEYS))}")
        ours = [p for p in plugins if p.get("name") == PLUGIN]
        if not ours:
            problems.append(f"{mp}: no plugin named {PLUGIN!r}")
        elif ours[0].get("source") != "./":
            problems.append(f"{mp}: plugin {PLUGIN!r} source is {ours[0].get('source')!r}, expected './'")
    elif doc is not None:
        problems.append(f"{mp}: not a JSON object")
    pj = repo / ".claude-plugin" / "plugin.json"
    doc = load_json(pj, problems)
    if isinstance(doc, dict):
        if doc.get("name") != PLUGIN:
            problems.append(f"{pj}: name is {doc.get('name')!r}, expected {PLUGIN!r}")
        for k in sorted(set(doc) - MANIFEST_KEYS):
            problems.append(f"{pj}: key {k!r} would declare more than metadata; "
                            f"the manifest may carry only {', '.join(sorted(MANIFEST_KEYS))}")
    elif doc is not None:
        problems.append(f"{pj}: not a JSON object")


def check_skill(skill_dir: Path, problems: list[str]) -> None:
    """Append problems with one skill's SKILL.md: missing, not UTF-8, frontmatter name or description."""
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        problems.append(f"{skill_dir}: no SKILL.md")
        return
    try:
        text = md.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        problems.append(f"{md}: not UTF-8")
        return
    fm = parse_frontmatter(text)
    if fm is None:
        problems.append(f"{md}: no frontmatter (a leading --- block)")
        return
    name = fm.get("name", "")
    if name != skill_dir.name:
        problems.append(f"{md}: name is {name!r}, expected the directory name {skill_dir.name!r}")
    if not NAME_RE.match(skill_dir.name) or len(skill_dir.name) > NAME_MAX:
        problems.append(f"{skill_dir}: directory name is not a portable skill name "
                        f"(lowercase letters, digits, single hyphens, at most {NAME_MAX})")
    desc = fm.get("description", "")
    if not desc:
        problems.append(f"{md}: description is missing or empty")
    elif len(desc) > DESCRIPTION_MAX:
        problems.append(f"{md}: description is {len(desc)} characters, more than {DESCRIPTION_MAX}")


def secret_name(name: str) -> bool:
    """True if a file name matches SECRET_FILES and is not in SECRET_EXEMPT."""
    return name not in SECRET_EXEMPT and any(fnmatch.fnmatchcase(name, p) for p in SECRET_FILES)


def git_ignored(repo: Path) -> set[Path]:
    """Paths under `repo` that git ignores (a directory stands for all it holds).

    Empty when `repo` is not a git work tree or git cannot run, so the caller then checks everything.
    See docs/decisions.md, "check.py skips git-ignored paths; SSH key names only".
    """
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--others", "--ignored",
                              "--exclude-standard", "--directory"],
                             capture_output=True, timeout=60, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    return {repo / p.decode("utf-8", "surrogateescape").rstrip("/") for p in out.split(b"\0") if p}


def check_hygiene(repo: Path, problems: list[str]) -> None:
    """Symlinks, oversized files and secret-shaped names anywhere outside .git and git-ignored paths."""
    ignored = git_ignored(repo)
    stack = [repo]
    while stack:
        d = stack.pop()
        for p in sorted(d.iterdir()):
            if (d == repo and p.name == ".git") or p in ignored:
                continue
            if p.is_symlink():
                problems.append(f"{p}: symlink; the tree must hold plain files only")
            elif p.is_dir():
                if p.name in SECRET_DIRS:
                    problems.append(f"{p}: secret-shaped directory name; secrets never belong here")
                stack.append(p)
            else:
                if secret_name(p.name):
                    problems.append(f"{p}: secret-shaped file name; secrets never belong here")
                size = p.stat().st_size
                if size > FILE_MAX:
                    problems.append(f"{p}: {size} bytes, more than {FILE_MAX} (1 MB)")


def check(repo: Path) -> list[str]:
    """Every problem in the repository at `repo`, as `path: problem` strings; empty when it passes."""
    problems: list[str] = []
    check_hygiene(repo, problems)
    tools = repo / "tools"
    if tools.is_dir() and not tools.is_symlink():
        for p in sorted(tools.rglob("*")):
            if p.suffix in TOOL_SCRIPT_SUFFIXES:
                problems.append(f"{p}: OMP would load it as a custom tool; tools/ holds Python only")
    for entry in FORBIDDEN_ROOT:
        if (repo / entry).exists() or (repo / entry).is_symlink():
            problems.append(f"{repo / entry}: would be loaded by an agent as more than skills; "
                            "keep it out of the repository root")
    check_catalog(repo, problems)

    skills_root = repo / "skills"
    if not skills_root.is_dir():
        problems.append(f"{skills_root}: missing")
        return problems
    for stray in sorted(p for p in skills_root.iterdir() if not p.is_dir()):
        problems.append(f"{stray}: only skill directories belong in skills/")
    skills = sorted(p for p in skills_root.iterdir() if p.is_dir())
    names = {p.name for p in skills}
    for missing in sorted(REQUIRED - names):
        problems.append(f"{skills_root / missing}: missing (one of the shared agentbox skills)")

    tp_path = repo / "THIRD_PARTY.md"
    sections = third_party_sections(tp_path)
    for skill_dir in skills:
        check_skill(skill_dir, problems)
        if skill_dir.name in OUR_SKILLS:
            continue
        if not any((skill_dir / n).is_file() for n in LICENSE_NAMES):
            problems.append(f"{skill_dir}: vendored skill has no {' / '.join(LICENSE_NAMES)}")
        section = sections.get(skill_dir.name)
        if section is None:
            problems.append(f"{tp_path}: no '## skills/{skill_dir.name}' section for a vendored skill")
        elif not SHA_RE.search(section):
            problems.append(f"{tp_path}: section skills/{skill_dir.name} records no 40-character commit sha")
    for orphan in sorted(set(sections) - names):
        problems.append(f"{tp_path}: section skills/{orphan} names a skill that is not in skills/")
    return problems


def main(argv: list[str]) -> int:
    """Check argv[1] (default: this repository), print each problem, return 1 if any else 0."""
    repo = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = check(repo)
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
