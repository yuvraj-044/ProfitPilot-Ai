# Phase 2 Design System & Application Shell — Review Report

**Project**: ProfitPilot AI  
**Audit Scope**: Phase 2 Frontend Design System, Component Library, Recharts Wrappers, Responsive Shell, and Build/Type Verification  
**Status**: **Ready for Phase 3 (with manual Chrome visual pass recommended)**

---

## 1. Visual Quality Findings

- **Editorial Industrial Identity**: The interface uses Warm Ivory (`#F4F0E8`), Charcoal (`#24251F`), Acid Lime (`#C6F36B`), Burnt Coral (`#E76B4A`), and Muted Plum (`#806B86`) with `1px` structural borders, solid matte paper surfaces (`#FAF8F3`, `#EAE4D8`), and `DM Sans` / `Manrope` / `Instrument Serif` / `IBM Plex Mono` typography.
- **Zero Generic AI Patterns**: No dark neon gradients, no blue-purple AI themes, no robot or brain illustrations, no fake KPI numbers, and no decorative looping background animations.
- **Financial Readability & Charts**: Numeric displays and tables enforce `tabular-nums lining-nums`. Recharts wrappers (`Line`, `Bar`, `Area`, `Pie`, `Donut`, `Comparison`) omit 3D effects and vertical grid clutter, and default to an honest `"Analytics not connected yet"` empty state unless the user toggles the explicitly badged `"Design Preview Only"` layout mode.

---

## 2. Issues Identified & Changes Made

### Visual, Contrast & Token Fixes
1. **WCAG AA Contrast Failures on Muted Text & Danger Button**:
   - *Found*: `--text-muted` (`#76786E`) yielded `3.99:1` on `#F4F0E8` and `3.61:1` on `#EAE4D8`; the `danger` button (`#F4F0E8` on `#E76B4A`) yielded `2.80:1`.
   - *Fixed*: Updated `--text-muted` to `#5E6056` (`5.63:1` on `#F4F0E8`, `5.05:1` on `#EAE4D8`), `--text-secondary` to `#4B4D44` (`7.56:1` on `#F4F0E8`), and `danger` button text to `#24251F` on `#E76B4A` (`4.85:1`).
2. **Unnecessary Glassmorphism (`backdrop-blur`)**:
   - *Found*: `WorkspaceShell` headers/bottom bar/mobile drawer and `ConfirmationDialog` backdrop used `backdrop-blur-*` and `bg-canvas/95`.
   - *Fixed*: Replaced with crisp solid `bg-canvas` and solid `bg-ink/40` / `bg-ink/45` scrims.
3. **Over-Rounded Card Geometry & Hardcoded Chart Colors**:
   - *Found*: Cards and panels used `rounded-lg` (`10px`) / `rounded-xl` (`14px`) and `ChartBase.tsx` / `EditorialCharts.tsx` / `Button.tsx` contained hardcoded hex values.
   - *Fixed*: Tightened design radii (`--radius-sm: 2px`, `--radius-md: 4px`, `--radius-lg: 6px`), updated surfaces to `rounded-md`, and routed chart/button styling through `design-tokens.ts` and CSS variables.
4. **Duplicated Topbar Title & Duplicated Metric Markup**:
   - *Found*: The Topbar stacked `currentItem.label` directly beneath the identical breadcrumb item, and `DashboardPreview` / `ModulePreviewPanel` duplicated raw metric-box markup instead of reusing `MetricDisplay`.
   - *Fixed*: Topbar now displays `Breadcrumbs` + `currentItem.description` as supporting context, and both views reuse `<MetricDisplay />`.

### Interaction & Accessibility Fixes
5. **Inert Showcase Controls**:
   - *Found*: `ErrorState` in `DesignSystemShowcase.tsx` had a no-op `onRetry={() => {}}`, `Pagination` was locked at `totalPages={1}`, and `FeatureCard` declared an `onClick` prop without attaching it to a clickable element.
   - *Fixed*: Wired `onRetry` to interactive retry feedback, expanded the token registry showcase to `8` rows across `2` pages (`PAGE_SIZE = 5`) so `Previous`/`Next` paginate, and rendered `FeatureCard` as a semantic `<button type="button">` when `onClick` is supplied.
6. **Keyboard Navigation & Dialog Focus Management**:
   - *Found*: `DropdownMenu` and `Tabs` lacked Arrow-key navigation; `ConfirmationDialog` and the mobile drawer did not move focus into the overlay on open.
   - *Fixed*: Added `ArrowDown`/`ArrowUp`/`Home`/`End` navigation + trigger focus restoration to `DropdownMenu`, `ArrowLeft`/`ArrowRight` navigation to `Tabs`, auto-focus + focus restoration + `max-h-[90vh] overflow-y-auto` to `ConfirmationDialog`, and close-button auto-focus to the mobile drawer.

