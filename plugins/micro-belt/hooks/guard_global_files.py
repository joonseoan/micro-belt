"""PreToolUse hook: global Claude Code files hold no project content.

An Edit, Write or MultiEdit of a global file (~/.claude/CLAUDE.md, rules/, skills/, hooks/, settings.json) whose new
text contains the current project's folder name or full path is sent to the permission prompt ("ask"), so project
content does not slip into files that every project loads.
Not covered: Bash commands that write those files, and project facts that name neither the folder nor the path.
"""
import json
import os
import re
import sys
from pathlib import Path

TOOLS = {"Edit", "Write", "MultiEdit"}
# Folder names this short or common are too likely to appear as ordinary words; only the full path is checked then.
MIN_NAME_LENGTH = 4


def new_text(tool, tool_input):
    if tool == "Write":
        return tool_input.get("content") or ""
    if tool == "Edit":
        return tool_input.get("new_string") or ""
    return "\n".join(e.get("new_string") or "" for e in tool_input.get("edits") or [])


def is_global_file(path, claude_home):
    if path == claude_home / "CLAUDE.md" or path == claude_home / "settings.json":
        return True
    return any(folder in path.parents for folder in (claude_home / "rules", claude_home / "skills", claude_home / "hooks"))


def main():
    data = json.load(sys.stdin)
    tool = data.get("tool_name")
    tool_input = data.get("tool_input") or {}
    if tool not in TOOLS or not tool_input.get("file_path"):
        return 0
    home = Path.home().resolve()
    claude_home = home / ".claude"
    path = Path(os.path.expanduser(tool_input["file_path"])).resolve()
    if not is_global_file(path, claude_home):
        return 0
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or home).resolve()
    # A session started in the home folder (or above it) has no project to keep out.
    if project == home or project in home.parents:
        return 0
    text = new_text(tool, tool_input)
    found = []
    if str(project) in text:
        found.append(str(project))
    name = project.name
    if len(name) >= MIN_NAME_LENGTH and re.search(re.escape(name), text, re.IGNORECASE):
        found.append(name)
    if not found:
        return 0
    reason = (f"GLOBAL FILE {path}: the new text contains the current project's {' and '.join(found)}. Global files hold "
              "only rules common to every project; put project content in "
              "the project's CLAUDE.md, .claude/ files or memory folder.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                             "permissionDecisionReason": reason}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
