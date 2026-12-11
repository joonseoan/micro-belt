# Next.js: SEO-First Architecture & Search Engine Optimization


**SEO IS A CORE ARCHITECTURAL REQUIREMENT.**

Every public-facing, indexable Next.js page MUST be designed
with search engine discoverability, crawlability, rendering,
indexability, and performance in mind.

SEO MUST be considered during architecture, routing,
data fetching, rendering, and component implementation.

SEO is NOT merely a metadata configuration task.

## Official Documentation

Next.js:

- https://nextjs.org/docs/app/getting-started/metadata-and-og-images
- https://nextjs.org/docs/app/api-reference/functions/generate-metadata
- https://nextjs.org/docs/app/api-reference/file-conventions/metadata/sitemap
- https://nextjs.org/docs/app/api-reference/file-conventions/metadata/robots

Google Search Central:

- https://developers.google.com/search/docs/fundamentals/seo-starter-guide
- https://developers.google.com/search/docs/crawling-indexing
- https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics
- https://developers.google.com/search/docs/crawling-indexing/canonicalization
- https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data

## SEO-First Rendering

- MUST prefer server-rendered or prerendered HTML for important
  public-facing, indexable content.
- MUST ensure primary content is available to crawlers without
  requiring user interaction.
- MUST NOT rely exclusively on client-side data fetching
  for essential SEO content when server rendering is feasible.
- SHOULD use Server Components for public SEO-sensitive content.
- SHOULD use prerendering and caching when appropriate.
- MAY use dynamic rendering when freshness or personalization
  requirements justify it.
- MUST ensure public pages return meaningful HTML content.
- MUST ensure that each independently indexable content item
  has a stable, crawlable URL.
- MUST distinguish public SEO pages from authenticated
  or private application interfaces.

## Metadata API

- MUST use the Next.js Metadata API for applicable metadata.
- MUST provide unique, descriptive titles for important
  indexable pages.
- SHOULD provide unique, useful meta descriptions.
- MUST avoid duplicate or misleading metadata.
- SHOULD configure metadata title templates for consistency.
- SHOULD define metadataBase where appropriate.
- MUST use generateMetadata() when metadata depends on
  dynamic content.
- SHOULD prefer static metadata when content is static.
- MUST ensure metadata accurately represents page content.
- MUST NOT implement duplicate or conflicting metadata tags.
- MUST NOT use obsolete meta keywords as an SEO strategy.

Example:

```tsx
import type { Metadata } from "next";

export const metadata: Metadata = {
  metadataBase: new URL("https://example.com"),
  title: {
    default: "Example",
    template: "%s | Example",
  },
  description: "A meaningful site description.",
};
```

## Canonical URLs

- MUST establish a canonical URL strategy for public pages.
- MUST use canonical URLs when duplicate or alternate
  URL variants can exist.
- MUST ensure canonical URLs reference the preferred
  indexable URL.
- MUST avoid conflicting canonical signals.
- MUST use consistent HTTPS and hostname conventions.
- SHOULD normalize trailing slashes and URL variants.
- SHOULD prevent unnecessary duplicate URLs caused
  by query parameters or filters.
- MUST ensure sitemap URLs and canonical URLs are consistent.
- MUST NOT canonicalize unrelated content to the homepage.

Use Next.js metadata alternates.canonical when appropriate.

## Sitemap Generation

- MUST provide an XML sitemap for public websites
  containing indexable content.
- SHOULD use app/sitemap.ts or supported sitemap conventions.
- MUST include preferred canonical URLs.
- MUST exclude private, noindex, and unavailable pages.
- SHOULD dynamically include published content.
- SHOULD provide accurate lastModified values when available.
- MUST NOT fabricate content modification dates.
- SHOULD split large sitemaps when necessary.
- SHOULD support multilingual or localized URLs
  when applicable.

## Robots & Indexing Controls

- MUST define an intentional indexing strategy.
- SHOULD use app/robots.ts for crawler access rules.
- MUST prevent unintended indexing of staging environments.
- MUST apply noindex directives to pages that should
  not appear in search results.
- MUST NOT rely on robots.txt alone to prevent indexing
  or protect sensitive information.
- MUST NOT block crawling of pages that require crawlers
  to discover their noindex directives.
- MUST keep protected content behind authorization.
- SHOULD avoid indexing duplicate search, filter,
  and internal utility pages where inappropriate.
- MUST verify robots directives against production URLs.

## Structured Data (JSON-LD)

- SHOULD use Schema.org structured data when relevant.
- MUST use valid structured data types and properties.
- MUST ensure structured data reflects visible page content.
- MUST NOT fabricate ratings, reviews, offers, or entities.
- MUST NOT add irrelevant schema solely to pursue rich results.
- SHOULD use JSON-LD for applicable structured data.
- MUST safely serialize data placed in JSON-LD scripts.
- SHOULD use Google's Rich Results Test where applicable.
- MUST understand that valid structured data does not
  guarantee rich results.

