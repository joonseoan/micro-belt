# Implementation and Testing

- When the project defines a testing process for code changes (in its CLAUDE.md or files it names), follow it; the work is done only when that process is complete. Otherwise follow the rules below.
- Implement in the order established by the design and verification plan when one is required.
- After each increment, run its relevant unit tests and resolve failures before proceeding to dependent steps.
- After implementation, run the full unit test suite for the affected project; clarify scope if the repository contains multiple independent projects.
- Verify applicable SPEC items and scenarios; identify requirements whose verification needs another test type.
- NEVER execute E2E, browser, or stress tests on your own. When one is needed, propose it and run it only after the user explicitly requests or approves that run.
- Investigate individual test failures methodically, one at a time.

## Completion Report

After coding or debugging, briefly report:

1. Root cause (if debugging) or objective, with supporting file/function evidence.
2. Changes made and why.
3. Checks/tests actually executed, commands and results; a needed test that requires the user's approval appears as one yes/no question, never as "not executed" (CLAUDE.md, Check Before Reporting).
4. Remaining issues, limitations, and regression risks.
