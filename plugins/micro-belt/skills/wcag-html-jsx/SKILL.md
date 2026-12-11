---
name: wcag-html-jsx
description: Write and review semantic, accessible HTML and JSX targeting WCAG 2.2 Level AA, with awareness of applicable Canadian, US, and UK accessibility requirements.
when_to_use: Use when planning, writing, modifying, or reviewing HTML or JSX markup - including forms, interactive controls, navigation, dialogs, images, and media.
---

# Modern, Accessible HTML & JSX

Produce clean, semantic, standards-compliant HTML and JSX for websites and applications, including React and Next.js. **Accessibility is a default acceptance criterion, not a feature to add later.**

## 1. Standards and jurisdiction

### Technical baseline

- **MUST target all applicable WCAG 2.2 Level A and AA success criteria** for new or substantially changed interfaces.
- Apply the four WCAG principles: **Perceivable, Operable, Understandable, Robust (POUR)**.
- Use the normative [WCAG 2.2 specification](https://www.w3.org/TR/WCAG22/) to resolve requirements; the [W3C Quick Reference](https://www.w3.org/WAI/WCAG22/quickref/) and [Understanding WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/) provide implementation guidance.
- Conformance applies to complete pages and user flows, not merely isolated widgets. Requirements have exceptions and conditions: read the actual success criteria rather than applying shorthand blindly.
- WCAG 2.2 removes the obsolete WCAG 2.1 success criterion 4.1.1 Parsing; continue to produce valid, semantic markup.

### Country-specific official references

Check which jurisdiction, organization, service, and dates apply. **Do not equate the project's WCAG 2.2 AA target with a legal determination.**

| Jurisdiction         | Official sources                                                                                                                                                                                                                                                                                                                                                                        | Practical interpretation                                                                                                                                                                                                                                                          |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Canada (federal)** | [Accessible Canada Act](https://laws-lois.justice.gc.ca/eng/acts/A-0.6/); [Accessibility Standards Canada](https://accessible.canada.ca/); [CAN/ASC–EN 301 549:2024](https://accessible.canada.ca/standards-and-technical-guides/standards-and-technical-guides-database/can-asc-en-301-5492024-accessibility-requirements-ict-products-and-services-en-301-5492021-idt?mode=full-html) | Federal obligations depend on the organization's regulatory context; the ICT standard references WCAG 2.1 AA for applicable web content.                                                                                                                                          |
| **Canada (Ontario)** | [AODA website accessibility requirements](https://www.ontario.ca/page/how-make-websites-accessible); [Ontario Regulation 191/11](https://www.ontario.ca/laws/regulation/110191)                                                                                                                                                                                                         | Covered public-sector entities and businesses/nonprofits with 50+ employees have specified WCAG 2.0 AA website obligations, with listed exceptions. Other provinces may have separate laws.                                                                                       |
| **United States**    | [ADA web accessibility guidance](https://www.ada.gov/resources/web-guidance/); [ADA Title II web and mobile rule](https://www.ada.gov/resources/2024-03-08-web-rule/); [Section 508](https://www.section508.gov/manage/laws-and-policies/)                                                                                                                                              | ADA Title II rule specifies WCAG 2.1 AA for covered state/local government web content and apps. Federal Section 508 incorporates WCAG 2.0 AA. ADA Title III and other obligations require context-specific evaluation; do not assert a universal private-sector version mandate. |
| **United Kingdom**   | [UK public sector website/app accessibility requirements](https://www.gov.uk/guidance/accessibility-requirements-for-public-sector-websites-and-apps); [Equality Act 2010](https://www.legislation.gov.uk/ukpga/2010/15/contents); [Public Sector Bodies Accessibility Regulations 2018](https://www.legislation.gov.uk/uksi/2018/952/contents)                                         | UK government guidance calls for WCAG 2.2 AA for covered public-sector sites/apps and an accessibility statement, subject to legal exemptions. Private-sector responsibilities vary.                                                                                              |

**Agent rules:**

- MUST use WCAG 2.2 AA as the skill's implementation baseline unless the user explicitly requests a stricter level.
- MUST consider additional applicable laws, standards, or contractual requirements. Never silently lower the baseline because a law cites an earlier WCAG version.
- SHOULD consult the linked official references when scope, compliance, or an edge case matters.
- MUST distinguish **implemented**, **automatically tested**, **manually tested**, and **legally certified**. Never claim a site is fully compliant solely because a linter, Lighthouse, or axe passed.

## 2. Semantic HTML and landmarks

- **MUST** choose native elements by meaning: `header`, `nav`, `main`, `section`, `article`, `aside`, `footer`, `button`, `a`, `form`, `fieldset`, `legend`, `table`, `ul`, `ol`, etc.
- **MUST** provide a clear page title, logical heading hierarchy, and a single primary `main` landmark per page.
- **MUST** use `button` for actions and `a href` for navigation. Do not simulate buttons with clickable `div`/`span` elements.
- **MUST** use semantic table headers (`th`, `scope`) for data tables; do not use tables for page layout.
- **SHOULD** provide a skip-to-main-content link for repeated navigation.
- **MUST NOT** nest interactive controls in other interactive controls.
- **MUST** preserve logical reading order even when CSS changes visual order.
- **MUST** set the document language (e.g., `<html lang="en">`) and mark passages in another language when needed.

## 3. Keyboard, focus, and pointer operation

- Every interactive feature **MUST** be keyboard operable without timing-dependent gestures or keyboard traps (WCAG 2.1.1, 2.1.2).
- **MUST** maintain sensible tab sequence and visible focus; do not use positive `tabIndex`.
- **MUST** ensure focused controls are not entirely obscured by sticky headers, footers, or overlays (WCAG 2.4.11 Focus Not Obscured (Minimum)).
- **MUST** use native keyboard behavior where available (Enter/Space activation for buttons). For composite widgets use the applicable [WAI-ARIA Authoring Practices Guide](https://www.w3.org/WAI/ARIA/apg/) pattern.
- Dialogs **MUST** set initial focus sensibly, contain focus while modal, support appropriate dismissal, and restore focus when practical.
- Dragging interactions **MUST** offer a non-dragging alternative unless the WCAG exception applies (2.5.7).
- Pointer targets **MUST** satisfy WCAG 2.5.8 Target Size (Minimum): generally at least **24×24 CSS pixels** or a specified exception (including sufficient spacing). Prefer larger targets when practical.
- **MUST** avoid accidental activation and provide required alternatives for complex gestures.

## 4. Accessible names, ARIA, and announcements

- **MUST** give every meaningful interactive element an accessible name through visible text, associated label, or appropriate accessible-name mechanism.
- **MUST** keep visible label text in the accessible name where WCAG 2.5.3 applies.
- **MUST** prefer HTML semantics to ARIA; **MUST NOT** use ARIA to disguise invalid or non-operable markup.
- **MUST** update `aria-expanded`, `aria-selected`, `aria-checked`, `aria-invalid`, etc. to match live UI state whenever used.
- **MUST** associate supplementary descriptions and error text using `aria-describedby` or equivalent supported semantics when required.
- **MUST** use status/live regions only for relevant asynchronous announcements, avoiding noisy or repeated screen-reader output.
- **MUST NOT** apply `aria-hidden="true"` to focusable or otherwise operable controls.

## 5. Forms, validation, and authentication

- **MUST** associate all controls with programmatic labels; placeholders are not substitutes for labels.
- **MUST** identify required fields and group related controls with `fieldset`/`legend` when appropriate.
- **MUST** use correct types (`email`, `tel`, `url`, etc.) and applicable `autocomplete` tokens.
- **MUST** describe errors in text (not color alone), identify affected fields, and connect errors to inputs. Important errors **SHOULD** be announced or receive focus appropriately.
- **MUST** provide useful error corrections and required confirmation/review mechanisms where WCAG 3.3.4 applies.
- **MUST NOT** require remembering or retyping previously entered information without an applicable exception (3.3.7 Redundant Entry).
- **MUST** support accessible authentication (3.3.8), including paste, password managers, and non-cognitive-function alternatives where applicable.
- **MUST** avoid unexpected context changes when focusing or changing controls.

## 6. Visual presentation and responsive behavior

- **MUST** meet WCAG 1.4.3 text contrast: **4.5:1** for normal text, **3:1** for large text, subject to defined exceptions.
- **MUST** meet WCAG 1.4.11 **3:1** non-text contrast for applicable controls, focus/state indicators, and graphical objects.
- **MUST NOT** convey information by color alone.
- **MUST** support 200% text resizing and the applicable reflow criterion at 320 CSS-pixel equivalent width without loss of information/functionality, subject to WCAG exceptions.
- **MUST** avoid blocking browser zoom, user text spacing, and orientation without a documented essential exception.
- **MUST** ensure hover/focus-revealed content is dismissible, hoverable, and persistent as required by WCAG 1.4.13.
- **MUST** avoid disallowed flashing and unnecessary motion; respect `prefers-reduced-motion` for nonessential animation.
- **MUST** provide a pause/stop/hide mechanism where moving or auto-updating content triggers WCAG 2.2.2.

## 7. Images, SVG, audio, and video

- Informative images **MUST** have concise, meaningful `alt` text; purely decorative images **MUST** have `alt=""`.
- Functional image alternative text **MUST** describe the action or destination, not merely the picture.
- Meaningful SVGs **MUST** have accessible names; decorative SVGs **SHOULD** be hidden from assistive technologies.
- **MUST** provide applicable captions, transcripts, and audio descriptions/alternatives according to the relevant WCAG Level A/AA media criteria; do not assume that transcript alone satisfies video caption or audio-description requirements.
- **MUST** ensure custom media controls are accessible and keyboard operable.

## 8. React, JSX, and Next.js rules

- **MUST** use JSX names such as `htmlFor`, `className`, and `tabIndex` correctly.
- **MUST** use stable IDs for labels and descriptions; React `useId()` is suitable for component-scoped relationships.
- **MUST** manage focus when dialogs, conditional panels, or client-side route transitions change context.
- **MUST** expose meaningful loading, error, empty, and success states without excessive announcements.
- **MUST** inspect rendered DOM semantics, not just component names or TypeScript props.
- **MUST NOT** assume a UI library's components are accessible without configuration and testing.
- **SHOULD** favor native HTML controls over custom widgets.

### Example: accessible React form field

```tsx
import { useId, useState } from "react";

export function EmailField() {
  const id = useId();
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!email.trim()) {
      setError("Enter your email address.");
      return;
    }
    setError("");
    // Submit to the application service here.
  }

  function handleEmailChange(event: React.ChangeEvent<HTMLInputElement>) {
    setEmail(event.target.value);
    if (error) setError("");
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <label htmlFor={id}>Email address</label>
      <input
        id={id}
        name="email"
        type="email"
        autoComplete="email"
        value={email}
        required
        aria-invalid={Boolean(error)}
        aria-describedby={error ? `${id}-error` : undefined}
        onChange={handleEmailChange}
      />
      {error && <p id={`${id}-error`}>{error}</p>}
      <button type="submit">Continue</button>
    </form>
  );
}
```

**Example scope:** demonstrates semantic labeling and programmatic error association; production validation must also check malformed email addresses, move focus or announce submission errors appropriately, and implement submission feedback.

## 9. Testing and verification

**Automated checks (when available):**

- `eslint-plugin-jsx-a11y` during development/CI.
- `axe-core` or `@axe-core/playwright` for critical components and flows.
- Lighthouse Accessibility and HTML validation as supplementary checks.

**Manual checks (as applicable to changes):**

- Keyboard-only navigation, activation, escape, focus visibility/order/return.
- Screen reader checks: NVDA + Chrome/Firefox, VoiceOver + Safari, or other supported combinations.
- Accessible names, roles, values, heading/landmark navigation, field descriptions and announcements.
- Color contrast (including focus and state changes), zoom, resize, text spacing, narrow screens, and orientation.
- Touch target size, dragging alternatives, timing, motion, media alternatives, and accessible authentication.
- Full user journeys including errors, dialogs, dynamic content, and route changes.

**Important:** Passing an automated audit does **not** establish WCAG conformance. If tools or manual testing are unavailable, say **not verified** rather than **passed**.

## 10. Skill execution workflow

When this skill is invoked to create, modify, or review HTML/JSX:

1. Determine what component, page, or user journey is in scope and identify any known jurisdiction-specific obligations.
2. Select semantic structure and correct native elements before choosing styling or ARIA.
3. Implement accessible names, descriptions, keyboard interaction, focus management, and relevant dynamic announcements.
4. Evaluate applicable WCAG 2.2 Level A and AA requirements for the resulting UI.
5. Run available static/automated checks and appropriate manual tests; do not claim tests ran if they did not.
6. Fix relevant defects within scope without introducing regressions.
7. Report any remaining issue with **location, impact, WCAG criterion, recommended correction, and verification status**.
8. If a requested design conflicts with accessibility, provide a compliant alternative and explain the tradeoff.

### Definition of Done

- [ ] Semantic structure and reading order reviewed.
- [ ] Controls have correct accessible names/roles/states.
- [ ] Keyboard access and focus behavior verified.
- [ ] Forms, validation, and dynamic content reviewed.
- [ ] Applicable visual, media, motion, pointer, and responsive criteria reviewed.
- [ ] Available automated checks completed and results recorded.
- [ ] Relevant manual checks completed **or marked not verified**.
- [ ] Outstanding accessibility risks and applicable WCAG criteria documented.
- [ ] No unverified claim of legal compliance or full certification.

**Final principle:** Use the platform's built-in semantics and behaviors wherever possible. If it works with keyboard, screen reader, zoom, and without CSS or JavaScript where feasible, it is more likely to be robust—but still requires verification against the applicable standards.
