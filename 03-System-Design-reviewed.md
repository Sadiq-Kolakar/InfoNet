# INFONET — System Design

**INFONET — College Information Management System**
*Local, read-only, English-only, CSE-only college knowledge-graph MVP*

Siddaganga Institute of Technology (SIT), Tumakuru — Department of Computer Science and Engineering

---

## 1. Document Control and Scope

### 1.1 Purpose

This document translates the PRD and the TRD into a coherent system architecture for the INFONET MVP. It states how the planned components divide responsibility, how data moves, what each component may read and write, how the graph is shaped and loaded, what the API and UI expose, and how each design element is traced to a requirement and a planned test. It is the third document in the sequence `01-PRD` → `02-TRD` → `03-System-Design`.

It does **not** rewrite the PRD or TRD, contain application code, define the later `04-Graph-Data-Design.md`, or claim that anything planned has been built, run, or tested.

### 1.2 Document control

| Field | Value |
|---|---|
| Document | `03-System-Design.md` |
| Version | 0.1 |
| Date | 2026-10-25 |
| Status | **DRAFT.** Not reviewed. No approvals are recorded or claimed. |
| Product-scope authority | The PRD supplied as `PRD.md`. Its own control block names it `01-PRD.md`, version 0.3, DRAFT. It is treated here as `01-PRD-revised.md`, exactly as TRD §1.2 treats it. |
| Technical-requirements authority | The TRD supplied as `02-TRD-revised.md`; a second upload, `02-TRD-revised_1.md`, is identical to it on a text comparison. Its own control block names it `02-TRD.md`, version 0.1, DRAFT. |
| Other artifacts read | `sit-kg-pipeline.zip`: file listing, `run_manifest.json`, and the field names and line counts of the normalized JSONL files were read directly. No code, test, or database command was executed. `Mini_Updated.pptx` was not consulted for this document. |
| Team and guide (from PRD §1.2) | Sharadhi H N, Sadiq B K, Sandesh L B, Shubham Patil. Guide: Dr. Srinivas K. |
| Approvals | **None recorded.** |

### 1.3 Source-of-truth rules applied

1. The PRD controls product scope; the TRD controls technical requirements. Where the TRD and PRD differ, the PRD wins (TRD §1.2).
2. Requirement IDs (FR, NFR, DR, DQ, UX, US, UN, UC, OQ, SM, TR-*, TD, TO, EN, V, L, E, Q, G, T-*, M-*, DQI, PN, S) are used exactly as defined in the PRD and TRD. This document adds only **DD-nn** (additional design decisions, §12.4) and **SC-nn** (source conflicts, §12.5).
3. Conflicts between source documents are listed in §12.5. Where the design needs a working default to stay coherent, the default is labeled as such and tied to an open item. Nothing is resolved silently.
4. Counts such as 59 or 14 describe the **current** dataset. No component may hard-code them (TRD §1.6); they are read from data and reconciled to the manifest.

### 1.4 Statement tags

| Tag | Meaning |
|---|---|
| **Existing** | An artifact that exists today: the Stage-1 pipeline and its `out/` directory. |
| **Planned** | To be built for the MVP. **Nothing marked Planned exists yet.** |
| **Future** | Long-term vision or later phases (PRD §16). Not part of this design. |
| **[Verified]** | Checked directly against a supplied artifact while drafting this document. |
| **Proposed** | A decision taken from the TRD/PRD register (TD-nn, TR-*) and not yet confirmed. |
| **Proposed (this document)** | A structural proposal made here to make the design implementable (for example module names inside a package). Adjustable without changing any requirement. |
| **Open** | Unresolved; carried in §12. |

### 1.5 MVP scope

| Area | MVP content | Requirements |
|---|---|---|
| Scope limits | Local demo; CSE department only; English only; read-only; data from the existing normalized dataset only. | PRD §9, FR-038, FR-033, DR-01, TR-ARCH-04 |
| Data | One department, 59 people (47 faculty + 12 support staff), 14 laboratories, 7 program records (6 distinct names), 1 unverified HOD claim, 1 preserved program conflict; 80 inferred relationships. | PRD §3.3, §11.1 |
| Load | Repeatable, idempotent, ownership-safe load from pipeline output into Neo4j with count and fingerprint reconciliation. | FR-028, NFR-007 |
| API | Read-only FastAPI endpoints E-01…E-09 under `/api/v1`. | FR-029, FR-033 |
| UI | Dashboard, People, Laboratories, Programs, Graph, entity detail, plus Data Quality and About (both Should). | FR-001…FR-039 (priorities per PRD), FR-034 |
| Honest data presentation | Inferred links, unverified claim, conflict, missing values, page-level provenance shown as such. | FR-015, FR-024, FR-030, FR-031, DQ-01…DQ-08 |

### 1.6 Explicit exclusions

Not designed and not to be implemented in the MVP (PRD FR-040…FR-047, TRD TR-ARCH-06): Kannada/Hindi UI or content; NLP extraction; natural-language search, chatbot, RAG; recommendations; scraping or crawling inside the application; authentication, roles, administrator editing; other departments, subjects, clubs, events, study resources; production deployment, Docker packaging of INFONET, institution-wide integration. Also excluded by TR-ARCH-01: any second database, cache, queue, search engine, or external runtime service. Also out of the application: URL availability checking (DV-01 is a separate data-steward activity) and data editing of any kind (DR-06).

### 1.7 Existing, planned, and future

| Item | Status | Notes |
|---|---|---|
| Stage-1 pipeline `sit-kg-pipeline` v0.1.0: `run_pipeline.py`, `src/sitkg_pipeline/{pipeline,normalize,validation,hashing,io_utils,report}.py`, `tests/`, `requirements.txt`, input bundle zip | **Existing** [Verified: file listing] | Unchanged by the MVP (DR-05). The 30 test functions were counted statically by the PRD/TRD authors; **the suite has not been executed** and no pass result exists. |
| Pipeline output `out/00_input_copy`, `01_raw_immutable`, `02_normalized`, `03_reports` | **Existing** [Verified: listing, manifest, JSONL field names and line counts] | `02_normalized` and `03_reports/run_manifest.json` are the loader's inputs. `00_input_copy` and `01_raw_immutable` are never opened by the loader. |
| Loader `infonet_loader`, shared catalogue `infonet_common`, API `infonet_api`, Neo4j database, React SPA, Cytoscape graph view, project-notes sidecar, `.env.example`, reports folder | **Planned** | None exists. |
| Multilingual UI/content, NLP extraction, admin workflow, other departments, chatbot/RAG, recommendations, production hosting | **Future** | PRD Phases 2–4. Not claimed anywhere in this design. |

### 1.8 Evidence limitations carried forward

| Limitation | Source | Design consequence |
|---|---|---|
| The pipeline test suite has not been executed; no pass result is claimed. | PRD NFR-010, SM-09; TRD T-PIPE-01 | S0 must execute it and record the real output before any regression claim (§11). |
| No record in the dataset is independently verified. | PRD §3.3, §12.2 | No "verified" display code exists (§4.8). |
| Every record traces to one saved HTML snapshot of one page; `source_url` is page-level. | EN-05 | `source_url_scope = page` labeling; no record-specific URL is ever invented. |
| Raw `faculty.jsonl` and `hod_claims.jsonl` are 0 bytes; the Ph.D. record has no counterpart in raw `programs.jsonl`. The normalized files carry no field recording this. | EN-08 | Caveats come from the version-controlled project-notes sidecar, labeled "Project note". |
| Laboratory entities carry names only and no evidence text. | PRD §3.3; TRD §4.3 | `evidence_note = no_evidence_text_stored`; static `absent_attributes` list. |
| 47 of 59 people carry a stored resume URL; no destination has been checked. | PRD §3.3, R-12 | Stored string displayed as recorded; no reachability claim. |
| Neo4j edition/version, demo machine, tool versions, and all setup commands are unselected or untested. | TO-01, TO-02, TO-03; TRD §11.3 | Marked Open in §9 and §12; no command is claimed tested. |
| Performance and usability thresholds are provisional. | NFR-001–003, TO-14 | Report-only until the environment is fixed. |

---

## 2. System Architecture

### 2.1 Context

INFONET is a single-machine application. A person opens the React app in a browser; the app calls a local FastAPI service; the service reads a local Neo4j database. The database content is produced offline by the Stage-1 pipeline and written by a separate command-line loader. No component contacts `sit.ac.in` or any other external service at runtime (TRD §2.1).

| Actor / system | Role |
|---|---|
| Student, visitor, faculty, evaluator | Read-only users of the browser UI. |
| Data steward (team member) | Runs the pipeline and the loader; reads the load report (UC-08). |
| Stage-1 pipeline (**Existing**) | Produces `02_normalized/*` and `03_reports/run_manifest.json`. Makes no network requests [Reported]. |
| SIT website | **Not contacted** at runtime. Resume URLs are displayed as recorded strings. |

### 2.2 Component responsibilities

| Component | Status | Responsibility | Must not |
|---|---|---|---|
| **Stage-1 pipeline** | Existing | Normalize the recovery bundle into entities, relationships, source observations, a validation report, and a manifest. | Be modified by the MVP; access Neo4j. |
| **Loader** `infonet_loader` (CLI `infonet-load`, placeholder name) | Planned | Discover and validate pipeline output; reconcile to the manifest; upsert idempotently into Neo4j in one transaction; prune only INFONET-managed stale records; verify counts and fingerprint; write a load report. The **only application component that writes to Neo4j**. | Edit, merge, dedupe, default, or silently drop records; create relationships absent from input; use `DETACH DELETE`; touch unmanaged data; open `01_raw_immutable/` or `00_input_copy/`; make network requests. |
| **Neo4j** | Planned (version Open, TO-01) | Store entities, the three whitelisted relationship types, two source-observation nodes, and one `PipelineRun` node. | Be reachable by the browser; hold a second copy of the data elsewhere. |
| **API** `infonet_api` (FastAPI + Uvicorn) | Planned | Serve read-only JSON for every UI feature: lists, search, detail with status and provenance, related groups, graph, data-quality items, about/health. Answers browser requests through read-access sessions only. | Expose any write path; run write Cypher; import `infonet_loader`; fetch external URLs; scrape; run NLP; edit data. |
| **Frontend** `frontend` (React + Vite + TypeScript + Tailwind CSS, Cytoscape.js) | Planned | Render the views of §7 with honest status markers. Talks only to the API. | Connect to Neo4j; compute facts the API did not supply; create graph nodes or edges client-side; claim a URL is reachable. |
| **Shared catalogue** `infonet_common` | Planned | One definition of labels, field allow-lists, required fields, status-code mapping, person-category grouping, relationship whitelist, settings. | Contain I/O or business logic. Settings only parse environment variables. |
| **Project-notes sidecar** `backend/content/project_notes.json` | Planned | Version-controlled project notes for caveats the data cannot express (PN-01…PN-04). | Alter or override any pipeline record. |

### 2.3 Container diagram

```mermaid
flowchart LR
    subgraph EX["Existing - Stage 1 pipeline"]
        RB["Recovery bundle zip"] --> PL["sit-kg-pipeline v0.1.0"]
        PL --> NO[("02_normalized: entities, relationships, source_observations")]
        PL --> MF["03_reports/run_manifest.json"]
    end

    subgraph PLN["Planned - MVP, all local, bound to 127.0.0.1"]
        LD["infonet_loader CLI - only writer"]
        NEO[("Neo4j")]
        API["infonet_api - FastAPI, read-only, /api/v1"]
        UI["React SPA with Cytoscape.js - served by Vite dev server"]
        SC["project_notes.json sidecar"]
    end

    NO -->|"read JSONL, cross-check CSV"| LD
    MF -->|"counts, hashes, version"| LD
    SC -->|"V17 note checks"| LD
    LD -->|"one write transaction"| NEO
    LD -.->|"reads for preflight, duplicate checks, reconciliation, fingerprint"| NEO
    API -->|"read-access sessions only"| NEO
    SC -->|"notes served in responses"| API
    UI -->|"HTTP GET"| API
    U(("Browser user")) --> UI
    DS(("Data steward")) --> LD
```

Reading the diagram:

- Solid arrow from the loader to Neo4j is the only write path. The dotted arrow is the loader's read path.
- The browser reaches Neo4j only through the API. No arrow connects the browser or the UI to Neo4j, and none may be added.
- The API is the reader that serves the frontend. It is **not** the database's only reader: the loader also reads Neo4j (§2.6).

### 2.4 Request path: browser to API to database

```mermaid
sequenceDiagram
    autonumber
    actor U as Browser user
    participant SPA as React SPA (Planned)
    participant VITE as Vite dev server and /api proxy (Planned)
    participant API as FastAPI (Planned)
    participant DB as Neo4j (Planned)
    U->>SPA: open a view or type a search
    SPA->>VITE: GET /api/v1/... via the single API client
    VITE->>API: forward to 127.0.0.1:8000
    API->>API: validate path and query parameters
    API->>DB: parameterized read-only Cypher via execute_read, per-query timeout
    DB-->>API: rows
    API->>API: map raw status to display code, add provenance, null and missing_fields
    API-->>VITE: JSON list, detail, or error envelope
    VITE-->>SPA: response
    SPA-->>U: loading, then data, empty, or error state
```

| Step | Behavior | Source |
|---|---|---|
| 2–3 | In development the browser calls the Vite origin; Vite proxies `/api` to `http://127.0.0.1:8000`. CORS is still configured on the API for direct calls. Dev-server and API ports are defaults to verify (TO-03). | TRD §7.4, TR-SEC-04 |
| 4 | Invalid `level`, `order`, `sort`, `limit`, `offset` → `422 INVALID_PARAMETER`. | TR-SEC-05, §6.5 |
| 5 | Every Cypher statement is parameterized and runs through `execute_read`. A shared guard returns `503 DATA_NOT_LOADED` if no `PipelineRun` node exists and `503 DATABASE_UNAVAILABLE` on connection, authentication, or timeout failure. `/health` is exempt and always returns HTTP 200. | TR-API-07, §6.5 |
| 7 | Absent properties are returned as explicit `null` and listed in `missing_fields`; raw status values are returned beside display codes. | TR-API-03, TR-API-04 |

### 2.5 Data-ingestion path (separate from the request path)

```mermaid
flowchart TD
    A["Data steward runs pipeline on recovery bundle - Existing"] --> B["out/02_normalized and run_manifest.json"]
    B --> C["infonet-load validate - V01 to V17, no database access"]
    C -->|"any fatal check"| X1["Exit 1 - nothing written"]
    C -->|"pass"| D["infonet-load load - connect, V18, record version"]
    D --> E["Idempotent schema DDL, own transactions"]
    E --> F["One explicit write transaction: preflight, upsert, scoped prune, PipelineRun, read-back, fingerprint"]
    F -->|"any failure or mismatch"| X2["Rollback - exit 2 - previous graph intact"]
    F -->|"all checks pass"| G["Commit"]
    G --> H["Write load report - exit 0, or exit 3 if the report cannot be written"]
    G --> I["API serves the committed graph read-only"]
```

The ingestion path and the request path share only Neo4j. They never run inside the same process, and `infonet_api` never imports `infonet_loader` (TR-ARCH-03). Full lifecycle in §5.

### 2.6 Database permissions and ownership

| Actor | Neo4j read | Neo4j write | Notes |
|---|---|---|---|
| Browser / React SPA | **Never** | **Never** | HTTP `GET` to the API only (TR-ARCH-02). |
| API | Yes, read-access sessions through `execute_read` only | **No** | Serves the frontend/application path. |
| Loader | Yes: connectivity check, ID-collision and ownership preflight, duplicate checks, read-back counts, relationship-whitelist and endpoint checks, managed-scope checks, fingerprint verification, and `infonet-load report` | **Yes — the only application writer** | Writes only inside one explicit transaction (§5.8). |
| Stage-1 pipeline | No | No | File output only. |
| Data steward | Through the loader only | Through the loader only | May use the Neo4j installation's own status tool for reachability. Hand-editing the graph is prohibited (DR-06). |

Ownership rules (TRD §5.5.1):

| # | Rule |
|---|---|
| O1 | INFONET owns nodes carrying the `:InfonetManaged` label (all entity and source-observation nodes it loads, plus the `PipelineRun` singleton) and relationships of the three whitelisted types whose two endpoints are both `:InfonetManaged`. |
| O2 | `:InfonetManaged` is a Neo4j label, not a property added to a source record. API graph responses still expose only `:Entity` nodes and the three whitelisted relationship types, so the marker does not change the user-facing 81 nodes / 80 edges. |
| O3 | The loader never adopts, modifies, or deletes an unmanaged node. Relationships have no Neo4j labels; a relationship is loader-owned only when its type is whitelisted and both endpoints carry `:InfonetManaged`. Any input-ID collision with an existing relationship that does not match the expected relationship type and managed endpoints aborts the load before mutation. |
| O4 | Pruning is type- and ownership-scoped, uses plain `DELETE` (never `DETACH DELETE`), and removes stale relationships before stale nodes. |
| O5 | A dedicated Neo4j database is preferred where the selected edition supports it (TO-01). If a shared database is used, O1–O4 are mandatory, and §12.4 DD-02 applies to read scoping. |

**Shared-credential caveat (TD-20, TO-11).** The baseline assumes the loader and the API use one Neo4j user. The database therefore does not itself prevent the API process from writing. Read-only behavior of the API rests on routing, code isolation, session mode, and CORS (§6.6). A separate read-only Neo4j role is used only if the chosen edition supports it; it is not assumed.

