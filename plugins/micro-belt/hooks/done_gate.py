"""Completion gate: a check counts as done only when a program ran it on the current files and it passed.

A project opts in with .claude/done-checks.json, for example:
    {"checks": [{"name": "unit tests", "command": "uv run pytest -q", "inputs": ["src/**/*.py", "tests/**/*.py"]}]}
Without that file every mode exits at once and prints nothing.

Usage:
    done_gate.py run <name> [--force]   run one check and write its receipt; a check that already passed on
    done_gate.py run --all [--force]    these exact files with the same command is not run again
    done_gate.py status                 one line per check: passed, failed, stale or never run
    done_gate.py                        hook mode: reads a Stop, SubagentStop, SessionStart or PreToolUse hook input on stdin
    done_gate.py wake                   wake mode: reads a SubagentStop hook input on stdin; registered beside the hook
                                        mode with "asyncRewake": true, it exits 2 to wake the main agent (see below)

Hook mode never runs a check. On PreToolUse of a report tool (SendMessage, SubagentHandback) inside a subagent or
teammate it denies a report that does not show the state of a check which that agent's own changes left without a
passing result; such a report is sent before the agent stops, so the stop block would come too late for it. On Stop and SubagentStop it blocks once per file state when the stopping agent's
own tool calls changed a check's input files or its command and no passing receipt covers them (a file that
another agent or program changed meanwhile is left to that agent, except that a main agent also answers for the
file state its own subagents were blocked for, once such a subagent has reached a stop; a SubagentStop without a
transcript file, as Claude Code's internal agents send it, is passed and leaves no record). It blocks again, up to three times per file
state, while the agent's report does not show the state of each such check (the line "<name>: FAILED", STALE or
NEVER RUN, as the RECEIPT line has it); if the agent stops anyway, a Stop hook tells the user. A main agent's stop also tells the user once when the checks list itself changed since it was last seen
(a check removed or added, a command or input patterns changed, the file removed). On SessionStart it adds one note when the working folder has no checks file, and only inside a
folder tree marked with an empty file named .require-done-checks at its top (the marker covers every project below it).

Wake mode covers a main agent that ended its turn before its subagent stopped: nothing holds it then, and it is held
only when it gets another turn. The hook mode records how it answered each stop of a subagent that had a check pending
(blocked, or released with the check still pending); the wake mode, started by the same SubagentStop event, waits for
that record and exits 2 with the pending lines when the stop was released, which makes Claude Code wake the main
agent. At the stop of that new turn the hook mode holds the main agent for what its subagent left.
"""
import glob
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

CONFIG = ".claude/done-checks.json"
RECEIPTS = ".claude/receipts"
SEEN = RECEIPTS + "/checks-seen.json"         # the checks list as the user was last told
CHANGES = RECEIPTS + "/checks-changes.log"   # every change of the checks list, one JSON line each
WAKE = RECEIPTS + "/wake"                    # per subagent: how the gate answered its last stop, read by the wake mode
MARKER = ".require-done-checks"
NOTE = ("Completion checks: this project has no .claude/done-checks.json, so no program checks finished work here. "
        "In your first reply, tell the user this in one line and offer to set it up with the completion-checks skill "
        "of the micro-belt plugin. Do not create the file without the user's agreement. "
        "If the user does not want checks in this project, offer to write {\"checks\": []} there, which ends this note.")
SELF = Path(__file__).resolve()
# Seconds allowed between a file write and the transcript lines of the tool call that made it.
SLACK = 2
# Blocks per file state: one to make the agent run the checks, then up to two while its report hides their state.
MAX_BLOCKS = 3
# Tools whose run_in_background call leaves a command running that can still write files.
COMMAND_TOOLS = ("Bash", "PowerShell")
# Tools that carry a subagent's or teammate's report to the agent that waits for it, before the sender stops.
REPORT_TOOLS = ("SendMessage", "SubagentHandback")
# The wake mode starts together with the hook mode: it first gives the hook mode WAKE_SETTLE seconds to write its
# record, takes a record written no earlier than one second before its own start, and gives up after WAKE_WAIT seconds.
WAKE_SETTLE = 2
WAKE_WAIT = 6


