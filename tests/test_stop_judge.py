"""Unit tests for the Stop hook stop_judge.py (what the judge is sent; no model call is made).

Usage: uv run --no-project python test_stop_judge.py <path of stop_judge.py>
"""
import importlib.util
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location("stop_judge", sys.argv[1])
sj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sj)
sj.RUN_LOG = Path(tempfile.mkdtemp()) / "runs.jsonl"  # the tests never write into the real run log
os.environ["CLAUDE_PLUGIN_OPTION_STOP_JUDGE"] = "true"  # the judge runs only when the plugin option is on; see S1-S6
results = []

LESSONS = """# Lessons Learned

## How to use this file
- Text before the entries, with a line that looks like one: - Check: reply

## Entries

### Reply entry
- Mistake: a reply mistake.
- Rule: the reply rule.
- Check: reply
- Seen: first 2026-01-01, last 2026-01-02, 2 dates
- Enforced by: the judge.

### Action entry
- Mistake: an action mistake.
- Rule: the action rule.
- Check: action
- Seen: first 2026-01-03, last 2026-01-03, 1 date
- Enforced by: none yet.

### Second reply entry
- Mistake: another reply mistake.
- Rule: another reply rule.
- Check: reply
- Seen: first 2026-01-04, last 2026-01-04, 1 date
"""

HISTORY = """# Lessons history

Notes under the same headings as the lessons file.

### Reply entry
- Seen: 2026-01-01 (1); the reply note with its own sentence.
- Seen also: 2026-01-02 (1)

### Action entry
- Seen: 2026-01-03 (1); the action note.

### Entry that is gone
- Seen: 2026-01-05 (1); the orphan note.
"""


def check(name, ok):
    results.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'} {name}")


out = sj.reply_rules(LESSONS, HISTORY)
check("R1 a reply entry keeps every line of its own, then its notes from the history file",
      "### Reply entry\n- Mistake: a reply mistake.\n- Rule: the reply rule.\n- Check: reply\n"
      "- Seen: first 2026-01-01, last 2026-01-02, 2 dates\n- Enforced by: the judge.\n"
      "- Seen: 2026-01-01 (1); the reply note with its own sentence.\n- Seen also: 2026-01-02 (1)" in out)
check("R2 an action entry and its notes are dropped",
      "Action entry" not in out and "the action rule" not in out and "the action note" not in out)
check("R3 text before the first entry of either file is dropped",
      "How to use" not in out and "Text before" not in out and "Notes under" not in out)
check("R4 every reply entry is kept, in order",
      [line for line in out.splitlines() if line.startswith("### ")] == ["### Reply entry", "### Second reply entry"])
check("R5 a note whose entry is gone is dropped", "orphan note" not in out)
check("R6 a reply entry without notes is kept as it is",
      out.endswith("### Second reply entry\n- Mistake: another reply mistake.\n- Rule: another reply rule.\n- Check: reply\n"
                   "- Seen: first 2026-01-04, last 2026-01-04, 1 date"))
check("R7 no history text: the reply entries alone", "the reply rule." in sj.reply_rules(LESSONS) and "reply note" not in sj.reply_rules(LESSONS))
check("R8 a file with no entries gives an empty text", sj.reply_rules("# Lessons Learned\n\nNothing yet.\n") == "")
sample = Path(__file__).resolve().parent.parent / "samples/rules/lessons.md"
check("R9 the sample lessons file of this repository holds no entry yet: an empty text", sj.reply_rules(sample.read_text(encoding="utf-8")) == "")

# The call itself: reply entries with notes in the prompt, prompt caching off, the verdict passed through.
calls = []
answers = []  # what the next calls print, first in first out; a call beyond the list passes the reply


def fake_run(command, **kwargs):
    calls.append((command, kwargs))
    answer = answers.pop(0) if answers else {"structured_output": {"ok": True}}
    return SimpleNamespace(stdout=answer if isinstance(answer, str) else json.dumps(answer))


