"""Unit tests for the plugin's files: the manifests, the hook registrations and the programs they name fit together.

Usage: uv run --no-project python tests/test_plugin_files.py <path of the plugin folder>
"""
import json
import os
import re
import sys
from pathlib import Path

PLUGIN = Path(sys.argv[1]).resolve()
results = []


def check(name, ok):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}")


manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
market = json.loads((PLUGIN.parent.parent / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
hooks = json.loads((PLUGIN / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
handlers = [h for groups in hooks.values() for group in groups for h in group["hooks"]]
scripts = [re.search(r'"\$\{CLAUDE_PLUGIN_ROOT\}/([^"]+)"', h["command"]) for h in handlers]

check("F1 every hook command names one program under the plugin root, in double quotes", all(scripts))
paths = [PLUGIN / m.group(1) for m in scripts if m]
check("F2 every named program exists", all(p.is_file() for p in paths))
check("F3 a program that is run directly (not through uv) is executable",
      all(os.access(p, os.X_OK) for h, p in zip(handlers, paths) if h["command"].startswith('"')))
check("F4 every program in hooks/ is registered", {p.name for p in paths} == {p.name for p in (PLUGIN / "hooks").iterdir() if p.suffix in (".py", ".sh")})
entry = [p for p in market["plugins"] if p["name"] == manifest["name"]]
check("F5 the marketplace lists the plugin under its manifest name, at this folder",
      len(entry) == 1 and (PLUGIN.parent.parent / entry[0]["source"]).resolve() == PLUGIN)
judge = (PLUGIN / "hooks/stop_judge.py").read_text(encoding="utf-8")
option = manifest["userConfig"]["stop_judge"]
check("F6 the judge is off by default and reads the option under the name Claude Code exports",
      option["type"] == "boolean" and option["default"] is False and 'SWITCH = "CLAUDE_PLUGIN_OPTION_STOP_JUDGE"' in judge)
check("F7 every skill folder holds a SKILL.md with a name and a description",
      all(re.search(r"^name: .+$", (d / "SKILL.md").read_text(encoding="utf-8"), re.M) and re.search(r"^description: .+$", (d / "SKILL.md").read_text(encoding="utf-8"), re.M)
          for d in (PLUGIN / "skills").iterdir()))
check("F8 no file of the plugin holds a home folder path", not [p for p in PLUGIN.rglob("*") if p.is_file() and p.suffix != ".pyc" and re.search(r"/home/[a-z]|/Users/[A-Za-z]", p.read_text(encoding="utf-8", errors="replace"))])
skills = {d.name for d in (PLUGIN / "skills").iterdir()}
skill_text = {p: p.read_text(encoding="utf-8") for p in (PLUGIN / "skills").rglob("*.md")}
check("F9 a skill's name line is its folder name",
      all(re.search(rf"^name: {re.escape(d)}$", (PLUGIN / "skills" / d / "SKILL.md").read_text(encoding="utf-8"), re.M) for d in skills))
named = {(p.relative_to(PLUGIN).as_posix(), name) for p, t in skill_text.items() for name in re.findall(r"`([a-z0-9-]+)` skill", t)}
check("F10 a skill that tells Claude to use another skill names one that this plugin holds, and no skill file points into ~/.claude",
      all(name in skills for _, name in named) and not [p for p, t in skill_text.items() if "~/.claude" in t])

print(f"{sum(results)}/{len(results)} passed")
