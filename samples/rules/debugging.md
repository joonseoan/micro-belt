# Debugging and Root Cause Analysis

## Investigation

- PROVE THE PROBLEM FIRST: reproduce the issue consistently when technically possible.
- Inspect relevant errors, logs, source code, dependencies, and execution paths.
- Identify and verify the root cause BEFORE implementing a corrective fix.
- If the cause is unclear, expand investigation to related code and behavior; continue until sufficient evidence is found.
- If reproduction or verification is impossible, report the limitation rather than declaring a cause.

## Fix and Verification

- Fix the verified cause rather than masking symptoms. NEVER apply speculative fixes or unexplained workarounds.
- Avoid unrelated refactoring; prefer the smallest correct fix.
- If a fix fails, investigate why before another attempt. Do not repeat failed approaches without new evidence.
- Run relevant unit tests, verify the original issue is resolved, and check affected paths for regressions.