with tempfile.TemporaryDirectory() as d:
    (Path(d) / "lessons.md").write_text(LESSONS, encoding="utf-8")
    (Path(d) / "history.md").write_text(HISTORY, encoding="utf-8")
    transcript = Path(d) / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    sj.LESSONS = Path(d) / "lessons.md"
    sj.HISTORY = Path(d) / "history.md"
    sj.subprocess = SimpleNamespace(run=fake_run)
    data = {"transcript_path": str(transcript), "last_assistant_message": "The reply."}
    verdict = sj.judge(data)
    sj.HISTORY = Path(d) / "missing.md"
    sj.judge(data)
command, kwargs = calls[0]
check("J1 the verdict of the call is returned", verdict == {"ok": True})
check("J2 the call turns prompt caching off", kwargs["env"].get("DISABLE_PROMPT_CACHING") == "1")
check("J3 the call keeps the rest of the environment", "PATH" in kwargs["env"])
check("J4 the prompt holds the reply rule and its note, and no action entry",
      "the reply rule." in kwargs["input"] and "the reply note" in kwargs["input"] and "the action rule" not in kwargs["input"])
check("J5 the prompt still holds the final reply", "<final_reply>\nThe reply.\n</final_reply>" in kwargs["input"])
check("J6 the judge still runs without tools or settings",
      command[command.index("--tools") + 1] == "" and command[command.index("--setting-sources") + 1] == "")
check("J7 a missing history file: the call is still made with the reply rules",
      len(calls) == 2 and "the reply rule." in calls[1][1]["input"] and "the reply note" not in calls[1][1]["input"])

# A short reply made while background work is in flight is not judged; every other reply is.
TASK = [{"id": "t1", "type": "teammate", "status": "running", "description": "worker"}]


def run_main(data):
    """Run the hook's main on one hook input; return its exit code and how many judge calls it made."""
    before = len(calls)
    sys.stdin = io.StringIO(json.dumps(data))
    try:
        code = sj.main()
    finally:
        sys.stdin = sys.__stdin__
    return code, len(calls) - before


