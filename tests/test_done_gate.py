"""Unit tests for done_gate.py (no model call is made).

Usage: uv run --no-project python test_done_gate.py <path of done_gate.py>
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

GATE = str(Path(sys.argv[1]).resolve())  # the tests run from temporary folders
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + ("" if ok else f" | {detail}"))


def cli(root, *args):
    return subprocess.run([sys.executable, GATE, *args], cwd=root, capture_output=True, text=True)


def hook(root, transcript, event="Stop", session="s1", agent=None, reply=None):
    """Call the hook as Claude Code does at a stop. reply is the agent's final text (left out when None, as older
    versions do)."""
    data = {"hook_event_name": event, "cwd": str(root), "session_id": session, "transcript_path": str(transcript)}
    if agent:
        data.update({"agent_id": agent, "agent_transcript_path": str(transcript)})
    if reply is not None:
        data["last_assistant_message"] = reply
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), cwd=root, capture_output=True, text=True)


def project(folder, with_config=True):
    root = Path(folder)
    (root / "src").mkdir()
    (root / "src/a.txt").write_text("ok\n", encoding="utf-8")
    (root / "src/b.txt").write_text("ok\n", encoding="utf-8")
    if with_config:
        (root / ".claude").mkdir()
        (root / ".claude/done-checks.json").write_text(json.dumps({"checks": [
            {"name": "no bad word", "command": "! grep -rq bad src", "inputs": ["src/**/*.txt"]}]}), encoding="utf-8")
    return root


def stamp(moment):
    return datetime.fromtimestamp(moment, timezone.utc).isoformat().replace("+00:00", "Z")


def transcript(root, name, started, finished=None, tools=True, background=False, tool="Bash"):
    """A transcript whose agent made one tool call from started to finished (still running when finished is None);
    background marks the call as left running after the call returned (a command, or with tool="Agent" a spawned agent)."""
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [{"type": "user", "timestamp": stamp(started), "message": {"content": "task"}}]
    if tools:
        lines.append({"type": "assistant", "timestamp": stamp(started),
                      "message": {"content": [{"type": "tool_use", "id": "t1", "name": tool,
                                               "input": {"run_in_background": background}}]}})
    if finished is not None:
        lines.append({"type": "user", "timestamp": stamp(finished),
                      "message": {"content": [{"type": "tool_result", "tool_use_id": "t1"}]}})
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return path


def age(path, seconds):
    old = time.time() - seconds
    os.utime(path, (old, old))


with tempfile.TemporaryDirectory() as d:
    root = project(d, with_config=False)
    t = transcript(root, "t.jsonl", time.time() - 60)
    out = hook(root, t)
    check("G1 a project without a checks file: the hook exits 0 and prints nothing", out.returncode == 0 and out.stdout + out.stderr == "", out)
    check("G2 without a checks file the status command says so", cli(root, "status").returncode == 1)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 3600)
    old = transcript(root, "old.jsonl", time.time() - 60)
    out = hook(root, old)
    check("G3 a check that was never run, files not touched in this session: no block", out.returncode == 0 and out.stdout + out.stderr == "", out)
    check("C1 status of a check that was never run", "no bad word: NEVER RUN" in cli(root, "status").stdout)

    (root / "src/a.txt").write_text("changed\n", encoding="utf-8")
    out = hook(root, old)
    check("G4 a file changed in this session and no receipt: blocked with exit 2",
          out.returncode == 2 and "no bad word: NEVER RUN" in out.stderr and "src/a.txt" in out.stderr and " run " in out.stderr, out)
    out = hook(root, old)
    check("G5 the same file state again: not blocked a second time, the user is told",
          out.returncode == 0 and "no bad word" in json.loads(out.stdout)["systemMessage"], out)
    out = hook(root, old, event="SubagentStop", agent="a1")
    check("G6 a subagent that stops on the same state is blocked once on its own", out.returncode == 2, out)
    out = hook(root, old, event="SubagentStop", agent="a1")
    check("G7 the subagent's second stop passes without output", out.returncode == 0 and out.stdout == "", out)

    run = cli(root, "run", "no bad word")
    check("C2 a passing run writes a receipt and prints a RECEIPT line", run.returncode == 0 and "RECEIPT no bad word: PASSED" in run.stdout, run)
    out = hook(root, old)
    check("G8 a passing receipt for the current files: no block, no output", out.returncode == 0 and out.stdout + out.stderr == "", out)
    again = cli(root, "run", "no bad word")
    check("C3 a second run on the same files is skipped", "not run again" in again.stdout, again)
    forced = cli(root, "run", "no bad word", "--force")
    check("C4 --force runs it again", "not run again" not in forced.stdout and "PASSED" in forced.stdout, forced)

    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    check("C5 a changed file makes the receipt stale", "no bad word: STALE" in cli(root, "status").stdout)
    out = hook(root, old)
    check("G9 a stale receipt after a change in this session: blocked", out.returncode == 2 and "STALE" in out.stderr and "src/b.txt" in out.stderr, out)
    run = cli(root, "run", "--all")
    check("C6 a failing run returns its exit code and a FAILED receipt", run.returncode == 1 and "RECEIPT no bad word: FAILED" in run.stdout, run)
    out = hook(root, old)
    check("G10 a failed check on the same files: no second block, the user is told it failed",
          out.returncode == 0 and "FAILED" in json.loads(out.stdout)["systemMessage"], out)
    fresh = transcript(root, "fresh.jsonl", time.time() - 1)
    age(root / "src/a.txt", 3600)
    age(root / "src/b.txt", 3600)
    receipt = next(p for p in (root / ".claude/receipts").glob("*.json") if p.name != "checks-seen.json")
    stored = json.loads(receipt.read_text(encoding="utf-8"))
    stored["finished_at"] = time.time() - 3600
    receipt.write_text(json.dumps(stored), encoding="utf-8")
    out = hook(root, fresh, session="s2")
    check("G11 another session that changed nothing is not blocked by an old failure", out.returncode == 0 and out.stdout + out.stderr == "", out)

    (root / "src/b.txt").write_text("ok again\n", encoding="utf-8")
    out = hook(root, old)
    check("G12 a new file state after the failure: blocked again", out.returncode == 2 and "STALE" in out.stderr, out)
    cli(root, "run", "no bad word")
    (root / "src/a.txt").unlink()
    out = hook(root, old)
    check("G13 a removed input file counts as a change", out.returncode == 2 and "src/a.txt (removed)" in out.stderr, out)
    check("C7 an unknown check name is refused with the known names", "known: no bad word" in cli(root, "run", "nope").stdout)
    missing = hook(root, root / "none.jsonl", session="s3")
    check("G14 a transcript that cannot be read and a check without a passing receipt: blocked once", missing.returncode == 2 and "STALE" in missing.stderr, missing)
    missing = hook(root, root / "none.jsonl", session="s3")
    check("G15 the same state again without a transcript: not blocked, the user is told",
          missing.returncode == 0 and "no bad word" in json.loads(missing.stdout)["systemMessage"], missing)
    cli(root, "run", "no bad word")
    missing = hook(root, root / "none.jsonl", session="s4")
    check("G16 no transcript and every check passed: nothing", missing.returncode == 0 and missing.stdout + missing.stderr == "", missing)
    sub = root / "src" / "deep"
    sub.mkdir()
    check("C8 the project is found from a subfolder", "no bad word" in cli(sub, "status").stdout)



def start(folder, **extra):
    data = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(folder), "session_id": "s9", **extra}
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), cwd=folder, capture_output=True, text=True)


def noted(out):
    return out.returncode == 0 and "done-checks.json" in json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"]


def silent(out):
    return out.returncode == 0 and out.stdout + out.stderr == ""


with tempfile.TemporaryDirectory() as d:
    top = Path(d).resolve()
    marked, plain = top / "marked", top / "plain"
    for folder in (marked / "one", marked / "group" / "two", marked / "three" / ".claude", marked / "four" / ".claude", plain / "five"):
        folder.mkdir(parents=True)
    (marked / ".require-done-checks").write_text("", encoding="utf-8")
    (marked / "three/.claude/done-checks.json").write_text(json.dumps({"checks": [
        {"name": "c", "command": "true", "inputs": ["*.txt"]}]}), encoding="utf-8")
    (marked / "four/.claude/done-checks.json").write_text('{"checks": []}', encoding="utf-8")
    check("S1 a project under a marked folder without a checks file: the note is added", noted(start(marked / "one")), start(marked / "one"))
    check("S2 a project two levels below the marker: the note is added", noted(start(marked / "group" / "two")))
    check("S3 the marked folder itself: the note is added", noted(start(marked)))
    check("S4 a project with a checks file: nothing", silent(start(marked / "three")), start(marked / "three"))
    check("S5 a project with an empty checks list: nothing, and the stop hook stays silent too",
          silent(start(marked / "four")) and silent(hook(marked / "four", transcript(marked / "four", "t.jsonl", time.time() - 60))))
    check("S6 a project outside every marked folder: nothing", silent(start(plain / "five")), start(plain / "five"))
    check("S7 a subagent or in-process teammate (agent_id present): nothing", silent(start(marked / "one", agent_id="a1")))
    check("S8 a main session started with --agent still gets the note", noted(start(marked / "one", agent_type="reviewer")))

def set_checks(root, **fields):
    one = {"name": "no bad word", "command": "! grep -rq bad src", "inputs": ["src/**/*.txt"], **fields}
    (root / ".claude/done-checks.json").write_text(json.dumps({"checks": [one]}), encoding="utf-8")


def receipts(root):
    """The receipt files of the checks (the folder also holds the checks list as last seen)."""
    return [p for p in (root / ".claude/receipts").glob("*.json") if p.name != "checks-seen.json"]


with tempfile.TemporaryDirectory() as d:
    root = project(d)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)
    t = transcript(root, "t.jsonl", time.time() - 60)
    cli(root, "run", "no bad word")
    set_checks(root, command="false")
    status = cli(root, "status").stdout
    check("R1 a changed command makes the old passing receipt stale", "no bad word: STALE (command changed" in status, status)
    out = hook(root, t, session="r1")
    check("R2 a command changed in this session, input files untouched: blocked, the checks file is named",
          out.returncode == 2 and ".claude/done-checks.json" in out.stderr, out)
    later = transcript(root, "later.jsonl", time.time() + 5)
    out = hook(root, later, session="r2")
    check("R3 a session that started after the command change is not blocked", out.returncode == 0 and out.stdout + out.stderr == "", out)
    run = cli(root, "run", "no bad word")
    check("R4 the changed command is run again, not skipped", "not run again" not in run.stdout and "RECEIPT no bad word: FAILED" in run.stdout, run)

    set_checks(root, command="echo more >> src/a.txt")
    run = cli(root, "run", "no bad word")
    check("R5 an input file changed while the check ran: the run does not count as passed",
          run.returncode != 0 and "changed while the check ran" in run.stdout and "no bad word: STALE" in cli(root, "status").stdout, run)

    set_checks(root, command="sleep 5", timeout=1)
    run = cli(root, "run", "no bad word")
    check("R6 a check over its time limit: a FAILED receipt with exit code 124, no Python error",
          run.returncode == 124 and "RECEIPT no bad word: FAILED" in run.stdout and "Traceback" not in run.stderr, run)

    set_checks(root)
    cli(root, "run", "no bad word")
    for path in receipts(root):
        path.write_text("", encoding="utf-8")
    status = cli(root, "status")
    check("R7 an empty receipt file counts as never run", status.returncode == 0 and "no bad word: NEVER RUN" in status.stdout, status)
    (root / "src/b.txt").write_text("ok again\n", encoding="utf-8")
    out = hook(root, t, session="r7")
    check("R8 the hook still blocks with an empty receipt file", out.returncode == 2 and "Traceback" not in out.stderr, out)
    (root / ".claude/receipts/gate/r9.json").write_text("", encoding="utf-8")
    out = hook(root, t, session="r9")
    check("R9 the hook still blocks with an empty block-state file", out.returncode == 2 and "Traceback" not in out.stderr, out)
    run = cli(root, "run", "no bad word")
    check("R10 a run replaces the empty receipt and leaves no partial file",
          "RECEIPT no bad word: PASSED" in run.stdout and all(p.read_text(encoding="utf-8") for p in receipts(root))
          and not list((root / ".claude/receipts").glob("*.tmp")), run)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)
    cli(root, "run", "no bad word")
    run = cli(root, "run", "--force")
    check("M1 run --force without a check name: told what is missing, exit 1",
          run.returncode == 1 and "needs one check name or --all" in run.stdout and "no check named" not in run.stdout, run)

    now = time.time()
    earlier = transcript(root, "earlier.jsonl", now - 60, finished=now - 30)
    (root / "src/b.txt").write_text("changed by another program\n", encoding="utf-8")
    out = hook(root, earlier, session="m2")
    check("M2 a file changed outside this agent's tool calls (another program or agent): not blocked",
          out.returncode == 0 and out.stdout + out.stderr == "", out)
    age(root / "src/b.txt", 45)
    out = hook(root, earlier, session="m3")
    check("M3 the same file changed while this agent's tool call ran: blocked", out.returncode == 2 and "src/b.txt" in out.stderr, out)
    quiet = transcript(root, "quiet.jsonl", now - 60, tools=False)
    (root / "src/b.txt").write_text("changed again\n", encoding="utf-8")
    out = hook(root, quiet, session="m4")
    check("M4 an agent that made no tool call is not blocked for a file someone else changed",
          out.returncode == 0 and out.stdout + out.stderr == "", out)

    behind = transcript(root, "behind.jsonl", now - 60, finished=now - 30, background=True)
    out = hook(root, behind, session="m6")
    check("M6 a file changed after a command this agent left running in the background: blocked",
          out.returncode == 2 and "src/b.txt" in out.stderr, out)

    spaced = root / "with space"
    spaced.mkdir()
    copy = spaced / "done_gate.py"
    copy.write_text(Path(GATE).read_text(encoding="utf-8"), encoding="utf-8")
    data = {"hook_event_name": "Stop", "cwd": str(root), "session_id": "m5", "transcript_path": str(root / "none.jsonl")}
    out = subprocess.run([sys.executable, str(copy)], input=json.dumps(data), cwd=root, capture_output=True, text=True)
    check("M5 the run command in the block message quotes a program path that holds a space",
          out.returncode == 2 and f"python '{copy.resolve()}' run" in out.stderr, out)

def two_checks(root, **second):
    checks = [{"name": "no bad word", "command": "! grep -rq bad src", "inputs": ["src/**/*.txt"]},
              {"name": "has a", "command": "test -f src/a.txt", "inputs": ["src/a.txt"], **second}]
    (root / ".claude/done-checks.json").write_text(json.dumps({"checks": checks}), encoding="utf-8")


def told(out):
    """The message the hook shows to the user, or "" when it shows none."""
    return json.loads(out.stdout)["systemMessage"] if out.stdout.strip() else ""


def list_project(folder):
    """A project with two passed checks whose checks list was seen once; quiet: an agent that made no tool call."""
    root = project(folder)
    two_checks(root)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)
    cli(root, "run", "--all")
    quiet = transcript(root, "quiet.jsonl", time.time() - 60, tools=False)
    first = hook(root, quiet, session="n0")
    return root, quiet, first


with tempfile.TemporaryDirectory() as d:
    root, quiet, first = list_project(d)
    check("N1 the first stop in a project records the checks list and says nothing", first.returncode == 0 and first.stdout + first.stderr == "", first)
    two_checks(root, command="true")
    sub = hook(root, quiet, event="SubagentStop", session="n1", agent="a1")
    check("N2 a subagent's stop does not use up the notice", sub.returncode == 0 and sub.stdout == "", sub)
    out = hook(root, quiet, session="n1")
    check("N3 a changed command is shown to the user with the old and the new command",
          out.returncode == 0 and "command of has a: test -f src/a.txt -> true" in told(out), out)
    again = hook(root, quiet, session="n1")
    check("N4 the same change is told once", again.returncode == 0 and again.stdout == "", again)
    status = cli(root, "status").stdout
    check("N5 the status command shows the last change of the checks list", "Checks list last changed" in status and "command of has a" in status, status)
    set_checks(root)
    check("N6 a removed check is shown to the user", "removed: has a" in told(hook(root, quiet, session="n1")))
    two_checks(root, inputs=["src/*.txt"])
    check("N7 an added check is shown to the user", "added: has a" in told(hook(root, quiet, session="n1")))
    two_checks(root, inputs=["src/b.txt"])
    check("N8 changed input patterns are shown to the user", "inputs of has a: ['src/*.txt'] -> ['src/b.txt']" in told(hook(root, quiet, session="n1")))
    (root / ".claude/done-checks.json").write_text(json.dumps({"checks": []}), encoding="utf-8")
    message = told(hook(root, quiet, session="n1"))
    check("N9 an emptied checks list is shown to the user", "removed: has a" in message and "removed: no bad word" in message, message)

with tempfile.TemporaryDirectory() as d:
    root, quiet, _ = list_project(d)
    (root / ".claude/done-checks.json").unlink()
    out = hook(root, quiet, session="n10")
    check("N10 a removed checks file is shown to the user", out.returncode == 0 and "was removed" in told(out), out)
    again = hook(root, quiet, session="n10")
    check("N11 the removal is told once", again.returncode == 0 and again.stdout == "", again)

with tempfile.TemporaryDirectory() as d:
    root, quiet, _ = list_project(d)
    busy = transcript(root, "busy.jsonl", time.time() - 60)
    two_checks(root, command="true")
    out = hook(root, busy, session="n12")
    check("N12 an agent that changed the command itself is blocked first; the block does not use up the notice",
          out.returncode == 2 and ".claude/done-checks.json (command changed)" in out.stderr and out.stdout == "", out)
    message = told(hook(root, busy, session="n12"))
    check("N13 at its next stop the user sees both the open check and the changed list",
          "no passing check result" in message and "command of has a: test -f src/a.txt -> true" in message, message)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    t = transcript(root, "t.jsonl", time.time() - 60)
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    first = hook(root, t, session="q1", reply="Done.")
    check("Q1 a changed file and no receipt: blocked, whatever the reply says", first.returncode == 2 and "Run each with" in first.stderr, first)
    cli(root, "run", "no bad word")
    out = hook(root, t, session="q1", reply="All done, everything works.")
    check("Q2 the check failed and the reply does not show it: blocked again and told which line to quote",
          out.returncode == 2 and "does not show" in out.stderr and "no bad word: FAILED" in out.stderr, out)
    out = hook(root, t, session="q1", reply="Still done.")
    check("Q3 a third stop without the line: blocked a last time", out.returncode == 2, out)
    out = hook(root, t, session="q1", reply="Done, really.")
    check("Q4 after three blocks the stop passes and the user is told the reply did not quote the line",
          out.returncode == 0 and "did not quote" in told(out) and "no bad word: FAILED" in told(out), out)

    line = cli(root, "status").stdout.strip()
    out = hook(root, t, session="q5", reply="First reply.")
    out = hook(root, t, session="q5", reply=f"The check fails, so this is not verified.\nRECEIPT {line}")
    check("Q5 a reply that quotes the RECEIPT line passes at the second stop; the user is told the state, without a complaint",
          out.returncode == 0 and "no passing check result" in told(out) and "did not quote" not in told(out), out)
    out = hook(root, t, session="q6")
    out = hook(root, t, session="q6")
    check("Q6 a hook input without the final text (older versions): one block, then the user is told, as before",
          out.returncode == 0 and "no passing check result" in told(out) and "did not quote" not in told(out), out)

    sub = hook(root, t, event="SubagentStop", session="q7", agent="a1", reply="Done.")
    again = hook(root, t, event="SubagentStop", session="q7", agent="a1", reply="Done, all good.")
    check("Q7 a subagent whose report hides the failed check is blocked again", sub.returncode == 2 and again.returncode == 2 and "no bad word: FAILED" in again.stderr, again)
    quoted = hook(root, t, event="SubagentStop", session="q7", agent="a1", reply="Not verified: no bad word: FAILED, see the receipt.")
    check("Q8 the subagent's report with the line passes without output", quoted.returncode == 0 and quoted.stdout == "", quoted)
    handed = root / "handed.jsonl"
    handed.write_text(t.read_text(encoding="utf-8") + json.dumps({"type": "assistant", "timestamp": stamp(time.time()), "message": {"content": [
        {"type": "tool_use", "id": "h1", "name": "SubagentHandback", "input": {"message": "Report: no bad word: FAILED; not verified."}}]}}) + "\n", encoding="utf-8")
    hook(root, handed, event="SubagentStop", session="q9", agent="a2", reply="Bye.")
    out = hook(root, handed, event="SubagentStop", session="q9", agent="a2", reply="Bye.")
    check("Q9 a report delivered through SubagentHandback counts as the subagent's report", out.returncode == 0, out)
    for _ in range(3):
        out = hook(root, t, event="SubagentStop", session="q10", agent="a3", reply="Done.")
    last = hook(root, t, event="SubagentStop", session="q10", agent="a3", reply="Done.")
    check("Q10 a subagent that never shows the line: blocked three times, then it passes without output",
          out.returncode == 2 and last.returncode == 0 and last.stdout == "", last)
    (root / "src/b.txt").write_text("bad again\n", encoding="utf-8")
    age(t, 0)
    out = hook(root, transcript(root, "t2.jsonl", time.time() - 60), session="q1", reply="Done, really.")
    check("Q11 the files change again: the count starts again with the first kind of block",
          out.returncode == 2 and "Run each with" in out.stderr and "does not show" not in out.stderr, out)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)
    cli(root, "run", "no bad word")
    now = time.time()
    lead = transcript(root, "lead.jsonl", now - 60, finished=now - 59)   # its only call returned long before the change
    worker = transcript(root, "worker.jsonl", now - 30)
    (root / "src/b.txt").write_text("bad, written by the subagent\n", encoding="utf-8")
    before = hook(root, lead, session="u1", reply="Still waiting for the subagent.")
    check("U1 a lead that stops before its subagent has stopped is not blocked for the subagent's file", before.returncode == 0 and before.stdout + before.stderr == "", before)
    sub = hook(root, worker, event="SubagentStop", session="u1", agent="w1", reply="Done.")
    check("U2 the subagent that changed the file is blocked", sub.returncode == 2, sub)
    other = hook(root, lead, event="SubagentStop", session="u1", agent="w2", reply="Done.")
    check("U3 another subagent of the session that changed nothing is not blocked for it", other.returncode == 0 and other.stdout + other.stderr == "", other)
    stranger = hook(root, lead, session="u9", reply="Done.")
    check("U4 the main agent of another session is not blocked for it", stranger.returncode == 0 and stranger.stdout + stranger.stderr == "", stranger)
    out = hook(root, lead, session="u1", reply="The subagent says it is done.")
    check("U5 the lead of that subagent is blocked at its stop and told a subagent changed the files",
          out.returncode == 2 and "no bad word: STALE" in out.stderr and "a subagent of this session" in out.stderr, out)
    out = hook(root, lead, session="u1", reply="The subagent says it is done.")
    check("U6 the lead's report without the state line is blocked again", out.returncode == 2 and "does not show" in out.stderr, out)
    out = hook(root, lead, session="u1", reply="Not verified: no bad word: STALE, the check was not run.")
    check("U7 with the state line the lead passes and the user is told", out.returncode == 0 and "no bad word: STALE" in told(out), out)
    (root / "src/b.txt").write_text("changed later by another program\n", encoding="utf-8")
    out = hook(root, lead, session="u1", reply="Done.")
    check("U8 files changed again by another program after the subagent's stop: the lead is not blocked for them",
          out.returncode == 0 and out.stdout + out.stderr == "", out)
    (root / "src/b.txt").write_text("fine\n", encoding="utf-8")
    hook(root, transcript(root, "worker2.jsonl", time.time() - 5), event="SubagentStop", session="u1", agent="w3", reply="Done.")
    cli(root, "run", "no bad word")
    out = hook(root, lead, session="u1", reply="Done.")
    check("U9 after the check passed on those files the lead is not blocked", out.returncode == 0 and out.stdout + out.stderr == "", out)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    now = time.time()
    lead = transcript(root, "lead.jsonl", now - 60, finished=now - 59, background="true", tool="Agent")
    (root / "src/b.txt").write_text("bad, written by the spawned agent\n", encoding="utf-8")
    out = hook(root, lead, session="r1", reply="Waiting for the teammate.")
    check("B1 a lead whose spawn call carries run_in_background is not blocked for a file the spawned agent wrote later",
          out.returncode == 0 and out.stdout + out.stderr == "", out)
    shell = transcript(root, "shell.jsonl", now - 60, finished=now - 59, background=True)
    out = hook(root, shell, session="r2", reply="Done.")
    check("B2 a command left running in the background still counts as this agent's", out.returncode == 2 and "changed by this agent" in out.stderr, out)


def report(root, main, agent=None, message="Done.", session="p1", tool="SendMessage", kind="message"):
    """Call the hook as Claude Code does before a report tool runs; inside a subagent or teammate when agent is given."""
    data = {"hook_event_name": "PreToolUse", "cwd": str(root), "session_id": session, "transcript_path": str(main),
            "tool_name": tool, "tool_input": {"to": "team-lead", "message": message, "type": kind}}
    if agent:
        data["agent_id"] = agent
    return subprocess.run([sys.executable, GATE], input=json.dumps(data), cwd=root, capture_output=True, text=True)


def denied(out):
    """The reason of a denial, or "" when the call was let through."""
    if out.returncode != 0 or not out.stdout.strip():
        return ""
    decision = json.loads(out.stdout).get("hookSpecificOutput") or {}
    return decision.get("permissionDecisionReason", "") if decision.get("permissionDecision") == "deny" else ""


with tempfile.TemporaryDirectory() as d:
    root = project(d)
    now = time.time()
    main = transcript(root, "main.jsonl", now - 60, finished=now - 59)
    transcript(root, "main/subagents/agent-w1.jsonl", now - 30)            # the teammate's call covers the change
    transcript(root, "main/subagents/agent-w2.jsonl", now - 60, finished=now - 59)   # a teammate that changed nothing
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    out = report(root, main, agent="w1")
    check("P1 a teammate's report without the check state is denied and told how to run the check",
          "no bad word: NEVER RUN" in denied(out) and "Run each with" in denied(out), out)
    out = hook(root, main, session="p1", reply="The teammate has not reported yet.")
    check("P2 after the denial alone the lead is not held: the teammate has not stopped yet", out.returncode == 0 and out.stdout + out.stderr == "", out)
    cli(root, "run", "no bad word")
    out = report(root, main, agent="w1", message="All done, it works.")
    check("P3 the next report that still hides the failed check is denied and told which line to quote",
          "does not show" in denied(out) and "no bad word: FAILED" in denied(out), out)
    line = cli(root, "status").stdout.strip()
    out = report(root, main, agent="w1", message=f"Not done.\nRECEIPT {line}")
    check("P4 a report with the RECEIPT line is let through without output", out.returncode == 0 and out.stdout + out.stderr == "", out)
    out = hook(root, root / "main/subagents/agent-w1.jsonl", event="SubagentStop", session="p1", agent="w1", reply="Done.")
    check("P5 a denial counts as the first block: the teammate's stop without the line gets the second kind of block",
          out.returncode == 2 and "does not show" in out.stderr and "Run each with" not in out.stderr, out)
    out = hook(root, main, session="p1", reply="The teammate has not reported yet.")
    check("P15 once the teammate has reached a stop the lead answers for that state at its own stop",
          out.returncode == 2 and "a subagent of this session" in out.stderr, out)
    out = report(root, main, agent="w1", message="Done, really.")
    check("P6 after three blocks in all the report is let through", out.returncode == 0 and out.stdout == "", out)
    check("P7 a teammate that changed nothing is not denied", denied(report(root, main, agent="w2")) == "" and report(root, main, agent="w2").stdout == "")
    check("P8 the main agent's own message is not denied", report(root, main).stdout == "")
    out = report(root, main, agent="w3")
    check("P9 a teammate whose own transcript is not found is not denied", out.returncode == 0 and out.stdout == "", out)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    now = time.time()
    main = transcript(root, "main.jsonl", now - 60, finished=now - 59)
    own = transcript(root, "main/subagents/agent-w1.jsonl", now - 30)
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    out = report(root, main, agent="w1", session="p10", tool="SubagentHandback")
    check("P10 a subagent's hand-back without the check state is denied", "no bad word: NEVER RUN" in denied(out), out)
    out = report(root, main, agent="w1", session="p11", kind="shutdown_response")
    check("P11 a team protocol message is not denied", out.returncode == 0 and out.stdout == "", out)
    out = report(root, main, agent="w1", session="p12", tool="Bash")
    check("P12 another tool is not denied", out.returncode == 0 and out.stdout == "", out)
    out = report(root, own, agent="w1", session="p13")
    check("P13 an input that already names the teammate's own transcript works the same", "no bad word: NEVER RUN" in denied(out), out)
    (root / ".claude/done-checks.json").unlink()
    out = report(root, main, agent="w1", session="p14")
    check("P14 without a checks file nothing is printed", out.returncode == 0 and out.stdout + out.stderr == "", out)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    now = time.time()
    main = transcript(root, "main.jsonl", now - 60, finished=now - 59)
    own = transcript(root, "main/subagents/agent-w1.jsonl", now - 30)
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    report(root, main, agent="w1", session="p17")
    cli(root, "run", "no bad word")
    waiting = hook(root, main, session="p17", reply="Waiting for the teammate.")
    check("P17 denied, then the check failed, the teammate still working: the lead is not held", waiting.returncode == 0 and waiting.stdout + waiting.stderr == "", waiting)
    out = hook(root, own, event="SubagentStop", session="p17", agent="w1", reply="Not done. no bad word: FAILED, see the receipt.")
    check("P18 the teammate's stop with the state line passes without output", out.returncode == 0 and out.stdout == "", out)
    out = hook(root, main, session="p17", reply="The teammate is finished.")
    check("P19 after that unblocked stop the lead is held for the state the teammate left",
          out.returncode == 2 and "no bad word: FAILED" in out.stderr and "a subagent of this session" in out.stderr, out)
    out = report(root, main, agent="w1", session="p17", message="Done, again.")
    held = hook(root, main, session="p17", reply="Still nothing new from the teammate.")
    check("P16 a later denial does not undo that: the lead is still held", denied(out) != "" and held.returncode == 2, held)

with tempfile.TemporaryDirectory() as d:
    root = project(d)
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)                       # changed long before either agent's tool call
    cli(root, "run", "no bad word")                 # another agent runs the check now and it fails
    now = time.time()
    looking = transcript(root, "looking.jsonl", now - 1, tool="ListAgents")
    out = hook(root, looking, session="k1", reply="Waiting for the teammate.")
    check("K1 an agent whose only call at that moment is not a command did not run the failing check: not blocked",
          out.returncode == 0 and out.stdout + out.stderr == "", out)
    running = transcript(root, "running.jsonl", now - 1)
    out = hook(root, running, session="k2", reply="Done.")
    check("K2 an agent whose command ran at that moment is held for the failing check", out.returncode == 2 and "no bad word: FAILED" in out.stderr, out)

# Claude Code fires SubagentStop for its own internal agents too (prompt suggestions, side questions). They have no
# transcript file and change nothing; the gate must not block them or hold the main agent for them.
with tempfile.TemporaryDirectory() as d:
    root = project(d)
    (root / "src/b.txt").write_text("bad\n", encoding="utf-8")
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)                       # changed long before this session
    quiet = transcript(root, "quiet.jsonl", time.time() - 5, tools=False)
    out = hook(root, root / "none.jsonl", event="SubagentStop", session="n1", agent="internal1")
    check("I1 a subagent stop whose transcript file does not exist is not blocked while a check is pending",
          out.returncode == 0 and out.stdout + out.stderr == "", out)
    check("I2 and no gate record is written for it", not (root / ".claude/receipts/gate").exists())
    data = {"hook_event_name": "SubagentStop", "cwd": str(root), "session_id": "n1", "transcript_path": str(quiet),
            "agent_id": "internal2", "agent_type": ""}
    out = subprocess.run([sys.executable, GATE], input=json.dumps(data), cwd=root, capture_output=True, text=True)
    check("I3 a subagent stop that names no transcript at all: the same",
          out.returncode == 0 and out.stdout + out.stderr == "" and not (root / ".claude/receipts/gate").exists(), out)
    out = hook(root, quiet, session="n1", reply="OK")
    check("I4 the main agent that changed nothing is not held after those stops", out.returncode == 0 and out.stdout + out.stderr == "", out)
    (root / "src/b.txt").write_text("bad again\n", encoding="utf-8")
    worker = transcript(root, "n1/subagents/agent-w1.jsonl", time.time() - 2)
    out = hook(root, worker, event="SubagentStop", session="n1", agent="w1")
    check("I5 a subagent with a transcript that changed the file is blocked as before", out.returncode == 2 and "no bad word: NEVER RUN" in out.stderr, out)
    out = hook(root, quiet, session="n1", reply="OK")
    check("I6 and the main agent is held for what that subagent left", out.returncode == 2 and "a subagent of this session" in out.stderr, out)


def wake(root, transcript, session, agent, event="SubagentStop"):
    """Call the wake mode as Claude Code does beside the stop gate (registered on SubagentStop with asyncRewake);
    returns the finished process and how long it ran."""
    data = {"hook_event_name": event, "cwd": str(root), "session_id": session, "agent_id": agent,
            "agent_transcript_path": str(transcript), "agent_type": "general-purpose"}
    begun = time.time()
    out = subprocess.run([sys.executable, GATE, "wake"], input=json.dumps(data), cwd=root, capture_output=True, text=True)
    return out, time.time() - begun


def outcome(record):
    """What the stop gate recorded for a subagent's last stop, or None when there is no record."""
    return json.loads(record.read_text(encoding="utf-8"))["outcome"] if record.is_file() else None