### 2.7 Runtime topology

| Process | Default binding (Proposed; ports to verify, TO-03) | Started by |
|---|---|---|
| Neo4j | `bolt://localhost:7687` (assumption, TO-01) | Operator, per the chosen install method (TO-13) |
| API (Uvicorn) | `127.0.0.1:8000` | Operator |
| Frontend dev server (Vite) | `http://localhost:5173` (default to verify) | Operator |
| Loader | Short-lived CLI run | Data steward |

LAN and public exposure are out of scope (TR-ARCH-04, TR-SEC-04).

### 2.8 How the architecture satisfies TR-ARCH-01…06

| ID | Design response |
|---|---|
| TR-ARCH-01 | Runtime parts are exactly Neo4j, API, SPA (Vite in development) and the offline loader CLI. The sidecar is a file, not a service. |
| TR-ARCH-02 | §2.3, §2.6: browser → API → Neo4j; loader is the only application writer and also a reader. |
| TR-ARCH-03 | One Python project, three packages, one virtual environment; import rules in §3.3. |
| TR-ARCH-04 | Loopback binding; no LAN exposure. |
| TR-ARCH-05 | Entity types defined once in the `infonet_common` catalogue; extension steps in §3.4. |
| TR-ARCH-06 | Exclusions in §1.6 are not designed. |

---

## 3. Repository and Module Structure

> **Proposed structure.** Apart from `sit-kg-pipeline/`, **nothing below exists yet.** Package-level layout follows TRD §2.5. Module-level files inside packages are **Proposed (this document)**; they can be renamed or merged without changing any requirement, provided the import rules in §3.3 hold.

### 3.1 Directory tree

```text
infonet/
├─ sit-kg-pipeline/                 # EXISTING - copied in unchanged (location: TO-05)
│  ├─ README.md, requirements.txt, run_pipeline.py
│  ├─ src/sitkg_pipeline/           # existing modules: pipeline, normalize, validation, hashing, io_utils, report
│  ├─ tests/                        # existing; 30 test functions counted statically, not executed
│  ├─ data/00_input/                # existing recovery-bundle zip
│  └─ out/                          # existing generated output; read-only loader input
│     ├─ 00_input_copy/, 01_raw_immutable/     # never opened by the loader (DR-05)
│     ├─ 02_normalized/{entities,relationships,source_observations}/
│     └─ 03_reports/{validation_report.md, run_manifest.json}
├─ backend/                         # PLANNED - one Python project, one virtual environment
│  ├─ pyproject.toml
│  ├─ content/project_notes.json    # PLANNED sidecar: PN-01..PN-04
│  ├─ src/
│  │  ├─ infonet_common/            # PLANNED
│  │  ├─ infonet_loader/            # PLANNED
│  │  └─ infonet_api/               # PLANNED
│  └─ tests/{unit,integration,fixtures}/   # PLANNED
├─ frontend/                        # PLANNED
│  ├─ package.json, vite.config.ts, Tailwind config, tsconfig (strict)
│  └─ src/{api,components,pages,graph,strings,hooks,types}/
├─ docs/                            # 01-PRD.md, 02-TRD.md, 03-System-Design.md (this file, once placed)
├─ reports/                         # PLANNED - generated load reports (reports/loads/) and test-record.md; not hand-edited
├─ .env.example                     # PLANNED - placeholders only
└─ .gitignore                       # PLANNED - includes .env
```

### 3.2 Module responsibilities

**Backend packages (all Planned)**

| Path | Responsibility | Notes |
|---|---|---|
| `infonet_common/catalogue.py` | Per entity type: Neo4j labels, pipeline file mapping, field allow-list, required fields, optional fields, summary and detail field lists, fields reported in `missing_fields`; relationship-type whitelist (`AFFILIATED_WITH`, `HAS_LABORATORY`, `OFFERS_PROGRAM`); observation subtypes. | The single place a new type is added (TR-ARCH-05). |
| `infonet_common/status.py` | The raw-status → display-code table (§4.8) and the faculty/support grouping from `person_category`. | TD-07. No "verified" code exists. |
| `infonet_common/settings.py` | Parses environment variables of §9. | Parsing only; no file, network, or database I/O. |
| `infonet_loader/cli.py` | Commands `validate`, `load`, `report`; options; exit codes 0–3. | Placeholder command names (TRD §5.2). |
| `infonet_loader/inputs.py` | Fixed, catalogue-driven list of input paths; JSONL/CSV/manifest readers. | Never lists or opens `01_raw_immutable/` or `00_input_copy/`. |
| `infonet_loader/checks.py` | Checks V01–V17 (and V18 on `load`), collecting every failure rather than stopping at the first. | §5.4 |
| `infonet_loader/projection.py` | The storable projection of each record: null → absent; `conflicting_fields` → `conflicting_fields_json`; no other change (TR-LOAD-04). One function feeds both the write and the input-side fingerprint. | Prevents drift between what is written and what is hashed. |
| `infonet_loader/fingerprint.py` | Canonical serialization and SHA-256 (TR-LOAD-03). | DD-03 |
| `infonet_loader/preflight.py` | Read-only ownership and ID-collision checks against Neo4j. | DD-05 |
| `infonet_loader/transaction.py` | Steps L5–L12: upsert entities, observations, relationships; scoped prune; `PipelineRun`; in-transaction read-back and reconciliation; commit or rollback. | Only module containing write Cypher. |
| `infonet_loader/report.py` | Load report as JSON and Markdown; `report` command summary. | §5.11 |
| `infonet_api/main.py` | App construction, CORS (methods `GET, HEAD, OPTIONS`), per-request logging, exception handlers. | `infonet_api.main:app` is the placeholder Uvicorn target in TRD §11.3. |
| `infonet_api/db.py` | Driver lifecycle; a single helper that opens read-access sessions and runs queries only through `execute_read` with the per-query timeout. | The only module that touches the driver. |
| `infonet_api/routers/` | One router per endpoint group: health, summary, about, people, laboratories, programs, entities, graph, data-quality. Only `GET` handlers. | E-01…E-09 |
| `infonet_api/queries/` | Parameterized Cypher text for Q-01…Q-09. | No write keywords (T-API-17 scans this package). |
| `infonet_api/schemas.py` | Pydantic response models: list, detail, error shapes; Badge, EntitySummary, EntityRef, RelatedGroup, Provenance, Observation, ProjectNote. | §6.2 |
| `infonet_api/serializers.py` | Row → schema mapping: status mapping via `infonet_common`, `null` materialization, `missing_fields`, `source_url_scope`, observation association, `absent_attributes`. | One place where "missing" and "not_recorded" are produced. |
| `infonet_api/errors.py` | Error envelope and the stable codes of §6.5. | TD-16 |
| `infonet_api/notes.py` | Reads `project_notes.json` for responses. | DD-08 |
| `backend/tests/` | `unit/` (no database), `integration/` (real Neo4j, marker `integration`), `fixtures/` (synthetic bundle and broken variants, §11). | |

**Frontend (all Planned)**

| Path | Responsibility |
|---|---|
| `src/api/client.ts`, `src/api/types.ts` | The single API client `apiGet<T>(path, params, signal)` and hand-written response types mirroring §6. Components never call `fetch` directly (TR-FE-04). |
| `src/hooks/` | `useApi(fetcher, deps)` (loading / error / success union), URL-state hooks, `useStrings()`. |
| `src/strings/en.ts` | All user-facing English text (TR-FE-06). |
| `src/components/` | Shared components of §7.3: `AppShell`, `NavBar`, state displays, `StatusBadge`, `StatusLegend`, `NotStated`, `RoleTitle`, `ResumeLink`, `ConflictBanner`, `SourceClaimCard`, `ProvenanceBlock`, `RelatedEntityList`, `EntityDetail`, `DetailDrawer`, `EntityPage`, `SearchBox`, `FilterSelect`, `EntityList`. |
| `src/pages/` | One page per route of §7.1. |
| `src/graph/` | `buildElements(apiGraph)` (pure, unit-tested), `GraphCanvas`, `GraphControls`, `GraphLegend`, `GraphSearch`, `EdgeInfo`. |
| `src/types/` | Shared TypeScript types. |

### 3.3 Import and dependency rules

```mermaid
flowchart LR
    COM["infonet_common - catalogue, status, settings"]
    LDR["infonet_loader"]
    API["infonet_api"]
    LDR --> COM
    API --> COM
    API -.->|"forbidden import - TR-ARCH-03"| LDR
```

| Rule | Enforcement |
|---|---|
| `infonet_api` must not import `infonet_loader` and contains no write Cypher. | T-API-17 (static scan and negative write test). |
| `infonet_common` has no I/O and no business logic. | Design review. |
| Only `infonet_loader/transaction.py` issues write statements; only `infonet_api/db.py` opens API sessions. | Design review; T-API-17 for the API side. |
| The frontend imports nothing from the backend; the contract is the HTTP API of §6. | Structure. |

### 3.4 Extension procedure (NFR-014, TRD §4.10)

To add an entity type or another department later: (1) add the type to the catalogue (labels, field allow-list, required fields, display fields); (2) add the pipeline file mapping to the loader inputs; (3) add a list router that reuses the generic query helpers (detail already works through `/entities/{id}`); (4) add the type's graph style, strings, and list route in the frontend. Multiple departments additionally need a `department_id` filter on list and summary endpoints, which is **not built** (TD-23). Verified by design review only.

---

## 4. Data and Graph Design

### 4.1 Source inventory

All counts are the **current** dataset (PRD §3.3, §11.1; manifest `counts`). They are read from data at runtime and reconciled; never hard-coded.

| Pipeline file | Records | Pipeline ID prefix [Verified, TRD] | Becomes |
|---|---|---|---|
| `entities/departments` | 1 | `DEPT-` | `:Entity:Department` |
| `entities/people` | 59 (47 faculty + 12 support staff) | `DERIVED-PERSON-` | `:Entity:Person` |
| `entities/laboratories` | 14 | `DERIVED-LAB-` | `:Entity:Laboratory` |
| `entities/programs` | 7 records, 6 distinct names (both evening-program records kept) | `DERIVED-PROG-` | `:Entity:Program` |
| `source_observations/hod_claims` | 1 | `DERIVED-HOD-CLAIM-` | `:SourceObservation:HodClaim` |
| `source_observations/program_conflicts` | 1 | `PROG-CONFLICT-` | `:SourceObservation:ProgramConflict` |
| `relationships/person_affiliated_with_department` | 59 | `REL-PERSON-DEPT-<person id>` | `AFFILIATED_WITH` |
| `relationships/department_has_laboratory` | 14 | `REL-DEPT-LAB-<lab id>` | `HAS_LABORATORY` |
| `relationships/department_offers_program` | 7 | `REL-DEPT-PROG-<program id>` | `OFFERS_PROGRAM` |
| `03_reports/run_manifest.json` | 1 | — | `:PipelineRun` (loader-defined singleton) |

Entity nodes in the graph: 1 + 59 + 14 + 7 = **81**. Relationships: 59 + 14 + 7 = **80**, all with `confidence_status = inferred_from_cse_department_page_needs_review`. Person role-title distribution (PRD §11.1): Assistant Professor 38, Instructor 8, Associate Professor 5, Professor 3, Professor & HOD 1, Computer Operator 2, System Manager 1, "Support Staff" 1. Person category counts: Professor 4 (including the record labeled "Professor & HOD"), Associate Professor 5, Assistant Professor 38, Support Staff 12.

IDs are preserved exactly (TR-DATA-01, DR-04). Entity **type** is read from labels, never parsed from an ID prefix (TD-03).

### 4.2 Graph model

```mermaid
flowchart TD
    subgraph ENT["Graph entities - label Entity plus one type label, all also InfonetManaged"]
        P["Person x59 - 47 faculty, 12 support staff"]
        D["Department x1"]
        L["Laboratory x14"]
        G["Program x7 - two share conflict_group PROG-CONFLICT-001"]
    end
    P -->|"AFFILIATED_WITH inferred x59"| D
    D -->|"HAS_LABORATORY inferred x14"| L
    D -->|"OFFERS_PROGRAM inferred x7"| G

    subgraph OBS["Source observations - SourceObservation label, NO edges"]
        H["HodClaim x1 - unverified"]
        C["ProgramConflict x1 - unresolved"]
    end

    subgraph META["Run metadata - NO edges"]
        R["PipelineRun x1 - singleton"]
    end
```

Observation and run-metadata nodes are separate labeled nodes with no relationships. They cannot appear in a graph query by construction (TD-04, TR-DATA-02). The graph is a **hub-and-spoke** structure: every relationship touches the single Department node. This is the decided MVP baseline (OQ-08, PRD §9.5).

### 4.3 Source-to-graph mapping

```mermaid
flowchart LR
    F1["people.jsonl"] --> N1["Person nodes"]
    F2["laboratories.jsonl"] --> N2["Laboratory nodes"]
    F3["programs.jsonl"] --> N3["Program nodes"]
    F4["departments.jsonl"] --> N4["Department node"]
    F5["three relationship files"] --> E1["three relationship types, endpoints located by person_id, laboratory_id, program_id, department_id"]
    F6["hod_claims.jsonl"] --> O1["HodClaim node, no edge"]
    F7["program_conflicts.jsonl"] --> O2["ProgramConflict node, no edge"]
    F8["run_manifest.json plus Department source_url plus loader output"] --> M1["PipelineRun node"]
```

### 4.4 Node labels and properties

Property names equal pipeline field names (snake_case). **Req** = key must be present and non-null in that record type's actual input schema (check V05). Optional properties are stored only when non-null (TD-05). The loader adds no property to any entity, observation, or relationship record other than `conflicting_fields_json` (TR-DATA-06).

**Department** (`:InfonetManaged:Entity:Department`)

| Property | Req | Notes |
|---|---|---|
| `id`, `name`, `description`, `source_url`, `content_hash` | Yes | `description` shown verbatim as source text (FR-003, DQ-08). `source_url` is page-level. |

The pipeline's Department record has **no** `extraction_status` or `department_link_status` [Verified, EN-01]. None is stored or added (§4.8).

**Person** (`:InfonetManaged:Entity:Person`)

| Property | Req | Notes |
|---|---|---|
| `id`, `name`, `role_title`, `person_category`, `directory_category`, `department_id` | Yes | `role_title` verbatim, never normalized (FR-008). `source_section` is `faculty` for all 59, including support staff; the faculty/support split relies on `person_category`. |
| `resume_url` | **No** | Absent for the 12 support staff. Stored exactly as recorded (DR-09). |
| `department_link_status`, `extraction_status` | Yes | Raw values (§4.8). |
| `source_url`, `source_section`, `source_evidence`, `content_hash` | Yes | |

**Laboratory** (`:InfonetManaged:Entity:Laboratory`)

| Property | Req | Notes |
|---|---|---|
| `id`, `name`, `department_id`, `department_link_status`, `extraction_status`, `extraction_method`, `source_section`, `source_url`, `content_hash` | Yes | `extraction_method` e.g. `explicit_laboratory_names_sentence_split`. **No `source_evidence` field exists** for laboratories; none is synthesized. Names only: no equipment, location, in-charge, or description. |

**Program** (`:InfonetManaged:Entity:Program`)

| Property | Req | Notes |
|---|---|---|
| `id`, `name`, `level`, `department_id`, `department_link_status`, `extraction_status`, `extraction_method`, `source_section`, `source_evidence`, `source_url`, `content_hash` | Yes | `level` ∈ UG / PG / Research in the current data. |
| `intake` (string), `intake_count` (integer), `duration` | **No** | Absent on the Ph.D. record. Both `intake` (raw, e.g. `"06"`) and `intake_count` (6) are stored (EN-03). |
| `conflict_group` | **No** | Present on exactly the two evening-program records. |

**HodClaim** (`:InfonetManaged:SourceObservation:HodClaim`)

| Property | Req | Notes |
|---|---|---|
| `id`, `claim_type`, `claim_status`, `person_name`, `role_title`, `department_id`, `source_section`, `source_evidence`, `source_url`, `content_hash` | Yes | `claim_status` = `source_claim_needs_independent_verification`. |
| `claim_promoted_to_relationship` | Yes (boolean) | Must be `false` (V11). |

The claim record has `person_name` and `role_title` but **no person ID** (EN-06).

**ProgramConflict** (`:InfonetManaged:SourceObservation:ProgramConflict`)

| Property | Req | Notes |
|---|---|---|
| `id`, `program_name`, `resolution_status` | Yes | `resolution_status` = `unresolved_preserved_both`. |
| `conflicting_entity_ids` | Yes (list of string) | The two Program IDs. |
| `conflicting_fields_json` | Yes (string) | Loader-serialized JSON of the source `conflicting_fields` map (Neo4j properties cannot hold nested maps). **Informational only:** its arrays are sorted independently and do not pair by position (EN-02). |

The supplied conflict record has no `source_url` or `content_hash` field [Verified: JSONL field names]. None is added.

**PipelineRun** (`:InfonetManaged:PipelineRun`, the only loader-authored data)

