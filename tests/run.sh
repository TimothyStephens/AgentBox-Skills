#!/usr/bin/env bash
#
# Tests for tools/check.py.
#
#   bash tests/run.sh
#
# First the repository itself must pass. Then each case copies the repository
# (its tracked and unignored files, without .git) to a temp directory, applies
# one mutation, and asserts that the check fails with a specific message -- or,
# for the cases marked "pass", that it still passes. Last, tests/test_scripts.py
# runs the patched skill scripts in temp directories (see its docstring).
#
# Exits 0 only if every case passes.
#
set -uo pipefail

TESTS_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname -- "$TESTS_DIR")"
CHECK="$REPO_DIR/tools/check.py"

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

PASSED=0
FAILED=0

pass() { PASSED=$((PASSED + 1)); printf 'ok    %s\n' "$1"; }
fail() { FAILED=$((FAILED + 1)); printf 'FAIL  %s\n' "$1"; printf '%s\n' "$2" | sed 's/^/        /'; }

fixture() {
	# Called as fx="$(fixture)", i.e. in a subshell, so a counter would not survive: mktemp names it.
	local fx
	fx="$(mktemp -d "$WORK/fx.XXXXXX")"
	# Ignored files (.dev/, __pycache__/) never reach a session, so they stay out of the fixture too.
	(cd "$REPO_DIR" && git ls-files -z --cached --others --exclude-standard \
		| python3 -I -c 'import os, sys; sys.stdout.write("".join(p + "\0" for p in sys.stdin.read().split("\0") if p and os.path.lexists(p)))' \
		| tar --null -T - -cf -) | (cd "$fx" && tar -xf -)
	printf '%s' "$fx"
}

run_check() { python3 -I "$CHECK" "$1" 2>&1; }

expect_pass() {
	local label="$1" fx="$2" out
	if out="$(run_check "$fx")"; then pass "$label"; else fail "$label" "$out"; fi
}

expect_fail() {
	local label="$1" fx="$2" needle="$3" out
	if out="$(run_check "$fx")"; then
		fail "$label" "check passed; expected a failure containing: $needle"
	elif grep -Fq -- "$needle" <<<"$out"; then
		pass "$label"
	else
		fail "$label" "expected '$needle' in:"$'\n'"$out"
	fi
}

set_desc() { # file, new description (single line)
	python3 -I - "$1" "$2" <<'EOF'
import re, sys
p, d = sys.argv[1], sys.argv[2]
t = open(p, encoding="utf-8").read()
head, sep, rest = t[4:].partition("\n---")
lines, out, skip = head.split("\n"), [], False
for l in lines:
    if skip and (l.startswith((" ", "\t")) or not l.strip()):
        continue
    skip = False
    if l.startswith("description:"):
        out.append("description: " + d); skip = True
    else:
        out.append(l)
open(p, "w", encoding="utf-8").write("---\n" + "\n".join(out) + sep + rest)
EOF
}

# --- the repository itself --------------------------------------------------

if out="$(run_check "$REPO_DIR")"; then pass "repo: passes as committed"; else fail "repo: passes as committed" "$out"; fi

# --- skills -----------------------------------------------------------------

fx="$(fixture)"; sed -i 's/^name: systematic-debugging$/name: debugging/' "$fx/skills/systematic-debugging/SKILL.md"
expect_fail "skill: name differs from directory" "$fx" "name is 'debugging', expected the directory name 'systematic-debugging'"

fx="$(fixture)"; set_desc "$fx/skills/learn-repo/SKILL.md" "$(printf 'x%.0s' $(seq 1 1025))"
expect_fail "skill: description over 1024 characters" "$fx" "description is 1025 characters"

fx="$(fixture)"; set_desc "$fx/skills/learn-repo/SKILL.md" "$(printf 'x%.0s' $(seq 1 1024))"
expect_pass "skill: description of exactly 1024 characters (pass)" "$fx"

fx="$(fixture)"; set_desc "$fx/skills/ub-mode/SKILL.md" '""'
expect_fail "skill: empty description" "$fx" "description is missing or empty"

fx="$(fixture)"; printf 'no frontmatter\n' >"$fx/skills/show-me/SKILL.md"
expect_fail "skill: no frontmatter" "$fx" "no frontmatter"

