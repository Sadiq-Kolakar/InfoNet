# INFONET — Backend Implementation Plan

**Version:** 1.0-draft  
**Date:** 2026-10-26  
**Owner/tool:** Antigravity agent (Claude model selected by user)  
**Source contracts:** `02-TRD-revised.md`, `03-System-Design-reviewed.md`, `04-API-Specification-reviewed.md`, and `05-Database-Design.md`.

## 1. Goal and scope

Build the local, read-only FastAPI service that exposes the current INFONET Neo4j graph to the React frontend. The backend must be based on the actual normalized schema and the reviewed API contract. It must not modify Stage-1 pipeline code or make the browser connect directly to Neo4j.

Included: health, summary, about, people, laboratories, programs, entity detail, graph, data quality; input validation; safe errors; read-only queries; tests; local configuration.

Excluded from MVP: live scraping, NLP extraction, chatbot/RAG, multilingual content, authentication/admin editing, write endpoints, and automatic fetching of source/resume URLs.

## 2. Required repository layout

Use the reviewed System Design's package layout where possible. Do not create a second backend layout merely to match this document if the repo already contains an equivalent approved structure; record the chosen mapping once.

```text
backend/
  pyproject.toml                  # preferred single dependency/project config
  .env.example
  README.md
  src/
    infonet_api/
      app.py
      config.py
      db/neo4j.py
      routers/{health,summary,about,people,laboratories,programs,entities,graph,data_quality}.py
      services/                    # read/query orchestration
      queries/                     # parameterized Cypher
      schemas/                     # Pydantic response models
      errors.py
      middleware.py
    infonet_common/
      catalogue.py                 # entity and relationship allow-lists
      status_mapping.py
      settings.py                  # shared config helpers if justified
  tests/
    unit/
    integration/
```

If `requirements.txt` is used instead of `pyproject.toml`, choose one authoritative dependency manifest; do not maintain conflicting lists.

## 3. Configuration and local run

Required environment variables:

```dotenv
NEO4J_URI=neo4j://127.0.0.1:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=replace-locally
NEO4J_DATABASE=neo4j
API_HOST=127.0.0.1
API_PORT=8000
QUERY_TIMEOUT_SECONDS=5
```

`.env.example` contains placeholders only. Add `.env` to `.gitignore`; never print, commit, or put the real database password in an agent prompt. Neo4j Desktop must be running for live integration checks. Fail fast with a safe, actionable startup/configuration message if required settings are missing. Use one driver per process, close it on shutdown, and verify connectivity without writing.

## 4. API contract

Implement the nine endpoints exactly as defined in `04-API-Specification-reviewed.md`:

1. `GET /api/v1/health`
2. `GET /api/v1/summary`
3. `GET /api/v1/about`
4. `GET /api/v1/people`
5. `GET /api/v1/laboratories`
6. `GET /api/v1/programs`
7. `GET /api/v1/entities/{id}`
8. `GET /api/v1/graph`
9. `GET /api/v1/data-quality`

Before coding, update the API spec's graph relationship allow-list deliberately to include `IS_HOD_OF`, reflecting `05-Database-Design.md`. Do not blindly copy the older rule that forbids all HOD edges; it predates the user's current-HOD confirmation. Preserve the distinction that this relationship is user-confirmed and not independently source-verified. The graph should now return 81 entity nodes and 81 edges for the current loaded graph, if read-back verification confirms that state.

### 4.1 Health and dependency semantics

- `GET /health` returns HTTP 200 with a body that separately reports API liveness, Neo4j connectivity, and data-loaded state.
- Data endpoints return `503 DATABASE_UNAVAILABLE` when Neo4j is unreachable, authentication fails, or a query times out.
- Data endpoints return `503 DATA_NOT_LOADED` if Neo4j is reachable but the expected usable loaded dataset/run is absent. If the manual desktop load does not yet include a `PipelineRun` record, do not fake one: document this as a loader prerequisite or implement the agreed transitional readiness check explicitly and update the contract.
- Every other application error uses the stable envelope `{ "error": { "code": ..., "message": ..., "details": {} } }`.
- Convert FastAPI validation failures to `422 INVALID_PARAMETER`; invalid enum/range values must not leak framework-default error shapes.

## 5. Neo4j query and security rules

- API is strictly read-only. Use `session.execute_read`/read transactions; no `CREATE`, `MERGE`, `SET`, `DELETE`, `DETACH DELETE`, loader imports, or write session methods in request code.
- All user-supplied values are parameters; never interpolate query strings from query parameters or IDs.
- Scope entities to `:InfonetManaged:Entity` and type labels. Related nodes must independently satisfy the ownership boundary.
- Restrict graph edges to `AFFILIATED_WITH`, `HAS_LABORATORY`, `OFFERS_PROGRAM`, and `IS_HOD_OF`, with both endpoints marked `:InfonetManaged`.
- Relationship ownership must not depend on a relationship label (relationships do not have labels).
- Set a query timeout of 5 seconds by default; handle timeout as `DATABASE_UNAVAILABLE` without exposing driver internals.
- CORS is not database security. Bind the API to `127.0.0.1` by default. Do not fetch source or resume URLs server-side.
- Do not return records from unrelated data even if a shared database is later used.