def find_root(start):
    """The nearest folder at or above start that holds the checks file, or None."""
    folder = Path(start).resolve()
    for candidate in [folder, *folder.parents]:
        if (candidate / CONFIG).is_file():
            return candidate
    return None


def load_checks(root):
    """The checks of the project; each needs a name, a command and at least one input pattern."""
    checks = json.loads((root / CONFIG).read_text(encoding="utf-8"))["checks"]
    for check in checks:
        if not (check.get("name") and check.get("command") and check.get("inputs")):
            raise SystemExit(f"{root / CONFIG}: every check needs a name, a command and inputs: {check}")
    return checks


def input_files(root, check):
    """The files a check covers, as sorted paths relative to the project root."""
    found = set()
    for pattern in check["inputs"]:
        for path in root.glob(pattern):
            relative = path.relative_to(root).as_posix()
            if path.is_file() and not relative.startswith(RECEIPTS):
                found.add(relative)
    return sorted(found)


def fingerprint(root, files):
    """One hash over the names and contents of the files: it changes when any of them changes."""
    total = hashlib.sha256()
    for relative in files:
        total.update(relative.encode() + b"\0" + hashlib.sha256((root / relative).read_bytes()).digest())
    return total.hexdigest()


def receipt_path(root, name):
    return root / RECEIPTS / (hashlib.sha256(name.encode()).hexdigest()[:16] + ".json")


def read_json(path):
    """The content of a file this program wrote, or None when it is missing or damaged (empty, cut short)."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_json(path, value):
    """Write the whole file or nothing: a stopped write must not leave a half file behind."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    partial.write_text(json.dumps(value, indent=1), encoding="utf-8")
    os.replace(partial, path)


def state_of(root, check):
    """The check with its current files and fingerprint, its last receipt, and its state for the current files."""
    files = input_files(root, check)
    current = fingerprint(root, files)
    receipt = read_json(receipt_path(root, check["name"]))
    # A receipt proves only the command it ran: a changed command needs a new run, like changed files.
    new_command = receipt is not None and receipt.get("command") != check["command"]
    if receipt is None:
        state = "never run"
    elif receipt["fingerprint"] != current or new_command:
        state = "stale"
    else:
        state = "passed" if receipt["exit_code"] == 0 else "failed"
    return {"name": check["name"], "state": state, "files": files, "fingerprint": current, "receipt": receipt,
            "new_command": new_command}


def describe(status):
    """One status line of a check, built from the receipt only."""
    receipt = status["receipt"]
    when = datetime.fromtimestamp(receipt["finished_at"]).strftime("%Y-%m-%d %H:%M") if receipt else ""
    what = "command changed" if status["new_command"] else "files changed"
    detail = {"never run": "no receipt", "stale": f"{what} since the run of {when}",
              "passed": f"ran {when}", "failed": f"ran {when}, exit code {receipt['exit_code'] if receipt else ''}"}
    return f"{status['name']}: {status['state'].upper()} ({detail[status['state']]}; {len(status['files'])} files, fingerprint {status['fingerprint'][:12]})"