with tempfile.TemporaryDirectory() as d:
    (Path(d) / "lessons.md").write_text(LESSONS, encoding="utf-8")
    transcript = Path(d) / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    sj.LESSONS = Path(d) / "lessons.md"
    base = {"transcript_path": str(transcript), "background_tasks": TASK}
    check("W1 a short reply while a background task is in flight is a waiting reply",
          sj.waiting_reply({**base, "last_assistant_message": "Waiting for worker."}))
    check("W2 the limit is the reply length: 299 characters yes, 300 no",
          sj.waiting_reply({**base, "last_assistant_message": "가" * 299})
          and not sj.waiting_reply({**base, "last_assistant_message": "가" * 300}))
    check("W3 nothing in flight, or a hook input without the field (older versions): not a waiting reply",
          not sj.waiting_reply({**base, "background_tasks": [], "last_assistant_message": "Done."})
          and not sj.waiting_reply({"transcript_path": str(transcript), "last_assistant_message": "Done."}))
    check("W4 a scheduled wakeup alone is not background work in flight",
          not sj.waiting_reply({**base, "background_tasks": [], "session_crons": [{"id": "c1"}], "last_assistant_message": "Done."}))
    check("W5 the hook makes no judge call for a waiting reply and lets it pass",
          run_main(dict(base, last_assistant_message="Waiting for worker.")) == (0, 0))
    check("W6 a long reply while a task is in flight is judged as before",
          run_main(dict(base, last_assistant_message="x" * 300)) == (0, sj.JUDGE_RUNS))
    check("W7 a short reply with nothing in flight is judged as before",
          run_main({"transcript_path": str(transcript), "background_tasks": [], "last_assistant_message": "Done."}) == (0, sj.JUDGE_RUNS))

    # A teammate that has gone idle stays listed as a running task; its idle notice in the transcript says it is done.
    def record(*lines):
        transcript.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        return {"transcript_path": str(transcript), "last_assistant_message": "worker is idle; its report is unchanged."}

    def notice(name, idle):
        body = '{"type":"idle_notification","from":"%s"}' % name if idle else "greet.py is changed."
        return {"type": "user", "timestamp": "2026-01-01T00:00:00Z", "message": {
            "content": f'Another Claude session sent a message:\n<teammate-message teammate_id="{name}" color="blue">\n{body}\n</teammate-message>'}}

    def sent(name):
        return {"type": "assistant", "timestamp": "2026-01-01T00:00:01Z", "message": {"content": [
            {"type": "tool_use", "id": "s1", "name": "SendMessage", "input": {"to": name, "message": "One more thing."}}]}}

    SHELL = {"id": "t2", "type": "shell", "status": "running", "command": "sleep 60"}
    check("W8 the only task is a teammate that sent its idle notice: not a waiting reply",
          not sj.waiting_reply(dict(record(notice("worker", False), notice("worker", True)), background_tasks=TASK)))
    check("W9 the teammate got a new message after its idle notice: a waiting reply again",
          sj.waiting_reply(dict(record(notice("worker", True), sent("worker")), background_tasks=TASK)))
    check("W10 the teammate sent a message after its idle notice (it is working again): a waiting reply",
          sj.waiting_reply(dict(record(notice("worker", True), notice("worker", False)), background_tasks=TASK)))
    check("W11 an idle teammate and a shell command in flight: a waiting reply",
          sj.waiting_reply(dict(record(notice("worker", True)), background_tasks=TASK + [SHELL])))
    check("W12 two teammates, one idle: a waiting reply; both idle: not",
          sj.waiting_reply(dict(record(notice("a", True)), background_tasks=TASK + TASK))
          and not sj.waiting_reply(dict(record(notice("a", True), notice("b", True)), background_tasks=TASK + TASK)))
    check("W13 the hook judges a short reply once the only teammate is idle",
          run_main(dict(record(notice("worker", True)), background_tasks=TASK)) == (0, sj.JUDGE_RUNS))

# The run log: one line per hook run with what was decided and what each judge call cost; it changes no decision.
CALL = {"total_cost_usd": 0.25, "num_turns": 2, "duration_ms": 9000,
        "usage": {"input_tokens": 100, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 3, "output_tokens": 40}}


def logged(data):
    """Run the hook on one input with an empty run log; return its exit code and the log's lines."""
    if sj.RUN_LOG.exists():
        sj.RUN_LOG.unlink()
    code, _ = run_main(data)
    return code, [json.loads(line) for line in sj.RUN_LOG.read_text(encoding="utf-8").splitlines()] if sj.RUN_LOG.exists() else []


