#!/usr/bin/env bash
# PreToolUse hook on Bash: block a redirect whose target is "--".
# A mistake seen in real sessions:
# `printf ... >> -- <path>` creates a stray file named "--" instead of appending to <path>.
input=$(cat)
command=$(jq -r '.tool_input.command // empty' <<<"$input")
[ -n "$command" ] || exit 0

# Split the command into shell words, so text inside quotes stays one word and is not mistaken
# for a redirect. Exit 0 = a redirect operator is followed by the word "--"; exit 1 = no such
# redirect, or the command cannot be split (unbalanced quotes), in which case it is let through.
uv run --no-project --quiet python - "$command" <<'PY' || exit 0
import shlex
import sys

try:
    lexer = shlex.shlex(sys.argv[1], posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    words = list(lexer)
except ValueError:
    sys.exit(1)


def is_redirect(word):
    return ">" in word and set(word) <= set("<>&|")


sys.exit(0 if any(is_redirect(a) and b == "--" for a, b in zip(words, words[1:])) else 1)
PY

jq -n '{hookSpecificOutput: {
  hookEventName: "PreToolUse",
  permissionDecision: "deny",
  permissionDecisionReason: "Blocked: this redirect writes to a file named \"--\". Put the target path directly after > or >>, without --."
}}'
