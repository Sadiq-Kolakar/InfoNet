# INFONET Handoff

## Architecture and stack
- Stage 1 is the existing Python `sit-kg-pipeline`; the application uses its loaded knowledge graph through a read-only FastAPI `/api/v1` service backed by Neo4j.
- Frontend is implemented in `frontend/`: React 19, Vite 8, strict TypeScript, Tailwind CSS 4, React Router 7, and Cytoscape.js. Browser requests go only to the FastAPI API.

## Specifications to read
Use `01-PRD.md` (draft), `02-TRD-revised.md`, `03-System-Design-reviewed.md`, `04-API-Specification-final.md`, `05-Database-Design.md`, `06-Backend-Implementation-Plan.md`, `07-Frontend-Implementation-Plan.md`, `08-Integration-and-Testing-Plan.md`, and `apple-design-skill.md`. Existing specifications remain authoritative; this handoff records implementation state and observed discrepancies only.

## Phase and completed milestones
Frontend milestones A–D are complete: app foundation and shared API client; dashboard, directories, details, data-quality and About pages; live Cytoscape graph; integration and quality checks. Search is debounced/cancellable, graph IDs and statuses come from the API, unresolved records stay distinct, and the graph has an accessible entity-list alternative.

## Constraints
- Preserve the FastAPI + Neo4j backend and its read-only boundary. Never connect the browser to Neo4j or expose server credentials.
- Do not modify, regenerate, move, rename, or delete Stage-1 `sit-kg-pipeline/` files or outputs.
- Do not modify Neo4j data/schema or invent records, relationships, provenance, or verification statuses.
- Preserve source observations, inferred links, the unresolved evening-program pair, missing values, and the HOD state as user-confirmed but not independently source-verified.
- No commit has been made. Do not commit or display `.env` secrets.

## Git and changes
Base commit remains `7867984c2d3e8a62114dab799b268db83c99bc5f` (`chore: checkpoint INFONET backend and project docs`). Since that checkpoint, `HANDOFF.md` has been updated and the new `frontend/` app, configuration, API types/client, pages/styles, favicon, and 7 frontend tests have been added. Backend and Stage-1 pipeline have no changes. Review the untracked changes before any commit.

## Tests and integration actually run
- `npm run lint` — passed (`oxlint src`, no diagnostics).
- `npm test` — passed: 7 tests across 2 files.
- `npm run build` — passed with strict TypeScript; Cytoscape is split into a lazy-loaded chunk.
- Live API smoke checks: health, summary, about, people, laboratories, programs, graph, and data quality returned HTTP 200; an existing entity returned 200 and a nonexistent ID returned the expected 404 error envelope. The browser reached the local API successfully, confirming CORS for Vite on port 5173.
- Browser review: routes exercised at desktop 1440×1000 and mobile 390×844. Unknown-entity UI showed a safe not-found state. Its expected HTTP 404 is reported by browser DevTools as a failed resource; normal routes had no console errors. No automated screen-reader/axe audit was run.
- Backend and Stage-1 test suites were not run; neither code area was changed.

## Known issues and API/spec discrepancies
- Live `/summary` reports `conflicts: 0` and `unverified_claims: 0`, while `/data-quality` returns five items including one conflict and one source claim. Neo4j also logged unknown-label warnings for `HodClaim` and `ProgramConflict`. The dashboard uses the detailed data-quality items for those two issue counts and shows the summary-derived relationship count separately.
- `04-API-Specification-final.md` describes entity-detail related items with `entity_id`, `type`, and `relationship_id`; the current backend returns `id` and `rel_type` and omits the relationship ID. The frontend accepts the returned shape and retains the supplied entity IDs/statuses.
- The PRD describes the earlier 80-edge graph; the live graph and summary return 81 relationships (80 inferred plus the user-confirmed HOD relationship). The UI uses live API counts.
- The app has no automated accessibility audit; review keyboard/screen-reader behavior before release.

## Exact next task
Review the new frontend in the local demo. Then decide whether to authorize backend alignment with the final API contract for the summary observation counts and entity-detail relationship fields. No backend change has been made; keep any such work separate and get approval first.

## Resume prompt
Continue INFONET from this handoff. The full frontend is implemented under `frontend/`; first review it against `07-Frontend-Implementation-Plan.md` and the live API. Preserve the FastAPI + Neo4j read-only backend and Stage-1 `sit-kg-pipeline/`; do not expose secrets, invent data, or alter provenance and review statuses. The live API discrepancies are recorded above. Do not change backend code or Neo4j unless the user explicitly authorizes that work. Record only checks actually run, update this file at meaningful milestones, and do not create other tracking or documentation files.
