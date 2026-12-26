# Implementation Plan: Collapsible panel groups

Source spec: `docs/specs/SPEC-collapsible-panel-groups.md`

## Overview
Ship one increment after V1: collapse the stage, sound and panel settings in `custom/bd2-fav-random.js` behind pointer-friendly toggle buttons, while keeping the character picker at the top.

## Architecture decisions
- Keep `bd2-fav-random.js` as the owner of panel decoration.
- Insert direct-child toggle buttons before each group start and tag members with `data-bd2-group-member` + CSS sibling rules, so Vue can re-render managed rows without wrappers.
- Keep group starts marked with `.bd2-group-start` / `data-bd2-group` for screen-reader grouping; hide the old pseudo-label.

## Task List
- [x] Task 1: Contract tests for group toggles, persistence key, states, compact-height CSS and pipeline (no search).
- [x] Task 2: Implement `decoratePanel()` group membership + toggles + persisted state + CSS; default collapsed.
- [x] Task 3: Verify panel height, click toggles, persistence, layout at 1920/1366/1280; commit.

## Outcome
- Collapsed picker panel: 713.5px tall at 1920×1080, 608.5px at ≤800px-tall viewports (fits 1366×768 and 1280×720) with no scroll. Expanded groups keep scroll inside the panel; paging still advances (`第 1/39 页` → `第 2/39 页`) while collapsed.
- Toggle buttons show localized labels and a rotating chevron; clicking one expands/collapses its group immediately and saves state across reloads.

## Risks
- Vue patching the picker row can drop injected nodes → MutationObserver ensures toggles are reattached idempotently.
- Accidental regressions to `check_fav_random.py` literals → keep existing style/JS strings; append overrides only.
- Collapsing hides slider values until expanded → group labels stay visible and state persists; acceptable for v2.
