# Portfolio Lab design brief

- Product: educational four-stock portfolio explorer for first-time investors.
- Job: enter an amount/profile, understand allocations and compare risk outcomes.
- Audience/locale: assumed English-speaking students, US stocks, USD; desktop and mobile.
- Primary language: en. Standard mode. Surface: Operate. Register: R1 Utility.
- Interaction: I2 form-to-result; server-rendered calculation, works without JavaScript.
- Memorable thing: see where every dollar goes and what a loss would mean.
- Existing system: partial green/navy palette, system sans, Portfolio Lab name; refine it.
- Constraints: Flask/Jinja, no external assets or runtime AI, no service schema changes.
- Assets: actual result data drives a labelled allocation diagram; no photographs needed.
- Attributes: explanatory (label values), calm (light surfaces), precise (tabular numerals).
- Avoid: trading-terminal urgency, decorative performance charts, oversized marketing hero.
- Personas: student exploring profiles; teammate/instructor checking required outputs.
- Success: first-screen form, labelled results, no page overflow at 375/768/1280px,
  keyboard path, retained errors, contrast checks, existing tests passing.
- Pending user intake: locale, brand, memorable thing, ambition; above defaults apply
  until answered. No assumed endorsements, metrics, or real historical results.

## User-directed palette refinement

The user explicitly selected a deep navy/charcoal base, crisp off-white reading
surfaces, and muted trust-blue accent. Green/red are exclusively market gain/loss
semantics. Keep the existing English/USD audience, R1/I2 interaction, and allocation
anchor. This is a scoped refinement, not a new research or identity engagement.

## Animated home extension

User selected: one-screen introduction above the builder, allocation sculpture,
scroll-led motion and gentle pointer tilt. R2 expression on the introduction;
retain R1 utility for the builder, I2 interaction. The later explicit home-page
request supersedes the original first-screen-form constraint. English/USD,
navy/off-white/blue/gold, green/red gains/losses only. No financial logic changes.

## Dark workspace and selected-stock carousel

User requested second-section scroll animation and animated stock browsing, and
provided deep navy/slate surface and off-white text guidance. This supersedes the
off-white panel direction. Use sky blue for actions/active states, gold details,
and emerald/coral strictly for market returns. Carousel browses the four selected
holdings after submission; the comparison table remains. Playback is opt-in;
keyboard, touch/native overflow and reduced motion are required.

## Current motion refinement

The carousel was removed at the user's request; selected holdings use the table.
Slow reversible workspace reveals to 900 ms. Label the illustrative hero sectors,
use blue glass with local studio reflections, and add gentle idle floating while
preserving scroll-controlled assembly. Provide pause/resume and the static
reduced-motion fallback. Retain the established palette, type and layout.

One continuous page background blends smoothly from navy at the top to slate
at the bottom on desktop and mobile. It spans the hero and workspace without
separate section backgrounds or a divider at their boundary.
