"""Unit tests for the PreToolUse hook guard_global_files.py (no project content in global Claude Code files).

Usage: uv run --no-project python test_guard_global_files.py <path of guard_global_files.py>
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HOOK = sys.argv[1]
results = []


def decision(home, project, tool, tool_input):
    """Run the hook once with a fake home and project and return its decision ("ask") or None."""
    payload = {"session_id": "S1", "hook_event_name": "PreToolUse", "cwd": str(project), "tool_name": tool, "tool_input": tool_input}
    env = dict(os.environ, HOME=str(home), CLAUDE_PROJECT_DIR=str(project))
    r = subprocess.run([sys.executable, "-I", HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env)
    if r.returncode != 0:
        return f"exit {r.returncode}: {r.stderr.strip()[:80]}"
    return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout.strip() else None


def case(name, tool, input_fn, expect, project_name="acme-app", project_at_home=False):
    with tempfile.TemporaryDirectory() as d:
        home = Path(d).resolve() / "home"
        project = home if project_at_home else home / "work" / project_name
        (home / ".claude").mkdir(parents=True)
        project.mkdir(parents=True, exist_ok=True)
        got = decision(home, project, tool, input_fn(home, project))
        ok = got == expect
        results.append(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: decision={got} expected={expect}")


case("G1 Write global CLAUDE.md with the project name -> ask", "Write",
     lambda h, p: {"file_path": str(h / ".claude/CLAUDE.md"), "content": "- In acme-app, run make test first."}, "ask")
case("G2 Write a global rule with the project path -> ask", "Write",
     lambda h, p: {"file_path": str(h / ".claude/rules/x.md"), "content": f"- Read {p}/docs first."}, "ask")
case("G3 Edit a global rule with neutral text", "Edit",
     lambda h, p: {"file_path": str(h / ".claude/rules/x.md"), "old_string": "a", "new_string": "- Run the project's tests."}, None)
case("G4 project name in other letter case -> ask", "Edit",
     lambda h, p: {"file_path": str(h / ".claude/rules/x.md"), "old_string": "a", "new_string": "Notes for ACME-APP."}, "ask")
case("G5 Write a file inside the project with its name", "Write",
     lambda h, p: {"file_path": str(p / "CLAUDE.md"), "content": "acme-app rules"}, None)
case("G6 Write the project's memory folder with its name", "Write",
     lambda h, p: {"file_path": str(h / ".claude/projects/-x/memory/a.md"), "content": "acme-app note"}, None)
case("G7 MultiEdit a global hook, name in the second edit -> ask", "MultiEdit",
     lambda h, p: {"file_path": str(h / ".claude/hooks/x.py"), "edits": [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": "# acme-app only"}]}, "ask")
case("G8 Edit global settings.json with the project path -> ask", "Edit",
     lambda h, p: {"file_path": str(h / ".claude/settings.json"), "old_string": "a", "new_string": f"\"{p}\""}, "ask")
case("G9 session started in the home folder (no project)", "Write",
     lambda h, p: {"file_path": str(h / ".claude/CLAUDE.md"), "content": f"- Paths under {h} are fine."}, None, project_at_home=True)
case("G10 short project folder name is not matched as a word", "Write",
     lambda h, p: {"file_path": str(h / ".claude/CLAUDE.md"), "content": "- Build the app."}, None, project_name="app")
case("G11 short project folder name: its full path still asks", "Write",
     lambda h, p: {"file_path": str(h / ".claude/CLAUDE.md"), "content": f"- Read {p}/README.md."}, "ask", project_name="app")
case("G12 Write a global skill with the project name -> ask", "Write",
     lambda h, p: {"file_path": str(h / ".claude/skills/demo/SKILL.md"), "content": "Use for acme-app."}, "ask")
case("G13 another tool is ignored", "Read", lambda h, p: {"file_path": str(h / ".claude/CLAUDE.md")}, None)
case("G14 global file outside the guarded set (keybindings) is ignored", "Write",
     lambda h, p: {"file_path": str(h / ".claude/keybindings.json"), "content": "acme-app"}, None)

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
