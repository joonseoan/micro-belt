---
name: modern-best-practice-nestjs
description: Build and review modern, secure, maintainable NestJS applications - modules, providers and dependency injection, REST controllers, GraphQL resolvers and subscriptions, WebSocket gateways, validation, persistence and migrations (Prisma, TypeORM, Mongoose), testing, and Node.js performance - following official documentation for the project's installed versions.
when_to_use: Use when planning, writing, modifying, or reviewing NestJS code - including adding or changing modules, controllers, resolvers, gateways, providers, DTOs, entities, schemas, or migrations in a NestJS project.
---

# NestJS Best Practices

Build and review NestJS applications following the official NestJS documentation for the installed versions.

Prioritize:

- Correct dependency injection wiring and request pipelines
- Runtime validation and authorization at every transport boundary
- Data integrity and safe migrations
- Evidence-based performance work
- Consistency with the project's existing conventions

Use the relevant workflow below; do not mechanically apply every step to every
change. The user's and the project's instructions govern accuracy,
version selection, approvals, and test permissions. This skill provides **NestJS execution workflows**, not a second set of
rules.

## 1. Official Documentation & Version Awareness

NestJS and its integrations change between major versions. Do not rely on memorized behavior for version-sensitive APIs.

- NestJS documentation: https://docs.nestjs.com
- NestJS migration guide: https://docs.nestjs.com/migration-guide
- Prisma: https://www.prisma.io/docs
- TypeORM: https://typeorm.io
- Mongoose: https://mongoosejs.com/docs

### Version checks

- Identify the installed `@nestjs/*`, ORM, and driver major versions before choosing an API; documentation sites may default to a newer or prerelease major version.
- NestJS 12 differs from 11 in ways that affect implementation: ESM core packages, Vitest as the default runner for new projects, and Standard Schema validation (`StandardSchemaValidationPipe`, `schema` option on `@Body()`, `@Query()`, and `@Param()`). Follow the approach the project already uses.
- Prisma setup and commands differ by major version (e.g., Prisma 7 requires a driver adapter; the Prisma 8 documentation replaces `prisma migrate deploy` with `db migrate`). Use the documentation for the installed major version.

## 2. Map the actual application

Locate the relevant files and trace the affected path:

- `package.json`, lockfile, `tsconfig`, bootstrap (`main.ts` or equivalent),
  root/feature modules, and configuration sources.
- Transport (HTTP, GraphQL, WebSockets, microservices), HTTP adapter where
  applicable, and installed NestJS/integration versions.
- Module imports/exports, provider registrations and injection tokens,
  provider scopes, and existing feature boundaries.
- Entry point -> Controller/Resolver/handler -> Provider -> persistence or
  external service; include middleware, guards, interceptors, pipes, and
  filters that affect this path.
- Actual database/driver/ORM, schema or document models, migration mechanism,
  and applicable unit-test commands.

Use documentation compatible with installed versions. Confirm the existing
behavior and wiring before selecting an implementation pattern.

## 3. Implement or review a feature slice

1. **Record the contract:** affected operation, request/message input,
   response/output, errors, permissions, and data side effects.
2. **Trace the boundary:** for HTTP, account for middleware -> guards ->
   interceptors (inbound) -> pipes -> handler, followed by outbound
   interceptors; exception filters handle uncaught exceptions. Adapt this
   analysis for GraphQL or other transports.
3. **Check runtime validation:** inspect the actual global, controller, and
   parameter Pipes and their configuration. `ValidationPipe` options such as
   `transform`, `whitelist`, and `forbidNonWhitelisted` are opt-in; DTO TypeScript
   annotations alone are not runtime validation.
   Declare DTOs as classes and import them as values; interfaces, generics, and
   `import type` DTOs are erased at runtime and cannot be validated.
4. **Assign responsibilities:** transport concerns in the relevant handler,
   business operations in Providers, persistence through the project's
   established data-access path. Reuse existing module boundaries.
5. **Connect DI correctly:** confirm registered providers, tokens,
   imports/exports, and scopes. Interfaces vanish at runtime and cannot be DI
   tokens by themselves. Inspect the dependency graph before changing scope or
   adding `forwardRef()`.
6. **Protect responses:** check serialization and exposure of sensitive fields.
   If using `ClassSerializerInterceptor`, verify the returned class instances
   or the configured plain-object transformation; do not assume arbitrary
   plain objects receive class-based serialization.
7. **Cover the affected slice:** check missing/invalid input, permissions,
   async failures, duplicate requests, and transaction boundaries where
   applicable. Use the project's unit-test runner; for Nest DI-sensitive
   cases, use `Test.createTestingModule()` and targeted provider overrides.
   `moduleRef.get()` retrieves static providers; use `resolve()` for scoped
   (request/transient) providers.

