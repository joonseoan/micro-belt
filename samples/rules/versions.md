# Versions and Upgrades

Applies to every stack: frontend, backend, languages, runtimes, frameworks, libraries, and tools.

- For new projects and new dependencies, use the latest stable release (e.g., the npm `latest` tag or the official stable channel); never use beta, rc, canary, nightly, or experimental builds.
- Before installing a dependency, confirm that the chosen version is not deprecated (e.g., `npm view <package>@<version> deprecated`) and is compatible with the project's runtime, framework, and existing dependencies (peer dependencies and `engines`).
- In existing projects, work with the installed versions.
- When a newer stable release than the installed version is available, ask the user for permission before migrating or upgrading, or the approver that the project's instructions name for upgrades; do not upgrade without that approval.
- Use the current, non-deprecated APIs of the installed versions.
- Confirm that the version a `latest` tag points to is not a prerelease (e.g., `-rc`, `-beta`); if it is, use the newest non-prerelease version.
