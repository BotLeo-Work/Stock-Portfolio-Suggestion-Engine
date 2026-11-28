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