with tempfile.TemporaryDirectory() as d:
    (Path(d) / "lessons.md").write_text(LESSONS, encoding="utf-8")
    transcript = Path(d) / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    sj.LESSONS = Path(d) / "lessons.md"
    reply = {"transcript_path": str(transcript), "session_id": "s1", "cwd": "/work/project", "last_assistant_message": "The secret reply text."}
    answers[:] = [dict(CALL, structured_output={"ok": True})] * sj.JUDGE_RUNS
    code, lines = logged(reply)
    check("L1 a reply that passes: one line, outcome pass, one entry per judge call with its cost and tokens",
          code == 0 and len(lines) == 1 and lines[0]["outcome"] == "pass" and lines[0]["runs"] == [
              {"ok": True, "cost_usd": 0.25, "input_tokens": 123, "output_tokens": 40, "turns": 2, "ms": 9000}] * sj.JUDGE_RUNS)
    check("L2 the line names the session, the working folder and the reply's length, and holds no reply text",
          len(lines) == 1 and lines[0]["session"] == "s1" and lines[0]["cwd"] == "/work/project" and lines[0]["reply_chars"] == 22
          and "secret" not in json.dumps(lines[0]) and lines[0]["at"][:2] == "20" and lines[0]["seconds"] >= 0)
    answers[:] = [dict(CALL, structured_output={"ok": False, "reason": "no source"})] * sj.JUDGE_RUNS
    code, lines = logged(reply)
    check("L3 a reply that every call fails: blocked as before, outcome block",
          code == 2 and len(lines) == 1 and lines[0]["outcome"] == "block" and [run["ok"] for run in lines[0]["runs"]] == [False] * sj.JUDGE_RUNS)
    answers[:] = [dict(CALL, structured_output={"ok": False, "reason": "no source"})] + [dict(CALL, structured_output={"ok": True})] * (sj.JUDGE_RUNS - 1)
    code, lines = logged(reply)
    check("L4 calls that disagree: blocked as before, and the line shows which calls passed the reply",
          code == 2 and len(lines) == 1 and lines[0]["outcome"] == "block"
          and sorted(run["ok"] for run in lines[0]["runs"]) == [False] + [True] * (sj.JUDGE_RUNS - 1))
    code, lines = logged(dict(reply, stop_hook_active=True))
    check("L5 a reply written because a Stop hook made Claude continue: outcome skip, no judge call",
          code == 0 and len(lines) == 1 and lines[0]["outcome"] == "skip: stop_hook_active" and lines[0]["runs"] == [])
    code, lines = logged(dict(reply, background_tasks=TASK))
    check("L6 a waiting reply: outcome skip, no judge call",
          code == 0 and len(lines) == 1 and lines[0]["outcome"] == "skip: waiting reply" and lines[0]["runs"] == [])
    answers[:] = ["not JSON"] * sj.JUDGE_RUNS
    code, lines = logged(reply)
    check("L7 every call broken: the reply passes as before, outcome no verdict",
          code == 0 and len(lines) == 1 and lines[0]["outcome"] == "no verdict" and lines[0]["runs"] == [])
    answers[:] = ["not JSON"] + [dict(CALL, structured_output={"ok": False, "reason": "no source"})] * (sj.JUDGE_RUNS - 1)
    code, lines = logged(reply)
    check("L8 one call broken and the rest fail the reply: blocked as before, the line holds the calls that came back",
          code == 2 and len(lines) == 1 and lines[0]["outcome"] == "block" and len(lines[0]["runs"]) == sj.JUDGE_RUNS - 1)
    answers[:] = [{"structured_output": {"ok": True}}] * sj.JUDGE_RUNS
    code, lines = logged(reply)
    check("L9 a call output without cost fields (an older CLI): the line is still written",
          code == 0 and len(lines) == 1 and lines[0]["runs"][0] == {"ok": True, "cost_usd": None, "input_tokens": 0, "output_tokens": None, "turns": None, "ms": None})
    kept, sj.RUN_LOG = sj.RUN_LOG, transcript / "inside-a-file.jsonl"
    answers[:] = [dict(CALL, structured_output={"ok": False, "reason": "no source"})] * sj.JUDGE_RUNS
    code, _ = run_main(reply)
    passed, _ = run_main(reply)
    sj.RUN_LOG = kept
    check("L10 a run log that cannot be written changes no decision: a failed reply is blocked, a passed one passes", (code, passed) == (2, 0))

