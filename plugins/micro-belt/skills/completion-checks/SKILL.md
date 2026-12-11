---
name: completion-checks
description: Set up, change or prove a project's completion checks file (.claude/done-checks.json), which the micro-belt completion gate reads. Use when a session note says the project has no completion checks, when the user asks to add or change a check, or when a stop was blocked by the completion gate and the checks list looks wrong.
---

# Completion checks

A project's `.claude/done-checks.json` lists the programs that decide whether work on its files is done. The plugin's hook `done_gate.py` reads it: when an agent changes a check's input files and stops without a passing run on those exact files, the stop is blocked once so the agent runs the check, then up to two more times while the agent's report does not show the check's state line (`<name>: FAILED`, `STALE` or `NEVER RUN`, as in the `RECEIPT` line); after that the user is told. A main agent is held in the same way for the files its own subagents left without a passing run. A subagent's or teammate's report message (`SendMessage`, `SubagentHandback`) that does not show that state line is refused before it is sent, and each refusal counts as one of those blocks; the main agent is held for that state only after the subagent has reached a stop, not while it is still working. When a subagent's stop passes with a check still pending, the hook's wake mode wakes the main agent with the check's state line, so a main agent that ended its turn before the subagent stopped is held too. Without the file, nothing is checked in that project.

The gate program is `"${CLAUDE_PLUGIN_ROOT}/hooks/done_gate.py"`; run it with `uv run --no-project python` from the project folder.

1. Find the checks the project already has, read-only: test, lint, type-check and build scripts (`package.json` scripts, `pyproject.toml`, `Makefile`), and any check or gate program the project's `CLAUDE.md` names. Do not invent a check the project does not have; a project with none gets `{"checks": []}` until it has one.
2. Show the user the proposed list (name, command, input patterns) and wait for agreement. In a project whose instructions name an approver for `.claude/` changes, follow them.
3. Write the file. Each check needs all three fields; `inputs` are glob patterns from the project root for the files the check covers; `timeout` (seconds, default 600) is optional:

```json
{"checks": [{"name": "unit tests", "command": "npm test", "inputs": ["src/**/*.ts", "test/**/*.ts"]}]}
```

4. Prove each command: `uv run --no-project python "${CLAUDE_PLUGIN_ROOT}/hooks/done_gate.py" run --all` from the project folder, then the same program with `status`. Report each `RECEIPT` line. A check that fails on untouched files is reported to the user, not removed.
5. Receipts are machine-local: add `.claude/receipts/` to the project's `.gitignore`. Whether `done-checks.json` is committed is the user's choice.
6. The session note about a missing file appears only under a folder that holds an empty file named `.require-done-checks` (it covers every project below it); `{"checks": []}` in a project ends the note there.
7. A change to the list is shown to the user: when a check is removed or added, a command or its input patterns change, or the file is removed, the next unblocked stop of a main session shows what changed, once; `done_gate.py status` shows the last change. Change the list only with the user's agreement (step 2), and say in the report what was changed.