For reviews, report concrete findings tied to the relevant code path; do not
rewrite code merely to match an example in this skill.

## 4. GraphQL

When the project uses `@nestjs/graphql`:

1. **Identify the setup:** driver (e.g., Apollo, Mercurius), code-first or
   schema-first, and where the GraphQL context is built.
2. **Adapt the pipeline:** guards and interceptors receive a generic
   `ExecutionContext`; convert it with `GqlExecutionContext.create()` to read
   arguments and the request from the GraphQL context.
3. **Check field resolvers:** look for N+1 queries in each `@ResolveField()`;
   batch per request (e.g., DataLoader instances created in the context
   factory, never shared across requests).
4. **Check limits:** paginate list fields; check query complexity limits
   (the NestJS complexity guide covers code-first with `graphql-query-complexity`).
5. **Check error output:** confirm what reaches clients (`formatError`,
   production stack-trace settings); do not expose internal details.
6. **Rate limiting:** `ThrottlerGuard` must override `getRequestResponse()` to
   read `req` and `res` from the GraphQL context.

## 5. WebSockets & Subscriptions

For `@WebSocketGateway()` gateways:

- **Adapter:** identify socket.io (`IoAdapter`) or `ws` (`WsAdapter`). With
  multiple socket.io instances, use the Redis adapter plus sticky sessions or
  websocket-only transport; Redis alone is not enough.
- **Authentication:** an async `handleConnection()` is not awaited before
  messages are handled. Reject unauthenticated clients at the connection
  level (socket.io `server.use()` in `afterInit()`, or `verifyClient` with
  `WsAdapter`); guards protect message handlers.
- **Validation and errors:** throw `WsException`; other exceptions, including
  `BadRequestException` from `ValidationPipe`, reach the client as
  `Internal server error`. Use `exceptionFactory: (errors) => new WsException(errors)`
  when validating message payloads.
- **Rate limiting:** extend `ThrottlerGuard` and override `handleRequest()`;
  do not register that guard globally.

For GraphQL subscriptions:

- Confirm `graphql-ws` is configured; authenticate in `onConnect` using
  `connectionParams`, and store extra context values in `extra`.
- Replace the default in-memory `PubSub` with an implementation backed by an
  external store (e.g., Redis) before running multiple instances or in production.

## 6. Evolve persistence (SQL or document database)

Before editing an entity, schema, model, index, or stored document, prepare a
small **change map**:

| Inspect        | Establish                                                             |
| -------------- | --------------------------------------------------------------------- |
| Existing shape | Tables/collections, fields, constraints, indexes, document variants   |
| Consumers      | Readers/writers, jobs, integrations, concurrently deployed versions   |
| Existing data  | Null/missing fields, defaults, uniqueness, volume and inconsistencies |
| Deployment     | Add -> backfill -> switch -> remove sequence, compatibility window    |
| Recovery       | Backup/restore or forward-recovery path, non-transactional steps      |

Choose the path supported by the project's database and tooling:

1. **Additive change:** verify old records/documents and readers still work.
2. **Data transformation:** plan restartable or idempotent backfills where
   appropriate, with progress tracking and post-change integrity checks.
3. **Breaking change:** when overlapping application versions matter, plan
   expand -> backfill -> switch -> contract; defer destructive cleanup.
4. **Document database:** inspect mixed document shapes, field validation,
   indexes, and version markers if needed; do not assume SQL-style migrations.
5. **TypeORM projects:** inspect the configured data source and migration
   runner; explicitly check that production does not use `synchronize: true`.
6. **Prisma projects:** confirm `prisma` and `@prisma/client` share a major
   version, and check the generator (`provider`, `output`, module format) and
   config file. Read each generated `migration.sql` before applying it; use
   the migration commands documented for the installed major version.

### ORM & database compatibility

Using the installed ORM, driver, and database versions identified in Section 2:

- Check ORM-specific behavior for relationships, eager/lazy loading, cascading
  operations, and transaction boundaries before changing persistence code.
- Inspect generated SQL or executed database operations when available;
  verify that reads, writes, and related queries match the intended behavior.
- Check the chosen ORM and database support each required feature; do not
  assume SQL features or migration semantics also apply to document databases.
- Confirm the migration runner and database limitations for the proposed
  change, including non-transactional operations and rollback constraints.
- Follow existing entities/models, repositories, transaction, and query
  conventions rather than introducing a new data-access pattern.

