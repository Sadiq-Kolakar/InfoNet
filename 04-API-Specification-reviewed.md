# INFONET API Specification

**Document ID:** INFONET-API-04  
**Version:** 0.1 (Draft for implementation)  
**Status:** Draft — derived from the current PRD, revised TRD, and reviewed System Design  
**Runtime:** Local MVP; React + Vite + TypeScript frontend, FastAPI backend, Neo4j database  
**Base path:** `/api/v1`

> This specification describes the planned API contract. It is not evidence that the endpoints have been implemented or tested. Examples are illustrative unless explicitly stated otherwise.

## 1. Purpose and scope

The API serves read-only JSON to the INFONET frontend for the CSE-only MVP. It exposes summary information, searchable directories, entity detail and provenance, the interactive knowledge graph, data-quality items, application metadata, and health status.

The API reads from Neo4j through the official Python driver and read-access sessions. The separate loader is the only application component that writes to Neo4j. The browser must never connect directly to Neo4j. The API does not scrape websites, fetch external URLs, run NLP, modify source data, or create graph relationships.

### 1.1 Included

- CSE department summary and data counts.
- People, laboratory, and program list endpoints.
- Case-insensitive name search and the specified list filters.
- Detail for any supported entity ID.
- Graph nodes and approved relationship edges.
- Provenance, raw status fields, display status codes, missing fields, observations, and project notes.
- Data-quality items, about metadata, and health status.
- Stable error responses and request validation.

### 1.2 Excluded from the MVP

Authentication and role-based editing, write endpoints, data-entry forms, live website scraping, outbound URL checks, multilingual search/UI, chatbot/RAG, subjects, clubs, events, courses, learning resources, and additional departments.

## 2. Normative rules

The words **MUST**, **MUST NOT**, **SHOULD**, and **MAY** indicate requirement strength.

1. All application endpoints use the `/api/v1` prefix.
2. The application exposes only `GET` routes. Framework-generated `HEAD` and `OPTIONS` behavior may exist, but must be verified against the selected FastAPI version. No `POST`, `PUT`, `PATCH`, or `DELETE` application routes are allowed.
3. Responses use UTF-8 JSON and `snake_case` field names.
4. API queries MUST use parameterized Cypher. Query values must never be interpolated into query strings.
5. Every graph/list/detail query MUST be scoped to INFONET-managed entities and approved relationship types. It must not leak unrelated records from a shared Neo4j database.
6. The API MUST NOT infer, add, deduplicate, merge, or silently correct source records or relationships.
7. Missing source values are represented as explicit `null`; the response includes `missing_fields` where applicable. The API must not substitute invented defaults or presentation text.
8. Status values from the pipeline are preserved as raw values and mapped separately to display codes. A display code is not a claim that a record has been independently verified.
9. Source URLs and resume URLs are returned as stored strings. The API MUST NOT fetch them or claim that they are reachable.
10. Counts must be computed from loaded data, not hard-coded to the current dataset size.
11. No endpoint may return auxiliary source-observation nodes as ordinary graph nodes.
12. The API uses a per-query timeout of 5 seconds by default, configurable through `INFONET_QUERY_TIMEOUT_S`.
13. Database errors must be logged with a sanitized message and error class; credentials and secrets must never be logged.

## 3. Common data conventions

### 3.1 Entity object

List responses return entity summaries. Detail responses return a richer entity object.

```json
{
  "id": "ENTITY-ID",
  "type": "Person",
  "name": "Example Name",
  "attributes": {},
  "missing_fields": [],
  "status": {
    "raw": {},
    "display_codes": []
  },
  "provenance": {
    "source_url": null,
    "source_url_scope": null,
    "source_section": null,
    "extraction_method": null,
    "source_evidence": null,
    "evidence_note": null,
    "content_hash": null,
    "pipeline_id": null
  },
  "badges": []
}
```

This is a structural example, not a promise that every entity type has every source field. Pydantic response models should preserve the documented keys and serialize absent source values as `null`.