## 6. Endpoint implementation order

### Milestone B1 — Foundation

- Project configuration, environment parsing, `.env.example`, `.gitignore`, README.
- FastAPI app lifecycle and Neo4j driver lifecycle.
- Health endpoint.
- Unit tests for config and health behavior with mocked driver.

**Acceptance:** app starts with valid local configuration; health responds safely when DB is up/down; no secrets in logs or response.

### Milestone B2 — Summary and About

- Implement database-derived entity/relationship counts, department summary, data-status counts.
- Do not hard-code snapshot counts. Count faculty/support staff from stored categories; unknown categories remain in people total and trigger a warning.
- About response only states supported facts and limitations.

**Acceptance:** summary values agree with verification Cypher; manual HOD edge is counted; no mock numbers are used as live values.

### Milestone B3 — List endpoints

- People search/filter/pagination.
- Laboratory search/pagination.
- Program search/level filter/pagination.
- Shared query helpers, response envelopes, deterministic ordering.

Search semantics: trim query; empty query is absent; lowercase and split on non-alphanumeric; every token must be a substring of lowercased name; contiguous whole query ranks first; tie-break by name then stable ID. Category/role filters are exact matches. `limit` defaults to 100, valid range 1–500; `offset` defaults to 0 and must be nonnegative. `sort=name` only for people; `order=asc|desc`.

**Acceptance:** search/filter/pagination contract tests pass against fixtures and a live integration dataset.

### Milestone B4 — Entity details and observations

- `GET /entities/{id}` with allow-listed fields, status, provenance, related entities, applicable observations, and project notes.
- Unknown IDs return scoped `404 NOT_FOUND`; don't reveal whether unmanaged IDs exist elsewhere.
- Missing values are explicit `null` and included in `missing_fields`.

**Acceptance:** a Person, Department, Laboratory, Program, HOD relationship, and unresolved program conflict are represented accurately without invented properties.

### Milestone B5 — Graph and data quality

- Cytoscape-friendly graph envelope.
- Graph only includes entity nodes and approved managed relationships; exclude auxiliary nodes.
- Include `IS_HOD_OF` with provenance metadata that clearly says user-confirmed, not independently source-verified.
- Five data-quality items come from the documented pipeline observations and maintained project notes/configuration; no request-time free-form inference and no fake IDs.

**Acceptance:** graph metadata matches returned node/edge counts and actual relationship types; data-quality item IDs/content are stable.

### Milestone B6 — Hardening and release check

- Error envelope, request logging, parameterization audit, read-only audit, timeout handling.
- Unit and integration tests; lint/type checks as configured.
- Record actual command results. Never state tests passed without running them.

## 7. Shared response/data conventions

- JSON uses `snake_case`.
- List envelope: `items`, `total`, `limit`, `offset`, `facets` as defined by API spec.
- Detail response contains `entity`, `status`, `provenance`, `related`, `observations`, `notes`.
- Entity type is derived from labels/catalogue, not guessed from ID prefix.
- Department's missing status fields must not be persisted as invented values; display-only metadata may use `not_recorded`.
- Resume URLs are returned exactly as stored; never imply reachability.
- Preserve the two evening-program rows and the Ph.D. row's missing fields.

## 8. Test plan

Minimum automated coverage:

- Health body and HTTP status with DB up/down/data missing.
- Summary counts are calculated, not constants.
- Every route's response schema.
- Invalid query parameter → 422 stable envelope.
- Empty query handling; tokenized substring search; contiguous match ranking; title prefixes; stable tie-breaks.
- Filters, totals-before-pagination, `limit` bounds, nonnegative `offset`.
- Missing entity 404 is scoped to managed records.
- Graph excludes unmanaged nodes and auxiliary nodes, includes only four approved relationship types, including `IS_HOD_OF`.
- Data-quality item stability and provenance.
- Read-only audit and parameterization; no URL fetching; no sensitive data in logs/errors.
- Live Neo4j integration tests are explicitly marked/skipped when DB is unavailable; report this honestly.

## 9. Handoff to frontend

The backend is ready for Codex when:

- OpenAPI schema matches the reviewed API contract.
- A local health and summary request works against the live Neo4j database.
- `.env.example` and run instructions are correct.
- All tests have a recorded outcome.
- API contract is updated for `IS_HOD_OF` before frontend graph integration.
- No endpoint is still returning hard-coded demo values.
