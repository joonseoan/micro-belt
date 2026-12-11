"""Unit tests for the PreToolUse hook block-bad-redirect.sh (a redirect whose target is "--").

Run: uv run --no-project python tests/test_block_bad_redirect.py plugins/micro-belt/hooks/block-bad-redirect.sh
"""
import json
import subprocess
import sys

HOOK = sys.argv[1]

DENY = [
    ("D1 append to --", "printf 'line' >> -- /tmp/x.md"),
    ("D2 write to --", "echo a > -- b"),
    ("D3 stderr to --", "cmd 2> -- err.log"),
    ("D4 both streams to --", "cmd &> -- all.log"),
    ("D5 clobber to --", "cmd >| -- f"),
    ("D6 no space before --", "printf x >>-- f"),
    ("D7 quoted --", 'echo a >> "--" f'),
    ("D8 inside a compound command", "cd /tmp && printf x >> -- f"),
]
ALLOW = [
    ("A1 normal append", "printf x >> /tmp/x.md"),
    ("A2 git path separator", "git diff 1746337 -- volunteer tests"),
    ("A3 git log separator", "git log --oneline -- docs"),
    ("A4 stderr merge then grep --", "cmd 2>&1 | grep -- pattern"),
    ("A5 ls separator", "ls -- dir"),
    ("A6 the text -- written to a file", "echo '--' > out.txt"),
    ("A7 file name that starts with --", "cmd > --file"),
    ("A8 plain command", "date"),
    # The redirect text only appears inside a quoted argument, so bash creates no file named "--".
    ("A10 redirect text inside double quotes", "claude -p \"Run this: printf 'x' >> -- out.txt\""),
    ("A11 redirect text inside single quotes", "echo 'use >> -- carefully' > notes.txt"),
]


def decision(command):
    """Run the hook with a Bash tool input and return (exit code, permissionDecision or None)."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
    run = subprocess.run([HOOK], input=json.dumps(payload), capture_output=True, text=True)
    out = run.stdout.strip()
    verdict = json.loads(out)["hookSpecificOutput"]["permissionDecision"] if out else None
    return run.returncode, verdict


def main():
    passed = 0
    cases = [(name, cmd, "deny") for name, cmd in DENY] + [(name, cmd, None) for name, cmd in ALLOW]
    for name, cmd, expected in cases:
        try:
            code, verdict = decision(cmd)
            ok = code == 0 and verdict == expected
        except Exception as error:  # a missing or broken hook counts as a failure
            code, verdict, ok = "error", repr(error), False
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: exit={code} decision={verdict} expected={expected}")
    # A tool input without a command (for example another tool) must pass silently.
    try:
        run = subprocess.run([HOOK], input=json.dumps({"tool_input": {}}), capture_output=True, text=True)
        code, out = run.returncode, run.stdout.strip()
        ok = code == 0 and not out
    except Exception as error:
        code, out, ok = "error", repr(error), False
    passed += ok
    print(f"[{'PASS' if ok else 'FAIL'}] A9 input without a command: exit={code} stdout={out!r}")
    total = len(cases) + 1
    print(f"{passed}/{total} passed")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
