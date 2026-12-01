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

## Animated home — implementation and review

User-approved direction: a full-screen navy introduction with a four-part 3D
allocation ring; blue/slate surfaces and a fine gold orbit. Copy/CTA on the left,
sculpture on the right; mobile stacks them. Anchor type: product diagram.
The meaning is diversification, not rising prices or forecast performance.
One finite 750ms assembly, limited pointer tilt, scroll-linked orientation;
no continuous idle spin, custom cursor, scroll interception or background effects.
Existing builder stays below; POST results/errors omit the hero. Static SVG is
visible until the first good WebGL frame, and remains for failed imports/reduced
motion. The landing portion is R2/I2; builder remains the existing R1/I2.

Review: 315 pytest tests pass (22.29s). Node syntax check passed. VM checks passed
for reduced motion avoiding import and failed import retaining the SVG. CUA
verified the actual 3D-ready canvas, navigation, return Home, and a Balanced
real-data result. Inspected 1280px desktop, 768px tablet, 375px phone screenshots;
phone/tablet page widths matched viewports. Browser error log was empty.
Mechanical template lint A. Self-assessment B: clear connection to allocation,
readable CTA, restrained materials; no independently measured frame-rate claim.
Hardware WebGL context loss, OS-level reduced motion, and browser JavaScript-off
were not manually toggled. Static fallback and native links are server-rendered;
module failure/reduced-motion unit checks supplement that inspection.
CUA was used instead of the skill's separate screenshot/crit-board scripts.

## Two-tone and reversible scroll refinement

Supersedes the timed-assembly description above: four pieces start separated,
close according to scroll position and reopen on upward scroll. There is no
elapsed-time assembly. The start threshold accounts for the sculpture being
below the copy on phones. Pointer tilt does not alter piece spacing.
Navy and slate form two broad home fields, diagonal on desktop and stacked on
mobile; the builder shell is charcoal. All colours remain tokens.
Browser screenshots confirmed separated/assembled/separated states on desktop,
and assembled mobile state at 375px without horizontal overflow; console errors
were empty. Four Node tests cover monotonicity, reversibility, mobile threshold
and clamping. The existing reduced-motion static fallback remains in place.

## Dark workspace and carousel refinement

Deep navy #0A192F, raised navy #112240, off-white #F8FAFC text, sky-blue actions,
restrained gold details. This replaces pale panels; 60/30/10 is a qualitative
hierarchy, not a measured pixel ratio. Depth comes from surface steps rather than
heavy panel borders. Sixteen recorded text/control pairs pass WCAG AA; APCA
advisories for small accent text remain distinct from WCAG contrast results.

The selected-stock carousel shows ticker, name, provider sector, historical return,
weight and dollars for each holding. The full table stays directly below. Cards
scroll/snap with keyboard arrows/Home/End and native touch. Previous/Next and
opt-in playback enhance the baseline; playback stops on hover, focus entering,
manual input, hidden tab or off-screen carousel, and reduced motion disables it.
No new financial calculations, third-party animation dependencies or fake stocks.

Inputs/results/comparison/education regions receive one short visible-to-visible
entrance as they enter view; reduced motion removes transforms. Content is never
hidden pending JavaScript. Scroll reveal code runs on POST pages as well as GET.

CUA verified real Balanced results, Next/Previous boundaries, optional playback
pressed state, keyboard Home and End (settled status stock 4/4, Next disabled),
and 375px card view. A mobile intrinsic-width overflow was found and fixed using
min-width:0 on output grid children; recheck found page width=viewport width=375.
Browser console errors were empty. Full screen-reader/OS preference testing was
not performed. No claimed compliance certification. Mechanical checks supplement
the actual browser inspection; existing static fallback/table behavior remains.

## Hero retention and table restoration

User requested removal of the carousel. It has been removed from markup,
JavaScript and styles; four stocks are displayed together in the original table.
The hero now renders on GET and POST, including validation errors. Submissions
still open at #results, but scrolling up or using Home reaches the hero on the
same document and preserves the submitted results. Dark palette and section
scroll reveals remain. Earlier carousel verification is historical.