Generate change artifacts with the actual project tool (TypeORM, Prisma,
Mongoose, native MongoDB driver, SQL, etc.). Read generated operations and
backfill logic; do not infer their behavior from model changes alone. Specify
non-production verification steps and deployment ordering, subject to the
user's and the project's approval and test rules.

## 7. Investigate performance and scaling

Classify the **observed** bottleneck before selecting a mechanism:

| Observed symptom                 | Examine before choosing                                         |
| -------------------------------- | --------------------------------------------------------------- |
| Event Loop delay during CPU work | Worker Threads / worker pool or separate processes              |
| Long-running or retryable jobs   | Background execution, queue durability and retry semantics      |
| Database / external I/O latency  | Queries, indexes, pools, timeouts, downstream services          |
| Single process saturated         | Multiple processes/instances, session and shared-state needs    |
| HTTP adapter overhead            | Profiling, middleware compatibility, Express/Fastify comparison |

A queue does **not** by itself move CPU work off the Node.js Event Loop; check
where its consumer runs. Worker Threads are for CPU-intensive JavaScript, not
ordinary asynchronous I/O. For each change, compare expected benefit, added
operational dependencies/cost, and the evidence needed to confirm improvement.

For new queues, prefer BullMQ (`@nestjs/bullmq`); Bull is in maintenance mode.
Processors running in a separate (forked) process do not get dependency injection.

## 8. Configuration & Lifecycle

- Validate environment variables at startup with `@nestjs/config`
  (`validationSchema` or `validate`) so missing configuration stops bootstrap.
  The NestJS documentation recommends a Standard Schema library (e.g., Zod) for
  new projects; Joi requires v18 or later.
- Shutdown hooks are disabled by default; call `app.enableShutdownHooks()` when
  providers must release resources in `onModuleDestroy()` or
  `onApplicationShutdown()`.

## 9. Testing & Validation

- Use the project's existing runner (Jest or Vitest); new NestJS 12 projects
  default to Vitest.
- Build DI-sensitive tests with `Test.createTestingModule()`; replace specific
  providers with `overrideProvider()`, and supply mocks for remaining
  dependencies with `useMocker()`.
- Follow the user's and the project's testing rules for which test types may run.

## 10. Focused change review

Review only the relevant surfaces:

- **Nest wiring:** module visibility, DI tokens, provider scopes, lifecycle.
- **Execution:** request pipeline, validation configuration, authorization,
  exception handling, response serialization, async failure paths.
- **Persistence:** consistency, migrations, old-data compatibility, indexes,
  query patterns, and concurrent behavior.
- **Verification:** focused unit-test cases and observed outcomes, following
  the user's and the project's testing restrictions and report format.

### Definition of Done

- [ ] Installed versions identified and matching documentation used.
- [ ] Affected path traced through module wiring and the transport pipeline.
- [ ] Runtime validation and authorization confirmed at each changed boundary.
- [ ] Response exposure and client-facing error output checked.
- [ ] Persistence changes have a change map, and generated migrations were read.
- [ ] Relevant unit tests run, or marked not verified.
- [ ] Remaining risks and limitations reported.

## Official references

- Nest request lifecycle: https://docs.nestjs.com/faq/request-lifecycle
- Nest custom providers: https://docs.nestjs.com/fundamentals/custom-providers
- Nest module reference: https://docs.nestjs.com/fundamentals/module-ref
- Nest lifecycle events: https://docs.nestjs.com/fundamentals/lifecycle-events
- Nest testing: https://docs.nestjs.com/fundamentals/testing
- Nest validation: https://docs.nestjs.com/techniques/validation
- Nest serialization: https://docs.nestjs.com/techniques/serialization
- Nest configuration: https://docs.nestjs.com/techniques/configuration
- Nest queues: https://docs.nestjs.com/techniques/queues
- Nest rate limiting: https://docs.nestjs.com/security/rate-limiting
- Nest GraphQL: https://docs.nestjs.com/graphql/quick-start
- Nest GraphQL guards and context: https://docs.nestjs.com/graphql/other-features
- Nest GraphQL complexity: https://docs.nestjs.com/graphql/complexity
- Nest GraphQL subscriptions: https://docs.nestjs.com/graphql/subscriptions
- Nest WebSocket gateways: https://docs.nestjs.com/websockets/gateways
- Nest WebSocket pipes: https://docs.nestjs.com/websockets/pipes
- Nest WebSocket adapters: https://docs.nestjs.com/websockets/adapter
- Nest TypeORM integration: https://docs.nestjs.com/data/typeorm
- Nest Prisma recipe: https://docs.nestjs.com/recipes/prisma
- Node.js Worker Threads: https://nodejs.org/api/worker_threads.html
