"""Unit tests for the PreToolUse hook ask_git_publish.py (commit, push and rebase need the user's go-ahead).

Run: uv run --no-project python tests/test_ask_git_publish.py plugins/micro-belt/hooks/ask_git_publish.py
"""
import json
import subprocess
import sys
import tempfile

HOOK = sys.argv[1]
# A scratch repository with aliases, to check that the hook resolves `git <alias>` (removed when the tests end).
ALIAS_REPO = tempfile.TemporaryDirectory()
subprocess.run(["git", "init", "-q", ALIAS_REPO.name], check=True)
for name, value in (("ci", "commit"), ("pub", "!git push"), ("st", "status")):
    subprocess.run(["git", "-C", ALIAS_REPO.name, "config", f"alias.{name}", value], check=True)

ASK = [
    ("Q1 plain commit", "git commit -m x"),
    ("Q2 commit with -C", "git -C /some/repo commit -m x"),
    ("Q3 commit with -c option", "git -c user.name=a commit -m x"),
    ("Q4 commit with --git-dir and --work-tree", "git --git-dir=/x/.git --work-tree=/x commit -m y"),
    ("Q5 push with -C", "git -C /some/repo push origin main"),
    ("Q6 rebase with -C", "git -C /some/repo rebase main"),
    ("Q7 commit after cd", "cd /some/repo && git commit -am x"),
    ("Q8 push as the second command", "git status && git -C . push"),
    ("Q9 commit inside bash -c", "bash -c 'git -C /some/repo commit -m x'"),
    ("Q10 commit with a full program path", "/usr/bin/git commit -m x"),
    ("Q11 commit after a variable assignment", "FOO=1 git commit -m x"),
    ("Q12 commit after another global option", "git --no-pager -C /some/repo commit --amend"),
    ("Q13 commit on the next line", "git status\ngit commit -m x"),
    ("Q14 unbalanced quotes still asked", "git commit -m \"unbalanced"),
    ("Q15 alias defined inside the command", "git -c alias.x=commit x -m y"),
    ("Q16 alias from the repository config", f"git -C {ALIAS_REPO.name} ci -m x"),
    ("Q17 shell alias that pushes", f"git -C {ALIAS_REPO.name} pub"),
    # Other subcommands that create commits.
    ("Q18 merge", "git -C /some/repo merge feature"),
    ("Q19 pull", "git pull"),
    ("Q20 cherry-pick", "git cherry-pick abc123"),
    ("Q21 revert", "git revert HEAD"),
    ("Q22 am", "git am patch.mbox"),
    ("Q23 commit-tree", "git commit-tree HEAD^{tree} -m x"),
]
ALLOW = [
    ("N1 status", "git status"),
    ("N2 log with -C", "git -C /some/repo log --oneline"),
    ("N3 diff with -C", "git -C /some/repo diff --stat HEAD"),
    ("N4 the word commit as a log argument", "git log --grep commit"),
    ("N5 the words inside an echo", "echo \"git commit later\""),
    ("N6 a search for push", "grep -n \"push\" docs/a.md"),
    ("N7 show", "git show --stat HEAD"),
    ("N8 branch list", "git branch -a -v"),
    ("N9 add is not a commit", "git -C /some/repo add docs/a.md"),
    ("N10 other program", "ls"),
    ("N12 alias to a read-only command", f"git -C {ALIAS_REPO.name} st"),
]


def decision(tool_input):
    """Run the hook and return (exit code, permissionDecision or None, reason)."""
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": tool_input}
    run = subprocess.run([sys.executable, HOOK], input=json.dumps(payload), capture_output=True, text=True)
    out = run.stdout.strip()
    if not out:
        return run.returncode, None, ""
    spec = json.loads(out)["hookSpecificOutput"]
    return run.returncode, spec["permissionDecision"], spec.get("permissionDecisionReason", "")


def main():
    passed = 0
    cases = [(name, {"command": cmd}, "ask") for name, cmd in ASK] + [(name, {"command": cmd}, None) for name, cmd in ALLOW]
    cases.append(("N11 input without a command", {}, None))
    for name, tool_input, expected in cases:
        try:
            code, verdict, reason = decision(tool_input)
            ok = code == 0 and verdict == expected
        except Exception as error:  # a missing or broken hook counts as a failure
            code, verdict, reason, ok = "error", repr(error), "", False
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: exit={code} decision={verdict} expected={expected} {reason[:80]}")
    print(f"{passed}/{len(cases)} passed")
    sys.exit(0 if passed == len(cases) else 1)


if __name__ == "__main__":
    main()
