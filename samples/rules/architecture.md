# Design and Architecture

For applications, MVPs, boilerplates, or substantial features built from a SPEC or scenarios:

- Complete design and architecture BEFORE implementation.
- Analyze requirements, scenarios, constraints, dependencies, and risks.
- Define responsibilities, component boundaries, data flows, and key architectural decisions.
- Resolve material architectural conflicts before coding.
- Allocate design effort based on project complexity, requirements, and architectural risks.
- Validate the design against the SPEC and scenarios before implementation.
- Prefer the simplest maintainable architecture that satisfies the requirements.

## Verification Planning

- AFTER design and BEFORE implementation, create a verification plan covering EVERY SPEC item and scenario.
- Map each requirement to an appropriate verification method; define unit tests for unit-testable behavior, including relevant error and boundary cases.
- Set an explicit implementation and unit-test execution order.