def run_check(root, check, force=False):
    """Run the check unless it already passed on these exact files; write the receipt; return the exit code.

    The receipt names the files as they were when the run began. When they changed during the run, the result
    covers neither the old nor the new files for certain, so the run does not count as passed."""
    before = state_of(root, check)
    if before["state"] == "passed" and not force:
        print(f"RECEIPT {describe(before)}; not run again (--force runs it again)")
        return 0
    limit = check.get("timeout", 600)
    try:
        done = subprocess.run(check["command"], shell=True, cwd=root, capture_output=True, text=True, timeout=limit)
        code, output = done.returncode, (done.stdout + done.stderr)[-3000:]
    except subprocess.TimeoutExpired:
        # 124 is the exit code the `timeout` command uses for a command it had to stop.
        code, output = 124, f"stopped: the check ran longer than its time limit of {limit} seconds"
    write_json(receipt_path(root, check["name"]),
               {"name": check["name"], "command": check["command"], "exit_code": code, "finished_at": time.time(),
                "files": before["files"], "fingerprint": before["fingerprint"], "output_tail": output})
    print(output.rstrip())
    after = state_of(root, check)
    if after["fingerprint"] != before["fingerprint"]:
        print("The input files changed while the check ran, so this result does not cover the current files; run it again.")
        code = code or 1
    print(f"RECEIPT {describe(after)}")
    return code


def own_transcript(data):
    """The transcript of the agent the hook fired in, or None.

    A SubagentStop input names it. A tool event inside a subagent or teammate carries the main session's transcript;
    the agent's own file lies beside it, in <session>/subagents/agent-<agent_id>.jsonl."""
    if data.get("hook_event_name") == "SubagentStop":
        return data.get("agent_transcript_path")
    main = data.get("transcript_path")
    if data.get("hook_event_name") == "PreToolUse" and main and Path(main).parent.name != "subagents":
        own = Path(main).with_suffix("") / "subagents" / f"agent-{data.get('agent_id')}.jsonl"
        return str(own) if own.is_file() else None
    return main


def own_tool_spans(data):
    """When the agent's own tool calls ran, as (begin, end, is a command tool) in epoch seconds read from its
    transcript, or None when the transcript cannot be read. A call whose result is not in the transcript yet lasts until now,
    and so does a command the agent left running in the background (run_in_background), which can still write
    files after its call returned. An agent spawned in the background is not such a command: what it writes is
    its own, and it is held for it at its own stop.

    A file written inside one of these spans counts as changed by this agent; a file written at another time was
    changed by another agent or program working in the same project."""
    path = own_transcript(data)
    if not path or not Path(path).is_file():
        return None
    begun, spans = {}, []
    with open(path, encoding="utf-8", errors="replace") as lines:
        for raw in lines:
            if '"tool_' not in raw:
                continue
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            if not entry.get("timestamp") or not isinstance(content, list):
                continue
            moment = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00")).timestamp()
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    # A background command keeps its first key, so its span never gets closed by a result.
                    command = block.get("name") in COMMAND_TOOLS
                    background = command and (block.get("input") or {}).get("run_in_background")
                    begun.setdefault(("background", len(begun)) if background else block.get("id"), (moment, command))
                elif block.get("type") == "tool_result" and block.get("tool_use_id") in begun:
                    spans.append((*begun.pop(block["tool_use_id"]), moment))
    return [(begin, end, command) for begin, command, end in spans] + [(begin, time.time(), command) for begin, command in begun.values()]


def changed_by(root, status, mine):
    """Input files written by this agent, and files of the last receipt that it removed; mine(time) says whose."""
    changed = [relative for relative in status["files"] if mine((root / relative).stat().st_mtime)]
    for relative in (status["receipt"] or {}).get("files", []):
        if relative not in status["files"]:
            parent = next(p for p in (root / relative).parents if p.exists())
            if mine(parent.stat().st_mtime):
                changed.append(relative + " (removed)")
    return changed


def left_by_subagents(root, data):
    """For a main agent's stop: check name -> the file states (fingerprints) that subagents of this session were
    blocked for. A subagent's report goes to the main agent, not to the user, and a subagent that already delivered
    its report does not always go on after a block, so the main agent answers for what its subagents left open.

    A state for which only a report was denied does not count until that subagent has reached a stop: until then
    it is still working on it, and the main agent that waits for it has nothing to answer for."""
    left = {}
    if data.get("hook_event_name") != "Stop":
        return left
    for path in (root / RECEIPTS / "gate").glob(f"{glob.escape(str(data.get('session_id')))}-*.json"):
        for name, mark in (read_json(path) or {}).items():
            # A record without the key was written at a stop (older versions wrote records only there).
            if not isinstance(mark, dict) or mark.get("stopped", True):
                left.setdefault(name, set()).add(mark["fingerprint"] if isinstance(mark, dict) else mark)
    return left


