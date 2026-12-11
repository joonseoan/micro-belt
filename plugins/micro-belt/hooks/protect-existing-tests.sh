#!/usr/bin/env bash
# PreToolUse hook: ask the user before Claude changes an existing test file.
# New test files pass, so writing tests first stays possible.
input=$(cat)
path=$(jq -r '.tool_input.file_path // .tool_input.notebook_path // empty' <<<"$input")
[ -n "$path" ] && [ -e "$path" ] || exit 0

is_test=""
case "$path" in
  */tests/*|*/__tests__/*|*/e2e/*) is_test=1 ;;
esac
case "$(basename "$path")" in
  *.test.*|*.spec.*|test_*.py|*_test.py) is_test=1 ;;
esac
[ -n "$is_test" ] || exit 0

jq -n --arg p "$path" '{hookSpecificOutput: {
  hookEventName: "PreToolUse",
  permissionDecision: "ask",
  permissionDecisionReason: ("Existing test file: " + $p + ". Approve only if changing this test is intended.")
}}'