fx="$(fixture)"; mkdir "$fx/skills/empty-dir"
expect_fail "skill: directory without SKILL.md" "$fx" "empty-dir: no SKILL.md"

fx="$(fixture)"; rm -r "$fx/skills/review-drift"
expect_fail "skill: a required shared skill is missing" "$fx" "review-drift: missing"

fx="$(fixture)"; rm -r "$fx/skills/full-review"
expect_fail "skill: a new own skill is required too" "$fx" "full-review: missing"

fx="$(fixture)"; printf -- '---\nname: handoff\ndescription: Hand off.\n---\n' >"$fx/skills/handoff/SKILL.md"
expect_pass "skill: an own skill needs no LICENSE or THIRD_PARTY section (pass)" "$fx"

fx="$(fixture)"; python3 -I - "$fx/skills/learn-repo/SKILL.md" <<'EOF'
import sys
p = sys.argv[1]; t = open(p, encoding="utf-8").read()
head, sep, rest = t[4:].partition("\n---")
out, skip = [], False
for l in head.split("\n"):
    if skip and (l.startswith((" ", "\t")) or not l.strip()):
        continue
    skip = False
    if l.startswith("description:"):
        out += ["description: Short first line,", "  " + "y" * 1100]; skip = True
    else:
        out.append(l)
open(p, "w", encoding="utf-8").write("---\n" + "\n".join(out) + sep + rest)
EOF
expect_fail "skill: a plain description continued on indented lines counts in full" "$fx" "description is 1118 characters"

fx="$(fixture)"; printf -- '---\nname: show-me\ndescription: caf\xe9\n---\n' >"$fx/skills/show-me/SKILL.md"
expect_fail "skill: SKILL.md not UTF-8" "$fx" "show-me/SKILL.md: not UTF-8"

fx="$(fixture)"; mkdir "$fx/skills/Bad_Name"; printf -- '---\nname: Bad_Name\ndescription: Bad.\n---\n' >"$fx/skills/Bad_Name/SKILL.md"
expect_fail "skill: directory name not portable" "$fx" "Bad_Name: directory name is not a portable skill name"

fx="$(fixture)"; rm -r "$fx/skills"
expect_fail "skill: skills/ missing" "$fx" "skills: missing"

fx="$(fixture)"; printf 'x\n' >"$fx/skills/notes.txt"
expect_fail "skill: stray file in skills/" "$fx" "notes.txt: only skill directories belong in skills/"

# --- vendored skills --------------------------------------------------------

fx="$(fixture)"; rm "$fx/skills/show-me/LICENSE"
expect_fail "vendored: show-me is vendored, so it needs its LICENSE" "$fx" "show-me: vendored skill has no"

fx="$(fixture)"; python3 -I - "$fx/THIRD_PARTY.md" <<'EOF'
import sys
p = sys.argv[1]; t = open(p, encoding="utf-8").read()
head, sep, rest = t.partition("## skills/ub-mode\n")
body, nxt, tail = rest.partition("\n## ")
open(p, "w", encoding="utf-8").write(head + nxt.lstrip("\n") + tail)
EOF
expect_fail "vendored: ub-mode is vendored, so it needs a THIRD_PARTY.md section" "$fx" "no '## skills/ub-mode' section"

fx="$(fixture)"; rm "$fx/skills/systematic-debugging/LICENSE"
expect_fail "vendored: no LICENSE" "$fx" "systematic-debugging: vendored skill has no"

fx="$(fixture)"; mkdir "$fx/skills/new-thing"; printf -- '---\nname: new-thing\ndescription: New.\n---\n' >"$fx/skills/new-thing/SKILL.md"; cp "$fx/skills/ub-mode/LICENSE" "$fx/skills/new-thing/"
expect_fail "vendored: no THIRD_PARTY.md section" "$fx" "no '## skills/new-thing' section"