def pending_checks(root, data):
    """Checks without a passing receipt for the current files, where the stopping agent's own tool calls changed
    the files or the command, or ran the failing check, or where a subagent of the stopping main agent was
    blocked for the same file state.

    When a main agent's transcript cannot be read, every check without a passing receipt counts (a subagent stop
    without a transcript file never gets here; see hook)."""
    pending = [status for status in (state_of(root, check) for check in load_checks(root)) if status["state"] != "passed"]
    if not pending:
        return []
    spans = own_tool_spans(data)
    if spans is None:
        return [dict(status, changed=[]) for status in pending]

    def mine(moment, commands_only=False):
        return any(begin - SLACK <= moment <= end + SLACK for begin, end, command in spans if command or not commands_only)

    kept, left = [], left_by_subagents(root, data)
    for status in pending:
        status["changed"] = changed_by(root, status, mine)
        status["by_subagent"] = status["fingerprint"] in left.get(status["name"], ())
        if status["new_command"] and mine((root / CONFIG).stat().st_mtime):
            status["changed"].append(f"{CONFIG} (command changed)")
        # A check is run with a command, so a call of another tool at that moment (a file read, an agent listing)
        # does not make this agent the one that ran it.
        ran_here = status["receipt"] is not None and mine(status["receipt"]["finished_at"], commands_only=True)
        if status["changed"] or status["by_subagent"] or (status["state"] == "failed" and ran_here):
            kept.append(status)
    return kept


def start_note(data):
    """SessionStart: one note for a main session under a marked folder when no checks file covers the working folder."""
    folder = Path(data.get("cwd") or os.getcwd()).resolve()
    marked = any((candidate / MARKER).is_file() for candidate in [folder, *folder.parents])
    if marked and find_root(folder) is None and not data.get("agent_id"):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": NOTE}}))
    return 0


def list_changes(old, new):
    """One line per difference between two checks lists (name -> [command, inputs])."""
    lines = [f"removed: {name}" for name in sorted(old.keys() - new.keys())]
    lines += [f"added: {name}" for name in sorted(new.keys() - old.keys())]
    for name in sorted(old.keys() & new.keys()):
        if old[name][0] != new[name][0]:
            lines.append(f"command of {name}: {old[name][0]} -> {new[name][0]}")
        if old[name][1] != new[name][1]:
            lines.append(f"inputs of {name}: {old[name][1]} -> {new[name][1]}")
    return lines


def list_notice(root, current):
    """What changed in the checks list since it was last seen, as one message for the user, or None.

    A weaker or removed check would otherwise pass unseen. The list as seen is kept in the receipts folder and
    every change is also written to a log there, so a change made where no user reads the message is kept.
    current is None when the checks file itself is gone."""
    seen = read_json(root / SEEN)
    now = {} if current is None else current
    if seen is None or seen["checks"] == now:
        if seen is None and current is not None:
            write_json(root / SEEN, {"checks": now, "seen_at": time.time()})
        return None
    since = datetime.fromtimestamp(seen["seen_at"]).strftime("%Y-%m-%d %H:%M")
    changes = [f"the checks file {CONFIG} was removed"] if current is None else list_changes(seen["checks"], now)
    with open(root / CHANGES, "a", encoding="utf-8") as log:
        log.write(json.dumps({"at": time.time(), "changes": changes}) + "\n")
    if current is None:
        (root / SEEN).unlink()
    else:
        write_json(root / SEEN, {"checks": now, "seen_at": time.time()})
    return (f"Completion checks of {root} changed since {since}:\n" + "\n".join(f"- {line}" for line in changes) +
            f"\nIf you did not ask for this, restore {CONFIG}.")


