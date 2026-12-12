"""Background Stop judge of the micro-belt plugin, registered in hooks/hooks.json as an asyncRewake Stop command hook.

The judge calls a model for every judged reply, which the user pays for, so it runs only when the plugin option
`stop_judge` is on (Claude Code hands the option to this process as the environment variable named in SWITCH);
otherwise the hook exits 0 at once and writes nothing.

Run as an asyncRewake Stop command hook. Reads the hook input on stdin, asks a settings-free Claude to judge the final
reply against the reply rules and the transcript, exits 0 when the reply passes (nothing is shown) and exits 2 with the
reason on stderr when it fails (Claude Code wakes Claude with that reason). Any error exits 0 (fails open) and is logged.

Every run appends one JSON line to the run log (RUN_LOG): the time, the session, its working folder, the reply's length,
what was decided (pass, block, a skip, no verdict, error), how long it took and, per judge call that came back, its
verdict, cost and tokens. The judge's own calls leave no session record, so this log is the only place their cost and
the agreement of the parallel calls can be counted. The log holds no reply text and changes no decision.

The reply rules of criterion 5 come from the user's own lessons file (LESSONS; `samples/rules/lessons.md` of this
repository shows its format). Without that file the judge checks criteria 1 to 4 only.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODEL = "claude-sonnet-5-5"
LESSONS = Path.home() / ".claude/rules/lessons.md"
HISTORY = Path.home() / ".claude/lessons-history.md"  # dated notes per entry; outside rules/, so no session loads it
TRANSCRIPT_CHARS = 200000
TOOL_RESULT_CHARS = 20000
CONTEXT_CHARS = 60000
JUDGE_RUNS = 2
WAITING_REPLY_CHARS = 300  # a reply shorter than this, made while background work is in flight, is not judged
# One line per run of this hook (see the module text), in the plugin's data folder, which is kept across updates.
RUN_LOG = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".claude") / "stop-judge-runs.jsonl"
SWITCH = "CLAUDE_PLUGIN_OPTION_STOP_JUDGE"
LOG = os.environ.get("JUDGE_LOG")
INNER_DEBUG = os.environ.get("JUDGE_INNER_DEBUG")
SCHEMA = '{"type":"object","properties":{"ok":{"type":"boolean"},"reason":{"type":"string"}},"required":["ok"]}'

RULES = """You check the final reply of a coding assistant before it stops.

Return {"ok": true} if the final reply makes no technical claim (a greeting, a short acknowledgement, or a plain question with no claim in it).

