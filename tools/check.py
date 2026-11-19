#!/usr/bin/env python3
"""Offline consistency check for the agentbox shared skills repository.

Reads nothing but this repository: no network, no `ab`, no agent. Every problem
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
  not name itself as plugins.toml declares (installer._CLAUDE_CHECK).
* Every skill that is not one of OUR_SKILLS is vendored: it carries the
  upstream licence file and a `## skills/<dir>` section in THIRD_PARTY.md with
  a 40-character commit sha. Our own skills need neither (some have one, which
  is fine).
* Nothing at the repository root would be auto-loaded as something other than
  skills: Claude Code and OMP load a plugin root's agents/, commands/, hooks/
  and .mcp.json; Pi loads a package root's extensions/, prompts/, themes/ and a
  package.json's `pi` manifest; OMP treats a root plugin.json as an Agent
  Plugins package with a stricter, closed frontmatter schema.

Frontmatter is parsed by the small parser below rather than PyYAML, so the
check needs no dependencies. It accepts the subset these skills use: top-level
`key: value`, quoted scalars, and `>` / `|` block scalars.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MARKETPLACE = "agentbox-skills"
PLUGIN = "agentbox"

# Skills written for agentbox (or carried over from the profiles), not vendored
# from a third party. REQUIRED must exist; PLANNED may be absent until added.
REQUIRED_OWN = {"learn-repo", "show-me", "ub-mode", "review-drift", "mags-manifest-design"}
PLANNED_OWN = {"full-review", "handoff", "characterization-tests"}
OUR_SKILLS = REQUIRED_OWN | PLANNED_OWN

LICENSE_NAMES = ("LICENSE", "LICENSE.txt", "LICENSE.md")
DESCRIPTION_MAX = 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
NAME_MAX = 64
SHA_RE = re.compile(r"\b[0-9a-f]{40}\b")

# Root entries that one of the three agents would load as something other than
# skills. See the module docstring.
FORBIDDEN_ROOT = ("agents", "commands", "hooks", ".mcp.json", "extensions", "prompts",
                  "themes", "package.json", "plugin.json", ".omp-plugin")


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
        elif len(rest) >= 2 and rest[0] == rest[-1] and rest[0] in "\"'":
            out[key] = rest[1:-1]
        else:
            out[key] = rest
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
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        problems.append(f"{path}: missing")
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        problems.append(f"{path}: not valid JSON ({e})")
    return None


def check_catalog(repo: Path, problems: list[str]) -> None:
    mp = repo / ".claude-plugin" / "marketplace.json"
    doc = load_json(mp, problems)
    if isinstance(doc, dict):
        if doc.get("name") != MARKETPLACE:
            problems.append(f"{mp}: name is {doc.get('name')!r}, expected {MARKETPLACE!r}")
        owner = doc.get("owner")
        if not isinstance(owner, dict) or not owner.get("name"):
            problems.append(f"{mp}: owner.name is required")
        plugins = [p for p in doc.get("plugins") or [] if isinstance(p, dict)]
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
    elif doc is not None:
        problems.append(f"{pj}: not a JSON object")


def check_skill(skill_dir: Path, problems: list[str]) -> None:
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


def check(repo: Path) -> list[str]:
    problems: list[str] = []
    for entry in FORBIDDEN_ROOT:
        if (repo / entry).exists():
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
    for missing in sorted(REQUIRED_OWN - names):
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
    repo = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = check(repo)
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
