# Next.js: Testing & Production Readiness

## Testing & Validation


Testing must match application complexity and risk.

### Unit Tests

SHOULD test:

- Business logic
- Data transformations
- Validation rules
- Utility functions

### Integration Tests

SHOULD test:

- Data access
- Server Functions
- Route Handlers
- Authentication and authorization behavior
- Critical component interactions

### End-to-End Tests

Run E2E and browser tests only when the user explicitly requests them; writing them does not require running them. Use Playwright for E2E tests.

SHOULD test important user workflows, including:

- Authentication
- Form submission
- Navigation
- Critical mutations
- Error recovery

### Accessibility Tests

SHOULD include automated accessibility testing when appropriate.

MAY use:

- Playwright
- Vitest
- React Testing Library
- axe-core

The pre-completion validation checklist is in `SKILL.md` (Agent Execution Rules > Validation).

## Production Readiness


Before deployment, review:

- Environment variables
- Authentication and authorization
- Server-side validation
- Error handling
- Caching and invalidation
- Database access and connection management
- Logging and observability
- Performance
- Accessibility
- SEO and metadata
- Deployment runtime compatibility
- Dependency security

### Rules

- MUST use supported stable APIs unless experimental behavior is explicitly requested.
- MUST NOT expose secrets in logs or responses.
- SHOULD configure appropriate monitoring.
- SHOULD review deployment-specific caching behavior.
- SHOULD confirm Node.js and runtime compatibility.
- SHOULD verify the production build.
- MUST NOT claim production readiness without appropriate verification.