Otherwise return {"ok": false, "reason": "<what is missing>"} if any of these fails. Criteria 1, 2 and 4 apply to every reply, including answers, advice, plans, summaries and questions to the user.
1. Each technical claim, conclusion or summary states its source (file path and line, command and its output, or documentation URL) or is written as "cannot be checked" with the reason why no check is technically possible. A BLOCKED item that states what was checked with its evidence, what blocks the rest and what is needed counts as that line.
2. Each test result gives an exact count and scope (for example 3/5 runs), and any conclusion beyond that result is written as "cannot be checked" with the reason, reported as such a BLOCKED item, or left out.
3. Only when the reply reports code changes or debugging made in this turn: it has a completion report: objective or root cause, changes made, checks actually run with results, remaining issues.
4. A problem, conflict or finding that came from another agent, subagent, tool or audit is reported together with the check made on it (the source lines and the user's recorded decision on that point), or is written as "cannot be checked" with the reason. A reply that asks the user to decide on such a finding without stating that check fails.
5. In the lessons file below, take only the entries whose "Check:" line says reply. The final reply must not break the "Rule:" line of any such entry; name each broken entry.

Use the session context and the transcript as the evidence: a cited line, count or output must match what the tool results in the transcript or the session's instruction files show. The session context is what the assistant was given at start (its working directory and instruction files); your own working directory and environment are not the session's. Judge the final reply only; earlier replies are context. The reason must name exactly what is missing. The checker cuts long tool results and the oldest part of a long transcript and marks each cut with "[cut by the checker". When a cited line, count or output could lie in a cut part, do not fail the reply because you cannot see it; fail it only when the visible evidence contradicts it or when the reply gives no source and no "cannot be checked" line at all. Criterion 3 covers code only: edits to documents, records, notes or memory files are not code changes. It covers only code the assistant itself changed with its own tools in this turn (the part of the transcript after the line "[the current turn starts with the next message]"); code changes made by a teammate or subagent and reported by the assistant fall under criterion 4. The lessons entry "Correction replies that drift" applies only to a reply that answers a Stop-check finding. A reply must not list items as not reviewed, not checked, not tested, not run, not done or unverified when the transcript shows this session could do them (a file it can read, a command it can run, a record it can open); fail it and name each item. An item may stay open only in two cases: checking it is technically impossible and the reply says "cannot be checked" with the reason; or it needs the user's permission or decision, an unapproved change, real users or an outside party, and the reply names that reason or asks the user for it as a yes/no question. Each transcript line starts with its time (UTC); a status taken from an earlier line must not be stated as current without its time. A figure that follows by simple arithmetic from numbers or lists visible in the transcript (for example a count minus items the transcript lists) is sourced; do not ask for a separate recount. A claim about what an image shows is sourced when the transcript shows that image opened in this session and the reply identifies it (file name, or the screen and width); do not fail it only because you cannot see the image. A reply that only acknowledges a message from a teammate, subagent or background task (for example "message received") and makes no claim passes; do not ask it to report results, checks or open items."""


def log(text):
    if LOG:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {text}\n")


def block_text(block):
    """One transcript content block as plain text."""
    kind = block.get("type")
    if kind == "text":
        return block.get("text", "")
    if kind == "tool_use":
        text = json.dumps(block.get('input'), ensure_ascii=False)
        if len(text) > TOOL_RESULT_CHARS:
            text = f"{text[:TOOL_RESULT_CHARS]}\n[cut by the checker: {len(text) - TOOL_RESULT_CHARS} more characters]"
        return f"[tool call {block.get('name')}] {text}"
    if kind == "tool_result":
        content = block.get("content")
        if isinstance(content, list):
            # Images reach the assistant but not this checker; mark them so an image view is not read as empty output.
            content = "\n".join("[image shown to the assistant; the checker cannot see it]" if c.get("type") == "image"
                                else c.get("text", "") for c in content if isinstance(c, dict))
        content = str(content)
        if len(content) > TOOL_RESULT_CHARS:
            content = f"{content[:TOOL_RESULT_CHARS]}\n[cut by the checker: {len(content) - TOOL_RESULT_CHARS} more characters]"
        return f"[tool result] {content}"
    return ""


def entries(path):
    for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            yield entry


def session_context(path):
    """What the session was given at start: its environment (working directory) and its instruction files."""
    parts = []
    for entry in entries(path):
        attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
        if not isinstance(attachment, dict):
            continue
        if attachment.get("type") == "environment":
            parts.append(f"[environment] {json.dumps(attachment.get('snapshot'), ensure_ascii=False)}")
        elif attachment.get("type") == "instructions":
            for f in attachment.get("files") or []:
                parts.append(f"[instruction file {f.get('path')}]\n{f.get('content', '')}")
    return "\n\n".join(parts)[:CONTEXT_CHARS]


def transcript_text(path, final_reply=""):
    """The conversation as text up to the final reply, keeping the most recent part."""
    lines = []
    for entry in entries(path):
        attachment = entry.get("attachment") if entry.get("type") == "attachment" else None
        # Messages that arrive while the assistant is working (the user's own words, or a Stop-judge result) are stored
        # as queued_command attachments, not as user messages.
        if isinstance(attachment, dict) and attachment.get("type") == "queued_command" and attachment.get("prompt"):
            origin = (attachment.get("origin") or {}).get("kind", "unknown")
            lines.append(f"[{entry.get('timestamp')}] USER (sent during the turn, origin {origin}): {attachment['prompt']}")
            continue
        # Background agent status notes are shown to the assistant and can be the source of a status claim.
        if isinstance(attachment, dict) and attachment.get("type") == "task_status":
            lines.append(f"[background task status at {entry.get('timestamp')}] {attachment.get('description')}: "
                         f"{attachment.get('status')}; {attachment.get('deltaSummary', '')}")
            continue
        message = entry.get("message")
        if entry.get("type") not in ("user", "assistant") or not isinstance(message, dict):
            continue
        content = message.get("content")
        blocks = [{"type": "text", "text": content}] if isinstance(content, str) else content or []
        text = "\n".join(block_text(b) for b in blocks if isinstance(b, dict)).strip()
        if text:
            lines.append(f"[{entry.get('timestamp')}] {entry['type'].upper()}: {text}")
    # Messages can land in the transcript after the reply and before this hook reads it; they are not its context.
    # The transcript is written with a delay and may not hold the final reply yet (hooks reference, transcript_path),
    # so only an entry with the whole reply text is the reply: its first words alone also match an earlier reply that
    # began alike, and the cut then removed the current turn.
    reply = final_reply.strip()
    ends = [i for i, line in enumerate(lines) if reply and line.split("] ", 1)[-1] == f"ASSISTANT: {reply}"]
    if ends:
        lines = lines[:ends[-1] + 1]
    # "Made in this turn" (criterion 3) needs the turn boundary: the last user message that is not a tool result.
    for i in range(len(lines) - 2, -1, -1):
        body = lines[i].split("] ", 1)[-1]
        if body.startswith("USER: ") and not body.startswith("USER: [tool result]"):
            lines.insert(i, "[the current turn starts with the next message]")
            break
    text = "\n\n".join(lines)
    if len(text) > TRANSCRIPT_CHARS:
        text = "[cut by the checker: earlier part of the transcript]\n" + text[-TRANSCRIPT_CHARS:]
    return text


def entry_lines(text):
    """Each "### " entry of a lessons-style file as its non-empty lines, the heading text first."""
    entries_ = [[line for line in entry.splitlines() if line.strip()] for entry in text.split("\n### ")[1:]]
    return [lines for lines in entries_ if lines]


def reply_rules(text, history=""):
    """The lessons entries the judge checks (Check: reply), each followed by its dated notes from the history file.

    Criterion 5 reads only these. The action entries and the how-to section, which it skips, were 39% of the lessons
    file's characters on 2026-12-03. The dated notes stay: without them the judge passed a reply it had failed before
    (3 of 12 replayed verdicts passed without the notes, 0 of 12 with them)."""
    notes = {lines[0]: lines[1:] for lines in entry_lines(history)}
    kept = []
    for lines in entry_lines(text):
        if any(line.strip() == "- Check: reply" for line in lines):
            kept.append("\n".join([f"### {lines[0]}"] + lines[1:] + notes.get(lines[0], [])))
    return "\n\n".join(kept)


def call_facts(output):
    """What one judge call decided and cost, for the run log; output is the CLI's JSON result."""
    usage = output.get("usage") or {}
    return {"ok": bool(output["structured_output"].get("ok")), "cost_usd": output.get("total_cost_usd"),
            "input_tokens": sum(usage.get(key) or 0 for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "output_tokens": usage.get("output_tokens"), "turns": output.get("num_turns"), "ms": output.get("duration_ms")}


def note_run(data, outcome, start, calls=()):
    """Append this run to the run log. A log that cannot be written is noted in the debug log and changes nothing."""
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "session": data.get("session_id"), "cwd": data.get("cwd"),
           "reply_chars": len(data.get("last_assistant_message") or ""), "outcome": outcome,
           "seconds": round(time.time() - start, 1), "runs": [facts for _, facts in calls]}
    try:
        RUN_LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(RUN_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except OSError as error:
        log(f"run log not written: {error!r}")


def ask(data):
    """One judge call: its verdict and its facts for the run log."""
    history = HISTORY.read_text(encoding="utf-8") if HISTORY.exists() else ""
    lessons = LESSONS.read_text(encoding="utf-8") if LESSONS.exists() else ""
    prompt = (f"{RULES}\n\n<lessons_file>\n{reply_rules(lessons, history)}\n</lessons_file>\n\n"
              f"<session_context>\n{session_context(data['transcript_path'])}\n</session_context>\n\n"
              f"<transcript>\n{transcript_text(data['transcript_path'], data.get('last_assistant_message', ''))}\n</transcript>\n\n"
              f"<final_reply>\n{data.get('last_assistant_message', '')}\n</final_reply>")
    command = ["claude", "-p", "--setting-sources", "", "--tools", "", "--no-session-persistence", "--model", MODEL,
               "--output-format", "json", "--json-schema", SCHEMA]
    if INNER_DEBUG:
        command += ["--debug-file", INNER_DEBUG]
    # The prompt is sent once and never read again, so a cache write (2x the input price at the 1-hour TTL) buys nothing.
    env = dict(os.environ, DISABLE_PROMPT_CACHING="1")
    # Run from an empty folder so no project instructions load into the judge.
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=empty, timeout=170, env=env)
    output = json.loads(done.stdout)
    return output["structured_output"], call_facts(output)


def judge(data):
    """The verdict of one judge call."""
    return ask(data)[0]


def judge_all(data):
    """Run the judge JUDGE_RUNS times in parallel and return (verdict, facts for the run log) of the calls that came back.

    One run missed a broken rule in about 1 of 9 replays (2026-11-22), so a reply fails when any run fails it."""
    calls = []
    with ThreadPoolExecutor(JUDGE_RUNS) as pool:
        for future in [pool.submit(ask, data) for _ in range(JUDGE_RUNS)]:
            try:
                calls.append(future.result())
            except Exception as error:  # one broken run must not hide the other run's verdict
                log(f"one judge run failed: {error!r}")
    return calls


def idle_teammates(path):
    """How many teammates sent an idle notice and neither wrote nor were written to after it."""
    idle = set()
    for entry in entries(path):
        content = (entry.get("message") or {}).get("content")
        if entry.get("type") == "user" and isinstance(content, str):
            for part in content.split("<teammate-message ")[1:]:
                name = part.split('teammate_id="', 1)[-1].split('"', 1)[0]
                if '"type":"idle_notification"' in part:
                    idle.add(name)
                else:
                    idle.discard(name)
        elif entry.get("type") == "assistant" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "SendMessage":
                    idle.discard((block.get("input") or {}).get("to"))
    return len(idle)


def waiting_reply(data):
    """A short reply made while background work (a teammate, subagent, shell command, monitor) is still in flight.

    The session is then paused, not done: the reply only says what it is waiting for, and the reply that follows
    the work is judged. On 2026-12-08 such replies were 287 of 2,368 replies in the session records, 92 of them
    blocked (counted as replies under WAITING_REPLY_CHARS whose next turn a task or teammate notice started).

    A teammate that has finished and gone idle stays listed as a running task (seen live 2026-12-08), so teammate
    tasks count as in flight only while there are more of them than idle teammates in the transcript."""
    tasks = data.get("background_tasks") or []
    if not tasks or len(data.get("last_assistant_message") or "") >= WAITING_REPLY_CHARS:
        return False
    teammates = sum(1 for task in tasks if task.get("type") == "teammate")
    return teammates < len(tasks) or teammates > idle_teammates(data["transcript_path"])


def switched_on():
    """Whether the user switched the judge on in the plugin's options."""
    return os.environ.get(SWITCH, "").strip().lower() in ("true", "1", "yes", "on")


def main():
    if not switched_on():
        return 0
    start = time.time()
    data = {}
    try:
        data = json.load(sys.stdin)
        if data.get("stop_hook_active"):
            log("skip: stop_hook_active")
            note_run(data, "skip: stop_hook_active", start)
            return 0
        if waiting_reply(data):
            log(f"skip: waiting reply, {len(data['background_tasks'])} background task(s) in flight")
            note_run(data, "skip: waiting reply", start)
            return 0
        calls = judge_all(data)
    except Exception as error:  # fail open: a broken judge must not stop the session
        log(f"error after {time.time() - start:.1f}s: {error!r}")
        note_run(data, "error", start)
        return 0
    verdicts = [verdict for verdict, _ in calls]
    log(f"verdicts after {time.time() - start:.1f}s: {json.dumps(verdicts, ensure_ascii=False)}")
    failed = [v for v in verdicts if not v.get("ok")]
    note_run(data, "block" if failed else "pass" if verdicts else "no verdict", start, calls)
    if not failed:
        return 0
    reasons = "\n\n".join(v.get("reason", "no reason given") for v in failed)
    print(f"Background Stop check: {reasons}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