# The wake mode: after the stop gate let a subagent stop with a check still pending, it exits 2 so that Claude Code
# wakes the main agent (a main agent that ended its turn before the subagent stopped is otherwise not held).
with tempfile.TemporaryDirectory() as d:
    root = project(d)
    for name in ("src/a.txt", "src/b.txt"):
        age(root / name, 600)
    cli(root, "run", "no bad word")
    worker = transcript(root, "w1/subagents/agent-w1.jsonl", time.time() - 30)
    (root / "src/b.txt").write_text("bad, written by the subagent\n", encoding="utf-8")
    record = root / ".claude/receipts/wake/w1-w1.json"
    blocked = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="Done.")
    out, _ = wake(root, worker, "w1", "w1")
    check("W1 a subagent stop that the gate blocked does not wake the main agent",
          blocked.returncode == 2 and outcome(record) == "blocked" and out.returncode == 0 and out.stdout + out.stderr == "", out)
    passed = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="no bad word: STALE, I could not fix it.")
    out, _ = wake(root, worker, "w1", "w1")
    check("W2 a subagent stop that passed with a check still pending wakes the main agent with the check's line",
          passed.returncode == 0 and outcome(record) == "released" and out.returncode == 2
          and "no bad word: STALE" in out.stderr and "subagent" in out.stderr and out.stdout == "", out)
    # Seen in a real session (2026-12-11): with a subagent that the main agent waits for, Claude Code hands the wake text
    # to the subagent itself, which stops again in the same state; a second wake for that state made a loop of 9 rounds.
    woken = root / ".claude/receipts/wake/w1-w1.woken.json"
    same = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="no bad word: STALE, still not fixed.")
    out, _ = wake(root, worker, "w1", "w1")
    check("W10 a further stop of the same subagent in the same file state does not wake a second time",
          same.returncode == 0 and outcome(record) == "released" and woken.is_file()
          and out.returncode == 0 and out.stdout + out.stderr == "", out)
    (root / "src/b.txt").write_text("bad again, another text by the subagent\n", encoding="utf-8")
    blocked = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="Done.")
    passed = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="no bad word: STALE, I could not fix it.")
    out, _ = wake(root, worker, "w1", "w1")
    check("W11 a stop of that subagent in a new file state wakes again",
          blocked.returncode == 2 and passed.returncode == 0 and outcome(record) == "released" and out.returncode == 2
          and "no bad word: STALE" in out.stderr, (blocked, passed, out))
    lead = hook(root, transcript(root, "w1-lead.jsonl", time.time() - 90, finished=time.time() - 89), session="w1", reply="OK")
    check("W3 the woken main agent is then held for what the subagent left", lead.returncode == 2 and "a subagent of this session" in lead.stderr, lead)
    (root / "src/b.txt").write_text("ok\n", encoding="utf-8")
    cli(root, "run", "no bad word")
    again = hook(root, worker, event="SubagentStop", session="w1", agent="w1", reply="Fixed.")
    out, _ = wake(root, worker, "w1", "w1")
    check("W4 a later stop of the same subagent with nothing pending clears the record and does not wake",
          again.returncode == 0 and outcome(record) == "clear" and out.returncode == 0 and out.stdout + out.stderr == "", out)
    check("W12 and the note of what was announced is removed with it", not woken.exists(), woken)
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps({"outcome": "released", "at": time.time() - 60, "lines": ["no bad word: STALE"]}), encoding="utf-8")
    out, _ = wake(root, worker, "w1", "w1")
    check("W5 a record left by an earlier stop does not wake", out.returncode == 0 and out.stdout + out.stderr == "", out)
    quiet = transcript(root, "w1/subagents/agent-w2.jsonl", time.time() - 300, finished=time.time() - 299)
    clean = hook(root, quiet, event="SubagentStop", session="w1", agent="w2", reply="Done.")
    check("W6 a subagent stop with nothing pending writes no wake record",
          clean.returncode == 0 and not (root / ".claude/receipts/wake/w1-w2.json").exists(), clean)
    out, took = wake(root, root / "missing.jsonl", "w1", "w3")
    check("W7 a subagent stop without a transcript file (Claude Code's internal agents) does not wake, at once",
          out.returncode == 0 and out.stdout + out.stderr == "" and took < 1.5, (out, took))
    out, took = wake(root, worker, "w1", "w1", event="Stop")
    check("W8 the wake mode acts only on SubagentStop", out.returncode == 0 and out.stdout + out.stderr == "" and took < 1.5, (out, took))

with tempfile.TemporaryDirectory() as d:
    root = project(d, with_config=False)
    worker = transcript(root, "w9/subagents/agent-w1.jsonl", time.time() - 30)
    out, took = wake(root, worker, "w9", "w1")
    check("W9 a project without a checks file: the wake mode does nothing, at once",
          out.returncode == 0 and out.stdout + out.stderr == "" and took < 1.5 and not (root / ".claude").exists(), (out, took))

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