- `id`: stable pipeline entity ID.
- `type`: entity type, such as `Department`, `Person`, `Laboratory`, or `Program`.
- `name`: source-derived display name.
- `attributes`: allow-listed fields for that entity type only.
- `missing_fields`: source fields absent from that record, using original field names.
- `status.raw`: raw status fields actually present in the normalized record.
- `status.display_codes`: normalized display codes for UI badges.
- `provenance`: source and extraction metadata; fields absent from a record are `null`.
- `badges`: structured UI-facing status indicators. Each badge should include a stable `code` and, where relevant, the source field and raw value.

**Department status exception:** the normalized Department record does not contain `extraction_status` or `department_link_status`. The API MUST NOT fabricate those as stored source fields. It may expose a separate display status of `not_recorded`, with UI wording such as “No status recorded in pipeline output”.

### 3.2 List envelope

All three list endpoints use the following envelope:

```json
{
  "items": [],
  "total": 0,
  "limit": 100,
  "offset": 0,
  "facets": {}
}
```

- `items`: current page of matching records.
- `total`: total number of matching records before pagination.
- `limit`: requested page size.
- `offset`: zero-based number of records skipped.
- `facets`: included where specified; contains counts for supported filter fields.

### 3.3 Detail envelope

```json
{
  "entity": {},
  "status": {},
  "provenance": {},
  "related": {},
  "observations": [],
  "notes": []
}
```

- `entity`: entity identity and allow-listed source attributes.
- `status`: raw and display status information.
- `provenance`: source metadata.
- `related`: groups of linked entities based only on stored, whitelisted relationships.
- `observations`: source observations such as the HOD claim or program conflict; these are not graph edges.
- `notes`: project notes that explain known provenance gaps or source conflicts. Each note must be identified as a project note, not as a source record.

### 3.4 Status and uncertainty

The API must preserve raw status values and provide a stable display code. Expected display-code examples include:

- `source_stated_needs_review`
- `inferred_link`
- `unverified_claim`
- `unresolved_conflict`
- `not_recorded`

The implementation must use the shared status catalogue from `infonet_common`; it must not create ad hoc mappings in individual route handlers.

Current dataset caveats that must remain visible:

- All current records require review; none is independently verified.
- All 80 current relationships are inferred from page context.
- The HOD statement is an unverified source claim, not an `HOD` graph edge.
- Two evening-program records are retained separately because the source conflict is unresolved.
- The Ph.D. program record was derived from the saved snapshot and has no matching raw `programs.jsonl` record.
- The department description and program table contain an unresolved discrepancy.
- Page-level provenance must be identified as page-level; it must not be represented as record-specific evidence.
- Where evidence text is not stored, use `evidence_note: "no_evidence_text_stored"` rather than inventing a quotation.

## 4. Endpoint catalogue

All endpoints below are planned. They must be implemented and tested before being described as working.

| ID | Method and path | Purpose |
|---|---|---|
| E-01 | `GET /api/v1/health` | Liveness, database connectivity, and whether usable data is loaded |
| E-02 | `GET /api/v1/summary` | Department summary, counts, and data-status counts |
| E-03 | `GET /api/v1/about` | Dataset, pipeline, run metadata, and MVP scope |
| E-04 | `GET /api/v1/people` | Searchable and filterable people directory |
| E-05 | `GET /api/v1/laboratories` | Searchable laboratory directory |
| E-06 | `GET /api/v1/programs` | Program directory, level filter, and conflict information |
| E-07 | `GET /api/v1/entities/{id}` | Detail for any supported entity ID |
| E-08 | `GET /api/v1/graph` | All eligible graph nodes, approved edges, and graph metadata |
| E-09 | `GET /api/v1/data-quality` | Current open data-quality items |

Defaults for list endpoints: `limit=100`, maximum `limit=500`, `offset=0`. Pagination and filtering are supported only by E-04, E-05, and E-06. FastAPI's local developer documentation may be available at `/docs` and `/openapi.json`.

## 5. Endpoint contracts

### E-01 — Health

**Request:** `GET /api/v1/health`  
**Parameters:** none.

Returns HTTP `200` for the health-status payload, including when the database is unavailable or data is not loaded, so local scripts can read the reason. The body must clearly indicate API liveness, Neo4j connectivity, and whether a usable pipeline run/data load exists. This is the sole endpoint exempt from the normal dependency error statuses. Do not expose credentials, connection strings, stack traces, or internal host details.

