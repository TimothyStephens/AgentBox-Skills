#!/usr/bin/env bash
# Bisection script to find which test creates unwanted files/state
# Usage: ./find-polluter.sh <file_or_dir_to_check> <test_pattern>
# Example: ./find-polluter.sh 'packages/core/.git' 'src/**/*.test.ts'

set -e

if [ $# -ne 2 ]; then
  echo "Usage: $0 <file_to_check> <test_pattern>"
  echo "Example: $0 'packages/core/.git' 'src/**/*.test.ts'"
  exit 1
fi

POLLUTION_CHECK="$1"
TEST_PATTERN="$2"

echo "🔍 Searching for test that creates: $POLLUTION_CHECK"
echo "Test pattern: $TEST_PATTERN"
echo ""

# Get list of test files (find . emits ./-prefixed paths, so accept the
# pattern written with or without a leading ./)
TEST_PATTERN="${TEST_PATTERN#./}"
# find -path can't match '**/' against zero directory levels, so a pattern
# like src/**/*.test.ts would skip src/top.test.ts; also try the pattern
# with '**/' collapsed to cover files directly under the base directory.
TEST_FILES=$(find . \( -path "./$TEST_PATTERN" -o -path "./${TEST_PATTERN//\*\*\//}" \) | sort -u)
if [ -z "$TEST_FILES" ]; then
  TOTAL=0
else
  TOTAL=$(printf '%s\n' "$TEST_FILES" | wc -l | tr -d ' ')
fi

echo "Found $TOTAL test files"
echo ""

if [ "$TOTAL" -eq 0 ]; then
  echo "❌ No test files match $TEST_PATTERN; nothing was checked."
  exit 2
fi

# Pollution that exists before any test runs makes every result meaningless.
if [ -e "$POLLUTION_CHECK" ]; then
  echo "❌ $POLLUTION_CHECK already exists before the first test, so no test can be shown to create it."
  echo "   Do not delete it to make this run: check what it is first (a repository's own .git is not"
  echo "   pollution). Remove it only if a test left it behind, or name a path that should not exist."
  exit 2
fi

# Each test's output goes to a log, so a broken `npm test` is visible.
LOG=$(mktemp "${TMPDIR:-/tmp}/find-polluter.XXXXXX")
trap 'rm -f "$LOG"' EXIT
COUNT=0
PASSED=0
FAILED=0
for TEST_FILE in $TEST_FILES; do
  COUNT=$((COUNT + 1))

  echo "[$COUNT/$TOTAL] Testing: $TEST_FILE"

  # Run the test
  if npm test "$TEST_FILE" > "$LOG" 2>&1; then
    PASSED=$((PASSED + 1))
  else
    FAILED=$((FAILED + 1))
    echo "   npm test exited non-zero; last lines:"
    tail -n 5 "$LOG" | sed 's/^/     /'
  fi

  # Check if pollution appeared
  if [ -e "$POLLUTION_CHECK" ]; then
    echo ""
    echo "🎯 FOUND POLLUTER!"
    echo "   Test: $TEST_FILE"
    echo "   Created: $POLLUTION_CHECK"
    echo ""
    echo "Pollution details:"
    ls -la "$POLLUTION_CHECK"
    echo ""
    echo "To investigate:"
    echo "  npm test $TEST_FILE    # Run just this test"
    echo "  cat $TEST_FILE         # Review test code"
    exit 1
  fi
done

echo ""
if [ "$PASSED" -eq 0 ]; then
  echo "❌ No test run succeeded ($FAILED of $TOTAL failed), so this proves nothing: fix \`npm test <file>\` first."
  exit 2
fi
if [ "$FAILED" -gt 0 ]; then
  echo "⚠️  No polluter found, but $FAILED of $TOTAL test files failed to run cleanly; those results are weak."
  exit 0
fi
echo "✅ No polluter found - all tests clean!"
exit 0
