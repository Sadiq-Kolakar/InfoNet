# INFONET — Frontend Implementation Plan

**Version:** 1.0-draft  
**Date:** 2026-10-26  
**Owner/tool:** Codex  
**Contract:** `04-API-Specification-reviewed.md` plus the deliberate HOD update described in `05-Database-Design.md`.

## 1. Goal

Build the read-only INFONET CSE web application with React, Vite, TypeScript, Tailwind CSS, and Cytoscape.js. The interface should make the CSE people, laboratories, programs, and relationships easy to find and explore while making provenance, inference, missing data, and conflicts visible. MVP is local-demo, English-only, and read-only.

The visual direction is Apple-inspired: restrained, high-craft, responsive, direct, spatially consistent, and accessible. This is not a request to copy Apple's proprietary UI; use the principles in `apple-design-skill.md` as interaction and visual quality requirements.

## 2. MVP screens

1. **Overview:** department identity and description, live counts from `/summary`, data-quality overview, shortcuts to people/labs/programs/graph.
2. **People directory:** search, category/role filters where supported, stable pagination, status/provenance badges, detail navigation.
3. **Laboratories:** name search, status/provenance, detail navigation; do not invent equipment or lab descriptions.
4. **Programs:** name search, level filter, intake/duration where present, visible conflict treatment for both evening-program records.
5. **Entity detail:** entity facts, missing-field indication, provenance, related entities, observations/project notes. Current HOD state is visible as “Current HOD — user-confirmed; not independently source-verified.”
6. **Knowledge graph:** Cytoscape graph from `/graph`; type filters/legend and selection details; inferred relationships visually distinct from the user-confirmed HOD edge.
7. **Data quality:** five stable issues from `/data-quality`, each with explanation and navigation target when available.
8. **About:** CSE-only scope, English-only/read-only MVP, dataset limitations, source and load metadata supported by `/about`.

No chatbot, RAG, live scraping, multilingual interface, admin editing, login, or synthetic data.

## 3. Frontend structure

```text
frontend/
  package.json
  vite.config.ts
  tsconfig.json
  .env.example
  src/
    main.tsx
    app/                 # routes, app shell, providers
    api/                 # typed fetch client and endpoint functions
    types/               # API request/response types
    components/
      layout/             # navigation, page shell, toolbar
      feedback/           # loading, empty, warning, error states
      data-quality/       # status markers, provenance labels
      entities/           # entity cards, property lists, related links
    pages/
      OverviewPage.tsx
      PeoplePage.tsx
      LaboratoriesPage.tsx
      ProgramsPage.tsx
      EntityDetailPage.tsx
      GraphPage.tsx
      DataQualityPage.tsx
      AboutPage.tsx
    features/graph/       # Cytoscape lifecycle, styling, selection
    hooks/                # query/state hooks
    styles/               # tokens, global CSS, reduced-motion styles
    test/                 # component and API-client tests
```

Keep all API calls inside `src/api/`; components must not construct ad hoc URLs or embed sample records. Use a single `VITE_API_BASE_URL` with local default `http://127.0.0.1:8000/api/v1` (or equivalent documented Vite config). Never place Neo4j credentials in frontend environment variables.

## 4. API integration

Use the nine endpoints from the reviewed API contract. Update the graph type union to include `IS_HOD_OF`; do not let the frontend invent edges. The graph edge style should distinguish:

- Inferred relationships (`AFFILIATED_WITH`, `HAS_LABORATORY`, `OFFERS_PROGRAM`) with an “inferred — needs review” legend.
- `IS_HOD_OF` with a distinct but restrained “user-confirmed; not independently source-verified” legend and detail panel.

If API implementation is not ready, temporary mock data may be used only in a dedicated mock adapter/test fixture and must be visibly identified as mock. It must be switchable off cleanly and must never be presented as live database data. Prefer a typed API client and realistic loading/error/empty states from the start.

## 5. Apple-inspired visual and interaction system

### 5.1 Design principles

Apply the uploaded Apple Design skill's principles: Purpose, Agency, Responsibility, Familiarity, Flexibility, Simplicity (not mere minimalism), Craft, and Delight. Every visual or motion effect must help comprehension, feedback, orientation, or task completion.

- Use the platform system font first (`system-ui`), optical sizing where supported, negative tracking for large display text, near-neutral body tracking, and comfortable body line height.
- Define a small token system for light/dark surfaces, text, borders, status colors, spacing, radii, shadows, and type scale. Prefer restrained neutrals and clear contrast over flashy gradients.
- Use translucent toolbars/sheets only where they clarify hierarchy; ensure legibility over changing content. Respect `prefers-reduced-transparency` with a more opaque background and no blur.
- Use consistent page transitions and anchored popovers/sheets. Enter/exit paths should be symmetric and originate from the control that opened the surface.
- Status must never be communicated by color alone; pair color with a label/icon/text.

### 5.2 Motion and direct manipulation