Illustrative response:

```json
{
  "api": "up",
  "database": "up",
  "data_loaded": true
}
```

Use `database: "down"` when Neo4j is unreachable and `data_loaded: false` when the expected pipeline data/run is absent. Keep HTTP `200` for this endpoint only. The frontend or scripts must not interpret HTTP 200 alone as proof that data is available.

### E-02 — Summary

**Request:** `GET /api/v1/summary`  
**Parameters:** none.

Returns department information, counts calculated from the database, and data-quality summary counts.

Illustrative response:

```json
{
  "department": {
    "id": "DEPT-EXAMPLE",
    "name": "Computer Science & Engineering",
    "description": null,
    "source_url": null
  },
  "department_count": 1,
  "counts": {
    "people": 59,
    "faculty": 47,
    "support_staff": 12,
    "laboratories": 14,
    "programs": 7,
    "relationships": 80
  },
  "data_status": {
    "relationships_total": 80,
    "relationships_inferred": 80,
    "unverified_claims": 1,
    "conflicts": 1,
    "open_data_quality_items": 5
  }
}
```

Numbers above describe the current snapshot only and are illustrative. They must be computed from loaded data. `faculty` is the count of people not categorized as `Support Staff`; `support_staff` is the count categorized as `Support Staff`. Unknown categories remain included in `people` but should produce a loader warning rather than being silently assigned to a category.

### E-03 — About

**Request:** `GET /api/v1/about`  
**Parameters:** none.

Returns the current pipeline/run metadata available in the loaded graph and the scope statements needed by the About view. Include only values supported by the manifest, loaded data, or maintained project configuration. Identify the MVP as local, CSE-only, English-only, read-only, and based on the existing normalized dataset. Do not claim that tests passed or that the dataset was independently verified unless there is a recorded result supporting that claim.

The response should include a clear list of known limitations/caveats or identifiers for the maintained project notes.

If Neo4j is reachable but the required pipeline run/data is absent, data endpoints return `503 DATA_NOT_LOADED`; if Neo4j cannot be reached or authenticated, they return `503 DATABASE_UNAVAILABLE`. The health endpoint still returns HTTP 200 and reports those conditions in its body.

### E-04 — People

**Request:** `GET /api/v1/people`

Supported query parameters:

| Parameter | Type | Default | Validation and behavior |
|---|---|---|---|
| `q` | string | absent | Trim whitespace; an empty trimmed query is treated as absent |
| `category` | string | absent | Exact-match filter against the stored person category |
| `role_title` | string | absent | Exact-match filter against the stored role title |
| `sort` | enum | `name` | Only `name` is supported |
| `order` | enum | `asc` | `asc` or `desc` |
| `limit` | integer | `100` | Range 1–500 |
| `offset` | integer | `0` | Must be ≥ 0 |

Search behavior:

1. Lowercase the trimmed query and split it on non-alphanumeric characters.
2. Require every resulting token to be a substring of the lowercased person's name.
3. Names containing the full trimmed query contiguously rank before other token matches.
4. Ties are sorted by name.
5. Titles such as `Dr.` and `Mrs.` must not prevent a match.
6. Search must remain case-insensitive substring search; tokenization must not weaken that requirement.

Response: list envelope. Each item includes stored person fields, department link where present, status badges, provenance fields, and `missing_fields`. The API must not invent email, phone, research interests, subjects, publications, or resume URLs. `resume_url` is returned exactly as stored, without reachability checks.

`facets` should provide counts for `person_category` and `role_title` across the filtered result set, before pagination.

### E-05 — Laboratories

**Request:** `GET /api/v1/laboratories`

Supported query parameters: `q`, `limit`, `offset`.

Use the same search tokenization and ordering behavior as E-04, searching the laboratory name. Response uses the list envelope. Each item includes the name, department relationship where present, status badges, provenance, and `missing_fields`.

Do not add or return unsupported details such as equipment, location, lab in-charge, or a descriptive summary unless those values exist in the normalized source record. The current dataset primarily provides laboratory names and inferred department links.

