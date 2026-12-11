---
name: nextjs-app-router-practices
description: Build modern, secure, performant, accessible, and maintainable Next.js applications using the App Router and current official best practices.
when_to_use: Use when planning, writing, modifying, or reviewing code in a Next.js App Router project - including pages, layouts, route handlers, Server and Client Components, data fetching, caching, Server Functions, metadata, and next.config.
---

# Next.js App Router Practices

Build modern Next.js applications following the official Next.js documentation for the installed version (the latest stable release for new projects).

**When the task plans, writes, or reviews React components or JSX markup, including planning a new app or page, also invoke the `wcag-html-jsx` skill of this plugin.**

Prioritize:

- Correctness and type safety
- Server-first architecture
- Performance and efficient caching
- Security and data protection
- Accessibility
- Maintainability and simplicity
- SEO and metadata
- Production readiness

**Before planning or changing metadata, sitemaps, robots rules, structured data, or other SEO-related behavior of public pages, read [references/seo.md](references/seo.md).** Other topic files are listed in Section 10.

## 1. Official Documentation & Version Awareness

Next.js evolves frequently. Do not rely exclusively on memorized framework behavior.

**MUST consult the official documentation for the installed Next.js version when implementing version-sensitive features or uncertain APIs. Next.js 16.2 and later ship it in `node_modules/next/dist/docs/`; read that first.**

