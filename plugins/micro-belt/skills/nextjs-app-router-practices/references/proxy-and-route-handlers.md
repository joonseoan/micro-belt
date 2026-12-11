# Next.js: Proxy & Route Handlers

## Proxy & Request Handling


In modern Next.js, use `proxy.ts` instead of the deprecated `middleware.ts` convention where supported.

Proxy is appropriate for:

- Redirects
- Rewrites
- Request or response header modifications
- Lightweight request processing
- Suitable authentication-related routing decisions

### Rules

- MUST use the filename and conventions supported by the installed Next.js version.
- SHOULD keep Proxy logic lightweight.
- MUST NOT use Proxy as the sole authorization layer.
- SHOULD enforce critical authorization near the data source and protected operation.
- SHOULD avoid expensive database operations in Proxy when unnecessary.
- MUST NOT assume Proxy shares process state with application code.

Official documentation:
https://nextjs.org/docs/app/api-reference/file-conventions/proxy

## Route Handlers & APIs


Use Route Handlers for explicit HTTP interfaces.

### Rules

- MUST define Route Handlers using `route.ts`.
- MUST use supported HTTP method exports.
- SHOULD use standard Web Request and Response APIs.
- MUST validate incoming request data.
- MUST apply authentication and authorization as appropriate.
- MUST use correct HTTP status codes.
- MUST handle failures appropriately.
- SHOULD return consistent response structures.
- MUST configure caching intentionally.
- MUST protect public-facing mutation endpoints from abuse.

SHOULD NOT introduce Route Handlers merely to call application server-side functions from Server Components.

Official documentation:
https://nextjs.org/docs/app/getting-started/route-handlers