### E-06 — Programs

**Request:** `GET /api/v1/programs`

Supported query parameters:

| Parameter | Type | Default | Validation and behavior |
|---|---|---|---|
| `level` | enum | absent | One of `UG`, `PG`, `Research` |
| `q` | string | absent | Search program name using the shared search behavior |
| `limit` | integer | `100` | Range 1–500 |
| `offset` | integer | `0` | Must be ≥ 0 |

Response uses the list envelope. Each item may include stored fields such as `level`, raw `intake`, `intake_count`, `duration`, `conflict_group`, department link, status badges, provenance, and `missing_fields`. Include a `conflict` object or `null` where applicable.

The two evening-program records must remain separate list items. Do not merge them or choose one as correct. The Ph.D. program record must return `intake`, `intake_count`, and `duration` as `null` where absent, and list those fields in `missing_fields`. Do not infer a level or fill in missing values unless the normalized record explicitly provides them.

### E-07 — Entity detail

**Request:** `GET /api/v1/entities/{id}`  
**Path parameter:** `id`, a non-empty entity ID.

Returns the detail envelope for any supported entity type. The implementation must query only INFONET-managed entities. Related entities must be grouped by the stored approved relationship type, and every related entity must be independently scoped to INFONET-managed data.

The detail response should include:

- `entity`: ID, type, name, and allow-listed source attributes.
- `status`: raw status fields and display codes.
- `provenance`: source URL, URL scope, source section, extraction method/status, evidence fields, content hash, and pipeline ID where present.
- `related`: linked entities grouped by relationship type.
- `observations`: applicable source observations, including the unverified HOD claim or unresolved program conflict.
- `notes`: matching maintained project notes, explicitly labeled as project notes.

If the ID does not exist within the INFONET-managed scope, return `404 NOT_FOUND`. Do not reveal whether an ID exists in unrelated database content.

### E-08 — Graph

**Request:** `GET /api/v1/graph`  
**Parameters:** none for the MVP.

Returns the complete eligible graph in a Cytoscape-friendly structure.

Illustrative response:

```json
{
  "nodes": [
    {
      "data": {
        "id": "ENTITY-ID",
        "label": "Example entity",
        "type": "Person",
        "status_codes": ["source_stated_needs_review"]
      }
    }
  ],
  "edges": [
    {
      "data": {
        "id": "RELATIONSHIP-ID",
        "source": "PERSON-ID",
        "target": "DEPARTMENT-ID",
        "type": "AFFILIATED_WITH",
        "raw_status": "inferred_from_cse_department_page_needs_review",
        "status_code": "inferred_link",
        "source_url": null
      }
    }
  ],
  "meta": {
    "node_count": 0,
    "edge_count": 0,
    "relationship_types": []
  }
}
```

Rules:

- Return only `:Entity` nodes marked as INFONET-managed and only the three approved relationship types: `AFFILIATED_WITH`, `HAS_LABORATORY`, and `OFFERS_PROGRAM`.
- `meta.relationship_types` lists the types actually returned, not merely all types permitted by the schema.
- Exclude `HodClaim`, `ProgramConflict`, source observations, `PipelineRun`, and any other auxiliary nodes from the graph.
- Never add an HOD edge. The HOD statement remains an observation/claim.
- Never synthesize relationships in the API or frontend.
- The current dataset is expected to produce 81 entity nodes and 80 relationships after a successful, reconciled load. These are verification expectations for the current snapshot, not constants to hard-code.
- The graph endpoint returns the whole graph for the MVP; graph type toggles and selection are frontend behavior.

### E-09 — Data quality

**Request:** `GET /api/v1/data-quality`  
**Parameters:** none.

Returns the five current open data-quality items as a list of structured items. Each item should have a stable ID, severity, short title, explanation, affected entity/observation selectors where available, and a route or entity ID for navigation where a reliable target exists. Do not create fake entity IDs. Use the source mapping defined in the TRD/System Design: DQI-01 (HOD source claim) and DQI-02 (program conflict) come from stored pipeline observation nodes; DQI-03 and DQI-05 come from maintained project notes; DQI-04 combines the maintained inferred-links note with the computed relationship-status count. Do not generate items through free-form inference during a request.

