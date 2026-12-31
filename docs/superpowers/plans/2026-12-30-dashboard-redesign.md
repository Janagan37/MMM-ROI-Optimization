# Dashboard Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox syntax.

**Goal:** A client-ready dashboard with one layout, light and dark themes, and no wrong-looking figures.

**Architecture:** Keep the React routes and components. Restyle through CSS variables, set the theme with
`data-theme` on `<html>`, and fix the three logic problems where they arise.

**Tech Stack:** React, Recharts, plain CSS, FastAPI, `@fontsource-variable/inter`.

**Spec:** `docs/superpowers/specs/2026-12-30-dashboard-redesign-design.md`

## Global Constraints
- Light: page `#f6f7f9`, surface `#ffffff`, text `#14171f`, accent `#2456d6`.
- Dark: page `#0f1420`, surface `#171e2d`, text `#eef1f7`, accent `#7aa2ff`.
- Sidebar 232px. Font Inter, self-hosted.
- The synthetic-data notice stays visible on every page.
- Sorting, filtering, CSV download, keyboard use and text size keep working.

## Review Focus
- Saved preferences from before this change (no `theme` key) must behave as System.
- Blocked localStorage: theme button still switches for the session.
- Null reach (channels that have none) shows "n/a", not 0.
- Counts under 1,000 and negative counts format correctly.
- Wide tables at phone width scroll inside their box; the page does not.

### Task 1: Weekly reach and number format
**Files:** `backend/app/analytics/roi.py`, `backend/tests/test_channels.py`,
`frontend/src/format.js`, `frontend/src/pages/Channels.jsx`
**Produces:** each `/api/channels` row has `avg_weekly_reach: float | null`; `compact(v): string`.
- [ ] Test `avg_weekly_reach` equals reach summed per week then averaged, and is null where reach is null. Run: fails.
- [ ] Add it in `channel_detail`. Run: passes.
- [ ] `compact`: >= 1e7 gives `"1,100 Cr"` style, >= 1e5 `L`, >= 1e3 `K`. Check with node.
- [ ] Channels table column "Avg weekly reach".

### Task 2: Themes, font, shell
**Files:** `frontend/package.json`, `main.jsx`, `styles.css`, `App.jsx`, `pages/Account.jsx`,
`components/icons.jsx` (new), `components/ui.jsx`, `pages/Budget.jsx`, `index.html`
**Produces:** preference `theme: "system" | "light" | "dark"`; `<Icon name />`.
- [ ] Install Inter; remove the Public Sans files.
- [ ] Rewrite `styles.css` with both token sets.
- [ ] Sidebar icons, header synthetic chip and theme button, Theme select in Settings.
- [ ] Budget shows `<Loading />` until the plan arrives.

### Task 3: Charts, tables, landing
**Files:** `components/charts.jsx`, `styles.css`, `landing.css`, `pages/Landing.jsx`
- [ ] Charts and tooltips read the tokens; sticky first table column; landing uses the same tokens and has the theme button.

### Task 4: Verify
- [ ] `backend/.venv/bin/pytest` passes; `npm run build` passes.
- [ ] Every route in both themes at 1280px and 375px; no console errors.