fx="$(fixture)"; python3 -I - "$fx/THIRD_PARTY.md" <<'EOF'
import re, sys
p = sys.argv[1]; t = open(p, encoding="utf-8").read()
head, sep, rest = t.partition("## skills/webapp-testing\n")
body, nxt, tail = rest.partition("\n## ")
body = re.sub(r"\b[0-9a-f]{40}\b", "main", body)
open(p, "w", encoding="utf-8").write(head + sep + body + nxt + tail)
EOF
expect_fail "vendored: THIRD_PARTY.md section without a sha" "$fx" "section skills/webapp-testing records no 40-character commit sha"

fx="$(fixture)"; printf '\n## skills/gone\n\nCommit 0123456789abcdef0123456789abcdef01234567\n' >>"$fx/THIRD_PARTY.md"
expect_fail "vendored: THIRD_PARTY.md section for a skill that is not here" "$fx" "section skills/gone names a skill"

# --- catalog ----------------------------------------------------------------

fx="$(fixture)"; sed -i 's/"name": "agentbox-skills"/"name": "other"/' "$fx/.claude-plugin/marketplace.json"
expect_fail "catalog: marketplace misnamed" "$fx" "name is 'other', expected 'agentbox-skills'"

fx="$(fixture)"; sed -i 's/"name": "agentbox",/"name": "other",/' "$fx/.claude-plugin/marketplace.json"
expect_fail "catalog: plugin not listed" "$fx" "no plugin named 'agentbox'"

fx="$(fixture)"; sed -i 's/"name": "agentbox",/"name": "other",/' "$fx/.claude-plugin/plugin.json"
expect_fail "catalog: plugin.json misnamed" "$fx" "plugin.json: name is 'other'"

fx="$(fixture)"; printf '{' >"$fx/.claude-plugin/plugin.json"
expect_fail "catalog: plugin.json not JSON" "$fx" "plugin.json: not valid JSON"

fx="$(fixture)"; rm "$fx/.claude-plugin/marketplace.json"
expect_fail "catalog: marketplace.json missing" "$fx" "marketplace.json: missing"

fx="$(fixture)"; python3 -I - "$fx/.claude-plugin/marketplace.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); del d["owner"]; json.dump(d, open(p, "w"))
EOF
expect_fail "catalog: owner.name missing" "$fx" "owner.name is required"

fx="$(fixture)"; sed -i 's|"source": "./"|"source": "./skills"|' "$fx/.claude-plugin/marketplace.json"
expect_fail "catalog: plugin source is not ./" "$fx" "source is './skills', expected './'"

fx="$(fixture)"; printf '[]' >"$fx/.claude-plugin/marketplace.json"
expect_fail "catalog: marketplace.json not an object" "$fx" "marketplace.json: not a JSON object"

fx="$(fixture)"; printf '[]' >"$fx/.claude-plugin/plugin.json"
expect_fail "catalog: plugin.json not an object" "$fx" "plugin.json: not a JSON object"

for key in hooks mcpServers lspServers monitors commands agents outputStyles strict; do
	fx="$(fixture)"; python3 -I - "$fx/.claude-plugin/plugin.json" "$key" <<'EOF'
import json, sys
p, k = sys.argv[1], sys.argv[2]; d = json.load(open(p)); d[k] = {}; json.dump(d, open(p, "w"))
EOF
	expect_fail "catalog: plugin.json declares $key" "$fx" "plugin.json: key '$key' would declare more than metadata"
	fx="$(fixture)"; python3 -I - "$fx/.claude-plugin/marketplace.json" "$key" <<'EOF'
import json, sys
p, k = sys.argv[1], sys.argv[2]; d = json.load(open(p)); d["plugins"][0][k] = {}; json.dump(d, open(p, "w"))
EOF
	expect_fail "catalog: marketplace entry declares $key" "$fx" "plugin 'agentbox' has key '$key'"
done

fx="$(fixture)"; python3 -I - "$fx/.claude-plugin/plugin.json" <<'EOF'
import json, sys
p = sys.argv[1]; d = json.load(open(p)); d["homepage"] = "https://example.org"; d["license"] = "MIT"; json.dump(d, open(p, "w"))
EOF
expect_pass "catalog: plugin.json with homepage and license is metadata (pass)" "$fx"

# --- repository root --------------------------------------------------------

