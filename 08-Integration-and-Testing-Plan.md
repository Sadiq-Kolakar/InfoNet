# INFONET — Integration and Testing Plan

**Version:** 1.0-draft  
**Date:** 2026-10-26  
**Purpose:** Shared release checklist for the database, Antigravity backend, and Codex frontend.

## 1. System under test

The MVP is a local read-only web application with the following path:

`React/Vite frontend → FastAPI backend → Neo4j Desktop local database`

The Stage-1 pipeline remains a separate immutable normalization process. A separate loader is responsible for loading/reconciling data. The frontend never talks directly to Neo4j; the API never writes to Neo4j.

### Current expected graph

- 81 `:InfonetManaged:Entity` nodes: 1 Department, 59 People, 14 Laboratories, 7 Programs.
- 81 relationships: 59 `AFFILIATED_WITH`, 14 `HAS_LABORATORY`, 7 `OFFERS_PROGRAM`, 1 `IS_HOD_OF`.
- The three original CSV-derived relationship classes are inferred and need review.
- `IS_HOD_OF` for Dr. R. Sumathi is user-confirmed on 2026-10-26 but not independently verified from an official source.
- The two evening-program records remain separate; the program conflict remains unresolved.
- The original normalized CSV snapshot has 80 relationships. The live HOD edge is a project-level override and must be made reproducible before release.

These counts are acceptance targets from the user-reported Neo4j session. Re-run verification before final sign-off.

## 2. Environments and configuration

### Local developer environment

- Neo4j Desktop instance: `infonet-local`, local database `neo4j`, connection URI `neo4j://127.0.0.1:7687`.
- Backend: FastAPI bound to `127.0.0.1:8000` by default.
- Frontend: Vite development server on its configured local port.
- Credentials are local environment variables only; never commit `.env`, expose passwords in screenshots/logs, or paste them into AI prompts.

Maintain `.env.example` with placeholders. Ensure `.env`, virtual environments, `node_modules`, caches, and generated secrets are ignored by Git.

## 3. Test layers

### L1 — Static/configuration checks

- Python dependency/project configuration resolves.
- TypeScript type-check passes.
- Frontend production build succeeds.
- Formatting/lint commands pass if configured.
- No real secrets in tracked files.

### L2 — Unit tests

Backend:
- Settings validation and missing configuration.
- Query helpers use parameters and expected ownership filters.
- Search tokenization/ranking, exact filters, pagination, and status mapping.
- Response serializers preserve nulls and `missing_fields`.
- Stable error envelope and health behavior.

Frontend:
- API client serializes query parameters and handles network/HTTP errors.
- Loading, empty, warning, and error states.
- Directory filters and pagination controls.
- Graph response-to-Cytoscape mapping.
- HOD provenance label, inferred-edge label, program conflict, and missing fields.
- Keyboard focus and reduced-motion behavior where testable.

### L3 — Neo4j integration tests

Run only when the local DB is available. Verify the schema and counts with read-only queries. Tests must not mutate the user's active graph unexpectedly. Use fixtures or a separate test database for loader write/idempotency tests where possible.

- Database connectivity and read-only query execution.
- Entity counts and type counts.
- Relationship counts and endpoint direction.
- HOD edge ID/provenance and uniqueness after reload.
- No disconnected entity nodes.
- No unmanaged records leaked by any API query.
- Program conflict and source observation handling.

### L4 — API contract tests

- Every endpoint follows `04-API-Specification-reviewed.md`, amended for `IS_HOD_OF`.
- Health returns HTTP 200 and accurately reports API/database/data-loaded states.
- Data endpoints return `503 DATABASE_UNAVAILABLE` for connection/auth/timeout failures and `503 DATA_NOT_LOADED` for a reachable DB without usable loaded data.
- Invalid parameters return `422 INVALID_PARAMETER` with the stable error envelope.
- Missing managed entity returns `404 NOT_FOUND` without disclosing unmanaged IDs.
- List totals are computed after filters and before pagination.
- All queries are parameterized and scoped.
- API exposes no write routes and executes no write Cypher.

### L5 — Browser end-to-end checks

Run the backend and frontend against the real local Neo4j data.

1. Open overview; verify live counts and data status.
2. Search for `Sumathi` and confirm Dr. R. Sumathi appears without invented profile fields.
3. Open her detail and verify the HOD state says user-confirmed/not independently source-verified.
4. Open the graph; check 81 nodes and 81 edges, four relationship types, and distinct HOD-edge status.
5. Select an inferred relationship and verify status/source information is visible.
6. Open programs; confirm both evening-program records remain visible and conflict is explained.
7. Open the Ph.D. program; absent fields remain absent/null and are shown as not recorded.
8. Open Data Quality; verify all five configured items and valid navigation targets.
9. Stop Neo4j or simulate API failure; ensure loading ends and a safe error state appears.
10. Check laptop and mobile widths, keyboard navigation, reduced motion, reduced transparency, and higher-contrast preference.

