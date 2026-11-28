# Portfolio Lab — allocation as the explanation

## Observed system and audit

Extracted 2026-11-27: green accent, navy header, system sans, round white panels.
Prior version buried the task beneath a large marketing heading, repeated panel
containers, and used a decorative bar chart unrelated to a portfolio. Baseline
slop lint F (47 minified lines, so density exaggerates the score); the substantive
findings were no declared anchor, ornamental chart, and coloured accent borders.

## Research and direction

Three job stories: choose a profile without financial jargon; see the dollar
allocation behind percentages; distinguish historical comparison from downside.
No user interviews or review mining were performed; these are design hypotheses.

References / annotated moodboard:
- US Investor.gov calculator: https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator
  Taken: short field instructions immediately beside inputs; reduce header height.
- US FINRA allocation learning: https://www.finra.org/investors/investing/investing-basics/asset-allocation-diversification
  Taken: separate diversification teaching from performance; label each holding.
- UK MoneyHelper: https://www.moneyhelper.org.uk/en/savings/investing/investing-beginners-guide
  Taken: beginner language and explanations; text inspected, visual review blocked.
- Non-UI reference: partition of a dollar into labelled portions (arithmetic model).
  Taken: an allocation strip with values, rather than a decorative rising chart.
- Non-UI reference: classroom percentage bar models (mathematical notation).
  Taken: compare a whole original investment with a 90% remaining portion.
The last two are conceptual references, not externally sourced visual moodboards;
this is a documented limitation of this Standard refinement.

Market: light;low;humanist;medium;soft;photo;left;none;solid — by-eye judgement of
Investor.gov and FINRA; MoneyHelper blocked browser review. Not a measured sample.
Design language: light;low;system;medium;soft;product;left;none;solid
Departs on: type (existing native system stack); imagery (real allocation diagram
per educational job, instead of article photos). Opening is compact title followed
by a form-left, result-right workspace; unlike article references it is a tool.
Anchor type: diagram — four labelled allocation segments with actual weights.
Visual direction: precise, light learning workbench; retained forest-green action,
navy text, chart colours distinct from positive/negative return semantics.
Alternative: R2 editorial lesson page; rejected because it adds scrolling before inputs.
No imagery: faces and stock-market photography do not explain allocation; no assets
were added to fill space. No new service policies or business claims proposed.
Convergence overrides: none; no prior skill history was found.

## System

DTCG tokens in tokens/interface.json, compiled CSS in portfolio_web/static/build/.
Keep the existing light-only surface explicitly; dark mode is outside this refinement.
Chart categories use numbered labels plus tickers; meaning never depends on colour.
System sans for controls, tabular numerals for quantities. Modest 6px controls,
12px workspace panels, line separators instead of repeated floating cards.

## Review

1. Brief fidelity: B — compact educational workspace; intake defaults unconfirmed.
2. Hierarchy: B — inputs near top, allocation first in results; source remains labelled.
3. Type/rhythm: B — native sans, tabular quantities, two compact result metrics.
4. Contrast: all 11 documented pairs pass WCAG AA; dark theme not implemented.
5. Responsive: inspected 1280, 768, and 375px screenshots in CUA.
6. Mobile result: after submit, top=24px at width=375px; document width=375px.
7. Error: negative input displays a useful alert and retains entered values.
8. Automation: 30 tests pass; slop lint A; token compilation/check succeeds.
9. Studio self-critique: idea 4, memorability 3, graphic craft 4, type 4,
   completeness 4, interaction 4 (23/30, B). It is a useful diagram, not novel art.
10. Limits: browser use must run through CUA, so shoot.py/crit_board.py were
    replaced with direct CUA screenshots, not an improvised rendering harness.
    No screenshot files or measured market fingerprint were produced. No axe,
    full keyboard audit, or user comprehension test performed. The page uses
    native form/details elements with no JavaScript; no-JS browser mode was not
    separately toggled. Functional tests validate server rendering.

Composition checkpoint: about eight minutes; visual QA followed. The refinement
retains the original green identity, improves task hierarchy, and replaces the
ornamental chart with a meaningful diagram. No unverified A+ claim.


## Navy / trust-blue refinement — 2026-11-27

User-directed palette supersedes the earlier green identity: deep navy shell,
off-white panels, muted blue actions, blue/slate categorical graphics. Green and
red are reserved for positive/negative returns and the explicit loss segment;
zero returns stay neutral. Form validation is amber, not market red. Numeric signs
and labels retain meaning without colour. Financial values and service contract
are unchanged.

Direction checkpoint: roughly one minute, scoped Standard R1 refinement.
Composition checkpoint: roughly three minutes. Existing diagram anchor retained.
No new competitor research was required for the explicit palette instruction;
prior research remains context. Surface is mixed, by eye, not pixel-measured.
Design language: mixed;low;system;medium;soft;product;left;none;solid
Departs on: surface/chroma at user's explicit request. Existing composition is
retained deliberately for this same product rather than diverging for novelty.

Review: desktop and 375px phone inspected in CUA; phone width=375 and document
width=375. Return styling issue discovered in review was corrected by scoping
metric-label CSS to direct children, preserving large coloured return values.
18 contrast pairs checked; 30 tests pass. Lint grade A is mechanical, not a claim
of independently assessed design quality. Manual assessment B: stronger colour
semantics and hierarchy; monochrome allocations need their ticker labels.
CUA remains the browser verification method; no shoot.py/crit-board used.

## Restrained gold accents

User requested a premium gold secondary/tertiary accent. Gold is confined to the
brand glyph, the intro eyebrow, and the allocation-section eyebrow. A pale gold
is used on navy; a darker gold is used for small text on off-white. No metallic
gradients, subscription badges, or invented premium-product claims. Blue stays
the interactive accent; financial gains/losses keep their semantic colours.
This is a scoped token refinement using the existing design brief and diagrams.
