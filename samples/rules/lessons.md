# Lessons Learned

Mistakes Claude made and the user confirmed, each with the rule that prevents it.

## How to use this file
- When the user points out a mistake, or you find one yourself, propose one entry in the format below and add it only after the user approves.
- If an existing entry already covers the mistake, do not add a new entry: update the last date and the count on its "Seen" line, and add one dated note under the same heading in ~/.claude/lessons-history.md (what happened and what would have caught it). Notes never go into this file; that file is not loaded into sessions.
- Each entry has a "Check" line that the user approves with the entry: `reply` for a mistake in what a reply says (sources, counts, quotes); `action` for a mistake in a command or file change; `guideline` for a preference that is not checked.
- `reply` entries are checked when the micro-belt plugin's background reply judge is switched on: it reads the `reply` entries of this file and their notes in ~/.claude/lessons-history.md after every reply and wakes Claude when a reply breaks a `reply` rule. `action` entries need their own PreToolUse command hook or permission rule; propose one when the entry is added. Fill in "Enforced by" when the check exists.
- An entry has a heading of level 3 with a short title, then five list lines that start with "Mistake:", "Rule:", "Check:", "Seen:" (first date, last date, number of dates in the notes) and "Enforced by:".
- Keep this file under 200 lines; remove entries the user agrees are obsolete.

## Entries