- Provide immediate pressed-state feedback on pointer-down/active state; don't add artificial delays.
- Gesture-driven interactions (graph pan/zoom, sheets, draggable panels if any) must follow pointer movement continuously and be interruptible. Use pointer capture for custom drag interactions and respect the original grab offset.
- Use spring motion for gesture-driven surfaces when needed. Default to critically damped/no overshoot (`bounce: 0`, response/duration roughly 0.3–0.4s in Motion's spring API); slight bounce is reserved for genuine momentum/flick behavior, not ordinary menus.
- When a gesture releases into a spring, carry release velocity if the interaction supports it. If a gesture reverses, animate from the current presentation value rather than jumping to a previous target.
- Avoid adding custom physics to Cytoscape's built-in pan/zoom unless necessary. Keep graph navigation predictable and avoid competing gesture recognizers.
- Prefer compositor-friendly `transform` and `opacity`; do not animate layout-heavy properties on every frame.
- Honor `prefers-reduced-motion: reduce`: remove parallax, large slides, elastic overshoot, and nonessential spring movement; use short opacity/cross-fades or immediate state changes while preserving meaningful feedback.
- Honor `prefers-reduced-transparency: reduce` and `prefers-contrast: more`.

### 5.3 Accessibility and usability

- Keyboard navigation and visible focus styles for all controls.
- Semantic headings, buttons, links, tables/lists, labels, and accessible names.
- Do not rely on hover alone; support touch and keyboard for status explanations and graph entity selection where practical.
- Search inputs validate inline; show loading, success/completion, warning, and error states distinctly.
- Empty states explain why there are no results and how to clear filters.
- On mobile widths, provide a usable navigation pattern and readable entity details; graph may use a simplified layout but must retain node/edge information.
- Text-size changes should not break layout; use `rem`, `em`, flexible layouts, and wrapping rather than fixed-height text containers.

## 6. Graph visualization

Use Cytoscape.js for the graph. Required behavior:

- Consume the actual `/graph` response and validate its shape before rendering.
- Map `data.id`, `label`, `type`, and status fields into Cytoscape elements; use stable IDs.
- Type-specific but restrained node styles; a clear legend; distinguish inferred links from `IS_HOD_OF`.
- Pan, zoom, fit-to-view, reset, select node/edge, and navigate from a selected entity to detail.
- Edge selection reveals relationship type, status/provenance, and source URL as stored. Do not fetch the URL.
- Graph view must not contain auxiliary observation/run nodes or synthesize connections.
- Provide a non-canvas/list alternative or accessible selected-element details so the core information isn't available only through graph visuals.
- If data is large in a future phase, revisit progressive rendering; current MVP has 81 nodes and 81 edges, which should be manageable without advanced graph virtualization.

## 7. Data quality and provenance presentation

Use one reusable status vocabulary with plain-language labels. Preserve raw status values in API/types but show understandable text such as “Inferred — needs review,” “User-confirmed — not independently source-verified,” “Conflict unresolved,” and “Not recorded.” Do not claim records are independently verified. Label source URL scope as page-level where appropriate. Show absent values as “Not recorded” rather than blank or fabricated.

Program conflict handling must keep both evening-program records visible and link them to the same conflict issue. The Ph.D. record's missing `intake`, `intake_count`, and `duration` stay missing. Never invent faculty email/phone/research interests/subjects/publications or lab equipment/location/in-charge.

## 8. Implementation milestones

### F1 — App shell and API client

Set up Vite/React/TypeScript/Tailwind, routing, design tokens, typed API client, error boundary, and global loading/empty/error components.

**Acceptance:** app runs locally; health can be checked; API errors render safely; no credentials are present in frontend config.

### F2 — Overview and About

Connect summary/about endpoints; build count cards and scope/caveat presentation from live data.

**Acceptance:** no hard-coded counts; DB unavailable and data-not-loaded states are clear.

### F3 — Directories and detail

Build people, lab, and program views with search/filter/pagination; implement entity details and provenance/related sections.

**Acceptance:** exact backend search/filter semantics, deterministic pagination, no fabricated data, accessible empty states.

### F4 — Graph

Build Cytoscape view and interaction details using actual API data; include `IS_HOD_OF` and its special provenance state.

**Acceptance:** node/edge counts and type set match API response; no synthetic nodes/edges; keyboard/touch alternatives exist for key actions.

### F5 — Data quality and polish

Implement issue list, entity navigation, reduced motion/transparency, responsive layouts, contrast/focus review, and motion refinement.

**Acceptance:** all five items display from API; preferences are respected; motion never blocks interaction.

### F6 — Frontend tests and integration

Test API client, loading/error/empty states, search controls, navigation, graph mapping, HOD badge, program conflict, missing fields, and responsive layouts.

## 9. Definition of done

- All MVP pages use the real backend API; mocks are removed or clearly isolated to tests.
- No direct Neo4j connection from the browser and no credentials in frontend files.
- No create/edit/delete UI actions.
- Graph is generated only from API nodes/edges and shows the four approved relationship types.
- The HOD relationship is not styled as independently verified.
- Reduced-motion and reduced-transparency preferences are honored.
- Keyboard focus, labels, contrast, mobile/laptop layouts, and loading/error/empty states are checked.
- Test commands and results are recorded honestly.