Possible types include:

- Organization
- WebSite
- BreadcrumbList
- Article
- Product
- Event
- LocalBusiness

Only implement types that accurately match the content.

## Semantic Content & Heading Structure

- MUST use semantic HTML elements.
- MUST create a clear primary page heading.
- MUST maintain a logical heading hierarchy.
- SHOULD provide meaningful descriptive link text.
- MUST use crawlable links for important navigation.
- MUST NOT rely exclusively on JavaScript click handlers
  for navigation to indexable pages.
- SHOULD use next/link for internal navigation.
- MUST provide meaningful image alt text.
- MUST avoid hidden or misleading keyword-stuffed content.
- SHOULD structure page content around user search intent.

## Dynamic Routes & Content SEO

- MUST ensure dynamic pages have meaningful titles
  and appropriate metadata.
- MUST return genuine 404 status codes for missing content.
- MUST use notFound() when applicable.
- MUST NOT return HTTP 200 for nonexistent content pages.
- SHOULD use permanent redirects for permanent URL changes.
- MUST avoid duplicate dynamic content URLs where possible.
- SHOULD ensure server-side data and generated metadata
  remain consistent.
- SHOULD handle removed, unpublished, and expired content
  with an explicit indexing strategy.

## International & Multilingual SEO

For multilingual or multi-region websites:

- MUST use correct document language attributes.
- SHOULD implement hreflang for genuine localized variants.
- MUST ensure alternate language URLs are valid.
- MUST use appropriate language-region codes.
- MUST provide consistent canonical and hreflang signals.
- SHOULD allow users and crawlers to access localized pages.
- SHOULD avoid forcing locale redirects that prevent
  crawlers from accessing alternate versions.
- MUST NOT assume that locale-specific domains
  or routes automatically provide proper hreflang metadata.

## Core Web Vitals & SEO Performance

Performance is an important component of technical SEO.

SHOULD monitor and optimize:

- Largest Contentful Paint (LCP): <= 2.5 seconds
- Interaction to Next Paint (INP): <= 200 milliseconds
- Cumulative Layout Shift (CLS): <= 0.1

These are good-experience thresholds, generally evaluated
at the 75th percentile of real-user page loads.

- SHOULD optimize above-the-fold content.
- SHOULD minimize unnecessary client-side JavaScript.
- SHOULD optimize images using next/image when appropriate.
- SHOULD optimize fonts using next/font.
- SHOULD avoid layout shifts.
- SHOULD avoid render-blocking resources.
- SHOULD measure using field data where available.
- SHOULD use Lighthouse and PageSpeed Insights
  as supplementary diagnostic tools.
- MUST NOT claim SEO improvements based solely
  on Lighthouse scores.

## Social Sharing Metadata

- SHOULD configure Open Graph metadata.
- SHOULD provide meaningful social sharing titles.
- SHOULD provide descriptions and images where appropriate.
- SHOULD use Next.js Open Graph image file conventions.
- MAY use ImageResponse for dynamic social images.
- SHOULD configure Twitter/X card metadata when appropriate.
- MUST ensure social metadata reflects actual content.

## SEO Verification & Testing

Before releasing public SEO-sensitive pages:

- MUST verify page titles and descriptions.
- MUST verify canonical URLs.
- MUST verify indexing directives.
- MUST verify HTTP status codes.
- MUST verify important content is present in rendered HTML.
- MUST verify internal navigation links are crawlable.
- MUST verify sitemap accessibility and accuracy.
- MUST verify robots.txt behavior.
- SHOULD validate relevant JSON-LD structured data.
- SHOULD check mobile rendering and usability.
- SHOULD evaluate Core Web Vitals.
- SHOULD use Google Search Console for production monitoring
  when available.
- MUST report SEO verification steps that could not be completed.

## SEO Definition of Done

A public SEO-sensitive Next.js page is NOT complete until:

1. Its rendering strategy supports search engine discovery.
2. It has appropriate title and description metadata.
3. Its canonical URL behavior is correct.
4. Its indexing eligibility has been evaluated.
5. Its primary content is accessible to crawlers.
6. Its navigation links are crawlable.
7. Missing content returns appropriate HTTP status codes.
8. Applicable structured data is valid.
9. Relevant sitemap entries are correct.
10. Applicable mobile and performance requirements
    have been reviewed.
11. SEO checks have been executed or explicitly documented
    as unverified.

**IMPORTANT: Search engine indexing and ranking are not
guaranteed by technical SEO compliance.**