Online official documentation (it documents the latest release; for an older installed version, check each page's Version History):

- Documentation: https://nextjs.org/docs
- App Router: https://nextjs.org/docs/app
- API Reference: https://nextjs.org/docs/app/api-reference
- Releases: https://nextjs.org/blog
- Upgrade Guides: https://nextjs.org/docs/app/guides/upgrading

### Agent Rules

- MUST inspect the installed Next.js and React versions before introducing version-dependent APIs.
- MUST prioritize the official Next.js documentation.
- MAY use Context7 MCP or DocsExplorer as a fallback when the bundled docs do not cover a topic; verify each snippet against the installed version.
- MUST verify third-party documentation against the installed versions.
- MUST avoid deprecated APIs for new implementations.
- MUST NOT introduce unstable or experimental functionality without explicit justification.
- MUST NOT upgrade existing dependencies unnecessarily.
- MUST preserve existing architecture unless changes are required.

For new projects, prefer the latest stable Next.js version.

For existing projects, follow the APIs supported by the installed version.

---

## 2. Routing & Project Structure

Use the **App Router** for new applications.

- MUST use the `app/` directory for new routing implementations.
- MUST use `page.tsx` for route pages.
- MUST use `layout.tsx` for shared layouts.
- MUST use `route.ts` for HTTP Route Handlers.
- SHOULD use nested layouts for shared UI.
- SHOULD use route groups `(group)` to organize routes without changing URLs.
- SHOULD use private folders `_folder` for non-routable implementation details when useful.
- SHOULD colocate route-specific components and utilities when practical.
- MUST avoid unnecessarily complex directory structures.

### Root Layout

- MUST define a root layout.
- MUST include `<html>` and `<body>` in the root layout.
- MUST NOT add `<html>` or `<body>` to ordinary nested layouts.
- MUST set an appropriate document language.

### Dynamic Routes

Use:

- `[slug]` for dynamic segments
- `[...slug]` for catch-all segments
- `[[...slug]]` for optional catch-all segments

In modern Next.js, `params` and `searchParams` are asynchronous.

MUST resolve them using `await` in asynchronous Server Components.

Example:

```tsx
export default async function Page({ params }: PageProps<"/posts/[slug]">) {
  const { slug } = await params;

  return <h1>{slug}</h1>;
}
```

Use Next.js-generated route-aware helpers such as `PageProps` when supported.

### Navigation

- MUST use `next/link` for internal navigation.
- SHOULD use `next/navigation` for App Router navigation APIs.
- MUST NOT use `next/router` inside App Router components.
- SHOULD use `redirect()` for server-side redirects.
- SHOULD use `notFound()` for missing resources.
- MUST NOT use imperative client navigation when a normal link is sufficient.

Official documentation:
https://nextjs.org/docs/app/getting-started/layouts-and-pages

---

## 3. Server Components & Client Components

**Server Components are the default.**

Use Server Components whenever client-side interactivity is unnecessary.

### Server Components

PREFER Server Components for:

- Database queries
- Server-side API requests
- Secure data access
- Server-side transformations
- Static content
- SEO-oriented content
- Rendering data-heavy pages

Benefits include reduced client-side JavaScript and secure access to server-side resources.

### Client Components

Use `'use client'` only when required for:

- React state
- Event handlers
- Browser APIs
- Effects
- Client-side context providers
- Interactive components
- Browser-dependent third-party libraries

### Mandatory Rules

- MUST keep `'use client'` boundaries as small as practical.
- MUST NOT convert entire pages or layouts into Client Components unnecessarily.
- SHOULD isolate interactive UI into smaller Client Components.
- SHOULD compose Server Components with Client Components.
- MUST pass only React-serializable props across server-client boundaries.
- MUST NOT import server-only modules into Client Components.
- MUST NOT expose credentials or secrets to the browser.

Use `server-only` to protect modules that must execute exclusively on the server.

### Important

`'use client'` defines a module boundary, not a requirement that every nested component must declare the directive.

Official documentation:
https://nextjs.org/docs/app/getting-started/server-and-client-components

---

## 4. Data Fetching

**Prefer fetching data in Server Components when the data is needed for initial rendering.**

Server Components can access:

- External APIs
- Databases
- ORMs
- Internal server-side services
- Other asynchronous resources

### Server-Side Fetching

- SHOULD fetch initial page data in Server Components.
- SHOULD use `async/await` for asynchronous operations.
- MUST handle failed HTTP responses appropriately.
- MUST validate untrusted external data.
- MUST avoid exposing server credentials.
- SHOULD fetch independent resources in parallel when appropriate.
- MUST avoid unnecessary sequential request waterfalls.
- SHOULD use streaming when slow operations block unrelated UI.

### Client-Side Fetching

Client-side fetching is valid when needed for:

- Browser-dependent data
- Live or frequently updated information
- User-triggered queries
- Polling
- Infinite scrolling
- Client-side cache synchronization

For complex client-side fetching, MAY use libraries such as:

- SWR
- TanStack Query

Use `useEffect()` for synchronization with external systems when appropriate.

For client-side data fetching: if the project already has a data library (e.g., SWR, TanStack Query), use it and do not fetch in `useEffect()`; if it has none, avoid `useEffect()` where possible (e.g., fetch on the server or in an event handler), and use `useEffect()` with `fetch()` only when no other option fits.

Avoid fetching initial page data in an Effect when server-side fetching is more appropriate.

### Internal API Calls

- SHOULD access databases and server services directly from Server Components.
- SHOULD NOT call the application's own Route Handlers from Server Components unless there is a specific architectural reason.
- MUST NOT create unnecessary HTTP requests between components and server-side logic in the same application.

Official documentation:
https://nextjs.org/docs/app/getting-started/fetching-data

---

## 5. Caching & Revalidation

**Caching must be explicit, intentional, and appropriate for the data.**

Next.js supports different caching models depending on version and configuration.

MUST check whether Cache Components are enabled before selecting caching APIs.

### Cache Components

When Cache Components are enabled:

- SHOULD use `'use cache'` for suitable reusable cacheable computations.
- SHOULD use `cacheLife()` to define cache lifetime.
- SHOULD use `cacheTag()` for targeted cache invalidation.
- MUST avoid caching user-specific or sensitive data in shared caches.
- MUST understand the distinction between cached and request-time data.
- MUST use appropriate Suspense boundaries for uncached asynchronous work.

Example:

```tsx
import { cacheLife, cacheTag } from "next/cache";

export async function getProducts() {
  "use cache";

  cacheLife("hours");
  cacheTag("products");

  return fetchProductsFromDatabase();
}
```

This example requires Cache Components to be enabled.

### Revalidation

Use the appropriate API:

- `updateTag()` for immediate expiration of tagged data following a mutation in a Server Action.
- `revalidateTag(tag, 'max')` for stale-while-revalidate behavior.
- `revalidatePath()` when invalidating a specific path is appropriate.

### Rules

- MUST NOT assume all `fetch()` requests are cached by default.
- MUST NOT cache highly dynamic or personalized content without appropriate isolation.
- SHOULD prefer precise tag-based invalidation when suitable.
- MUST avoid unnecessary full-route invalidation.
- SHOULD document important cache freshness requirements.
- MUST NOT mix incompatible caching patterns without checking the relevant configuration.
- MUST distinguish React request-level memoization from persistent Next.js caching.

For applications not using Cache Components, follow the official previous caching model supported by the installed version.

Official documentation:

- https://nextjs.org/docs/app/guides/caching
- https://nextjs.org/docs/app/api-reference/directives/use-cache
- https://nextjs.org/docs/app/getting-started/revalidating

---

## 6. Server Functions & Mutations

Use Server Functions, including Server Actions, for server-side mutations initiated by the application.

Typical operations include:

- Creating records
- Updating records
- Deleting records
- Processing forms
- Updating user preferences

### Implementation Rules

- MUST use `'use server'` appropriately.
- MUST validate all incoming data.
- MUST authenticate users when required.
- MUST verify authorization for every protected operation.
- MUST treat Server Functions as externally reachable server endpoints.
- MUST NOT trust client-provided user IDs, roles, or permissions.
- MUST handle expected errors explicitly.
- MUST NOT expose sensitive internal errors to the client.
- SHOULD revalidate affected cached data after mutations.
- SHOULD return structured validation results.

### Forms

PREFER native HTML forms integrated with Server Actions.

MAY use:

- `useActionState()` for action state and validation feedback
- `useFormStatus()` for pending form submissions
- `useOptimistic()` for optimistic UI updates

SHOULD preserve progressive enhancement when practical.

### Important

Server Actions are not a replacement for every HTTP API.

Use Route Handlers when implementing:

- Public APIs
- Webhooks
- Third-party integrations
- Explicit HTTP endpoints
- Non-UI HTTP workflows

Official documentation:
https://nextjs.org/docs/app/getting-started/updating-data

---

## 7. Loading, Streaming & Error Handling

Every asynchronous UI experience SHOULD provide appropriate loading, error, and empty states.

### Loading

- SHOULD use `loading.tsx` for meaningful route-level loading experiences.
- SHOULD use `<Suspense>` around slow or independent asynchronous UI sections.
- SHOULD place Suspense boundaries close to the work they isolate.
- SHOULD use meaningful skeletons or loading indicators.
- MUST avoid unnecessary layout shifts.

### Streaming

- SHOULD use React Suspense and Next.js streaming to improve perceived performance.
- SHOULD allow independent content sections to render progressively.
- MUST avoid forcing unrelated data requests into a single blocking operation.

### Errors

- SHOULD use `error.tsx` for unexpected route-segment rendering errors.
- MUST recognize that `error.tsx` is a Client Component.
- SHOULD use `global-error.tsx` for root-level error handling when appropriate.
- SHOULD use `not-found.tsx` for missing resources.
- MUST distinguish expected errors from unexpected exceptions.
- MUST NOT use error boundaries as ordinary control flow.
- MUST NOT expose stack traces or sensitive details to end users.

Expected validation or business errors SHOULD be handled explicitly rather than thrown as unexpected failures.

Official documentation:
https://nextjs.org/docs/app/getting-started/error-handling

---

## 8. Security & Authorization

**Security checks must be enforced on the server.**

### Authentication & Authorization

- MUST authenticate protected requests.
- MUST authorize access to protected resources.
- MUST perform authorization checks in Server Functions.
- MUST protect sensitive operations in Route Handlers.
- SHOULD centralize reusable authorization logic.
- MUST NOT rely exclusively on client-side checks.
- MUST NOT rely exclusively on Proxy for authorization.
- MUST NOT trust client-controlled role or ownership information.

### Data Protection

- MUST validate user-controlled input.
- MUST protect sensitive information.
- MUST avoid exposing environment secrets.
- MUST distinguish server-only and public environment variables.
- MUST NOT put private credentials in `NEXT_PUBLIC_` variables.
- MUST use appropriate protection against injection attacks.
- MUST avoid leaking internal implementation details through errors.
- SHOULD use appropriate security headers.
- SHOULD set a Content Security Policy that includes `object-src 'none'` and `base-uri 'none'`, does not allow `'unsafe-inline'` or `'unsafe-eval'` for scripts in production, and sends `frame-ancestors` on every response (API routes and static assets included); the Next.js guide examples use `base-uri 'self'`, which does not meet OWASP ASVS 5.0 3.4.3.
- SHOULD decide the CSP approach before relying on static rendering: in Next.js 16.x a nonce-based CSP requires every page to be dynamically rendered and is incompatible with Partial Prerendering, which Cache Components uses by default; check the installed version's `content-security-policy.md` ("Static vs Dynamic Rendering with CSP") before deciding.
- SHOULD verify webhook signatures where applicable.

### Server Boundaries

- SHOULD use `server-only` for sensitive server modules.
- MUST NOT pass secrets into Client Components.
- MUST NOT assume Server Functions are private merely because they are imported from server-side files.

Official documentation:
https://nextjs.org/docs/app/guides/data-security

---

## 9. Accessibility

**Accessibility is mandatory, not optional.** Target WCAG 2.2 Level AA for application interfaces.

A short checklist is in [references/accessibility.md](references/accessibility.md); the detailed requirements are in the `wcag-html-jsx` skill.
Invoke the `wcag-html-jsx` skill when implementing or reviewing accessibility-sensitive UI.

---

## 10. Reference Files

Read the matching file when the task involves its topic:

- [references/seo.md](references/seo.md): public, indexable pages - SEO-first rendering, Metadata API, canonical URLs, sitemaps, robots, structured data, Core Web Vitals, social metadata, SEO verification.
- [references/assets-and-performance.md](references/assets-and-performance.md): `next/image`, `next/font`, `next/script`, performance optimization, Turbopack, React Compiler.
- [references/proxy-and-route-handlers.md](references/proxy-and-route-handlers.md): `proxy.ts` request handling and Route Handlers (`route.ts`).
- [references/accessibility.md](references/accessibility.md): accessibility checklist for Next.js interfaces.
- [references/typescript-and-code-quality.md](references/typescript-and-code-quality.md): TypeScript rules and code organization.
- [references/testing-and-production.md](references/testing-and-production.md): unit, integration, end-to-end, and accessibility test scope; production readiness review.

---

## 11. Agent Execution Rules

When generating, reviewing, or modifying a Next.js application:

1. Inspect the installed Next.js and React versions.
2. Identify the existing App Router architecture.
3. Consult official documentation for version-sensitive behavior.
4. Prefer Server Components by default.
5. Introduce Client Components only when needed.
6. Choose suitable server-side and client-side data-fetching patterns.
7. Define caching and revalidation behavior intentionally.
8. Validate inputs and enforce server-side authorization.
9. Implement appropriate loading, error, and empty states.
10. Apply accessibility and metadata requirements; for public, indexable pages, read `references/seo.md` first.
11. Optimize performance without unnecessary complexity.
12. Preserve existing project conventions where appropriate.
13. Run available checks and tests.
14. Report unresolved issues and relevant limitations.

### Validation

Before marking work complete:

- MUST run TypeScript checks when available.
- MUST run linting when available.
- MUST run relevant unit tests when available.
- NEVER execute E2E, browser, or stress tests unless the user explicitly requests them.
- SHOULD verify production builds for significant changes.
- MUST NOT claim tests passed unless they were actually executed.
- MUST report validation failures and unresolved issues.

### Definition of Done

A Next.js implementation is complete when:

- The selected APIs are compatible with the installed version.
- Routing and component boundaries are correct.
- Data access and caching behavior are appropriate.
- Mutations include necessary validation and authorization.
- Loading and error states are handled.
- Accessibility requirements have been evaluated.
- Metadata is configured where applicable.
- TypeScript and lint checks pass when executed.
- Relevant tests pass when executed.
- No known critical security or correctness issues remain.

Do not prioritize novelty over reliability.

Prefer simple, documented, stable Next.js patterns that solve the actual problem.

When uncertain about an API, verify it against official documentation rather than guessing.
