# Next.js: TypeScript & Code Quality


PREFER TypeScript for application code.

## Rules

- MUST use meaningful types.
- SHOULD use strict TypeScript settings.
- MUST avoid unnecessary `any`.
- MUST validate external data at runtime where necessary.
- SHOULD prefer clear functions and components.
- SHOULD keep components focused.
- MUST avoid unnecessary abstractions.
- MUST avoid duplicated business logic.
- SHOULD use consistent naming conventions.
- SHOULD use ESLint and the project's formatter.
- MUST preserve existing code conventions unless there is a compelling reason to change them.

## Code Organization

Organize by responsibility and maintainability.

Common directories may include:

- `app/`
- `components/`
- `lib/`
- `hooks/`
- `types/`
- `public/`

These are architectural conventions, not mandatory Next.js directories.

Prefer colocating feature-specific logic when it improves clarity.
