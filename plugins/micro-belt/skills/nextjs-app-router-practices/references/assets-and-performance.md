# Next.js: Assets & Performance

## Images, Fonts & Static Assets


### Images

PREFER `next/image` for supported images.

- MUST provide meaningful `alt` text for informative images.
- MUST use `alt=""` for decorative images.
- SHOULD define image dimensions or use an appropriate `fill` layout.
- SHOULD use responsive image sizing.
- SHOULD configure `sizes` for responsive fill images.
- SHOULD avoid unnecessary image priority or preload.
- SHOULD use modern optimized image formats when supported.
- MUST configure trusted remote image sources appropriately.

### Fonts

PREFER `next/font` for supported font optimization.

- SHOULD minimize unnecessary font variants.
- SHOULD avoid layout shifts caused by font loading.
- SHOULD use appropriate fallback fonts.
- SHOULD avoid unnecessary third-party font requests.

### Scripts

- SHOULD use `next/script` when appropriate for third-party scripts.
- SHOULD choose an appropriate loading strategy.
- MUST avoid unnecessary blocking scripts.
- MUST minimize third-party JavaScript.

Official documentation:

- https://nextjs.org/docs/app/api-reference/components/image
- https://nextjs.org/docs/app/api-reference/components/font
- https://nextjs.org/docs/app/api-reference/components/script

## Performance Optimization


Optimize measurable user experience rather than implementing complexity without evidence.

### Core Web Vitals

Monitor:

- Largest Contentful Paint (LCP)
- Interaction to Next Paint (INP)
- Cumulative Layout Shift (CLS)

### Rules

- SHOULD minimize client-side JavaScript.
- SHOULD prefer Server Components for non-interactive content.
- SHOULD use streaming for slow server-rendered sections.
- SHOULD avoid unnecessary network waterfalls.
- SHOULD optimize images and fonts.
- SHOULD use dynamic imports when they provide meaningful benefits.
- SHOULD avoid oversized dependencies.
- SHOULD colocate state and context providers appropriately.
- SHOULD prevent unnecessary client-side rerenders.
- MUST measure performance before introducing complex optimizations.

### Turbopack

- SHOULD use the stable Turbopack workflow supported by the installed Next.js version.
- MUST verify compatibility before introducing custom bundler configuration.
- MUST NOT assume webpack-specific configuration behaves identically under Turbopack.

### React Compiler

- MAY use React Compiler when supported and suitable.
- MUST verify version compatibility and configuration.
- MUST NOT assume manual memoization is always required.
- SHOULD optimize based on profiling evidence.

Official documentation:
https://nextjs.org/docs/app/guides/package-bundling
