#!/usr/bin/env bash
#
# Tests for tools/check.py.
#
#   bash tests/run.sh
#
# First the repository itself must pass. Then each case copies the repository
# (without .git) to a temp directory, applies one mutation, and asserts that the
# check fails with a specific message -- or, for the cases marked "pass", that
# it still passes. Nothing here executes anything from skills/.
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
	(cd "$REPO_DIR" && tar --exclude=.git -cf - .) | (cd "$fx" && tar -xf -)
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

fx="$(fixture)"; rm -rf "$fx/skills/full-review" "$fx/skills/handoff" "$fx/skills/characterization-tests"
expect_pass "skill: planned own skills may be absent (pass)" "$fx"

fx="$(fixture)"; mkdir "$fx/skills/handoff"; printf -- '---\nname: handoff\ndescription: Hand off.\n---\n' >"$fx/skills/handoff/SKILL.md"
expect_pass "skill: an own skill needs no LICENSE or THIRD_PARTY section (pass)" "$fx"

# --- vendored skills --------------------------------------------------------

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

# --- repository root --------------------------------------------------------

for entry in agents prompts extensions; do
	fx="$(fixture)"; mkdir "$fx/$entry"
	expect_fail "root: $entry/ would be auto-loaded" "$fx" "$entry: would be loaded by an agent"
done
fx="$(fixture)"; printf '{}' >"$fx/package.json"
expect_fail "root: package.json would be read by Pi" "$fx" "package.json: would be loaded by an agent"

printf '\n%d passed, %d failed\n' "$PASSED" "$FAILED"
[ "$FAILED" -eq 0 ]