| Property | Notes |
|---|---|
| `id` | Constant `PIPELINE-RUN-CURRENT`. |
| `pipeline_version`, `run_at_utc`, `input_zip_name`, `input_zip_sha256`, `verified_snapshot_sha256` | Copied from `run_manifest.json`. |
| `source_page_url` | Taken from the Department record's `source_url` (the manifest has none, EN-07). |
| `manifest_counts_json` | Manifest `counts` serialized as JSON. |
| `validation_errors`, `validation_warnings` | Integers from the manifest. In the supplied manifest these two values sit **inside** `counts` [Verified], so the loader reads them from there and excludes them from record-count comparisons (V04). |
| `fingerprint` | Deterministic graph fingerprint (§5.9). Stable across idempotent reloads. |
| `loader_version`, `neo4j_version` | Recorded for NFR-016. |
| `last_loaded_at` | UTC timestamp. The only property expected to change on an idempotent reload. |

### 4.5 Relationship types

| Type | Direction | Pipeline file | ID pattern | Stored properties | Current count |
|---|---|---|---|---|---|
| `AFFILIATED_WITH` | `(:Person)→(:Department)` | `person_affiliated_with_department` | `REL-PERSON-DEPT-<person id>` | `id`, `relationship_type`, `confidence_status`, `source_url` | 59 |
| `HAS_LABORATORY` | `(:Department)→(:Laboratory)` | `department_has_laboratory` | `REL-DEPT-LAB-<lab id>` | same | 14 |
| `OFFERS_PROGRAM` | `(:Department)→(:Program)` | `department_offers_program` | `REL-DEPT-PROG-<program id>` | same | 7 |

Endpoint IDs (`person_id`, `laboratory_id`, `program_id`, `department_id`) locate endpoints and are not stored on the relationship. `relationship_type` is stored for fidelity and must equal the Neo4j type (V10).

**There is no `HOD_OF` or any HOD-type relationship; no faculty–laboratory, faculty–subject, or faculty–program relationship; and no relationship from or to a source observation or `PipelineRun`.** The whitelist in `infonet_common` contains exactly the three types above (TR-DATA-02, TR-DQ-06).

### 4.6 Transformations applied by the loader

The loader makes no value changes: no trimming, case-folding, deduplication, merging, or defaulting (TR-LOAD-04). The only transformations are:

| Transformation | Where |
|---|---|
| null → absent property | All optional fields (TD-05). |
| `conflicting_fields` map → `conflicting_fields_json` string | `ProgramConflict`. |
| Add labels `:InfonetManaged`, `:Entity` or `:SourceObservation`, and the type label | Every loaded node. |
| Create `PipelineRun` from manifest + Department `source_url` + loader metadata | Singleton. |

The raw immutable evidence (`01_raw_immutable`) and the input copy are never read or modified (DR-05).

### 4.7 Stable IDs and constraints

| ID | Design |
|---|---|
| TR-DATA-01 | Pipeline `id` stored as `id` on every node and relationship; never regenerated. |
| TR-DATA-02 | Entity nodes carry `:Entity` plus exactly one type label; observation nodes carry `:SourceObservation` plus one subtype label; only `:Entity` nodes and the three whitelisted types may appear in graph responses. |
| TR-DATA-03 | Node-uniqueness constraints where supported; loader duplicate-ID checks and read-back checks are mandatory regardless; existence constraints are not relied on. |
| TR-DATA-04 | Null source values stored as absent properties; the API returns explicit `null` and `missing_fields`; nothing is defaulted or estimated. |
| TR-DATA-05 | Provenance and status are properties, not edges to a snapshot node, so the graph stays at 81 nodes and 80 edges. |
| TR-DATA-06 | The loader adds nothing beyond `conflicting_fields_json`; all other loader data lives on `PipelineRun`. |

Constraint DDL (from TRD §4.5). The Neo4j version is **Open (TO-01)**: validate syntax against the selected release's documentation before use. No version or DDL is claimed tested. Relationship-property uniqueness constraints are optional and are omitted where unsupported (TO-07).

```cypher
CREATE CONSTRAINT entity_id          IF NOT EXISTS FOR (n:Entity)            REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT observation_id     IF NOT EXISTS FOR (n:SourceObservation) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT pipeline_run_id    IF NOT EXISTS FOR (n:PipelineRun)       REQUIRE n.id IS UNIQUE;
```

Indexes on `Person(name)`, `Laboratory(name)`, `Program(name)`, `Person(person_category)`, `Program(level)` are **Could** (tidiness, not performance). Name search uses `toLower(name) CONTAINS` without a text index.

### 4.8 Status handling

Raw values are stored unchanged. The API maps each raw value to a display code through one table in `infonet_common` (TD-07); the UI owns the human-readable labels (§7.7).

| Raw field → raw value | Display code | Applies to (current data) |
|---|---|---|
| `extraction_status` = `derived_from_saved_snapshot_needs_review` | `source_stated_needs_review` | 59 Person, 14 Laboratory, 7 Program |
| `department_link_status` = `inferred_from_cse_department_page_needs_review` (entities) | `inferred_link` | 59 Person, 14 Laboratory, 7 Program |
| `confidence_status` = `inferred_from_cse_department_page_needs_review` (relationships) | `inferred_link` | all 80 relationships |
| `claim_status` = `source_claim_needs_independent_verification` | `unverified_claim` | 1 HodClaim |
| `resolution_status` = `unresolved_preserved_both`, or non-null `conflict_group` | `conflicting` | 1 ProgramConflict, 2 Program |
| Field absent or null | `missing` (per field, via `missing_fields`) | Ph.D. intake / intake_count / duration; 12 resume URLs |
| No status field exists on the record type | `not_recorded` | 1 Department |
| Any raw value not in this table | `unmapped` (raw shown as-is; loader warns) | none in current data |

No record is ever assigned a "verified" display code (PRD §12.2).

**Department status — no fabricated source property.**

| Aspect | Design |
|---|---|
| Stored | Nothing. The Department node has exactly `id, name, description, source_url, content_hash`. The loader neither requires nor adds `extraction_status` or `department_link_status` (V05 is type-aware; T-LOAD-04). |
| Display | The API maps the absent source status to the **display-only** code `not_recorded`; the UI shows "No status recorded in pipeline output" and never "needs review" for the Department. |
| Provenance | `provenance.extraction_status` is `null` for the Department. |
| Unsettled | The exact response shape (empty `badges` vs a single display-only badge) is internally inconsistent in the TRD: **SC-02, DD-01**. The PRD §12.2 grouping of the Department under "Source-stated, needs review" conflicts with the data: **SC-01, TO-06**. |

### 4.9 Source observations

| Observation | Representation | Read-time association (no stored edge or key) |
|---|---|---|
| HOD claim | One `:SourceObservation:HodClaim` node; `claim_promoted_to_relationship = false`. | A Person is associated with the claim when `claim.person_name = person.name` **and** `claim.role_title = person.role_title` (exact match, TD-09, EN-06). The claim is also shown on the Department detail via `claim.department_id`. |
| Program conflict | One `:SourceObservation:ProgramConflict` node. **Both Program nodes are retained, unmodified**, with `conflict_group = PROG-CONFLICT-001`. | Members are the Program nodes whose `conflict_group` equals the conflict `id`. The level/duration pairing is read from the member Program records, never from `conflicting_fields_json` (EN-02). |

For the evening program the two members are `DERIVED-PROG-727a0dbda979` (UG, intake 18, 3 years) and `DERIVED-PROG-6a45904664ab` (PG, intake 18, 2 years) (IDs as in TRD §6.4 and the supplied conflict record). **Which is correct remains unresolved** (OQ-02). The design never chooses, orders one as "correct", merges, or deduplicates.

The HOD claim for "Dr. R Sumathi — Professor & HOD" is **not** a graph edge and never becomes one. It stays an unverified source claim (OQ-01). Guards: V10 and V11 at load; the relationship whitelist and `meta.relationship_types` at read time; `RoleTitle` and `SourceClaimCard` in the UI (§7.6).

### 4.10 Missing and absent values

| Case | Stored | API | UI |
|---|---|---|---|
| Ph.D. `intake`, `intake_count`, `duration` | Absent | Explicit `null`; listed in `missing_fields` | "Not stated in source" per field |
| 12 support-staff `resume_url` | Absent | `null`; `missing_fields: ["resume_url"]` | "Not available in source"; no link |
| `conflict_group` on 5 programs | Absent | `null` | Not shown as missing (see DD-04) |
| Laboratory equipment, location, in-charge, description | Never existed | Static `absent_attributes` list | "Not available in dataset" |
| Department status fields | Never existed | Display-only `not_recorded` (SC-02) | "No status recorded in pipeline output" |
| Emails, phones, research interests, subjects, publications | Never existed | Nothing | Nothing (NFR-012, DR-08, TR-DQ-06) |

Wording such as "Not stated in source" is a UI string, never an API value (TR-API-04).

### 4.11 Provenance handling