# A user without a lessons file: the judge is still asked, with an empty lessons block.
with tempfile.TemporaryDirectory() as d:
    transcript = Path(d) / "t.jsonl"
    transcript.write_text("", encoding="utf-8")
    sj.LESSONS = Path(d) / "no-lessons.md"
    sj.HISTORY = Path(d) / "no-history.md"
    reply = {"transcript_path": str(transcript), "session_id": "s2", "cwd": "/work/project", "last_assistant_message": "The reply."}
    answers[:] = [dict(CALL, structured_output={"ok": False, "reason": "no source"})] * sj.JUDGE_RUNS
    before = len(calls)
    code, lines = logged(reply)
    prompts = [kwargs["input"] for _, kwargs in calls[before:]]
    check("N1 no lessons file: every judge call is made with an empty lessons block, and its verdict counts",
          code == 2 and len(prompts) == sj.JUDGE_RUNS and all("<lessons_file>\n\n</lessons_file>" in p for p in prompts)
          and len(lines) == 1 and lines[0]["outcome"] == "block")

    # The plugin option: the judge costs money per reply, so it runs only when the user switched it on.
    for name, value, on in (("S1 the option is not set", None, False), ("S2 the option is false", "false", False),
                            ("S3 the option is empty", "", False), ("S4 the option is true", "true", True),
                            ("S5 the option is TRUE", "TRUE", True), ("S6 the option is 1", "1", True)):
        os.environ.pop("CLAUDE_PLUGIN_OPTION_STOP_JUDGE", None)
        if value is not None:
            os.environ["CLAUDE_PLUGIN_OPTION_STOP_JUDGE"] = value
        answers[:] = [dict(CALL, structured_output={"ok": False, "reason": "no source"})] * sj.JUDGE_RUNS
        if sj.RUN_LOG.exists():
            sj.RUN_LOG.unlink()
        code, made = run_main(reply)
        written = len(sj.RUN_LOG.read_text(encoding="utf-8").splitlines()) if sj.RUN_LOG.exists() else 0
        wanted = (2, sj.JUDGE_RUNS, 1) if on else (0, 0, 0)
        check(f"{name}: {'judged and blocked' if on else 'exit 0 at once, no judge call, no log line'}", (code, made, written) == wanted)

# What the judge is shown of the record: everything up to the final reply, and never less than the current turn.
def transcript_of(*entries):
    """Write a session record of (type, content) pairs and return its path."""
    path = Path(tempfile.mkdtemp()) / "record.jsonl"
    path.write_text("".join(json.dumps({"type": kind, "timestamp": f"2026-01-01T00:00:{i:02d}Z", "message": {"content": content}}) + "\n"
                            for i, (kind, content) in enumerate(entries)), encoding="utf-8")
    return str(path)


def edit_call(name):
    return [{"type": "tool_use", "name": "Edit", "input": {"file_path": name}}]


def said(text):
    return ("assistant", [{"type": "text", "text": text}])


SAME_START = "Done: the line was added to the end of the file that the request named, "  # longer than 60 characters
first, second = SAME_START + "a.md.", SAME_START + "b.md."
turns = [("user", "edit a.md"), ("assistant", edit_call("a.md")), ("user", [{"type": "tool_result", "content": "updated"}]), said(first),
         ("user", "edit b.md"), ("assistant", edit_call("b.md")), ("user", [{"type": "tool_result", "content": "updated"}])]
shown = sj.transcript_text(transcript_of(*turns), second)
check("T1 the final reply is not in the record yet and an earlier reply starts with the same words: nothing of the current turn is cut",
      shown.count("[tool call Edit]") == 2 and '"b.md"' in shown)
shown = sj.transcript_text(transcript_of(*turns, said(second), ("user", "a later message")), second)
check("T2 the final reply is in the record: the text ends with it, and a message that landed after it is cut",
      shown.endswith(second) and "a later message" not in shown and shown.count("[tool call Edit]") == 2)
shown = sj.transcript_text(transcript_of(*turns, said(first), ("user", "a later message")), first)
check("T3 two replies with the same text: the cut is at the last one", shown.count("[tool call Edit]") == 2 and "a later message" not in shown)
check("T4 the current turn is marked before its first message",
      "[the current turn starts with the next message]\n\n[2026-01-01T00:00:04Z] USER: edit b.md" in sj.transcript_text(transcript_of(*turns, said(second)), second))

print(f"{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
