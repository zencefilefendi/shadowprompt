#!/bin/sh
# Entrypoint for the SHADOWPROMPT Prompt Audit action.
# Args: <directory> <fail-on> <intelligence>
set -e

DIR="${1:-.}"
FAIL_ON="${2:-high}"
INTEL="${3:-false}"

TARGET="${GITHUB_WORKSPACE:-.}/${DIR}"
ARGS="$TARGET --fail-on $FAIL_ON --md /tmp/audit.md --json /tmp/audit.json"
if [ "$INTEL" = "true" ]; then
  ARGS="$ARGS --intelligence"
fi

echo "🛡️  SHADOWPROMPT Prompt Audit → $TARGET (fail-on: $FAIL_ON)"
exec python3 /action/scripts/prompt_audit.py $ARGS