| Element | Handling |
|---|---|
| `source_url` | Page-level for all records that carry it (EN-05). API sets `source_url_scope = page` when it equals the loaded page URL (the Department's `source_url`), else `record`. The UI labels it "recorded page source". |
| `content_hash` | Equals the verified snapshot hash on every record that carries it (V13). Abbreviated in the UI, full value on expansion (FR-027, Could). |
| `source_section` | `faculty` for all 59 people; "Infrastructure & Facilities" is an example laboratory value. |
| Evidence text | Present for Person and Program (`source_evidence`). **Absent for Laboratory** (`evidence_note = no_evidence_text_stored`). Department evidence is URL and hash only. |
| Relationship provenance | `confidence_status` and `source_url` on every relationship. |
| Records without `source_url` | `ProgramConflict` (no such field). The design does not synthesize one. |
| Resume URLs | Stored and displayed exactly as recorded (DR-09); no reachability claim; availability results (DV-01) would live outside the source records. |
| Gaps the data cannot express | PN-01 (faculty/HOD 0-byte raw files), PN-02 (Ph.D. record), PN-03 (description vs program table), PN-04 (all relationships inferred), served from the sidecar and labeled "Project note" (TD-10). |
| Lineage | `sit.ac.in CSE page (HTML snapshot, SHA-256 3607b50f…7234a9) → recovery bundle → Stage-1 pipeline v0.1.0 → 02_normalized → [Planned] loader → [Planned] Neo4j → [Planned] API → [Planned] UI`. Caveats apply at every step downstream of the bundle. |

### 4.12 Uncertainty ledger

| Item | Stored as | Exposed by | Shown as | Status |
|---|---|---|---|---|
| HOD claim (Dr. R Sumathi) | `HodClaim` node, no edge | Person and Department detail `observations`; Data Quality DQI-01 | Qualified role text + "Unverified source claim" badge; "Source claim — not independently verified" card | Unresolved (OQ-01) |
| Evening-program conflict | Two Program nodes + `ProgramConflict` node | Program items' `conflict` object; DQI-02 | `ConflictBanner` with both observations and "unresolved" | Unresolved (OQ-02) |
| Department text vs program table | Department `description` + 7 Program records as stored | DQI-05 `details`; PN-03 | Two panels side by side; no total or reconciliation | Unresolved (OQ-03) |
| Inferred links | `confidence_status` on 80 relationships | Edge status; summary `data_status` | Dashed edges, "Inferred link · needs review" | Standing property of the data |
| Provenance gaps | Not in data | PN-01, PN-02 via sidecar | "Project note" labels | Standing |
| Resume URLs | `resume_url` string | As stored | External-source link, "not checked by INFONET" | Unverified (R-12) |
| Department has no status fields | Nothing | Display-only `not_recorded` | "No status recorded in pipeline output" | SC-01, SC-02, TO-06 |

### 4.13 Deliberately not added

No HOD or other new relationship type; no provenance/snapshot node or edge; no faculty–laboratory, faculty–subject, faculty–program link; no synthesized evidence text, lab attributes, or Department status; no "verified" status; no email or phone property; no normalization of `role_title`; no merging of evening-program records; no computed program totals. Doing any of these would exceed TRD §4 and PRD §12.1.

---

## 5. Data Loading and Reconciliation

The loader is **Planned**. Everything below specifies behavior from TRD §5; no step has been executed. Command names are placeholders (TRD §5.2).

### 5.1 Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor DS as Data steward
    participant LD as Loader CLI (Planned)
    participant FS as Pipeline out and project notes
    participant DB as Neo4j (Planned)
    DS->>LD: infonet-load validate
    LD->>FS: read manifest, JSONL, CSV, project notes, read-only
    LD->>LD: run V01 to V17 and collect every failure
    LD-->>DS: checks, reconciliation, warnings, no database access
    DS->>LD: infonet-load load
    LD->>LD: L1 resolve configuration, L2 run V01 to V17
    LD->>DB: L3 connect, V18, record Neo4j version
    LD->>DB: L4 constraints and indexes IF NOT EXISTS, own transactions
    LD->>DB: L5 begin one explicit write transaction
    LD->>DB: preflight reads for ID collisions and ownership
    alt collision or unsafe incident relationship
        LD->>DB: rollback with nothing mutated
        LD-->>DS: abort report, previous graph intact
    else preflight clean
        LD->>DB: L6 to L8 upsert entities, observations, relationships
        LD->>DB: L9 scoped prune unless no-prune
        LD->>DB: L10 upsert PipelineRun
        LD->>DB: L11 read back counts, duplicates, whitelist, endpoints, managed scope, fingerprint
        alt all reconciliation checks pass
            LD->>DB: L12 commit
            LD->>FS: L13 write load report under reports/loads
            LD-->>DS: load report, exit 0 or exit 3 if the report was not written
        else mismatch or driver error
            LD->>DB: rollback
            LD-->>DS: error report with expected vs actual, previous graph intact
        end
    end
```

### 5.2 Interface and exit codes (placeholders)

| Command | Behavior |
|---|---|
| `infonet-load validate` | Runs V01–V17 only. **No database access.** Non-zero exit on any fatal check. `--dry-run` on `load` is an alias. |
| `infonet-load load` | Runs `validate`, then loads. Options `--input <path>`, `--report-dir <path>`, `--no-prune`, `--dry-run`. |
| `infonet-load report` | Prints the last stored `PipelineRun` summary and live counts. Read-only. |

| Exit | Meaning |
|---|---|
| `0` | Success. |
| `1` | Validation failed; nothing written. |
| `2` | Database or load failed; rolled back; previous graph unchanged. |
| `3` | Loaded and committed, but the report file could not be written. The load is not undone. |

The exit code for a preflight collision or ownership abort is not specified in the TRD; this design uses `2` (no mutation occurred). Open under DD-05.

### 5.3 Input discovery

| Input | Path under `INFONET_PIPELINE_OUT` (default `../sit-kg-pipeline/out`) | Use |
|---|---|---|
| Entities | `02_normalized/entities/{departments,people,laboratories,programs}.jsonl` | Primary load source |
| Relationships | `02_normalized/relationships/{person_affiliated_with_department,department_has_laboratory,department_offers_program}.jsonl` | Primary load source |
| Source observations | `02_normalized/source_observations/{hod_claims,program_conflicts}.jsonl` | Primary load source; the HOD claim stays an observation |
| Same files as CSV (UTF-8 with BOM) | same names, `.csv` | Independent cross-check only (V14) |
| Manifest | `03_reports/run_manifest.json` | Counts, hashes, version, run time |
| Validation report | `03_reports/validation_report.md` | Presence check and cross-reference; **not parsed** for data |
| Project notes | `backend/content/project_notes.json` | V17 (DD-08 on path resolution) |

Discovery is a **fixed, catalogue-driven list** of these paths. The loader does not walk directories and never opens `01_raw_immutable/` or `00_input_copy/`. A test checksums the input tree before and after a load (T-LOAD-11). The loader reads input read-only and never writes under `out/` (TR-LOAD-06).

### 5.4 Validation checks

Fatal checks stop the run **before any database write**. Warnings are reported and never hidden. The loader collects every failure and reports all of them (TRD §5.7).

| ID | Check | Severity | Implements |
|---|---|---|---|
| V01 | Manifest exists, parses, has required keys (`counts`, `pipeline_version`, `run_at_utc`, `input_zip_sha256`, `verified_snapshot_sha256`). | Fatal | DQ-05 |
| V02 | Manifest `validation_errors` = 0 (fatal if > 0); `validation_warnings` > 0 is a warning. | Fatal / Warn | DQ-05 |
| V03 | Every input file exists, is UTF-8, and each JSONL line parses as one object. | Fatal | DQ-05 |
| V04 | Record count per file equals the manifest count (`departments`, `people`, `laboratories`, `programs`, `hod_claims`, `program_conflicts`, three `relationship_*`); faculty and support counts derived from `person_category` equal `faculty` and `support_staff`. | Fatal | FR-028, NFR-007, DQ-05 |
| V05 | Required fields present and non-null **per the type's actual schema** (§4.4). **Department is exempt from status-field requirements** because its source record has none. No field is fabricated to satisfy a check. | Fatal | DQ-05 |
| V06 | No field outside the per-type allow-list (fail-closed; blocks extra personal data). | Fatal | NFR-012, DR-08 |
| V07 | `id` unique within each file and across all entity files; relationship IDs unique. Repeated during database read-back. | Fatal | FR-028 |
| V08 | Known status values map to display codes; an unknown value loads, warns, and displays as `unmapped`. Absence is fatal only where V05 requires the field. | Warn | NFR-008 |
| V09 | Referential integrity: every relationship endpoint exists; every entity `department_id` exists; each Person, Laboratory, Program has exactly one relationship to its department and the IDs agree. | Fatal | FR-028 |
| V10 | `relationship_type` ∈ whitelist and matches its file. No other type is ever created. | Fatal | FR-017, FR-031, DQ-03 |
| V11 | Each HodClaim has `claim_promoted_to_relationship` = `false`. | Fatal | FR-031 |
| V12 | Conflict integrity: every `conflicting_entity_id` is a Program; each such Program has `conflict_group` = the conflict `id`; every non-null `conflict_group` has a conflict record. | Fatal | DQ-02, FR-015 |
| V13 | Every `content_hash` equals the manifest `verified_snapshot_sha256`. | Fatal | DR-07 |
| V14 | CSV cross-check: row counts equal; scalar columns equal after normalizing BOM, `""`↔null, number formatting; list/map columns compared after JSON parsing when parseable, otherwise reported as "not cross-checked". | Fatal (scalars) | NFR-007 |
| V15 | All `source_url` values equal the Department `source_url`. | Warn | EN-05 |
| V16 | Each HodClaim matches exactly one Person by exact `person_name`/`role_title`; any Person whose `role_title` contains "HOD" must match a claim. | Warn | FR-008, FR-031 |
| V17 | Project-notes file parses; each `applies_to` selector resolves; each `quotes` entry occurs in the Department `description`. A selector matching nothing warns and does not fail. | Warn | DQ-08 |
| V18 | (`load` only) Neo4j reachable; server version recorded. | Fatal | NFR-016 |

Design notes on the checks:

- V13 and V15 apply to records whose type defines `content_hash` / `source_url`. The supplied `ProgramConflict` record defines neither [Verified], so it is not checked and not given one.
- V02 and V04: the supplied manifest holds `validation_errors` and `validation_warnings` **inside** `counts` [Verified]. They are read from there and excluded from record-count comparisons.
- `validate` has no database access, so it cannot run V18 or the ownership/collision preflight. Those run only on `load`, before any mutation.
- Dataset shape (TD-23): if the manifest reports a department count other than 1, the loader warns; the MVP UI shows the first department and the API reports `department_count`.
- An unknown field (V06) fails the load; the response to a legitimate pipeline change is a deliberate catalogue change, never a bypass (TRD §12.2).

### 5.5 Duplicate-ID and relationship validation

| Layer | Check | When |
|---|---|---|
| Input | Unique IDs within and across entity files; unique relationship IDs (V07) | Before any DB connection |
| Input | Endpoint existence; each non-Department entity has exactly one relationship to its department; IDs agree (V09) | Before any DB connection |
| Input | Whitelisted `relationship_type` matching the file (V10); `claim_promoted_to_relationship = false` (V11); conflict integrity (V12) | Before any DB connection |
| Database preflight | For nodes: any existing node of any label whose `id` equals an input ID but lacks `:InfonetManaged` → abort. For relationships: any existing relationship whose `id` equals an input relationship ID but does not match the expected whitelisted type and the expected pair of managed endpoints → abort. Relationships are not checked for a label/marker they cannot carry. | After `begin`, before the first mutating statement (DD-05) |
| Database read-back (L11) | Zero duplicate `id`; zero relationship types outside the whitelist; every Person, Laboratory, Program has exactly one relationship to a Department; relationship endpoints exist and are managed | Inside the transaction |

Constraints supplement but never replace these checks (TR-LOAD-01).

### 5.6 Safe, idempotent upsert

| Step | Specification |
|---|---|
| L6 entities | Per type, `UNWIND` rows and `MERGE` a node on `id` carrying `:InfonetManaged:Entity:<Type>`, then `SET n = row.props` (property **replace**, so a removed field cannot linger; `props` includes `id`). Fail if a node with a colliding ID is not managed. Never take ownership of an unrelated node. |
| L7 observations | Same with `:InfonetManaged:SourceObservation:<Subtype>`. |
| L8 relationships | Match both endpoints **only among** `:InfonetManaged` nodes by `id`; `MERGE` each whitelisted relationship on its `id`; set its properties. A relationship-ID collision outside the managed endpoint scope is a failure, not an adoption. |
| L10 run record | Upsert the `:InfonetManaged:PipelineRun` singleton; fail if its ID collides with an unmanaged node. |

Because every write is keyed on the pipeline `id` through `MERGE` (TR-LOAD-01), a rerun creates nothing new. Idempotency is judged by **created** node and relationship counters, counts, and the fingerprint. "Properties set" counters are not the signal because `SET n = map` can report writes for unchanged values (TR-LOAD-02).

### 5.7 Ownership-scoped pruning

```mermaid
flowchart TD
    S["L9 start - pruning enabled"] --> P1{"Is every relationship incident to a managed node an approved type between two managed endpoints?"}
    P1 -->|"no"| A1["Abort and roll back - nothing deleted"]
    P1 -->|"yes"| P2["Select stale relationships: approved type, both endpoints managed, id not in input"]
    P2 --> P3["Delete them with plain DELETE"]
    P3 --> P4["Select stale managed nodes: Entity or SourceObservation, managed, id not in input, PipelineRun excluded"]
    P4 --> P5{"Does any stale node still have a relationship?"}
    P5 -->|"yes"| A1
    P5 -->|"no"| P6["Delete stale nodes with plain DELETE"]
    P6 --> N["Continue to L10"]
```

| Rule | Statement |
|---|---|
| Scope | Only nodes with `:InfonetManaged` and a loader-owned label, and only the three whitelisted relationship types between two managed endpoints. |
| No `DETACH DELETE` | Never used, anywhere in the loader, so deleting a managed node cannot implicitly delete an unowned relationship (TRD §5.5.1 and L9; see **SC-03** for the TRD §2.6 inconsistency). |
| Order | Stale relationships first; stale nodes only after confirming they have no remaining relationships. |
| Unrelated data | Nodes without `:InfonetManaged` are never matched by node pruning. Relationships are pruned only when their type is whitelisted, both endpoints are managed, and their ID is stale. Labels and types outside INFONET are never pruned. A matching ID alone never authorizes a deletion. |
| `--no-prune` | Disables all stale-data deletion. See DD-06 for its interaction with reconciliation. |
| Dedicated database | Preferred where the edition supports it (TO-01). Safeguards are mandatory either way. |
| Scope of verification | T-LOAD-13 seeds unrelated nodes and relationships, loads and prunes, and checks they are byte-for-byte unchanged; a colliding unmanaged ID must abort cleanly before mutation. |

Loading into a fresh database proceeds normally. A database holding earlier unmarked INFONET nodes aborts at preflight (O3): the loader does not adopt them, and the remedy is a dedicated empty database, not hand edits (DR-06). Existing relationships are checked by their ID, type, and endpoints rather than by a nonexistent relationship marker.

### 5.8 Transaction boundaries and failure handling

| Phase | Steps | Inside the write transaction? | On failure |
|---|---|---|---|
| Config and input validation | L1–L2 | No | Exit `1`; no database write. |
| Connection | L3 | No | Exit `2`; nothing written; message names host and error class, never the password. |
| Schema DDL | L4 | No — own transactions, idempotent, never mutate graph records | Stop; data transaction never starts; retry is safe. Exit `2`. |
| Preflight, upsert, prune, `PipelineRun`, read-back, fingerprint | L5–L11 | **Yes — one explicit write transaction** | Raise → rollback → previous graph unchanged. Exit `2`. |
| Commit | L12 | Ends the transaction | — |
| Report | L13 | No | Load stands; exit `3`. |
| Process killed mid-transaction | — | Yes | Neo4j discards the uncommitted transaction; previous graph unchanged. |

Nothing is committed unless every L11 check passes. Reconciliation runs in the same transaction as the writes, so there is no window in which a committed graph has not been verified.

### 5.9 Reconciliation, fingerprint, and record-count verification

**Count reconciliation** (inputs per V04; database counts inside the transaction at L11):

| Manifest key | Input rule | Database rule |
|---|---|---|
| `departments` | lines in `departments.jsonl` | count `:Department` |
| `people` | lines in `people.jsonl` | count `:Person` |
| `faculty` / `support_staff` | `person_category` ≠ / = `Support Staff` | same, over loaded Person nodes |
| `laboratories` | lines in `laboratories.jsonl` | count `:Laboratory` |
| `programs` | lines in `programs.jsonl` (both evening records counted) | count `:Program` |
| `hod_claims` | lines | count `:HodClaim` |
| `program_conflicts` | lines | count `:ProgramConflict` |
| `relationship_person_affiliated_with_department` | lines | count `AFFILIATED_WITH` |
| `relationship_department_has_laboratory` | lines | count `HAS_LABORATORY` |
| `relationship_department_offers_program` | lines | count `OFFERS_PROGRAM` |

Database counts and checks are taken over the managed scope (TRD L11 "managed-scope checks"; DD-02 for shared databases). Beyond counts: zero duplicate `id`; zero relationship types outside the whitelist; every Person, Laboratory, and Program has exactly one relationship to a Department; and `fingerprint(database) = fingerprint(input)`.

**Fingerprint (TR-LOAD-03).** SHA-256 of a canonical serialization — sorted by label then `id`, keys sorted, null fields omitted, relationship endpoints included — computed once from the input's storable projection (`projection.py`) and once from the database read-back. Equality shows that what was stored is what was read. Open details (PipelineRun excluded because it stores the fingerprint and `last_loaded_at`; the label component; deterministic serialization of `conflicting_fields_json`) are DD-03.

### 5.10 Reruns and changed input

| Situation | Expected behavior |
|---|---|
| Unchanged input | Zero created nodes, zero created relationships, unchanged counts, identical fingerprint. Only `last_loaded_at` changes (TR-LOAD-02, T-LOAD-02). |
| Changed field value | `SET n = props` replaces the property map; the fingerprint changes; counts unchanged. |
| Record added in input | Created; counts and manifest move together. |
| Record removed from input | Pruned per §5.7 (relationship first, then node). |
| Pipeline re-run (new manifest values) | New input: `PipelineRun` manifest fields change; the refresh path is pipeline → `validate` → `load` and never a hand edit (TR-LOAD-07, DF-08). |
| Empty database | First load creates everything; before it, the API answers `503 DATA_NOT_LOADED`. |
| Concurrent writer or bug | L11 mismatch → rollback → previous graph intact. |

### 5.11 Load report

Printed to stdout and saved as JSON and Markdown under `reports/loads/`. Contents: run timestamp; loader, Neo4j, and pipeline versions; input root; manifest values; a per-type table (manifest | input | database | created | pruned); the pass/fail table for V01–V18 and the in-transaction checks; all warnings; the fingerprint; and a **preserved-uncertainty summary** (HOD claims, conflicts, evening-program records, Ph.D. missing fields, null resume URLs, relationships by display status). The report is written on success and on failure and contains no credentials (TR-OPS-04, TR-SEC-02). The excerpt in TRD §5.8 is illustrative and **not the output of an executed run**.

### 5.12 What the loader never does

Hand-edit source records; dedupe or merge the two evening-program records; promote the HOD claim; infer faculty–laboratory, faculty–subject, or any other absent relationship; download or check resume URLs; make network requests; write under `out/`; use `DETACH DELETE`; adopt, modify, or delete unmanaged data; delete everything and reload.

---

## 6. Backend/API Design

The API is **Planned**. It serves only what is loaded in Neo4j. Examples below show **shape**; values come from the current dataset and are abbreviated with `…`. They are illustrative, not captured output.

> **MVP boundaries.** The API performs **no** live scraping or crawling, **no** NLP extraction, **no** natural-language search, **no** data editing, and **no** administrative writes. It makes no outbound request (it never fetches a resume URL) and adds no reachability field (TR-API-10). It has no authentication or roles (FR-045).

### 6.1 Conventions

| ID | Convention | Implements |
|---|---|---|
| TR-API-01 | Base path `/api/v1`; JSON, UTF-8; only `GET` handlers are registered. | FR-029, FR-033 |
| TR-API-02 | Three shapes everywhere: **list** (`items`, `total`, `limit`, `offset`, optional `facets`), **detail** (`entity`, `status`, `provenance`, `related`, `observations`, `notes`), **error** (§6.5). Field names are snake_case and, where a pipeline field exists, identical to it. | FR-029 |
| TR-API-03 | Every entity and relationship in any response carries its stored raw status field(s), a display code, and `source_url`. | FR-030, FR-024, NFR-017 |
| TR-API-04 | Absent source values are explicit `null`; each entity lists them in `missing_fields`. The API never substitutes defaults or placeholder text. | FR-014, UX-07 |
| TR-API-05 | Every error uses the envelope with a stable `code`. | FR-029, FR-036 |
| TR-API-06 | Read-only is enforced in layers (§6.6). | FR-033, NFR-011 |
| TR-API-07 | All Cypher parameterized; read-access sessions via `execute_read`; per-query timeout (default 5 s, `INFONET_QUERY_TIMEOUT_S`; TO-03). | NFR-011 |
| TR-API-08 | Name search: lowercase the query, split on non-alphanumeric characters, require **every** token to be a substring of the lowercased name. Names containing the whole trimmed query contiguously rank first; ties sort by name. Titles ("Dr.", "Mrs.") never block a match. | FR-005, FR-011, R-11, SM-04 |
| TR-API-09 | Graph queries select only `:Entity` nodes and only whitelisted relationship types; `meta` reports the types actually returned. | FR-017, FR-031, DQ-03 |
| TR-API-10 | `resume_url` returned exactly as stored; no outbound request; no reachability field. | FR-007, DR-09 |
| TR-API-11 | One log line per request (method, path, status, duration); database errors logged with class and a sanitized message. | NFR-015 |

Defaults: `limit` = 100 (maximum 500), `offset` = 0. Filtering and pagination exist only on the three list endpoints. `/docs` and `/openapi.json` are served on the local machine for developers. TRD §6.1 describes `HEAD`/`OPTIONS` as automatic; whether the framework provides `HEAD` for each route is not claimed here and is confirmed in S2 (DD-09).

### 6.2 Request validation, serialization, query boundaries, errors

| Concern | Design |
|---|---|
| **Request validation** | Parameters are validated by type, enum, and range before any query runs (TR-SEC-05): `limit` 1–500, `offset` ≥ 0, `level` ∈ {UG, PG, Research}, `order` ∈ {asc, desc}, `sort` ∈ {name}. A custom handler turns framework validation errors into `422 INVALID_PARAMETER` with `details.parameter`, not the framework's default body. A trimmed empty `q` is treated as absent. `category` and `role_title` are exact-match filters; an unmatched value yields `total: 0` (the TRD lists `INVALID_PARAMETER` only for `level`, `order`, `limit`, `offset`). |
| **Serialization** | Pydantic response models. `None` is serialized as explicit `null` and keys are never dropped. Status values are returned twice: raw (stored) and display code. `source_url_scope` and `evidence_note` make page-level provenance and absent evidence explicit. Human-readable wording ("Not stated in source") is never produced by the API. |
| **Graph query boundaries** | Lists query only their own entity label. The graph and related-entity queries select only `:Entity` nodes and only the three whitelisted relationship types, passed as a parameter from the catalogue. Observation nodes and `PipelineRun` are reached only by dedicated queries (Q-06, Q-08), never by graph traversal. Related groups return full lists (the largest is 59). Pagination applies only to the three list endpoints. |
| **Detail lookup** | `/entities/{id}` resolves `:Entity` nodes only. An observation ID or the `PipelineRun` ID returns `404 ENTITY_NOT_FOUND`, because observations are not entities (TR-DATA-02). |
| **Data-loaded guard** | Every data endpoint first checks that a `PipelineRun` node exists; otherwise `503 DATA_NOT_LOADED`. |
| **Error handling** | One envelope, stable codes (§6.5). Unexpected exceptions return a generic `INTERNAL_ERROR` message; the traceback goes to the log only. Credentials never appear in a response or log (TR-SEC-08). |
| **Default list order** | Unspecified in the TRD; this design orders by `name` then `id` so results are deterministic (DD-04). |

### 6.3 Shared objects

| Object | Fields |
|---|---|
| **Badge** | `code` (display code), `source_field` (e.g. `extraction_status`), `raw_value` (stored value or `null`). |
| **EntitySummary** | `id`, `type` (`Department` / `Person` / `Laboratory` / `Program`), `name`, `attributes` (type-specific key fields), `missing_fields`, `badges`, `department` (`{id, name}` or `null`). |
| **EntityRef** | `id`, `type`, `name`, `badges` — used in related lists and graph nodes. |
| **RelatedGroup** | `relationship_type`, `direction` (`out`/`in` relative to the detail entity), `count`, `items` of `{entity: EntityRef, relationship: {id, confidence_status, status_code, source_url}}`. |
| **Provenance** | `source_url`, `source_url_scope` (`page` or `record`), `source_section`, `extraction_method`, `extraction_status`, `source_evidence`, `evidence_note` (`no_evidence_text_stored` or `null`), `content_hash`, `pipeline_id` (= `id`). Fields the record type lacks are `null`. |
| **Observation** | `observation_type` (`hod_claim` / `program_conflict`), `id`, `status_code`, `raw_status`, plus type-specific fields (§6.4, E-07). |
| **ProjectNote** | `id`, `kind`, `text`, `origin` (always `project_note`), `source_refs`. |

### 6.4 Endpoints

All endpoints are `GET`. Data endpoints can return `503 DATABASE_UNAVAILABLE` and `503 DATA_NOT_LOADED`. E-01 is the exception: `/health` always returns HTTP 200 and reports database/data status in its body. Existing paths reject other methods with `405`; unknown paths return `404 NOT_FOUND`. These common responses are not repeated below.

**E-01 `GET /api/v1/health`** — liveness and database/data status.

| Item | Detail |
|---|---|
| Parameters | none |
| Response | `{ "api": "up", "database": "up" \| "down", "data_loaded": true \| false }` |
| Behavior | **Always HTTP 200**, so a script can read the reason (TR-OPS-05). Performs a connectivity check and a `PipelineRun` existence read only. |
| Serves | NFR-015, NFR-009 |

**E-02 `GET /api/v1/summary`** — department and counts.

| Item | Detail |
|---|---|
| Parameters | none |
| Response | `department` (`id`, `name`, `description`, `source_url`), `department_count`, `counts` (`people`, `faculty`, `support_staff`, `laboratories`, `programs`, `relationships`), `data_status` (`relationships_total`, `relationships_inferred`, `unverified_claims`, `conflicts`, `open_data_quality_items`) |
| Notes | `faculty` = people whose `person_category` is not `Support Staff`; `support_staff` = those that are; an unknown category is counted only under `people` (the loader warns). `open_data_quality_items` is the number of items E-09 returns. If `department_count` ≠ 1, the first department is shown (TD-23). |
| Errors | 503 codes only |
| Serves | FR-001–FR-003 |

```json
{
  "department": { "id": "DEPT-9d979a8ef1d6", "name": "Computer Science & Engineering",
                  "description": "The Department of Computer Science and Engineering was established in 1986 …",
                  "source_url": "https://sit.ac.in/best-engineering-college-in-bangalore-for-computer-science/" },
  "department_count": 1,
  "counts": { "people": 59, "faculty": 47, "support_staff": 12, "laboratories": 14, "programs": 7, "relationships": 80 },
  "data_status": { "relationships_total": 80, "relationships_inferred": 80,
                   "unverified_claims": 1, "conflicts": 1, "open_data_quality_items": 5 }
}
```

**E-03 `GET /api/v1/about`** — pipeline/run metadata and scope inputs.

| Item | Detail |
|---|---|
| Parameters | none |
| Response | `pipeline_version`, `run_at_utc`, `input_zip_name`, `input_zip_sha256`, `verified_snapshot_sha256`, `source_page_url`, `last_loaded_at`, `loader_version`, `neo4j_version`, `scope: { coverage: "CSE department page only", language: "English", mode: "read-only" }` |
| Notes | Values come from the `PipelineRun` node. The scope strings are keys the UI maps to text. |
| Serves | FR-035, DR-07 |

**E-04 `GET /api/v1/people`** — people list, search, filters, sort.

| Item | Detail |
|---|---|
| Parameters | `q`, `category`, `role_title`, `sort=name`, `order=asc\|desc`, `limit`, `offset` |
| Response | List shape of EntitySummary. `attributes`: `role_title`, `person_category`, `directory_category`, `resume_url`. `facets`: `{ person_category: {…}, role_title: {…} }`, counted over the `q`-matched set **before** `category`/`role_title` filters, so filter counts stay visible. |
| Badges | `source_stated_needs_review` (from `extraction_status`), `inferred_link` (from `department_link_status`), and `unverified_claim` (source field `hod_claim`) when the read-time exact name+role match finds the HOD claim (TD-09). |
| Missing | A support-staff item has `"resume_url": null` and `"missing_fields": ["resume_url"]`. |
| Errors | `422 INVALID_PARAMETER` |
| Serves | FR-004–FR-006 (FR-006 Should), FR-009 (Could) |

```json
{
  "items": [ {
    "id": "DERIVED-PERSON-3e943445fa58", "type": "Person", "name": "Dr. R Sumathi",
    "attributes": { "role_title": "Professor & HOD", "person_category": "Professor",
                    "directory_category": "Professors", "resume_url": "https://sit.ac.in/…/Dr.-Sumathi.pdf" },
    "missing_fields": [],
    "badges": [ { "code": "source_stated_needs_review", "source_field": "extraction_status", "raw_value": "derived_from_saved_snapshot_needs_review" },
                { "code": "inferred_link", "source_field": "department_link_status", "raw_value": "inferred_from_cse_department_page_needs_review" },
                { "code": "unverified_claim", "source_field": "hod_claim", "raw_value": "source_claim_needs_independent_verification" } ],
    "department": { "id": "DEPT-9d979a8ef1d6", "name": "Computer Science & Engineering" } } ],
  "total": 1, "limit": 100, "offset": 0,
  "facets": { "person_category": { "Professor": 1 }, "role_title": { "Professor & HOD": 1 } }
}
```

**E-05 `GET /api/v1/laboratories`** — laboratory list and search.

| Item | Detail |
|---|---|
| Parameters | `q`, `limit`, `offset` |
| Response | List shape. Each item has name, department link, badges, `missing_fields`. Only stored fields appear; **no** equipment, location, in-charge, or description is ever returned (FR-012). |
| Errors | `422 INVALID_PARAMETER` |
| Serves | FR-010, FR-011 (Should) |

**E-06 `GET /api/v1/programs`** — program list, level filter, conflict data.

| Item | Detail |
|---|---|
| Parameters | `level` (`UG\|PG\|Research`), `q`, `limit`, `offset` |
| Response | List shape. `attributes`: `level`, `intake` (raw string), `intake_count`, `duration`, `conflict_group`. Each item has `conflict` (object or `null`). Both evening-program records appear as ordinary items; the total is unchanged at 7. |
| Missing | The Ph.D. item has `intake`, `intake_count`, `duration` = `null` and `missing_fields: ["intake","intake_count","duration"]`. |
| Errors | `422 INVALID_PARAMETER` for a bad `level` |
| Serves | FR-013–FR-016 (FR-016 Should) |

```json
{
  "id": "DERIVED-PROG-727a0dbda979", "type": "Program",
  "name": "B.E. Computer Science and Engineering (Evening Program for Working Professionals)",
  "attributes": { "level": "UG", "intake": "18", "intake_count": 18, "duration": "3 years", "conflict_group": "PROG-CONFLICT-001" },
  "missing_fields": [],
  "badges": [ { "code": "conflicting", "source_field": "conflict_group", "raw_value": "PROG-CONFLICT-001" }, "…" ],
  "department": { "id": "DEPT-9d979a8ef1d6", "name": "Computer Science & Engineering" },
  "conflict": {
    "id": "PROG-CONFLICT-001", "status_code": "conflicting", "raw_status": "unresolved_preserved_both",
    "members": [ { "id": "DERIVED-PROG-727a0dbda979", "level": "UG", "intake_count": 18, "duration": "3 years" },
                 { "id": "DERIVED-PROG-6a45904664ab", "level": "PG", "intake_count": 18, "duration": "2 years" } ] }
}
```

`members` are read from the two member Program nodes, never from `conflicting_fields_json` (EN-02). Neither member is marked correct.

**E-07 `GET /api/v1/entities/{id}`** — detail for any entity type.

| Item | Detail |
|---|---|
| Parameters | path `id` (a pipeline ID) |
| Response | Detail shape: `entity` (`id`, `type`, `name`, `attributes`, `missing_fields`, `absent_attributes`), `status` (`badges`), `provenance` (§6.3), `related` (RelatedGroup list), `observations`, `notes`. |
| Errors | `404 ENTITY_NOT_FOUND` for an unknown ID. |
| Serves | FR-020, FR-023–FR-027, FR-031 |

Per-type differences:

| Type | `related` | `observations` | Other |
|---|---|---|---|
| **Person** | `AFFILIATED_WITH` out (1) | The HodClaim, when the exact name+role match holds | `notes`: PN-01 where the sidecar selector applies |
| **Department** | `HAS_LABORATORY` out (14), `OFFERS_PROGRAM` out (7), `AFFILIATED_WITH` in (59) | The HodClaim (via `department_id`), FR-031 | `provenance.extraction_status` is `null` (EN-01); `status.badges` per DD-01 |
| **Laboratory** | `HAS_LABORATORY` in (1) | none | `absent_attributes` = `["equipment","location","in_charge","description"]` (a static, documented list); `provenance.source_evidence` = `null` with `evidence_note: "no_evidence_text_stored"` |
| **Program** | `OFFERS_PROGRAM` in (1) | The ProgramConflict with `members`, when `conflict_group` is set | `notes`: PN-02 on the Ph.D. record |

The HodClaim observation carries `observation_type`, `id`, `status_code` (`unverified_claim`), `raw_status`, `person_name`, `role_title`, `source_evidence`, `claim_promoted_to_relationship` (`false`), `source_url`. The ProgramConflict observation carries the common fields plus the stored `program_name` and `conflicting_entity_ids` and the derived `members`; whether `conflicting_fields_json` is exposed is unspecified and defaults to **not exposed** (DD-04).

**E-08 `GET /api/v1/graph`** — whole graph.

| Item | Detail |
|---|---|
| Parameters | none (type filtering is done in the browser, TD-12) |
| Response | `nodes` (`id`, `type`, `name`, `badge_codes`), `edges` (`id`, `type`, `source`, `target`, `confidence_status`, `status_code`, `source_url`), `meta` (`node_count`, `edge_count`, `node_types`, `relationship_types`). `source`/`target` follow the stored direction. |
| Current expectation | 81 nodes, 80 edges, `relationship_types` = `["AFFILIATED_WITH","HAS_LABORATORY","OFFERS_PROGRAM"]`. No node has an observation label; no edge type contains "HOD". |
| Serves | FR-017, FR-020–FR-022 |

**E-09 `GET /api/v1/data-quality`** — the five open data-quality items.

| Item ID | `kind` | `origin` | Built from |
|---|---|---|---|
| DQI-01 | `source_claim` | `pipeline_observation` | HodClaim node(s) (FR-031) |
| DQI-02 | `conflict` | `pipeline_observation` | ProgramConflict node(s) and their member Programs |
| DQI-03 | `provenance_gap` | `project_note` | PN-01, PN-02 |
| DQI-04 | `inferred_links` | `project_note` + computed | Relationship count by display code (80 inferred in current data) + PN-04 |
| DQI-05 | `summary_vs_table` | `project_note` | PN-03 plus, in `details`, the Department `description` and the Program records as stored. **No sum or reconciliation is computed** (OQ-03). |

Each item is `{id, kind, origin, title, summary, entity_refs, source_refs, details}`. Serves FR-032 (Should), DQ-08.

### 6.5 Errors

```json
{ "error": { "code": "ENTITY_NOT_FOUND", "message": "No entity with id 'DERIVED-PERSON-0000'.", "details": { "id": "DERIVED-PERSON-0000" } } }
```

| HTTP | `code` | When |
|---|---|---|
| 404 | `ENTITY_NOT_FOUND` | Unknown `id` on E-07. |
| 404 | `NOT_FOUND` | Unknown path. |
| 405 | `METHOD_NOT_ALLOWED` | Any non-GET method on an existing path; `Allow` header preserved (FR-033). |
| 422 | `INVALID_PARAMETER` | Bad `level`, `order`, `limit`, `offset` (and `sort`, per TR-SEC-05); `details` names the parameter. |
| 503 | `DATABASE_UNAVAILABLE` | Neo4j unreachable, authentication failure, or timeout. Logged with class and sanitized message. |
| 503 | `DATA_NOT_LOADED` | Database reachable but no `PipelineRun` node; message tells the operator to run the loader. |
| 500 | `INTERNAL_ERROR` | Anything unexpected; generic message, full trace in the log only. |

### 6.6 How every endpoint stays read-only

The actual read-only controls are route registration, code isolation, and read-access database sessions; a database read-only role would add a fourth control if supported. CORS is a separate browser-origin policy, not a security boundary for non-browser clients.

| Control | Mechanism | Verified by |
|---|---|---|
| 1. Routing | Only `GET` handlers; other methods on existing paths → 405. | T-API-16 enumerates routes and asserts all are `GET`; POST/PUT/PATCH/DELETE → 405. |
| 2. Code isolation | `infonet_api` contains no write Cypher and does not import `infonet_loader`. | T-API-17 scans for `CREATE`, `MERGE`, `SET`, `DELETE`, `REMOVE`, `DROP`, `LOAD CSV`, `CALL` and for the import. |
| 3. Session mode | Read-access sessions used only through `execute_read`; a write attempted inside one fails. | T-API-17 negative test. |
| Additional browser-origin policy (not a read-only control) | CORS limits browser cross-origin access to configured origins and methods (`GET, HEAD, OPTIONS`). It does not stop `curl` or another non-browser client and is not counted as an enforcement layer. | T-API-16 |
| Optional database enforcement | A read-only Neo4j user for the API, if the edition supports roles. **Not assumed** (TO-11). | — |

### 6.7 Query catalogue

| ID | Intent |
|---|---|
| Q-01 | Counts by type, faculty/support split, relationship counts by status. |
| Q-02 | People list with search, filters, facets, sort, each person's department. |
| Q-03 | Laboratory list with search and department. |
| Q-04 | Program list with filter, department, conflict members. |
| Q-05 | Entity by `id` with labels, properties, outgoing/incoming related groups. |
| Q-06 | Observations for an entity: claims by exact name+role match (Person) or `department_id` (Department); conflicts by `conflict_group` (Program). |
| Q-07 | Whole graph (nodes, edges, meta). |
| Q-08 | `PipelineRun` metadata. |
| Q-09 | Data-quality item inputs. |

Two rules, shown as specification (TRD §6.7), not application code:

```cypher
// Q-07: only entities, only whitelisted relationship types
MATCH (a:Entity)-[r]->(b:Entity) WHERE type(r) IN $allowed_relationship_types
RETURN r.id, type(r), a.id, b.id, r.confidence_status, r.source_url

// Q-06 (Person): association by exact match - read-time lookup, never an edge
MATCH (p:Person {id: $id})
OPTIONAL MATCH (c:HodClaim) WHERE c.person_name = p.name AND c.role_title = p.role_title
RETURN p, collect(c) AS claims
```

In a dedicated database these select exactly the loaded graph. In a shared database, whether they also require `:InfonetManaged` is **DD-02**.

---

## 7. Frontend Design and User Flows

The frontend is **Planned**: a React + Vite + TypeScript (strict) + Tailwind CSS single-page app in `frontend/`, using `react-router-dom`, with Cytoscape.js for the graph. It is limited to approved MVP functionality (TR-FE-01, TR-FE-15). No global state library and no UI component framework.

### 7.1 Views and routes

| Route | View | Query parameters | Content | PRD IDs (priority) |
|---|---|---|---|---|
| `/` | Dashboard | — | Department name; counts (47 faculty, 12 support staff, 14 laboratories, 7 program records in current data); data-status summary; department description with source link | FR-001 (Must); FR-002, FR-003 (Should) |
| `/people` | People directory | `q`, `category`, `role_title`, `sort`, `order`, `entity` | Search box, filters, list (name, role text, category, badges), resume link, drawer | FR-004, 005, 007, 008 (Must); FR-006 (Should); FR-009 (Could) |
| `/laboratories` | Laboratory directory | `q`, `entity` | Search, list (name, department link, badges), drawer | FR-010, 012 (Must); FR-011 (Should) |
| `/programs` | Program directory | `level`, `q`, `entity` | List (name, level, intake, duration, badges), conflict banners, level filter, drawer | FR-013–015 (Must); FR-016 (Should) |
| `/graph` | Graph explorer | `entity`, `focus` | Canvas, legend, type toggles, graph search, reset, drawer | FR-017, 020 (Must); FR-018, 019, 021, 022 (Should) |
| `/entities/:id` | Entity page | — | Full-page `EntityDetail`; the non-graph route to every relationship | FR-023–025 (Must); FR-026 (Should); FR-027 (Could); NFR-006 (Must) |
| `/data-quality` | Data Quality | — | Items DQI-01…DQI-05 | FR-032 (Should) |
| `/about` | About | — | Run/provenance metadata, scope, "Planned" list | FR-035 (Should) |
| `*` | Not found | — | Message and link to the Dashboard | — (TRD §7.2) |

Persistent top navigation lists Dashboard, People, Laboratories, Programs, Graph (all Must, FR-034), plus Data Quality and About once implemented. On narrow screens the items wrap or scroll **inside** the bar; there is no hamburger menu (TR-FE-02). The landing view is the Dashboard (UX-02).

**Not in the MVP UI:** any other page; a chatbot or natural-language search box; sign-in or account controls; any create/edit/delete control or form that submits to the API (TR-FE-15); a language switcher (English only, FR-038; strings are merely externalized, FR-037); other-department selectors; "verified" markers; link-status indicators. Planned features appear only on the About view, labeled "Planned" (TR-FE-16, UX-08).

### 7.2 Component structure

```mermaid
flowchart TD
    APP["App with StringsProvider and router"] --> SHELL["AppShell with NavBar"]
    SHELL --> PG["Pages: Dashboard, People, Laboratories, Programs, Graph, EntityPage, DataQuality, About, NotFound"]
    PG --> LIST["SearchBox, FilterSelect, EntityList"]
    PG --> DRW["DetailDrawer"]
    PG --> GR["GraphCanvas with GraphControls, GraphLegend, GraphSearch, EdgeInfo"]
    DRW --> ED["EntityDetail"]
    PG --> ED
    ED --> SB["StatusBadge and StatusLegend"]
    ED --> RT["RoleTitle and ResumeLink"]
    ED --> CB["ConflictBanner and SourceClaimCard"]
    ED --> PB["ProvenanceBlock"]
    ED --> REL["RelatedEntityList"]
    PG --> ST["LoadingState, ErrorState, EmptyState, NotStated"]
    PG --> HK["useApi hook"]
    GR --> HK
    HK --> CLI["api/client.ts apiGet"]
    CLI -->|"HTTP GET"| API["FastAPI /api/v1 - Planned"]
```

### 7.3 State ownership

| State | Owner | Notes |
|---|---|---|
| Search text, filters, sort, order | **URL query string** (TR-FE-03, TD-14) | Shareable and reload-safe. `SearchBox` and `FilterSelect` are URL-bound; search input is debounced 250 ms. |
| Selected entity | URL `?entity=<id>` on list and graph views; `/entities/:id` on the entity page | Deep links reopen the same entity (FR-026). |
| Graph focus | URL `?focus=` | Highlight and center from graph search. |
| Graph type toggles, zoom, pan, camera, hover | `GraphCanvas` local state | TRD does not place them in the URL. Reset restores initial layout, fit, and clears selection. |
| Server data, per view | `useApi` hook result (`loading` / `error` / `success`) | Previous data stays visible while refetching, with an "Updating…" indicator. "Empty" is derived by the page from `total === 0`. No global cache. |
| English strings | `StringsProvider` context via `useStrings()` | One source: `src/strings/en.ts` (TR-FE-06). Data-originated text is content, not strings. |
| Display facts (counts, statuses, relationships) | **The API only** | The UI never computes a fact the API did not supply and never creates nodes or edges (G-01). |

### 7.4 API integration

| Aspect | Design |
|---|---|
| Module | `src/api/client.ts`: `apiGet<T>(path, params, signal)`. Typed interfaces in `src/api/types.ts`, hand-written to mirror §6. Components never call `fetch` directly (TR-FE-04). |
| Base URL | `VITE_API_BASE_URL`, default `/api/v1`. In development Vite proxies `/api` to `http://127.0.0.1:8000`, so browser calls are same-origin; CORS remains configured for direct use (TO-03). |
| Errors | Throws `ApiError {code, message, status, details}` parsed from the error envelope; a network failure → `NETWORK_ERROR`; an unparsable body → `PARSE_ERROR`. |
| Cancellation | Every request takes an `AbortSignal`; a newer search cancels the previous one. |
| Endpoint use | Dashboard → E-02; People → E-04; Laboratories → E-05; Programs → E-06; Graph → E-08; drawer and entity page → E-07; Data Quality → E-09; About → E-03. E-01 serves scripts and operators; no view in the TRD calls it. |
| Telemetry | None. Errors are mapped to messages and logged to the browser console in development only (TR-OPS-06). |

### 7.5 Loading, error, and empty states

```mermaid
stateDiagram-v2
    [*] --> Loading
    Loading --> Success: response received
    Loading --> Error: ApiError or NETWORK_ERROR
    Success --> Empty: total is 0
    Success --> Refetching: parameters change
    Refetching --> Success
    Refetching --> Error
    Empty --> Refetching: search or filter changed
    Error --> Loading: Retry
```

| State | Trigger | Display |
|---|---|---|
| Loading | Request in flight, no data yet | Skeleton or spinner with text; never a blank screen |
| Error — network | Backend not running | "Cannot reach the INFONET API" with Retry |
| Error — `DATABASE_UNAVAILABLE` | Neo4j down | "The database is not available" with Retry |
| Error — `DATA_NOT_LOADED` | Database empty | "No data has been loaded yet" with the loader hint for the data steward |
| Error — `ENTITY_NOT_FOUND` | Bad deep link | "This entity does not exist in the loaded data" with a link back |
| Error — other | 4xx/5xx | Generic message with the error `code` |
| Empty — no results | `total === 0` with a search or filter | "No people match 'xyz'" (or labs/programs) with a Clear action |
| Empty — no data | `total === 0` with no filters | "The dataset contains no records of this type." |
| Graph | Same states; an empty graph shows the empty message instead of a canvas | Same as above |

Required for list, search, and detail views (Must, FR-036); for the graph view it is Should.

### 7.6 Entity detail and the presentation of provenance and uncertainty

`EntityDetail` is one component hosted by a drawer (right-hand side panel at ≥ 1024 px, full-screen sheet below) and by the full page `/entities/:id`. Its order is fixed (TR-FE-08, UX-04): **attributes → status badges → observations and project notes → evidence (provenance) → related entities.** The drawer traps focus and closes on Esc.

| Element | Presentation |
|---|---|
| Missing values | `NotStated`: "Not stated in source" (a field the source left blank), "Not available in dataset" (an attribute the dataset does not model), never blank or "N/A" (TR-DQ-07). |
| `ProvenanceBlock` | Source URL labeled as the **recorded page source**, section, extraction method and status, evidence text or "no evidence text stored", abbreviated hash with expand (Could). Never implies the URL was checked. |
| `ResumeLink` | `http`/`https` only; `target="_blank"` with `rel="noopener noreferrer"`; label "Resume (external source link — not checked by INFONET)"; stored URL string visible in detail; null → "Not available in source", no anchor. A non-`http(s)` string renders as text. No text says a link is working or verified (TR-FE-12). INFONET stays usable if a destination is dead (M-11). |
| `RoleTitle` | Shows `role_title` exactly as stored. If the text matches `\bHOD\b` or "Head of Department" (case-insensitive), it **always** appends the "Unverified source claim" badge, independent of the claim lookup (TR-FE-13, TD-19). |
| `SourceClaimCard` | On the Department detail: "Source claim — not independently verified", with claimed name, claimed role text, evidence text, source link, and the caption "Not a confirmed relationship; not shown in the graph." On the matching Person detail, the same card appears alongside the role text. |
| `ConflictBanner` | On both evening-program rows and on each record's detail: both observations ("UG · 3 years" and "PG · 2 years") side by side with the text "unresolved" and links to each record; the raw `conflict_group` on detail. No single level or duration is shown for the program. |
| DQI-05 panels | Two panels: the Department `description` exactly as stored; the seven Program records exactly as stored. Project note PN-03 states the relationship is not established. No total or reconciled value. |
| Laboratory detail | Only stored fields; "Not available in dataset" for equipment, location, in-charge, description; "no evidence text stored". |
| Department detail | Status line per **SC-02/DD-01**; the wording is "No status recorded in pipeline output", never "needs review". |
| `RelatedEntityList` | Groups from `related`; every item links to its entity (`?entity=` in the drawer, `/entities/:id` on the page) and shows its relationship badge. The department page lists 14 laboratories, 7 programs, 59 people in current data; each person, laboratory, program lists its department. |
| Project notes | Labeled "Project note"; never merged into or presented as pipeline data. |

**Status markers** (`StatusBadge`: icon and text, never colour alone; tooltip; one `StatusLegend` reachable from every view that shows badges — TR-FE-07). Labels live in `en.ts`:

| Code | Label | Tooltip |
|---|---|---|
| `source_stated_needs_review` | Source-stated · needs review | Extracted from the saved SIT CSE page snapshot; not independently verified. |
| `inferred_link` | Inferred link · needs review | Inferred from page context, not from an explicit link on the site. |
| `unverified_claim` | Unverified source claim | Stated on the source page; not independently verified and not shown as a relationship. |
| `conflicting` | Conflicting · unresolved | The source gives different values. Both are shown; none is chosen. |
| `missing` | Not stated in source | The source has no value for this field. |
| `not_recorded` | No status recorded | The pipeline output carries no status field for this record type. |
| `unmapped` | Unrecognised status | Shown as stored: *raw value*. |

There is no "verified" marker (T-UI-09). A scan of the rendered text of every view must find no unqualified "HOD" or "Head of Department" (T-UI-04).

### 7.7 Graph explorer (Cytoscape.js)

| ID | Design | Priority basis |
|---|---|---|
| G-01 | `GraphCanvas` builds elements from E-08 only, through a pure, unit-tested `buildElements(apiGraph)`. The client never creates nodes or edges. | FR-017, FR-031 — Must |
| G-02 | Types distinguished by shape and colour: Department large hexagon, Laboratory rounded rectangle, Program diamond, Person small circle; legend lists all four. | FR-017 — Must |
| G-03 | All edges carry `inferred_link` and are drawn **dashed**, with a legend entry "Inferred link". A solid style is reserved for a future verified status and is unused. | FR-022 — Should (FR-030 inferred marking is also met in detail and related lists) |
| G-04 | Built-in `concentric` layout, no animation: Department at the centre, Laboratories and Programs on an inner ring, Persons on the outer ring; persons small and unlabeled by default. Fallback `cose` (TO-12). | UX-06, R-08 |
| G-05 | Department, Laboratory, Program always labeled; Person labels on hover, selection, search match, or zoom past a threshold. | UX-06 |
| G-06 | Tap node → select it, set `?entity=<id>`, open the drawer; tap background → clear selection. | FR-020 — Must |
| G-07 | Tap edge → `EdgeInfo` shows relationship type, raw `confidence_status`, display label, source URL. | FR-022 — Should |
| G-08 | Hover node → highlight neighbours, dim the rest. | UX-06 |
| G-09 | Type toggles (Person, Laboratory, Program) hide/show nodes in the browser; connected edges follow; a caption reports visible node/edge counts (81/80; 22 nodes with Person hidden). | FR-019 — Should |
| G-10 | Zoom, pan, drag use library defaults; **Reset view** restores initial layout and fit and clears selection in one action. | FR-018 — Should |
| G-11 | Graph search lists matching nodes; choosing one highlights, centres it, and opens the drawer. | FR-021 — Should |
| G-12 | Canvas container has `role="img"` and an `aria-label` summarizing counts; a link "Browse these relationships as a list" goes to `/entities/<department id>`. Keyboard users search and select through G-11. | NFR-005 (Should), NFR-006 (Must) |
| G-13 | The initial view shows every node returned (81 in current data). Any default subset must be user-controllable and stated on screen. | FR-017 — Must |

Hub-and-spoke is the MVP baseline. The graph adds no relationship type absent from the loaded data, and displays no HOD edge.

### 7.8 User flows

```mermaid
flowchart TD
    DASH["Dashboard /"] --> PEOPLE["People /people"]
    DASH --> LABS["Laboratories /laboratories"]
    DASH --> PROGS["Programs /programs"]
    DASH --> GRAPH["Graph /graph"]
    DASH --> DQ["Data Quality /data-quality"]
    DASH --> ABOUT["About /about"]
    DASH -->|"department and status links"| PAGE["Entity page /entities/id"]
    PEOPLE -->|"select row"| DRW["Detail drawer ?entity=id"]
    LABS -->|"select row"| DRW
    PROGS -->|"select row"| DRW
    GRAPH -->|"tap node or graph search"| DRW
    DRW -->|"related item"| DRW
    GRAPH -->|"Browse as list"| PAGE
    DQ -->|"entity link"| PAGE
    PAGE -->|"related item"| PAGE
```

Example flows required by the PRD, expressed against the views:

| Flow | Path | Reference |
|---|---|---|
| Find a person and see role, resume link, evidence | People → search "sumathi" → select → drawer | US-01, UC-01 |
| Inspect the HOD claim | Same result: qualified role text and claim card; Department detail also shows the card | US-09, UC-06 |
| Filter support staff (Should) | People → `category=Support Staff` → 12 records, resume "Not available in source" | US-02, UC-02 |
| Laboratory to department to program in ≤ 2 clicks | Laboratories → Param Lab → department link → a program in the department's related list | US-07 |
| See the evening-program conflict | Programs → either evening row → banner with both observations, "unresolved" | US-05, UC-04 |
| Explore the graph | Graph → toggle Person (22 nodes) → tap node → drawer | US-06, UC-05 |

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant P as People page
    participant H as useApi and api client
    participant A as API
    participant D as DetailDrawer
    U->>P: type sumathi in SearchBox
    P->>P: update URL query after 250 ms debounce
    P->>H: fetch people with q
    H->>A: GET /api/v1/people with q, abort any earlier request
    A-->>H: list with one item and badges
    H-->>P: success, total is 1
    P-->>U: row with RoleTitle and Unverified source claim badge
    U->>P: select the row
    P->>D: set entity in URL
    D->>H: fetch entity detail
    H->>A: GET /api/v1/entities/id
    A-->>D: entity, status, provenance, related, observations, notes
    D-->>U: attributes, badges, claim card, evidence, related list
```

### 7.9 Responsive behavior and accessibility

| Width | Behavior |
|---|---|
| 360 px | Single column; nav wraps inside its bar; lists as cards; detail as full-screen sheet with Back; graph full width, legend collapsed behind a toggle (Should, M-04) |
| 768 px | Lists as tables; filters inline; detail still a full-screen sheet (Should) |
| 1024 px | Detail becomes a right-hand side panel |
| 1280 px | Max-width container; **no horizontal page scroll** (Must, M-03); wide content scrolls only inside its own container |

Accessibility baseline (Should, NFR-005): semantic landmarks and headings, keyboard-operable directory functions, visible focus, focus-trapped drawer, status by text and icon, body-text contrast ≥ 4.5:1 checked with an automated tool. The graph is never the only route to a relationship (NFR-006, Must).

---

## 8. Security, Privacy, and Operational Boundaries

### 8.1 Local runtime boundaries

| Boundary | Design |
|---|---|
| Network exposure | API and dev server bind to `127.0.0.1`; CORS allows only configured origins and `GET`/`HEAD`/`OPTIONS`. Not exposed to a LAN or the internet (TR-ARCH-04, TR-SEC-04). |
| Browser ↔ database | The browser never connects to Neo4j. Neo4j credentials exist only in the backend process environment. |
| API ↔ database | Read-access sessions only; no write Cypher in `infonet_api`; `infonet_api` does not import `infonet_loader` (§2.6, §6.6). |
| Loader ↔ database | The only application writer; one explicit transaction; ownership-scoped (§5). |
| Outbound traffic | No application process performs outbound requests or fetches/checks URLs (TR-API-10, TR-LOAD-06). A user may deliberately click a recorded source or resume link, which navigates their browser externally. |
| Telemetry | None. |

### 8.2 Configuration and secrets

| Requirement | Design |
|---|---|
| TR-SEC-01 | All configuration comes from environment variables loaded from a local `.env`, which is git-ignored. `.env.example` is committed with placeholders only. |
| TR-SEC-02 | No credential, token, or connection secret appears in committed files, test fixtures, logs, reports, or error responses. |
| Frontend | `VITE_*` variables carry public values only (default `/api/v1`). No secret is ever placed in frontend code or a `VITE_*` variable. |
| Documentation | Examples in this document and the setup guide use placeholders (`INFONET_NEO4J_PASSWORD` has no default and is never shown with a value). |
| TR-SEC-09 | Dependency lockfiles are committed; a dependency audit is a Could before the final demo. |
| Verification | T-SEC-01 (repository scan: `.env` untracked, no password/token patterns, placeholders only). |

### 8.3 Safe error responses

| Audience | Content |
|---|---|
| Client | The envelope of §6.5: a stable `code` and a plain message. Unexpected failures return a generic `INTERNAL_ERROR`; no stack trace, Cypher text, or driver internals. |
| Operator log | Request line (method, path, status, duration); database errors with exception class and a sanitized message; connection errors name the URI host and error class only, **never the password** (TR-SEC-08). |
| Loader | Error report lists failed checks and expected-versus-actual counts; no credentials. |

### 8.4 Input and output handling

Cypher is parameterized only and parameters are validated by type, enum, and range (TR-SEC-05). The UI uses React's default escaping and never `dangerouslySetInnerHTML`; resume URLs render as links only for `http`/`https`, with `rel="noopener noreferrer"` (TR-SEC-07).

### 8.5 Privacy

| Requirement | Design |
|---|---|
| NFR-012, DR-08, TR-SEC-06 | Only information already in the source data is displayed. The loader rejects unknown fields (V06) so no email, phone, or other personal field can enter; the UI renders only API fields. |
| OQ-04, A-02, TR-SEC-10 (Assumption) | Display permission for staff names, roles, and resume URLs is **unconfirmed**. Until settled, the app is shown only to the team and guide, on local machines (TO-08). |

### 8.6 No authentication or authorization

The MVP has **no authentication, roles, or RBAC** and none is introduced here: FR-045 is Won't and TR-ARCH-06 excludes it. Compensating boundaries are loopback binding, the read-only layers, and the absence of any write path. Administrator editing, JWT, and RBAC are Future (Phase 3).

### 8.7 Residual risks

| Risk | Mitigation or status |
|---|---|
| Loader and API share one Neo4j user (TD-20), so the database does not stop the API process from writing. | Four software layers (§6.6); optional read-only role if supported (TO-11). |
| Shared (non-dedicated) Neo4j database. | Ownership marker, collision abort, scoped pruning (§5.7); dedicated database preferred (TO-01); read-scoping decision DD-02. |
| Unverified data presented to viewers. | Status taxonomy, unverified-claim and conflict markers, no "verified" code; display restricted to team and guide until OQ-04 settles. |
| Resume URLs may be dead or changed (R-12). | No reachability claim; INFONET unaffected; DV-01 is a separate activity. |
| Dependency vulnerabilities. | Lockfiles; audit is a Could (TR-SEC-09). |

---

## 9. Configuration and Local Execution

### 9.1 Configuration values

Names are **Proposed**; defaults marked "assumption" must be confirmed for the chosen install. No value below has been tested.

| Variable | Used by | Default / example | Status |
|---|---|---|---|
| `INFONET_NEO4J_URI` | loader, API | `bolt://localhost:7687` | Default is an assumption; confirm for the chosen install (TO-01). |
| `INFONET_NEO4J_USER` | loader, API | `neo4j` | Shared user assumed (TD-20, TO-11). |
| `INFONET_NEO4J_PASSWORD` | loader, API | *(no default)* | Local `.env` only. Never committed. |
| `INFONET_NEO4J_DATABASE` | loader, API | `neo4j` | Dedicated INFONET database preferred if the edition supports it (TO-01). |
| `INFONET_PIPELINE_OUT` | loader | `../sit-kg-pipeline/out` | Read-only input root; location of `sit-kg-pipeline/` relative to the repo is TO-05. |
| `INFONET_API_HOST` / `INFONET_API_PORT` | API | `127.0.0.1` / `8000` | Port in use → change and update CORS and proxy. |
| `INFONET_CORS_ORIGINS` | API | `http://localhost:5173` | Comma-separated; dev-server port is a default to verify. |
| `INFONET_QUERY_TIMEOUT_S` | API | `5` | Default is a proposal (TO-03). |
| `INFONET_LOG_LEVEL` | loader, API | `INFO` | |
| `VITE_API_BASE_URL` | frontend | `/api/v1` | Public value only. Vite dev proxy target `http://127.0.0.1:8000`. |
| `INFONET_TEST_NEO4J_*`, `INFONET_TEST_ALLOW_WIPE` | tests | *(unset)* | Integration tests only; exact variable names beyond the prefix are **unspecified**; wipe only when `INFONET_TEST_ALLOW_WIPE=1` **and** the target URI is the configured test URI (TD-22, TO-04). |

Not environment configuration: the relationship whitelist, field allow-lists, and status-mapping table live in the `infonet_common` catalogue (a deliberate code change to alter them). The load-report directory defaults to `reports/loads/` (overridable with `--report-dir`). Project-notes path resolution is **DD-08**.

**Unresolved (not guessed here):** Neo4j edition and version (TO-01); install method, native vs Docker for the database only (TO-13); demo machine (TO-02); Python, Node, React, Vite, Tailwind (major version), FastAPI, Neo4j driver, and Cytoscape versions (TO-03); whether optional relationship-property constraints are supported (TO-07); whether a read-only database role exists (TO-11).

### 9.2 Prerequisites

| Prerequisite | Note |
|---|---|
| OS | Windows 11 is the pipeline's documented target [Reported]; demo machine **Open** (TO-02). POSIX equivalents expected to work but unverified. |
| Python | 3.10+ [Reported by the pipeline README]; exact version Open (TO-03). |
| Node.js + npm | A current LTS release; exact version Open (TO-03). |
| Neo4j | Edition/version Open (TO-01): select a maintained release that supports the documented Cypher syntax, official Python driver compatibility, transactions, and node uniqueness constraints; check the release's Java requirement. No version is claimed as tested. |
| Git, a browser | Chrome, Edge, or Firefox (NFR-013). |

### 9.3 Startup order and service dependencies

```mermaid
flowchart LR
    N["1 Neo4j running"] --> L["2 Loader validate, then load"]
    L --> A["3 API"]
    A --> Q["4 API data check"]
    Q --> F["5 Frontend dev server"]
    P["Pipeline out/ - Existing, no service"] -.-> L
```

| Order | Start | Health check |
|---|---|---|
| 1 | Neo4j | Reachable on the configured URI (use the install's own status tool). |
| 2 | Loader `validate`, then `load` | Load report shows all checks PASS; counts equal manifest. |
| 3 | API | `GET /api/v1/health` → `{api: up, database: up, data_loaded: true}`. |
| 4 | API data check | `GET /api/v1/summary` counts equal the load report. |
| 5 | Frontend | Open the dev-server URL (default `http://localhost:5173`, to verify); the Dashboard shows the same counts. |

The API can start before step 2 and will answer `DATA_NOT_LOADED` until a load commits. T-INT-03 automates checks 3–4.

### 9.4 Commands

> **None of the commands below has been executed or verified.** Pipeline commands are quoted from the pipeline README [Reported]. All others are **placeholders** that depend on files that do not exist yet. A command is marked verified only in `reports/test-record.md` after it is run.

| Step | Command | Status |
|---|---|---|
| Pipeline (optional re-run) | `cd sit-kg-pipeline` → `py -3 -m venv .venv` → `.venv\Scripts\Activate.ps1` → `pip install -r requirements.txt` → `python run_pipeline.py --input data\00_input\sit-kg-scraper-recovery-bundle.zip --output out` | [Reported] |
| Pipeline tests | `pytest -q` (inside `sit-kg-pipeline`) | [Reported]; **result not recorded** (T-PIPE-01) |
| Backend env | `cd backend` → `py -3 -m venv .venv` → activate → `pip install -e ".[dev]"` | UNVERIFIED placeholder |
| Validate / Load | `infonet-load validate` / `infonet-load load` | UNVERIFIED placeholder |
| Start API | `uvicorn infonet_api.main:app --host 127.0.0.1 --port 8000` | UNVERIFIED placeholder |
| Frontend | `cd frontend` → `npm install` → `npm run dev` | UNVERIFIED placeholder |
| Tests | `pytest` / `pytest -m integration` / `npm test` | UNVERIFIED placeholder |

The pipeline need not be re-run: the existing `out/` is the MVP input (A-01, A-07, OQ-07 default). Setup: copy `.env.example` to `.env`, set the password, confirm the Neo4j URI, and point `INFONET_PIPELINE_OUT` at `out/`.

**Reset.** Stop the API; re-run `infonet-load load` (idempotent; prunes stale managed data). Never edit the database by hand (DR-06).

**Demo.** The roughly 8-minute demo flow is TRD §11.5 (ten steps from the load report through a stopped-API error state), tracked by M-07; it is not duplicated here.

---

## 10. Failure Modes and Recovery

Expected behavior follows the controlling documents; nothing here adds a requirement. "Recovery" never means hand-editing the graph (DR-06).

| # | Failure mode | Detected by | Expected system behavior | Recovery |
|---|---|---|---|---|
| F-01 | **Neo4j unavailable to the API** (stopped, wrong URI or credentials, timeout) | Driver error in a read session | `503 DATABASE_UNAVAILABLE`; `/health` reports `database: down` (HTTP 200); one readable log line with class and host, no password; UI shows "The database is not available" with Retry (T-API-18, T-UI-12). | Start Neo4j; verify `INFONET_NEO4J_*`; read the API log. |
| F-02 | **API unavailable to the UI** | Network failure in the API client | `NETWORK_ERROR` → "Cannot reach the INFONET API" with Retry; list, search, and detail views show an error state, never a blank screen (FR-036). | Check `/api/v1/health`; confirm API port and Vite proxy target. |
| F-03 | **Database reachable but empty** | No `PipelineRun` node | `503 DATA_NOT_LOADED`; UI says no data has been loaded, with the loader hint. | Run `infonet-load load` against the configured database. |
| F-04 | **Query exceeds the timeout** | Per-query timeout (default 5 s) | Treated as `DATABASE_UNAVAILABLE`; logged. | Retry; record T-API-22 results; consider the text index only if measurements fail (TO-14). |
| F-05 | **Invalid normalized record** (count mismatch, missing required field, unknown field, dangling relationship, bad claim flag, hash mismatch, CSV disagreement) | V01–V14 | Loader exits `1`, lists **every** failed check, writes nothing (T-LOAD-03/04/05/08/12). | Re-run the pipeline cleanly; never edit files by hand. For a legitimate new field, extend the catalogue deliberately; never bypass V06. |
| F-06 | **Duplicate IDs** | V07 on input; read-back duplicate check in the transaction | Input duplicates: exit `1`. Database duplicates found at L11: rollback, exit `2`. | Fix the input; reload. |
| F-07 | **Unmanaged ID collision, or unsafe relationship incident to a managed node** | Preflight (L5–L6, L9 step P1) | Abort **before mutation** (or roll back); no data adopted, modified, or deleted; report names the colliding ID class, not the data. | Use a dedicated empty database (TO-01); do not hand-edit (DD-05). |
| F-08 | **Failed transaction** (driver or Cypher error, process killed) | Exception at L6–L11, or Neo4j discards the open transaction | Rollback; previous graph unchanged; exit `2` (T-LOAD-09 proves a failure injected before commit leaves the fingerprint identical). | Re-run; the load is idempotent. |
| F-09 | **Reconciliation mismatch** (count, whitelist, endpoint, managed-scope, or fingerprint) | L11, same transaction | Raise → rollback → exit `2`; the report shows expected vs actual per metric. | Inspect the report; suspect a concurrent writer or a bug; re-run. |
| F-10 | **Schema DDL failure** (unsupported syntax for the selected Neo4j version) | L4 | Stop before the data transaction; exit `2`; DDL is idempotent. | Check the selected release's documentation; omit unsupported optional constraints (TO-07). Loader checks still protect uniqueness. |
| F-11 | **Report not written** after commit | L13 | Load stands; exit `3`; message says the report was not written. | Fix directory permissions; re-run `infonet-load report` for live counts. |
| F-12 | **`--no-prune` with removed input records** | L11 | Stale managed records remain, so counts exceed the manifest and reconciliation fails closed (DD-06). | Re-run without `--no-prune`. |
| F-13 | **Empty search or filter result** | `total === 0` | Explicit "no results" state with Clear action; not an error (FR-005, FR-036). | Clear the filter. |
| F-14 | **Missing optional properties** (12 resume URLs; Ph.D. intake/duration; laboratory attributes; Department status) | Absent properties | API returns `null` and `missing_fields`; UI shows "Not available in source" / "Not stated in source" / "Not available in dataset" / "No status recorded in pipeline output". Nothing is defaulted or estimated (TR-DATA-04, TR-DQ-06). | None needed; this is the data's real state. |
| F-15 | **Inconsistent source observations** (evening-program level/duration; HOD claim; description vs program table) | Stored observations | Shown as unresolved, never reconciled: both program records, "unresolved" banner; HOD as unverified claim, no edge; two-panel DQI-05 with no computed total (FR-015, FR-031, DQ-08). | Only authoritative evidence plus a recorded decision (DQ-06), a pipeline re-run, and a reload can change them. |
| F-16 | **HOD claim does not match exactly one Person** | V16 (warning) | Loader warns; the UI's `RoleTitle` guard still qualifies any HOD text (TD-19). | Review the pipeline output. |
| F-17 | **Unknown status value or person category** | V08; summary derivation | Value loads, loader warns; displayed as `unmapped` with the raw value; an unknown category counts only under `people`. | Extend the mapping deliberately. |
| F-18 | **Project-note drift** (selector matches nothing; quote absent from the description) | V17; T-API-20 | Loader warns and does not fail; the test fails so the note cannot silently drift. | Update the sidecar after review. |
| F-19 | **Source URLs differ from the page URL** | V15 (warning) | Loader warns; `source_url_scope` becomes `record` for such a record; the UI still labels what is stored. | Review the pipeline output. |
| F-20 | **Department count other than 1** | Loader warning (TD-23) | UI shows the first department; summary reports `department_count`. | Out of MVP scope. |
| F-21 | **Unknown or non-GET request to the API** | Router | `404 NOT_FOUND` / `405 METHOD_NOT_ALLOWED`; nothing is modified. | — |
| F-22 | **Bad query parameter** | Validation | `422 INVALID_PARAMETER` naming the parameter. | Correct the request. |
| F-23 | **Unknown entity ID or deep link** | Q-05 | `404 ENTITY_NOT_FOUND`; UI shows "This entity does not exist in the loaded data" with a link back. | Follow the link back. |
| F-24 | **A resume URL destination is dead or changed** | Not detected by INFONET | No effect on INFONET (M-11); no claim is ever made about the link. | Optional DV-01 run, stored separately. |
| F-25 | **Port or CORS mismatch** | Browser console | Fix the configured origin or use the dev proxy. | Update `INFONET_CORS_ORIGINS` / ports. |

---

## 11. Testing and Traceability

### 11.1 Status of tests

> **No test described in this document has been executed. No pass result, coverage figure, benchmark, or integration result is claimed.** The existing pipeline suite (30 test functions counted statically) has not been run (T-PIPE-01 — status today: **not executed**). A test row is a plan until it has captured output. Actual results go only into `reports/test-record.md` (TRD §10.5), filled from executed runs, with environment and output reference.

### 11.2 Levels and tools (TRD §10.1)

| Level | Tool | Scope |
|---|---|---|
| Pipeline (**Existing**) | `pytest` in `sit-kg-pipeline/` | T-PIPE-01 only |
| Loader / API unit | `pytest`, FastAPI `TestClient` | Validation rules, catalogue mapping, query helpers, error envelope, route read-only checks |
| Backend integration | `pytest -m integration`, real local Neo4j | Loader → database → API with the real output and with small fixtures |
| Frontend | Vitest + React Testing Library, API mocked at the client boundary | Components, states, text rules, graph element building |
| Manual | M-01…M-12 | Rendering, responsive, browsers, keyboard, setup guide, demo |

Fixtures (TRD §10.2): the real `out/02_normalized` plus manifest, and a small synthetic bundle (e.g. 3 people, 2 labs, 2 programs including a conflicting pair, 1 claim) proving counts are not hard-coded, plus broken variants (count mismatch, missing field, unknown field, dangling relationship, bad claim flag, CSV disagreement). Integration tests use a dedicated second instance or a guarded wipe (TD-22, TO-04).

### 11.3 Mapping architecture to concerns and tests

| Concern | Design mechanism (this document) | Tests / checks |
|---|---|---|
| **Data fidelity** | Fixed inputs, type-aware validation, no value changes, CSV cross-check, count and fingerprint reconciliation (§5.4, §5.9) | T-LOAD-01, T-LOAD-07, T-LOAD-10, T-LOAD-12; NFR-007 |
| **Read-only behavior** | Five layers (§6.6); no write UI path | T-API-16, T-API-17, M-09; T-UI-11/12 cover navigation and states |
| **Provenance** | `Provenance` object, page-level `source_url_scope`, `evidence_note`, `ProvenanceBlock` (§4.11, §7.6) | T-API-12, T-API-14, T-UI-08; M-08 |
| **Uncertainty preservation** | Observation nodes with no edges; `conflict` object; `RoleTitle` guard; `ConflictBanner` (§4.9, §7.6) | T-LOAD-06, T-API-09, T-API-11, T-UI-04, T-UI-06, T-UI-10 |
| **Department status handling** | No stored status; display-only `not_recorded` (§4.8) | T-LOAD-04 (loads without invented fields; maps to `not_recorded`) |
| **Loader idempotency** | `MERGE` on `id`, replace-semantics `SET`, fingerprint (§5.6, §5.9) | T-LOAD-02, T-INT-02 |
| **Ownership-safe pruning** | `:InfonetManaged`, preflight, no `DETACH DELETE`, order of deletion (§5.7) | T-LOAD-13, T-LOAD-09 |
| **Transaction safety** | One write transaction with in-transaction reconciliation (§5.8) | T-LOAD-09 |
| **API behavior** | §6 | T-API-01…T-API-21; T-API-22 report-only |
| **Non-graph route to relationships** | `/entities/:id`, `RelatedEntityList` (§7.6) | T-UI-14, T-INT-01 |
| **Secrets** | §8.2 | T-SEC-01 |
| **Reproducible local demo** | §9, S7 | T-INT-03, M-06, M-07, M-10 |

### 11.4 Traceability: PRD Must requirements

Must lists are PRD §17. Design sections point to this document; TRD design and tests are those of TRD §10.4 and §15.

| PRD Must | This document | TRD design | Automated | Manual |
|---|---|---|---|---|
| FR-001 | §6.4 E-02, §7.1 | E-02; TR-FE-02 | T-API-01, T-UI-01 | — |
| FR-004 | §6.4 E-04, §7.1 | E-04 | T-API-02, T-UI-02 | — |
| FR-005 | §6.1 TR-API-08, §6.4 E-04 | TR-API-08; TD-08 | T-API-03, T-UI-02, T-INT-03 | — |
| FR-007 | §7.6 `ResumeLink`, §4.11 | TR-API-10; TR-FE-12; TR-DQ-09 | T-API-05, T-UI-03 | M-11 |
| FR-008 | §7.6 `RoleTitle`, §4.9 | TR-FE-13; TR-DQ-01; TD-09; TD-19 | T-API-06, T-UI-04 | — |
| FR-010 | §6.4 E-05 | E-05 | T-API-07 | — |
| FR-012 | §4.10, §6.4 E-07 | TR-DATA-04; `absent_attributes`; TR-DQ-06 | T-API-07, T-UI-05 | M-09 |
| FR-013, FR-014 | §6.4 E-06, §4.10 | E-06; TR-DQ-07 | T-API-08, T-UI-06 | — |
| FR-015 | §4.9, §7.6 | TR-DQ-03 | T-API-09, T-UI-06, T-LOAD-06 | — |
| FR-017 | §4.2, §6.4 E-08, §7.7 | TR-API-09; G-01–G-04; G-13 | T-API-11, T-UI-07 | M-01 |
| FR-020 | §7.7 G-06 | G-06; TR-FE-08 | T-UI-07 | M-01 |
| FR-023 | §6.4 E-07, §7.6 | E-07; TR-FE-08 | T-API-12, T-UI-08 | — |
| FR-024 | §4.11, §6.3 | `Provenance`; `ProvenanceBlock` | T-API-12, T-UI-08 | M-08 |
| FR-025 | §6.4 E-07, §7.6 | `RelatedGroup`; TR-FE-11 | T-API-13, T-UI-08, T-UI-14, T-INT-01 | — |
| FR-028 | §5 | TR-LOAD-01–07 | T-LOAD-01, T-LOAD-02, T-LOAD-09, T-INT-02 | — |
| FR-029 | §6 | TR-API-01–11 | T-API-15, T-API-16, T-API-21 | — |
| FR-030 | §4.8, §7.6 | TR-API-03; TR-FE-07 | T-API-14, T-UI-09 | M-02 |
| FR-031 | §4.9, §7.6 | TR-DQ-01, TR-DQ-02; `SourceClaimCard` | T-LOAD-06, T-API-11, T-UI-10 | — |
| FR-033 | §6.6, §8 | TR-API-06; TR-SEC-03; TR-FE-15 | T-API-16, T-API-17 | M-09 |
| FR-034 | §7.1 | TR-FE-02 | T-UI-11 | — |
| FR-036 | §7.5, §10 | TR-FE-05 | T-UI-12, T-API-18 | — |
| FR-038 | §7.1 | TR-FE-06 | T-UI-13 | M-12 |
| NFR-004 (laptop) | §7.9 | TR-FE-09 | — | M-03 |
| NFR-006 | §7.6, §7.7 G-12 | TR-FE-11; §7.8 | T-UI-14, T-INT-01 | — |
| NFR-007 | §5.4, §5.9 | §5.4; TR-LOAD-03 | T-LOAD-01, T-LOAD-07, T-LOAD-12 | — |
| NFR-008 | §4.9, §7.6 | TR-DQ-01–05; TR-LOAD-05 | T-LOAD-06, T-API-09, T-UI-06, T-UI-10 | — |
| NFR-009 | §9 | §11; TR-OPS-05 | T-INT-03 | M-06 |
| NFR-010 | §11.1 | §10 | T-PIPE-01 | test record (`reports/test-record.md`) |
| NFR-011 | §8 | §9; TR-API-06 | T-API-16, T-API-17, T-SEC-01 | — |
| NFR-012 | §8.5 | TR-SEC-06; V06 | T-LOAD-08 | M-09 |
| NFR-017 | §6.3, §4.11 | `Provenance`; TR-API-03 | T-API-12 | M-08 |

PRD §17 also requires the pipeline suite to be executed and its result recorded, a test record and demo-machine specification (NFR-010, NFR-016), the setup guide followed by a second team member (M-06), the demo run once end to end (M-07), and no unimplemented feature described as available (M-12).

### 11.5 Mandatory versus optional tests

TRD completion rule: tests and manual checks tied to PRD **Must** requirements are MVP blockers; those tied only to **Should/Could**, optional graph polish, expanded browser coverage, and provisional performance targets are non-blocking unless the PRD priority is raised. A test implementing both a Must and a Should requirement is a blocker for its Must portion.

| Class | Tests / checks |
|---|---|
| **Mandatory** (all others not listed below) | T-PIPE-01 (execute and record); T-LOAD-01…13; T-API-01…03, 05, 06, 08, 09, 11…18, 21; T-UI-01…12, 14; T-INT-01…03; T-SEC-01; M-02, M-03, M-06, M-07, M-09, M-10, M-11, M-12 |
| **Mandatory for the Must portion only** | T-API-01 (FR-002 is Should); T-API-07 (the FR-011 "computer centre" assertion is Should); T-UI-08 (FR-026, FR-027 portions are Should/Could); T-UI-13 (FR-037 is Should, FR-038 Must); M-01 (Must portion: 81 nodes / 80 edges render and node selection opens detail; cross-browser, drag/reset/toggle polish, and render-time measurement are optional) |
| **Non-blocking (Should/Could or report-only)** | T-API-04 (FR-006); T-API-10 (FR-016); T-API-19 (FR-035); T-API-20 (FR-032, DQ-08); T-API-22 (NFR-001, provisional, report-only until TO-14); M-04, M-05 (Should); M-08 (PRD describes the manual spot check as optional; SM-07 is Should) |

T-LOAD-03, T-LOAD-04, T-LOAD-10, and T-LOAD-11 implement DQ/DR items that the PRD does not priority-tag; this document classifies them as mandatory because they directly protect FR-028 and NFR-007 and because TRD §13 says data-integrity requirements are never dropped. Open for confirmation under DD-10.

### 11.6 Performance and usability

NFR-001 and NFR-002 stay **provisional** until the environment is fixed (TO-01, TO-02, TO-14). T-API-22 records p95 over about 20 people-search requests; M-01 records graph render time (median of 5); UI search-to-render time is read from browser developer tools. Results are recorded with the machine specification (NFR-016); none is asserted here. NFR-003 and SM-05 (informal usability check) are Could and carry no technical requirement.

### 11.7 Observed gaps in the test plan

These are recorded, not resolved, and carry no new test IDs (DD-10): (a) no enumerated test covers a record **removed** from input being pruned in the right order; (b) no enumerated test covers the abort when a relationship incident to a managed node is unapproved or unmanaged (P1 in §5.7), although T-LOAD-13 covers unrelated-data preservation and unmanaged-ID collisions; (c) no test covers read scoping when a shared database holds unmanaged `:Entity` nodes (DD-02); (d) the Department `not_recorded` response shape has no explicit assertion until SC-02 is settled. T-LOAD-13 may be extended with fixture variants rather than adding IDs.

---

## 12. Decisions, Assumptions, and Open Questions

### 12.1 Confirmed decisions

"Confirmed" here means recorded as decided or fixed in the source documents or the project brief. Neither controlling document is approved.

| Decision | Source |
|---|---|
| MVP is local, CSE-only, English-only, read-only, on the existing normalized dataset. | PRD §9; project brief |
| Stack: React + Vite + TypeScript + Tailwind CSS; Cytoscape.js; Python + FastAPI; Neo4j; existing normalization pipeline. No other database, cache, queue, search engine, or external runtime service. | Project brief; TRD §2.6 ("fixed by the brief"); TR-ARCH-01. (PRD C-03 tags the stack **[Proposed]**.) |
| A hub-and-spoke graph is retained as the MVP baseline; no synthetic relationships. | OQ-08 ("Decided in review"); PRD §9.5 |
| FR-040…FR-047 are Won't. | PRD §7.9 |
| The PRD wins where PRD and TRD differ. | TRD §1.2 |

### 12.2 Documented assumptions

| Assumption | Source |
|---|---|
| The pipeline's `out/` is the intended MVP input and is current as of the manifest run; the snapshot is frozen. | A-01, A-07, OQ-07 default |
| Public staff names and resume links may be displayed in a college project; **local use by team and guide only** until confirmed. | A-02, OQ-04, TR-SEC-10 |
| A Neo4j instance can run on team machines. | A-03 |
| A hub-and-spoke graph is acceptable. | A-04 (adopted) |
| Role title text exactly as extracted is acceptable. | A-05 |
| Loader and API share one local Neo4j user. | TD-20 |
| The MVP has one department; otherwise the loader warns and the API reports `department_count`. | TD-23 |
| Pipeline README targets Windows 11, PowerShell, Python 3.10+; runtime stdlib-only. | EN-09 [Reported] |

### 12.3 Technical decision register carried forward (all Proposed or Assumption)

| ID | Decision (short) |
|---|---|
| TD-01 | One Python project, three packages, one virtual environment. |
| TD-02 | Load from JSONL; CSV only as cross-check. |
| TD-03 | Preserve pipeline IDs; derive type from labels. |
| TD-04 | `:Entity` + type label; observations as edge-less `:SourceObservation` nodes; provenance as properties. |
| TD-05 | Null → absent property; API returns `null` and `missing_fields`. |
| TD-06 | Replace-semantics upsert, prune of stale managed data, one transaction, in-transaction reconciliation, fingerprint. |
| TD-07 | Raw statuses mapped once in `infonet_common`; UI owns labels. |
| TD-08 | Token-substring name search; whole-query matches first. |
| TD-09 | HOD claim associated with a person by exact name+role at read time; no edge or foreign key. |
| TD-10 | Project-notes sidecar for caveats the data cannot express. |
| TD-11 | One `/entities/{id}` detail endpoint; typed list endpoints. |
| TD-12 | Whole-graph endpoint without parameters; type toggles in the browser. |
| TD-13 | `concentric` layout; shape + colour per type; dashed inferred edges; Person labels on demand. |
| TD-14 | URL query string as view state; no global state library. |
| TD-15 | `EntityDetail` in a drawer and on `/entities/:id`. |
| TD-16 | Single error envelope with stable codes. |
| TD-17 | Read-only enforced in five layers. |
| TD-18 | UI strings through a provider/hook over `en.ts`. |
| TD-19 | `RoleTitle` always qualifies HOD text. |
| TD-20 | Loader and API share one Neo4j user (Assumption). |
| TD-21 | Unknown fields fail the load; unknown status values load, warn, display `unmapped`. |
| TD-22 | Integration tests use a dedicated test instance or a guarded wipe. |
| TD-23 | One department assumed (Assumption). |

### 12.4 Additional design decisions needed before implementation

These are the only open points this design found that the PRD/TRD do not settle and that a developer would otherwise have to guess. Each has a proposed default used in this document; none changes a requirement.

| ID | Decision needed | Proposed default in this document | Needed by |
|---|---|---|---|
| **DD-01** | Response shape for the Department's display-only `not_recorded` (SC-02, TO-06). | Both choices keep the stored node free of status properties. Isolate the choice in one serializer function so either can be adopted without touching the UI. Default: Department summaries/detail carry a single display-only Badge `{code: not_recorded, source_field: null, raw_value: null}` and graph `badge_codes: ["not_recorded"]`, so the UI needs no type-specific conditional (TR-ARCH-05). The alternative is the TRD §6.4 example shape (empty `badges`, UI derives the text from `type = Department`). **Not final.** | Before S5 |
| **DD-02** | Whether API reads and loader reconciliation are scoped to `:InfonetManaged` when INFONET shares a database with other data. | Loader reconciliation always uses the managed scope (TRD L11). API queries follow TRD Q-06/Q-07 unscoped, which is exact only in a **dedicated** database; if a shared database is chosen, add a managed-scope predicate to API queries and the graph guard. | S1 (with TO-01) |
| **DD-03** | Canonical fingerprint details (TR-LOAD-03). | Cover entities, observations, and relationships; **exclude** `PipelineRun` (it stores the fingerprint and `last_loaded_at`); use the type or subtype label as the label component, with shared labels checked by the managed-scope checks; serialize `conflicting_fields_json` deterministically (sorted keys, fixed separators); preserve integer and boolean typing. | S1 |
| **DD-04** | API field lists the TRD does not enumerate. | `missing_fields` reports only `resume_url` (Person) and `intake`, `intake_count`, `duration` (Program), consistent with TRD §6.4 (a program without `conflict_group` is not "missing" a field); Laboratory and Department attributes limited to stored fields; default list order `name` then `id`; ProgramConflict observation exposes `program_name`, `conflicting_entity_ids`, `members`, and **not** `conflicting_fields_json`. | S1–S4 |
| **DD-05** | Placement and scope of the ownership/collision preflight, and its exit code. | First statements inside the explicit write transaction, read-only, before any mutation; match **any** node or relationship by `id` regardless of label or type; abort with exit `2`. TRD §5.5.1 requires abort before mutation but names no exit code. | S1 |
| **DD-06** | `--no-prune` versus reconciliation. | Reconciliation is unchanged, so `--no-prune` on input with removed records fails closed (rollback). | S1 |
| **DD-07** | A relationship `id` that persists while its endpoints change (MERGE would create a second relationship with the same `id`). | Detected by the read-back duplicate-ID check and rolled back (fail closed); no change to step order. | S1 |
| **DD-08** | How the loader and API locate `backend/content/project_notes.json`. | Resolved from the backend project root, not user-configurable in the MVP (no new environment variable). | S1 / S4 |
| **DD-09** | `HEAD` behavior claimed as "automatic" in TRD §6.1. | Not claimed here; confirm framework behavior in S2 and align T-API-16 wording if needed. | S2 |
| **DD-10** | Test classification and gaps (§11.5, §11.7). | DQ/DR-only loader tests treated as mandatory; extend T-LOAD-13 fixtures for pruning order and unsafe-incident-relationship abort without new IDs. | S1 |

### 12.5 Source conflicts and inconsistencies

| ID | Conflict | Handling in this document |
|---|---|---|
| **SC-01** | PRD §12.2 places the Department record under "Source-stated, needs review" and §3.3 states every entity has `department_link_status`. The supplied Department record has **no status fields** (TRD EN-01; the field names were also read from the supplied JSONL). | Design follows the data and the TRD: no stored status, display-only `not_recorded`. The PRD owner may amend §12.2 (TO-06). Unresolved until the PRD is revised. |
| **SC-02** | TRD internal: §4.7, EN-01, and V08 map the Department's absent status to display code `not_recorded` through the API, but §6.4 (E-07 per-type note and the E-08 example) shows the Department with empty `badges`/`badge_codes`. | Marked **DD-01**; default adopted and isolated in one serializer. Not final. |
| **SC-03** | TRD internal: §2.6 lists `DETACH DELETE` among permitted Cypher; §5.5.1 and step L9 forbid it. | The specific, safer ownership rule controls: plain `DELETE` only (§5.7). The TRD §2.6 sentence needs correction. |
| **SC-04** | File naming: the brief and TRD §1.2 refer to `01-PRD-revised.md`; the supplied file is `PRD.md` (self-named `01-PRD.md` v0.3). Two byte-identical TRD copies were supplied. The TRD is titled "revised" but its control block still reads v0.1 `02-TRD.md`. | Treated as the revised PRD and TRD, as TRD §1.2 does. No content conflict. |
| **SC-05** | PRD FR-005 requires case-insensitive substring name search; TRD TR-API-08/TD-08 adds tokenized matching, which can also match queries such as "dr sumathi". | The required PRD substring behavior must remain supported. Tokenized matching is an additional TRD behavior, not a reason to weaken the PRD acceptance criteria. Preserve both required examples ("sumathi", "akshatha"); if the team intends tokenized matching to replace substring matching, revise the PRD before implementation. |
| **SC-06** | TRD §5.4 says "zero `:Entity` nodes without exactly one relationship to a Department", which read literally also catches the Department node itself. V09 limits the rule to Person, Laboratory, Program. | V09's wording applied (§5.5); the Department is excluded. |

### 12.6 Unresolved questions carried forward

**Blocking decisions (PRD §18.1) — still open.**

| ID | Question | Design treatment |
|---|---|---|
| OQ-04 | Is it acceptable to display staff names, roles, and resume URLs? | Local use by team and guide only (TR-SEC-10, TO-08). |
| OQ-05 | Weeks remaining and review milestones? | Build the Must set first; cut order in TRD §13 (TO-09). |
| OQ-09 | Keyword search only, or natural-language search? | Keyword/name search only (FR-042 stays Won't, TO-10). |
| OQ-12 | Neo4j edition/version and demo machine? | Open: TO-01, TO-02, TO-14; performance targets provisional. |
| OQ-13 | PRD approver and guide designation? | Not a technical decision; documents remain DRAFT. |

**Unresolved data questions (non-blocking; must stay unresolved in the MVP).**

| ID | Question | MVP handling |
|---|---|---|
| OQ-01 | Is "Dr. R Sumathi — Professor & HOD" correct? | Unverified source claim; no HOD edge. |
| OQ-02 | Correct level and duration of the Evening Program (UG/3 years vs PG/2 years)? | Both records kept, flagged unresolved. |
| OQ-03 | How do the department description ("three autonomous programs", "present intake of 240") and the seven program records relate? | Both shown as stated; no reconciliation (DQI-05). |

**Other non-blocking.** OQ-06 (presentation wording; reviewed by M-12 for UI and docs only), OQ-07 (snapshot frozen by default), OQ-08 (decided), OQ-10 (category from `person_category`, role text always shown), OQ-11 (Ph.D. included with "Not stated in source" and PN-02), OQ-14 (DV-01 outside the MVP).

**Open technical decisions (TRD §14.2).**

| ID | Open question | Needed by |
|---|---|---|
| TO-01 | Neo4j edition and version | Start of S1 |
| TO-02 | Demo and measurement machine | Before any timing |
| TO-03 | Exact versions of Python, Node, React, Vite, Tailwind, FastAPI, Neo4j driver, Cytoscape; query timeout; proxy/CORS values | S0 |
| TO-04 | Integration-test data isolation | S1 |
| TO-05 | Location of `sit-kg-pipeline/` relative to the app repo | S0 |
| TO-06 | Department detail wording given no status fields (see SC-01, SC-02, DD-01) | Before S5 |
| TO-07 | Supported optional relationship-property constraints | S1 |
| TO-08 | Display permission | Before any demo beyond team and guide |
| TO-09 | Weeks remaining and milestones | Before planning S6/S7 |
| TO-10 | Search scope | S2 |
| TO-11 | Read-only database role for the API | S1 |
| TO-12 | Graph layout tuning and fallback | S6 |
| TO-13 | Neo4j install method | S1 |
| TO-14 | Final performance thresholds | After TO-01/02 |
| TO-15 | Browser end-to-end automation (Could) | S7 |

### 12.7 Implementation order

Slices S0–S8 are defined in TRD §13 and are not redefined here. S2 is the first end-to-end thread (database → API → browser). S0–S5 plus the Must parts of S6 and S7 are the minimum; data-integrity requirements (FR-008, 012, 014, 015, 030, 031; NFR-007, 008, 017) are never dropped. DD-01 must be settled before S5; DD-02 through DD-08 and DD-10 before or during S1.