def report_text(data):
    """The stopping agent's report: its final text and, for a subagent, what it delivered through SubagentHandback.
    None when the hook input carries no final text (older Claude Code), so the report cannot be judged."""
    text = data.get("last_assistant_message")
    path = data.get("agent_transcript_path")
    if text is None or data.get("hook_event_name") != "SubagentStop" or not path or not Path(path).is_file():
        return text
    with open(path, encoding="utf-8", errors="replace") as lines:
        for raw in lines:
            if '"SubagentHandback"' not in raw:
                continue
            try:
                content = (json.loads(raw).get("message") or {}).get("content")
            except ValueError:
                continue
            for block in content if isinstance(content, list) else []:
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "SubagentHandback":
                    text += "\n" + str((block.get("input") or {}).get("message", ""))
    return text


def gate_lines(pending):
    """One line per pending check: its state line and who left it so."""
    return [f"- {describe(s)}" + (f"; changed by this agent: {', '.join(s['changed'][:5])}" if s["changed"] else "")
            + ("; left in this state by a subagent of this session" if s.get("by_subagent") else "") for s in pending]


def report_gate(data):
    """PreToolUse on a report tool, inside a subagent or teammate: deny the message while it does not show the state
    of each check that this agent's own changes left without a passing result.

    Such a message is sent before the agent stops, so it would reach the waiting agent before the stop gate acts.
    A denial counts as a block of that file state: after MAX_BLOCKS in all the message passes. The main agent
    answers for the state at its own stop once this agent has reached a stop (see left_by_subagents), not while it
    is still working. Team protocol messages and a main agent's own messages are not reports."""
    tool_input = data.get("tool_input") or {}
    message = tool_input.get("message")
    if (data.get("tool_name") not in REPORT_TOOLS or not data.get("agent_id") or not isinstance(message, str)
            or tool_input.get("type", "message") != "message"):
        return 0
    root = find_root(Path(data.get("cwd") or os.getcwd()).resolve())
    if root is None or own_transcript(data) is None:
        return 0
    pending = pending_checks(root, data)
    if not pending or all(f"{s['name']}: {s['state'].upper()}" in message for s in pending):
        return 0
    seen_path = root / RECEIPTS / "gate" / f"{data.get('session_id')}-{data.get('agent_id')}.json"
    seen = read_json(seen_path) or {}
    marks = {name: mark if isinstance(mark, dict) else {"fingerprint": mark, "blocks": 1} for name, mark in seen.items()}
    known = all(marks.get(s["name"], {}).get("fingerprint") == s["fingerprint"] for s in pending)
    blocks = max(marks.get(s["name"], {}).get("blocks", 0) for s in pending) if known else 0
    if blocks >= MAX_BLOCKS:
        return 0
    # stopped: whether this agent has reached a stop with this file state; a denial alone leaves it False.
    seen.update({s["name"]: {"fingerprint": s["fingerprint"], "blocks": blocks + 1,
                             "stopped": known and marks[s["name"]].get("stopped", True)} for s in pending})
    write_json(seen_path, seen)
    command = f'uv run --no-project python {shlex.quote(str(SELF))} run "<name>"'
    lines = "\n".join(gate_lines(pending))
    if known:
        reason = ("Completion gate: this report was not sent, because it does not show the state of these checks. Put each "
                  "line below in it exactly as written (or run the check and put its RECEIPT line there), then send it "
                  f"again:\n{lines}\nRun a check with: {command}")
    else:
        reason = ("Completion gate: this report was not sent. These checks have no passing result for the files you "
                  f"changed:\n{lines}\nRun each with: {command}\nFix what fails and run it again, then send the report with "
                  "the RECEIPT line of each check. If a check technically cannot be run here, put its line above in the "
                  "report as written and say why it cannot be checked.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}))
    return 0


def note_stop(root, data, outcome, pending=()):
    """Record how the gate answered a subagent's stop, for the wake mode that runs beside it: "blocked", "released"
    (the stop passed with these checks pending) or "clear" (nothing pending; written only over an earlier record)."""
    path = root / WAKE / f"{data.get('session_id')}-{data.get('agent_id')}.json"
    if outcome != "clear" or path.is_file():
        write_json(path, {"at": time.time(), "outcome": outcome, "lines": [describe(status) for status in pending],
                          "state": sorted([status["name"], status["fingerprint"]] for status in pending)})


def wake(data):
    """SubagentStop, run with asyncRewake: exit 2 with the pending lines when the gate let this subagent stop with a
    check still pending, so that Claude Code wakes the main agent; exit 0 in every other case. One file state of one
    subagent is announced once: when the main agent waits for the subagent, Claude Code hands the text to the subagent
    itself, which then stops again in the same state (seen 2026-12-11: 9 rounds until this note was added)."""
    started = time.time()
    if data.get("hook_event_name") != "SubagentStop" or not Path(data.get("agent_transcript_path") or "").is_file():
        return 0
    root = find_root(Path(data.get("cwd") or os.getcwd()).resolve())
    if root is None:
        return 0
    path = root / WAKE / f"{data.get('session_id')}-{data.get('agent_id')}.json"
    time.sleep(WAKE_SETTLE)
    record = read_json(path)
    # A record older than this event belongs to an earlier stop of the same subagent: wait for the new one.
    while not record or record.get("at", 0) < started - 1:
        if time.time() - started >= WAKE_WAIT:
            return 0
        time.sleep(0.2)
        record = read_json(path)
    woken = path.with_suffix(".woken.json")
    if record.get("outcome") != "released":
        if record.get("outcome") == "clear":
            woken.unlink(missing_ok=True)
        return 0
    state = record.get("state") or record.get("lines")
    if (read_json(woken) or {}).get("state") == state:
        return 0
    write_json(woken, {"at": time.time(), "state": state})
    command = f'uv run --no-project python {shlex.quote(str(SELF))} run "<name>"'
    print(f"Completion gate: a subagent of this session ({data.get('agent_type') or 'no type name'}) stopped and left "
          "these checks without a passing result:\n" + "\n".join(f"- {line}" for line in record.get("lines", [])) +
          f"\nRun each with: {command}\nFix what fails and run it again, and put the state line of each check in your "
          "report to the user.", file=sys.stderr)
    return 2


def hook(data):
    """Block a stop while a check is pending: once per file state so the agent runs the checks, then again, up to
    MAX_BLOCKS in all, while its report does not show the state of each pending check; afterwards tell the user.

    A main agent's stop that is not blocked also tells the user once when the checks list changed."""
    if data.get("hook_event_name") == "SessionStart":
        return start_note(data)
    if data.get("hook_event_name") == "PreToolUse":
        return report_gate(data)
    subagent = data.get("hook_event_name") == "SubagentStop"
    if subagent and not Path(data.get("agent_transcript_path") or "").is_file():
        # Claude Code also fires SubagentStop for its own internal agents (prompt suggestions, side questions).
        # They have no transcript file and change no file; a block here would also hold the main agent for them.
        return 0
    folder = Path(data.get("cwd") or os.getcwd()).resolve()
    root = find_root(folder)
    if root is None:
        # The checks file may have been removed from a project whose list was seen before.
        seen_root = next((c for c in [folder, *folder.parents] if (c / SEEN).is_file()), None)
        notice = list_notice(seen_root, None) if seen_root and not subagent else None
        if notice:
            print(json.dumps({"systemMessage": notice}))
        return 0
    messages = []
    pending = pending_checks(root, data)
    if pending:
        key = f"{data.get('session_id')}-{data.get('agent_id')}" if subagent else str(data.get("session_id"))
        seen_path = root / RECEIPTS / "gate" / f"{key}.json"
        seen = read_json(seen_path) or {}
        lines = gate_lines(pending)
        # Per check: the file state it was blocked for and how often (a bare string is the record of an older version).
        marks = {name: mark if isinstance(mark, dict) else {"fingerprint": mark, "blocks": 1} for name, mark in seen.items()}
        command = f'uv run --no-project python {shlex.quote(str(SELF))} run "<name>"'
        report = report_text(data)
        hidden = report is not None and not all(f"{s['name']}: {s['state'].upper()}" in report for s in pending)
        blocks = max(marks.get(s["name"], {}).get("blocks", 0) for s in pending)
        if not all(marks.get(s["name"], {}).get("fingerprint") == s["fingerprint"] for s in pending):
            seen.update({s["name"]: {"fingerprint": s["fingerprint"], "blocks": 1, "stopped": True} for s in pending})
            write_json(seen_path, seen)
            if subagent:
                note_stop(root, data, "blocked", pending)
            print("Completion gate: these checks have no passing result for the current files:\n" + "\n".join(lines) +
                  f"\nRun each with: {command}\nFix what fails and run it again; put the RECEIPT line of each check in your report. "
                  "If a check technically cannot be run here, say in the report that it cannot be checked and why.", file=sys.stderr)
            return 2
        if hidden and blocks < MAX_BLOCKS:
            seen.update({s["name"]: {"fingerprint": s["fingerprint"], "blocks": blocks + 1, "stopped": True} for s in pending})
            write_json(seen_path, seen)
            if subagent:
                note_stop(root, data, "blocked", pending)
            print("Completion gate: your report does not show the state of these checks. Put each line below in your report "
                  "exactly as written (or run the check and put its RECEIPT line there):\n" +
                  "\n".join(lines) + f"\nRun a check with: {command}", file=sys.stderr)
            return 2
        if not all(marks[s["name"]].get("stopped", True) for s in pending):
            # Only a report was denied for this state so far; this unblocked stop is what the main agent waits for.
            seen.update({s["name"]: dict(marks[s["name"]], stopped=True) for s in pending})
            write_json(seen_path, seen)
        messages.append("Completion gate: no passing check result for the current files:\n" + "\n".join(lines) +
                        ("\nThe agent's last reply did not quote these lines." if hidden else ""))
    if subagent:
        note_stop(root, data, "released" if pending else "clear", pending)
    else:
        notice = list_notice(root, {c["name"]: [c["command"], c["inputs"]] for c in load_checks(root)})
        if notice:
            messages.append(notice)
        if messages:
            print(json.dumps({"systemMessage": "\n".join(messages)}))
    return 0


def main(argv):
    if not argv:
        return hook(json.load(sys.stdin))
    if argv[0] == "wake":
        return wake(json.load(sys.stdin))
    root = find_root(os.getcwd())
    if root is None:
        print(f"no {CONFIG} at or above {os.getcwd()}")
        return 1
    checks = load_checks(root)
    if argv[0] == "status":
        for check in checks:
            print(describe(state_of(root, check)))
        if (root / CHANGES).is_file():
            last = json.loads((root / CHANGES).read_text(encoding="utf-8").splitlines()[-1])
            when = datetime.fromtimestamp(last["at"]).strftime("%Y-%m-%d %H:%M")
            print(f"Checks list last changed {when}: {'; '.join(last['changes'])}")
        return 0
    if argv[0] == "run":
        targets = [word for word in argv[1:] if word != "--force"]
        if len(targets) != 1:
            print(f"run needs one check name or --all; known: {', '.join(c['name'] for c in checks)}")
            return 1
        chosen = checks if targets[0] == "--all" else [c for c in checks if c["name"] == targets[0]]
        if not chosen:
            print(f"no check named {targets[0]!r}; known: {', '.join(c['name'] for c in checks)}")
            return 1
        return max(run_check(root, check, "--force" in argv) for check in chosen)
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