The items must cover the current known caveats, including provenance gaps, the Ph.D. record's missing raw counterpart, the department summary/table discrepancy, the unresolved evening-program conflict, and inferred relationships. If the final project-note file defines a different grouping, keep the API consistent with that reviewed file and update this document deliberately.

## 6. Search, filtering, and pagination

- `limit` is an integer from 1 through 500.
- `offset` is an integer greater than or equal to 0.
- Default sort is by name ascending.
- For E-04, `sort=name` is the only supported sort key; `order` accepts `asc` or `desc`.
- `category` and `role_title` are exact-match filters. A valid but unmatched value returns an empty result set (`total: 0`), not a validation error.
- `level` accepts only `UG`, `PG`, or `Research`. An invalid value returns `422 INVALID_PARAMETER`.
- The total is calculated after filters and before pagination.
- List items must have deterministic ordering; add a stable ID as a final tie-breaker when names are identical.
- Do not implement filtering or pagination on E-07 or E-08 for the MVP.

## 7. Error contract

Every application error other than the health endpoint’s status-in-body response uses the same envelope:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "The requested INFONET resource was not found.",
    "details": {}
  }
}
```

`message` must be safe for end users. `details` may be an empty object. Do not return stack traces, Cypher text, credentials, database URLs, or raw driver exceptions.

| HTTP status | Error code | When to use |
|---|---|---|
| `404` | `NOT_FOUND` | Entity ID does not exist within INFONET-managed scope |
| `422` | `INVALID_PARAMETER` | Invalid query parameter, enum, type, or range |
| `500` | `INTERNAL_ERROR` | Unexpected internal error |
| `503` | `DATABASE_UNAVAILABLE` | Neo4j is unreachable, authentication fails, or a database query times out; health remains HTTP 200 and reports `database: "down"`. |
| `503` | `DATA_NOT_LOADED` | The database is reachable but the required pipeline run/data is absent; health remains HTTP 200 and reports `data_loaded: false`. |

FastAPI request-validation exceptions must be converted to `422 INVALID_PARAMETER`, with `details.parameter` identifying the invalid parameter when possible. A trimmed empty `q` is treated as absent, not as an error. Invalid `level`, `order`, `sort`, `limit`, or `offset` values are validation errors. An unmatched `category` or `role_title` is not an error.

The final implementation must apply the health endpoint's special HTTP 200 behavior consistently with the TRD; do not accidentally replace it with the generic error status behavior.

## 8. Database scope and security

1. Every query must enforce INFONET ownership boundaries.
2. Entity nodes must be selected only when they are marked as INFONET-managed and carry the expected `:Entity` label.
3. Relationships must be restricted to the approved relationship-type allow-list and must connect eligible INFONET-managed endpoints. Do not rely on a nonexistent relationship ownership label.
4. If the database is shared, every summary, list, detail, related-entity, graph, and data-quality query must be scoped. Prefer a dedicated database where supported; otherwise apply the ownership filter consistently.
5. The API must use read-access sessions (`execute_read`) and must not issue write Cypher. For data endpoints, a missing required `PipelineRun`/usable loaded dataset returns `503 DATA_NOT_LOADED`; database connectivity/authentication/timeout failures return `503 DATABASE_UNAVAILABLE`. The health endpoint is the exception and always returns HTTP 200 with component state in its body.
6. The API must not import or call the loader.
7. CORS is a browser-origin policy, not a database authorization mechanism. It does not protect the database from non-browser clients.
8. Bind the local API to `127.0.0.1` by default. The browser communicates only with the API.
9. Do not log passwords, authorization headers, complete connection strings, or sensitive environment values.
10. Resume/source URLs are returned as data; they are not fetched server-side.

## 9. Logging and operational behavior

Log one structured line per request containing method, path, HTTP status, and duration. Database failures may include the exception class and a sanitized message. Do not log request secrets or entire records unnecessarily.

The API should fail clearly if required configuration is missing. Health output should distinguish service liveness, database connectivity, and data-loaded state. It must not imply the source data is accurate merely because the database is reachable.

## 10. Acceptance tests

The following tests are required before the API is considered complete.

### Contract and validation

- Every endpoint returns the documented response shape.
- All JSON field names use `snake_case`.
- Missing source values serialize as `null`; `missing_fields` is populated where applicable.
- `limit` values below 1 or above 500 return `422 INVALID_PARAMETER`.
- Negative `offset` returns `422 INVALID_PARAMETER`.
- Invalid `level`, `order`, and `sort` values return `422 INVALID_PARAMETER`.
- Empty/whitespace-only `q` behaves as absent.
- Unknown entity ID returns `404 NOT_FOUND` without revealing unrelated database records.
- All errors use the stable error envelope.

### Search and list behavior

- Search is case-insensitive.
- Every query token must match the name as a substring.
- Contiguous whole-query matches rank first.
- Titles such as `Dr.` and `Mrs.` do not block search.
- Category and role filters use exact matching.
- Pagination has stable ordering and correct totals.
- A valid but unmatched category or role returns `total: 0`.

### Data integrity and uncertainty

- Summary counts are calculated from the database and not hard-coded.
- Current successful dataset reconciliation expects 81 graph entity nodes and 80 graph edges.
- All 80 current relationships retain an inferred-link status.
- No HOD edge appears in graph or related-relationship output.
- The HOD claim is exposed as an observation/claim and marked unverified.
- Both evening-program records remain present and the conflict is visible.
- The Ph.D. record's missing fields remain `null` and appear in `missing_fields`.
- Department status fields absent from normalized input are not invented.
- Page-level provenance is labeled as page-level.
- No source or resume URL is fetched or reported as reachable.
- Auxiliary observation/run nodes never appear as graph entities.

### Security and isolation

- All Cypher uses parameters for user-supplied values.
- All graph and list queries enforce INFONET ownership and approved labels/types.
- Queries cannot return unmanaged records from a shared database.
- API route tests confirm no application write methods are registered.
- API sessions use read-access transactions.
- Database errors do not expose stack traces, credentials, or raw Cypher.

### Test reporting

Test results must be recorded only after execution. The pre-existing pipeline suite has not been established as passing by this document. Do not mark any test as passed based on static inspection or an illustrative response.

## 11. Implementation mapping

Suggested backend modules, consistent with the technical design:

- `src/infonet_api/app.py` — FastAPI app, middleware, exception handlers.
- `src/infonet_api/routers/health.py`
- `src/infonet_api/routers/summary.py`
- `src/infonet_api/routers/about.py`
- `src/infonet_api/routers/people.py`
- `src/infonet_api/routers/laboratories.py`
- `src/infonet_api/routers/programs.py`
- `src/infonet_api/routers/entities.py`
- `src/infonet_api/routers/graph.py`
- `src/infonet_api/routers/data_quality.py`
- `src/infonet_api/queries/` — parameterized Cypher/query helpers.
- `src/infonet_api/schemas/` — Pydantic request/response models.
- `src/infonet_api/errors.py` — stable error envelope.
- `src/infonet_common/` — entity catalogue, relationship allow-list, status mapping, settings.

Route handlers should remain thin: validate input, call a query/service helper, and serialize through Pydantic response models. The shared catalogue owns allow-lists and status mappings.

## 12. Open decisions to resolve before implementation

1. **Database isolation:** use a dedicated Neo4j database if the selected edition/configuration supports it; otherwise ensure every query scopes to INFONET-managed data. Record the chosen option in the TRD/System Design.
2. **Department status representation:** consistently expose `not_recorded` as display metadata only; do not add absent status fields to stored source records.
3. **Data-quality item source:** confirm the final `project_notes.json` / data-quality configuration and keep the five displayed items aligned with it.
4. **Neo4j version and capabilities:** confirm the actual local version and validate driver/query behavior.
5. **Test evidence:** execute unit and integration tests and record actual results before claiming completion.

## 13. Version history

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-10-25 | Initial API contract draft based on the current PRD, revised TRD, and reviewed System Design. |
| 0.2 | 2026-10-26 | Cross-checked against revised TRD/System Design; clarified dependency error codes and data-quality item sources. |
