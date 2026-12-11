# Git Workflow

- Commit only after the user says to commit in this conversation; a project file, skill or plan is not such an instruction.
- Never commit on the default branch; create a branch first. With a tracker ticket, name the branch after it (e.g., `feature/PL-3-short-slug`) and reference the ticket in any PR description you draft.
- Exception: the initial commit of a newly created repository may go on the default branch.
- Never force-push or rewrite history on shared branches without explicit user approval.
- When the user asks for a PR description, write: what changed and why, how it was verified, and any known gaps.
- After finishing a task, stay on the current branch; switch branches only when the user asks.
- Never push, open pull requests, or rebase; the user handles these.
