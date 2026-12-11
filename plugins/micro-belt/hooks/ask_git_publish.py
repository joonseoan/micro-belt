"""PreToolUse hook on Bash: ask the user before any git command that commits, pushes or rebases, in whatever form.

Rule: commit only after the user says to commit in this conversation; push and rebase are the user's (the sample
rules file `samples/rules/git.md` of this repository). The permission rules Bash(git commit *) and Bash(git push *) match the command as written, so forms such
as `git -C <path> commit` pass them (permissions docs, "Bash rule limits"; tested 2026-11-16: both ran without a prompt
in auto mode). This hook reads every simple command, skips git's global options, resolves git aliases (from `-c
alias.<name>=...` in the command and from `git config`) and checks the subcommand.
Not covered: programs other than git that run git themselves (for example a build script).
"""
import json
import os
import re
import shlex
import subprocess
import sys

# Subcommands that commit, push or rebase; merge, pull, cherry-pick, revert, am and commit-tree also create commits.
GUARDED = {"commit", "push", "rebase", "merge", "pull", "cherry-pick", "revert", "am", "commit-tree"}
# Global options of git that take their value as the next word (git --help, OPTIONS).
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env"}
WRAPPERS = {"env", "command", "builtin", "exec", "nohup", "time", "sudo"}
SHELLS = {"bash", "sh", "zsh", "dash"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Used only when the command cannot be split into words (for example unbalanced quotes).
FALLBACK = re.compile(r"\bgit\b[^;&|\n]*\b(" + "|".join(sorted(GUARDED, key=len, reverse=True)) + r")\b")
MAX_DEPTH = 3


def simple_commands(command):
    """Split a command line into lists of words, one list per simple command."""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    current, result = [], []
    for token in lexer:
        if token and set(token) <= set(";&|()"):
            result.append(current)
            current = []
        else:
            current.append(token)
    result.append(current)
    return [words for words in result if words]


def git_call(words):
    """Return (subcommand, global options) of one simple command, or None when it does not run git."""
    words = list(words)
    while words and (ASSIGNMENT.match(words[0]) or words[0] in WRAPPERS
                     or (words[0].startswith("-") and words[0] != "-c")):
        words.pop(0)
    if not words or os.path.basename(words[0]) != "git":
        return None
    i, options = 1, []
    while i < len(words) and words[i].startswith("-"):
        step = 2 if words[i] in GIT_OPTIONS_WITH_VALUE else 1
        options += words[i:i + step]
        i += step
    return (words[i] if i < len(words) else None), options


def alias_value(sub, options, cwd):
    """Return what the git alias `sub` expands to, or None. Git ignores aliases named like its own commands."""
    for key, value in zip(options, options[1:]):
        if key == "-c" and value.startswith(f"alias.{sub}="):
            return value.split("=", 1)[1]
    try:
        run = subprocess.run(["git", *options, "config", "--get", f"alias.{sub}"], cwd=cwd or None,
                             capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return run.stdout.strip() or None


def guarded(command, cwd, depth=0):
    """Return the first guarded git subcommand the command runs, looking inside `bash -c '...'` and aliases too."""
    try:
        commands = simple_commands(command)
    except ValueError:
        match = FALLBACK.search(command)
        return match.group(1) if match else None
    for words in commands:
        call = git_call(words)
        if call and call[0]:
            sub, options = call
            if sub in GUARDED:
                return sub
            value = alias_value(sub, options, cwd) if depth < MAX_DEPTH else None
            if value:
                inner = guarded(value[1:], cwd, depth + 1) if value.startswith("!") else (
                    value.split()[0] if value.split()[0] in GUARDED else None)
                if inner:
                    return f"{inner} (through the alias `{sub}`)"
        elif depth < MAX_DEPTH and os.path.basename(words[0]) in SHELLS and "-c" in words[1:-1]:
            inner = guarded(words[words.index("-c") + 1], cwd, depth + 1)
            if inner:
                return inner
    return None


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command") or ""
    sub = guarded(command, data.get("cwd")) if command else None
    if sub:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"This command runs `git {sub}`. Commits, pushes and rebases need the user's "
                                        "go-ahead in this conversation."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