## 4. Database verification queries

Entity counts:

```cypher
MATCH (n:InfonetManaged:Entity)
RETURN count(n) AS totalNodes,
       count(CASE WHEN n:Department THEN 1 END) AS departments,
       count(CASE WHEN n:Person THEN 1 END) AS people,
       count(CASE WHEN n:Laboratory THEN 1 END) AS laboratories,
       count(CASE WHEN n:Program THEN 1 END) AS programs;
```

Relationship counts:

```cypher
MATCH (:InfonetManaged)-[r]->(:InfonetManaged)
RETURN type(r) AS relationshipType, count(r) AS total
ORDER BY relationshipType;
```

HOD check:

```cypher
MATCH (p:InfonetManaged:Person)-[r:IS_HOD_OF]->(d:InfonetManaged:Department)
RETURN p.id, p.name, d.id, d.name, properties(r);
```

Unconnected entities:

```cypher
MATCH (n:InfonetManaged:Entity)
WHERE NOT (n)--()
RETURN n.id, labels(n);
```

Expected: 81 entities; relationships 59/14/7/1; no unconnected entity nodes. If the results differ, stop and investigate instead of adjusting expected counts to match a faulty load.

## 5. Loader/rebuild safety tests

Before release, implement and verify the separate loader so the database can be rebuilt reproducibly. Required checks:

- A clean load from the normalized snapshot plus explicit HOD override produces the expected graph.
- Running the loader twice does not create duplicate nodes or relationships.
- The HOD override is applied idempotently and receives a deterministic relationship ID.
- Missing endpoints, duplicate IDs, invalid types, or manifest mismatch fail before destructive pruning.
- A failed load does not report success.
- Pruning is limited to INFONET-managed nodes and approved relationships between managed endpoints; unrelated records are never deleted.
- Original Stage-1 inputs/outputs are not silently rewritten by the loader.
- A report captures counts, input hashes, warnings/errors, loader version, and Neo4j version.

The existing manual database load is not proof that this loader exists or that reload is safe. Do not run destructive loader tests against a shared or valuable database.

## 6. Security and privacy checks

- API database account should be read-only where practical; if local setup initially uses the Desktop `neo4j` admin account, document this as a development limitation and do not let API code issue writes.
- Never expose the Neo4j password, full connection string, raw exceptions, stack traces, or Cypher query text in API responses.
- All Cypher values supplied by requests are parameters.
- CORS is not treated as database security.
- Backend does not request source/resume URLs.
- Every query is scoped to managed data and approved relationships.
- No browser direct database access and no write endpoints/UI.

## 7. Apple-inspired UI quality checks

Use the uploaded `apple-design-skill.md` as a concrete checklist, not as an instruction to add animation everywhere.

- Interaction feedback starts immediately; no unnecessary delay/debounce.
- Gesture-driven interactions follow input continuously, remain interruptible, and hand off velocity when relevant.
- Springs are critically damped by default; bounce is reserved for momentum-driven gestures.
- Enter/exit paths are spatially consistent and anchored to their trigger.
- Motion uses `transform`/`opacity` where possible and does not block user input.
- `prefers-reduced-motion`, `prefers-reduced-transparency`, and `prefers-contrast: more` are respected.
- Translucent surfaces remain legible and fall back to solid/opaque surfaces when requested.
- Typography uses responsive sizing, considered tracking/leading, and system fonts by default.
- Every state has understandable feedback: loading/status, completion, warning, and error.
- Keyboard focus and non-hover interaction paths are present; status is not communicated by color alone.

## 8. Release gates

### Gate A — Database

- Live counts verified.
- HOD override documented and repeatable.
- Program conflict and source observations preserved.
- Loader idempotency/pruning boundaries tested.

### Gate B — Backend

- All nine endpoints implemented.
- Contract and security tests pass.
- Test outcomes and known limitations recorded.

### Gate C — Frontend

- All MVP pages use real API data.
- Search/details/graph/data-quality flows work.
- Accessibility, reduced motion/transparency, and responsive checks recorded.

### Gate D — Integrated demo

- Fresh start instructions followed from a clean terminal.
- Neo4j, API, and UI start without undocumented manual steps.
- Full end-to-end checklist passes or remaining failures are explicitly listed.
- No claim of “complete” or “tested” without recorded evidence.

## 9. Test report template

| Check | Command / method | Result (pass/fail/blocked) | Evidence / notes |
|---|---|---|---|
| Python tests | Fill in after implementation | Not run | — |
| Frontend type-check | Fill in after implementation | Not run | — |
| Frontend build | Fill in after implementation | Not run | — |
| API contract tests | Fill in after implementation | Not run | — |
| Neo4j integration | Fill in after implementation | Not run | — |
| End-to-end flow | Fill in after implementation | Not run | — |
| Reduced-motion / accessibility | Manual checklist | Not run | — |

Never replace “Not run” with “Pass” based on code inspection alone.