for entry in agents commands hooks monitors bin workflows output-styles rules prompts extensions themes .omp-plugin; do
	fx="$(fixture)"; mkdir "$fx/$entry"
	expect_fail "root: $entry/ would be auto-loaded" "$fx" "$entry: would be loaded by an agent"
done
for entry in package.json plugin.json settings.json .mcp.json .lsp.json .dap.json .dap.yaml .dap.yml SKILL.md; do
	fx="$(fixture)"; printf '{}' >"$fx/$entry"
	expect_fail "root: $entry would be auto-loaded" "$fx" "$entry: would be loaded by an agent"
done
for f in tool.ts tool.js sub/tool.mjs; do
	fx="$(fixture)"; mkdir -p "$(dirname "$fx/tools/$f")"; printf 'export {}\n' >"$fx/tools/$f"
	expect_fail "root: tools/$f would be loaded by OMP as a custom tool" "$fx" "$f: OMP would load it as a custom tool"
done

# --- hygiene ----------------------------------------------------------------

fx="$(fixture)"; ln -s SKILL.md "$fx/skills/handoff/link.md"
expect_fail "hygiene: a symlink inside a skill" "$fx" "handoff/link.md: symlink"

fx="$(fixture)"; ln -s /etc/hostname "$fx/outside"
expect_fail "hygiene: a symlink out of the tree" "$fx" "outside: symlink"

fx="$(fixture)"; head -c 1048577 /dev/zero >"$fx/skills/handoff/big.bin"
expect_fail "hygiene: a file over 1 MB" "$fx" "big.bin: 1048577 bytes, more than 1048576"

fx="$(fixture)"; head -c 1048576 /dev/zero >"$fx/skills/handoff/big.bin"
expect_pass "hygiene: a file of exactly 1 MB (pass)" "$fx"

for name in .env .env.production prod.env .netrc .pgpass server.pem server.key cert.p12 cert.pfx store.jks id_rsa id_dsa id_ecdsa id_ed25519.pub id_ed25519_sk; do
	fx="$(fixture)"; : >"$fx/skills/handoff/$name"
	expect_fail "hygiene: secret-shaped name $name" "$fx" "handoff/$name: secret-shaped file name"
done

fx="$(fixture)"; mkdir "$fx/skills/handoff/secrets"
expect_fail "hygiene: a secrets/ directory" "$fx" "handoff/secrets: secret-shaped directory name"

fx="$(fixture)"; : >"$fx/skills/handoff/.env.example"; : >"$fx/skills/handoff/.env.dev"
expect_pass "hygiene: .env.example and .env.dev are not secrets (pass)" "$fx"

fx="$(fixture)"; : >"$fx/skills/handoff/id_generation.md"; : >"$fx/skills/handoff/id_map.json"
expect_pass "hygiene: a file merely starting with id_ is not a key (pass)" "$fx"

# A git repository: what git ignores never reaches a session, so it is not checked.
fx="$(fixture)"; git -C "$fx" init -q; mkdir -p "$fx/.dev/venv/bin"; ln -s /usr/bin/python3 "$fx/.dev/venv/bin/python"
head -c 1048577 /dev/zero >"$fx/.dev/big.bin"; : >"$fx/.dev/.env"
expect_pass "hygiene: symlinks, big files and secret names under an ignored .dev/ (pass)" "$fx"

fx="$(fixture)"; git -C "$fx" init -q; mkdir "$fx/scratch"; head -c 1048577 /dev/zero >"$fx/scratch/big.bin"
expect_fail "hygiene: an untracked, unignored file is still checked" "$fx" "scratch/big.bin: 1048577 bytes"

fx="$(fixture)"; mkdir -p "$fx/.dev"; head -c 1048577 /dev/zero >"$fx/.dev/big.bin"
expect_fail "hygiene: without git, ignored paths are checked too" "$fx" ".dev/big.bin: 1048577 bytes"

# --- skill scripts ----------------------------------------------------------

if out="$(python3 -I "$TESTS_DIR/test_scripts.py" 2>&1)"; then pass "scripts: tests/test_scripts.py"; else fail "scripts: tests/test_scripts.py" "$out"; fi

printf '\n%d passed, %d failed\n' "$PASSED" "$FAILED"
[ "$FAILED" -eq 0 ]
