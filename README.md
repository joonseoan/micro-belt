# micro-belt

A Claude Code plugin with guard hooks: programs that run at fixed moments of a session and hold Claude to a few working rules.

## What it adds

| Hook | When it runs | What it does |
|---|---|---|
| `done_gate.py` | when an agent stops or reports | Completion gate: blocks the stop while a check listed in the project's `.claude/done-checks.json` has no passing run on the current files |
| `stop_judge.py` | after every reply (off by default) | Background reply judge: a second model checks that the reply states its sources and wakes Claude when it does not |
| `ask_git_publish.py` | before a Bash command | Asks before any git command that commits, pushes or rebases |
| `protect-existing-tests.sh` | before a file edit | Asks before an existing test file is changed |
| `block-bad-redirect.sh` | before a Bash command | Blocks a redirect whose target is `--` |
| `guard_global_files.py` | before a file edit | Asks before a project's folder name or path is written into a global file under `~/.claude` |

Skills (each is called as `/micro-belt:<name>`): `completion-checks` (set up a project's checks file), `cloud-cost-estimation`, `cited-document-review`, `nextjs-app-router-practices`, `wcag-html-jsx`, `modern-best-practice-nestjs`, `modern-docker`, `modern-cicd`, `modern-redis`.

## Requirements

`uv`, `jq`, `git` and the `claude` command on the `PATH`. The tests ran on Linux only.

## Install

```bash
claude plugin marketplace add <owner>/micro-belt
claude plugin install micro-belt@micro-belt
```

To try it from a local copy for one session: `claude --plugin-dir ./plugins/micro-belt`.

## The background reply judge

It is off until you switch on the plugin option "Background reply judge". Each judged reply makes two model calls that you pay for; the longer the session, the larger each call. Every run adds one line (outcome, cost, tokens; no reply text) to `stop-judge-runs.jsonl` in the plugin's data folder.

The judge checks its built-in criteria (sources, test counts, completion reports, relayed findings). It also checks your own rules when `~/.claude/rules/lessons.md` exists; `samples/rules/lessons.md` shows the format.

## Completion checks

A project opts in with `.claude/done-checks.json`:

```json
{"checks": [{"name": "unit tests", "command": "npm test", "inputs": ["src/**/*.ts", "test/**/*.ts"]}]}
```

Without that file the gate does nothing in that project. Ask Claude to run the `completion-checks` skill to set it up.

## Sample instructions

A plugin cannot ship instructions that load into every session, so `samples/` holds files to copy by hand: `samples/CLAUDE.md` to `~/.claude/CLAUDE.md` and `samples/rules/*.md` to `~/.claude/rules/`. Read them first and merge them with your own files; copying over an existing file replaces it.

## Tests

```bash
uv run --no-project python tests/test_done_gate.py plugins/micro-belt/hooks/done_gate.py
uv run --no-project python tests/test_stop_judge.py plugins/micro-belt/hooks/stop_judge.py
uv run --no-project python tests/test_ask_git_publish.py plugins/micro-belt/hooks/ask_git_publish.py
uv run --no-project python tests/test_block_bad_redirect.py plugins/micro-belt/hooks/block-bad-redirect.sh
uv run --no-project python tests/test_guard_global_files.py plugins/micro-belt/hooks/guard_global_files.py
claude plugin validate ./plugins/micro-belt
```
