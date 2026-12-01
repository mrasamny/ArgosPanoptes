# ADR-014: Frontend UI foundation: accessible primitives and in-house charts

| Field | Value |
|---|---|
| Status | **Accepted** by the owner with Phase 6 approval (D-110; `docs/workflows/UI_WORKFLOW_DESIGN.md` v1.0) |
| Date | 2026-12-01 |
| Deciders | Owner (approval); Claude Code (proposal) |

## Context

Architecture v1.1 fixes React with TypeScript and Vite (ADR-002). It leaves two choices to Phase 6:

- the component library and accessibility patterns (architecture §18, NFR-USA-004);
- a charting library (architecture §4).

The constraints:

- WCAG 2.2 Level AA (NFR-USA-004);
- every chart needs an accessible data-table alternative (AC-29.3);
- displayed values must be the server's exact values, rounded half-up (AC-26.6);
- a Content Security Policy that loads no third-party scripts (architecture §8.2);
- no unnecessary dependencies (`CLAUDE.md`).

The design needs only four chart types, all bar-based: a histogram, actual versus target, contribution shares, and official versus diagnostic (UI design §11.6).

## Decision

1. **React Aria Components** for interactive primitives: dialogs, menus, tabs, comboboxes, tables, checkboxes, date fields and file triggers. They provide tested keyboard, focus and screen-reader behaviour and carry no visual styling.
2. **CSS Modules with design tokens** for styling, with no runtime styling library. The tokens encode the contrast-checked palette, spacing and type scale.
3. **In-house SVG chart components**, with no charting library. Each chart:
   - is rendered from the server's report model;
   - has a caption giving the period, methodology version, N and meaning;
   - is paired with a table component showing the same data;
   - uses patterns as well as colour.
4. **React Router** for routing, and **TanStack Query** for server state, including uniform handling of `412` conflicts and problem-detail errors (ADR-011).

## Alternatives Considered

- **A styled component library (for example, MUI).** It is faster to start with, but it carries its own design system and runtime styling, and its accessibility still has to be verified screen by screen. Rejected in favour of unstyled accessible primitives.
- **Recharts or Chart.js.**
  - Recharts would serve, but adds a dependency tree for four simple bar charts.
  - Chart.js draws on canvas, which needs a separate accessible layer.
  - Neither removes the need for the paired data tables.
- **Building every primitive by hand.** Correct keyboard and screen-reader behaviour for dialogs, comboboxes and grids is costly to get right. Rejected.

## Consequences

- Accessibility rests on a maintained library for the hard widgets, and on the paired tables for charts. Automated axe-core checks and manual reviews remain required (UI design §15.2).
- Chart code is small but owned by the project. If post-MVP visualizations (trends, multi-term charts) outgrow it, a charting library can be added behind the same chart-and-table component interface.
- The visual design is the project's own, so it needs a short design-token specification at the start of Phase 8.

## References

ADR-002, ADR-011; architecture §4, §5.2, §8.2, §11, §18; NFR-USA-004; AC-26.6, AC-29.3; `docs/workflows/UI_WORKFLOW_DESIGN.md` §11.6, §15, §16