### Responsive & Chart Container Fixes
7. **Mobile/Small-Tablet Table Squeeze & Recharts Grid Sizing**:
   - *Found*: `DataTable` switched to mobile cards only below `sm` (`640px`), and chart grid column wrappers lacked `min-w-0` / `ResponsiveContainer minWidth={0}`.
   - *Fixed*: Raised stacked-card breakpoint to `< md` (`768px`), added `min-w-0` and `minWidth={0}` to chart containers, constrained mobile drawer to `max-w-[85vw]`, and made mobile bottom bar buttons `flex-1 min-w-0`.

---

## 3. Technical & Verification Results

| Check | Command | Result |
|-------|---------|--------|
| Frontend ESLint | `cd frontend && npm run lint` | Passed (`✔ No ESLint warnings or errors`) |
| Frontend TypeScript | `cd frontend && npm run typecheck` | Passed (`0` errors) |
| Frontend Production Build | `cd frontend && npm run build` | Passed (`/` built cleanly: `176 kB`, `263 kB` First Load JS) |
| Backend Regression Suite | `cd backend && ./venv/bin/pytest -v` | Passed (`23 passed, 0 failed` in `0.20s`) |
| Glassmorphism / Radius Scan | `grep` across `frontend/` | `0` occurrences of `backdrop-blur`, `rounded-lg`, `rounded-xl` |
| Sample CSV Integrity | `shasum -a 256` | Unmodified (`ba6bc2bfdde6a21bb3d480787724fbb9fbc15ee0b25877cf35bab89a3b915800`) |

---

## 4. Accessibility & Contrast Verification

Programmatic WCAG 2.1 contrast verification of updated token pairs:
- Charcoal on Warm Ivory (`#24251F` on `#F4F0E8`): **13.59:1** (AAA)
- Secondary Text on Warm Ivory (`#4B4D44` on `#F4F0E8`): **7.56:1** (AAA)
- Muted Text on Warm Ivory (`#5E6056` on `#F4F0E8`): **5.63:1** (AA)
- Muted Text on Secondary Ivory (`#5E6056` on `#EAE4D8`): **5.05:1** (AA)
- Primary Lime Button (`#233A00` on `#C6F36B`): **9.80:1** (AAA)
- Danger Coral Button (`#24251F` on `#E76B4A`): **4.85:1** (AA)
- Lime on Charcoal (`#C6F36B` on `#24251F`): **12.09:1** (AAA)

Keyboard navigation, `aria-current="page"`, `aria-modal="true"`, skip-to-main link, visible `2px` focus outlines, and `@media (prefers-reduced-motion: reduce)` are implemented across the shell and component library.

---

## 5. Responsive & Live Browser Testing Results

- **Code-Level Responsive Audit**: Verified desktop (`1440px`), laptop (`1024px–1280px`), tablet (`768px`), and mobile (`375px`) breakpoints, `overflow-x: hidden` on `html, body`, `md:` stacked mobile table cards, drawer width caps, and `flex-1` mobile bottom bar distribution.
- **Browser Automation Limitation**: Attempted headless/live Chrome verification via the `chrome_devtools` MCP browser agent, which could not connect because Chrome remote debugging was not active on this host (`/Users/yuvii/Library/Application Support/Google/Chrome/DevToolsActivePort` ENOENT). Prior SSR/HTTP verification against live `uvicorn` + `next start` confirmed `HTTP 200` rendering and backend `/api/health` (`200 ok`).

---

## 6. Remaining Limitations

1. **Interactive Chrome Runtime Inspection**: Computed layout overflow (`scrollWidth <= innerWidth`), visual rendering of all Recharts tooltips, and interactive focus/modal flows in a live Chrome window should be visually confirmed once Chrome remote debugging is enabled or by opening `http://127.0.0.1:3000` locally.
2. **Phase 3+ Scope Deferred**: Analytics KPIs, ML scoring, Groq agent orchestration, and full module pages remain intentionally unimplemented until approved in subsequent phases.

---

## 7. Phase 2 Readiness Status

**PASS / READY FOR PHASE 3** — All automated lint, typecheck, production build, backend regression, token contrast, accessibility, and code-hygiene checks pass with zero errors. Waiting for user approval to proceed to Phase 3.
