# INFONET — Technical Requirements Document (TRD)

**INFONET — College Information Management System**
*Local, read-only, English-only, CSE-only college knowledge-graph MVP*

Siddaganga Institute of Technology (SIT), Tumakuru — Department of Computer Science and Engineering

---

## 1. Document Purpose, Version, Status, and PRD Linkage

### 1.1 Purpose

This TRD turns the approved INFONET PRD into an implementable technical plan for the MVP. It specifies the architecture, the Neo4j data model, the import/refresh procedure, the read-only API, the React frontend, data-quality behavior, security, testing, local setup, and an implementation sequence. It does **not** rewrite the PRD, contain application code, or define the later System Design document (`03-System-Design.md`).

### 1.2 Document control

| Field | Value |
|---|---|
| Document | `02-TRD.md` |
| Version | 0.1 |
| Date | 2026-10-25 |
| Status | **DRAFT.** Not reviewed. No approvals are recorded or claimed. |
| Controlling requirements document | The PRD supplied as `PRD.md` (its own document-control block names it `01-PRD.md`, version 0.3, DRAFT). It is treated here as `01-PRD-revised.md`. If the two differ, the PRD wins. |
| Supporting artifacts | `Mini_Updated.pptx` (only slides 9, 11, 12 consulted), `sit-kg-pipeline.zip` (README, source, tests, `out/`). |
| Team (from PRD §1.2) | Sharadhi H N, Sadiq B K, Sandesh L B, Shubham Patil. Guide: Dr. Srinivas K. |

### 1.3 Statement tags

| Tag | Meaning |
|---|---|
| **Existing** | An artifact that exists today (the Stage-1 pipeline and its `out/` directory). |
| **Planned** | To be implemented for the MVP; **nothing marked Planned exists yet** (Neo4j loader, FastAPI backend, React UI, graph view). |
| **[Verified]** | Checked directly against the supplied artifacts while drafting this TRD. |
| **[Reported]** | Stated in an artifact's own documentation; not re-executed here. |
| **Proposed** | A technical decision proposed by this TRD, with a default; not yet confirmed. |
| **Assumption** | Believed true for planning; needs confirmation. |
| **Open** | Unresolved; tracked in Section 14.2. |

### 1.4 Evidence notes (technically relevant findings)

Checked while drafting by re-reading the normalized JSONL/CSV, the manifest, and the pipeline source. The 30 pipeline test functions were counted statically; **the pipeline test suite was not executed** and no pass result is claimed (see T-PIPE-01).

| ID | Finding | Technical consequence |
|---|---|---|
| EN-01 | [Verified] The Department record has only `id, name, description, source_url, content_hash`. It has **no** `extraction_status` or `department_link_status`, although PRD §12.2 lists the department record under "Source-stated, needs review". | The Department source record remains unchanged and contains no status properties. The API maps the absent source status to the display-only status code `not_recorded`; the UI displays "No status recorded in pipeline output". This is a presentation mapping, not a fabricated stored source field (TO-06). |
| EN-02 | [Verified] In the program-conflict record, `conflicting_fields` holds independently sorted arrays (`level: [PG, UG]`, `duration: [2 years, 3 years]`). The arrays do **not** pair up by position. | The level/duration pairing (UG/3 years, PG/2 years) must be read from the two member Program records, never from `conflicting_fields`. |
| EN-03 | [Verified] Program `intake` is a string (M.Tech is `"06"`); `intake_count` is an integer (6) and is null when intake is blank. | Store both. Display `intake_count`; keep the raw string available. |
| EN-04 | [Verified] Nulls occur in `people.resume_url` (12), `programs.conflict_group` (5), and `programs.intake/intake_count/duration` (1 each, the Ph.D. record). | Neo4j cannot store null properties: null → property absent. The API re-materializes absent fields as explicit `null` and derives `missing_fields`. |
| EN-05 | [Verified] Every record's `source_url` is the same page-level URL (the CSE department page); every `content_hash` equals the verified snapshot hash. | `source_url` is page-level provenance. The API labels it as the recorded page source and never presents it as a record-specific URL. |
| EN-06 | [Verified] The HOD claim has `person_name` and `role_title` but **no person ID**. Exactly one Person has the identical name and role title (`Dr. R Sumathi`, `Professor & HOD`). | The claim↔person association is an exact-match lookup at read time, not a stored relationship (TD-09). |
| EN-07 | [Verified] `run_manifest.json` contains counts, `pipeline_version` (0.1.0), `run_at_utc`, `input_zip_sha256`, `verified_snapshot_sha256` — but no ID lists and no source-page URL. | Reconciliation against the manifest is count-based plus referential checks plus a CSV cross-check; the page URL comes from the Department record. |
| EN-08 | [Verified] Raw `faculty.jsonl` and `hod_claims.jsonl` inside `raw-original.zip` are 0 bytes, and the Ph.D. record has no counterpart in raw `programs.jsonl`. The normalized files carry no field that records this. | Provenance-gap caveats cannot come from the loaded data. They are shown from a version-controlled project-notes sidecar and labeled as project notes (TD-10). |
| EN-09 | [Reported] The pipeline README targets Windows 11 / PowerShell / Python 3.10+; the pipeline needs only the standard library at runtime (pytest for tests). | The setup guide leads with Windows/PowerShell and notes POSIX equivalents as unverified. |
| EN-10 | The presentation (slides 9, 11, 12) mentions natural-language search, spaCy, JWT/RBAC, Docker, and multilingual UI. | Ignored for the MVP per the PRD (FR-040–FR-047). |

### 1.5 PRD requirements implemented

| PRD area | PRD IDs | Implemented in |
|---|---|---|
| Graph load | FR-028, NFR-007, DR-01–DR-09, DQ-02, DQ-05 | §4, §5 |
| Read-only API | FR-029, FR-033, NFR-011, NFR-015, NFR-017 | §6, §9, §12 |
| Dashboard, directories, detail, graph UI | FR-001–FR-027, FR-034–FR-039, NFR-001–006, NFR-013, UX-01–UX-10 | §7 |
| Data-quality presentation | FR-008, FR-014, FR-015, FR-030–FR-032, DQ-01–DQ-08, NFR-008 | §8 |
| Security and privacy | NFR-011, NFR-012, DR-08 | §9 |
| Testing and reproducibility | NFR-009, NFR-010, NFR-016, SM-01–SM-09 | §10, §11 |
| Excluded features | FR-040–FR-047 | Not implemented; see §2.4 (TR-ARCH-06) |

The full per-ID mapping is Section 15.

### 1.6 ID conventions

| Prefix | Meaning |
|---|---|
| `TR-<AREA>-nn` | Technical requirement (AREA = ARCH, DATA, LOAD, API, FE, DQ, SEC, OPS). Each lists the PRD IDs it implements. |
| `TD-nn` | Technical decision (Proposed or Assumption), Section 14.1. |
| `TO-nn` | Open technical decision, Section 14.2. |
| `T-<KIND>-nn` | Automated test (PIPE, LOAD, API, UI, INT, SEC). `M-nn` is a written manual check. |
| `S<n>` | Implementation slice, Section 13. |
| `DQI-nn` | Data-quality view item (the five items of FR-032). |
| `EN-nn` | Evidence note (Section 1.4). |

Counts such as 59 or 14 describe the **current** dataset. No application or loader code may hard-code them; they are read from the data and reconciled to the manifest.

---

## 2. System Context and Architecture

### 2.1 Context

INFONET is a single-machine application. A person opens the React app in a browser; the app calls a local FastAPI service; the service reads a local Neo4j database. The database content is produced offline by the Stage-1 pipeline and loaded by a separate command-line loader. No component contacts sit.ac.in or any other external service at runtime.

| Actor / system | Role |
|---|---|
| Student, visitor, faculty, evaluator | Read-only users of the browser UI (PRD §5). |
| Data steward (team member) | Runs the pipeline, runs the loader, reads the load report (UC-08). |
| Stage-1 pipeline (**Existing**) | Produces `02_normalized/*` and `03_reports/run_manifest.json` from the saved recovery bundle. Makes no network requests [Reported]. |
| SIT website | **Not contacted** at runtime. Resume URL strings are displayed as recorded links when present; INFONET does not check or claim that any URL is reachable. |

### 2.2 Components and responsibilities

| Component | Status | Technology | Responsibility | Must not |
|---|---|---|---|---|
| Stage-1 pipeline (`sit-kg-pipeline`) | **Existing** | Python (stdlib), pytest | Normalize the recovery bundle into entities, relationships, source observations, report, manifest. | Be modified by the MVP (DR-05). |
| Loader (`infonet_loader`) | Planned | Python, official `neo4j` driver | Validate pipeline output, reconcile to the manifest, upsert into Neo4j idempotently in one transaction, emit a load report. The **only** writer. | Hand-edit, merge, dedupe, or silently drop records; create relationships absent from the input. |
| Neo4j | Planned (**Open** version, TO-01) | Neo4j, Cypher | Store entities, relationships, source observations, and run metadata. | Be reachable by the browser; hold a second copy of the data in another database. |
| API (`infonet_api`) | Planned | Python, FastAPI, Uvicorn, official `neo4j` driver | Serve read-only JSON for every UI feature, including status, provenance, related entities, graph data. | Expose any write path; run write Cypher; fetch external URLs. |
| Frontend (`frontend`) | Planned | React + Vite + TypeScript + Tailwind CSS, Cytoscape.js | Render dashboard, directories, detail, graph, data-quality and about views with honest status markers. | Compute facts the API did not supply; create graph edges client-side; claim a URL is reachable. |
| Shared catalogue (`infonet_common`) | Planned | Python | One definition of labels, field allow-lists, status taxonomy mapping, relationship whitelist, settings. | Contain I/O or business logic. |
| Project-notes sidecar (`backend/content/project_notes.json`) | Planned | JSON, version-controlled | Hold reviewed project notes that cannot come from the data (EN-08, OQ-03). Clearly labeled "project note" in the UI. | Alter or override any pipeline record. |

### 2.3 Architecture diagram

```mermaid
flowchart LR
    subgraph EX["Existing - Stage 1"]
        RB["Recovery bundle zip"] --> PL["sit-kg-pipeline v0.1.0"]
        PL --> NO[("02_normalized: entities, relationships, source_observations")]
        PL --> MF["03_reports/run_manifest.json"]
    end

    subgraph PLN["Planned - MVP, all local"]
        LD["infonet_loader CLI (only writer)"]
        NEO[("Neo4j")]
        API["FastAPI read-only API /api/v1"]
        UI["React + Vite SPA with Cytoscape.js"]
        SC["project_notes.json sidecar"]
    end

    NO -->|"read JSONL, cross-check CSV"| LD
    MF -->|"counts, hashes, version"| LD
    LD -->|"one write transaction"| NEO
    API -->|"read-only sessions"| NEO
    LD -.->|"read for preflight / reconciliation only"| NEO
    SC --> API
    SC --> LD
    UI -->|"HTTP GET"| API
    U(("Browser user")) --> UI
    DS(("Data steward")) --> LD
```

### 2.4 Architecture requirements

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-ARCH-01 | The MVP consists of exactly these runtime parts: Neo4j, the FastAPI API, the React SPA (served by Vite in development), plus the offline loader CLI. No second database, cache, queue, search engine, or auth service. | Proposed | C-03, FR-029, FR-044, FR-045 |
| TR-ARCH-02 | Data flows from pipeline files through the loader into Neo4j, then through the read-only API to the browser. The browser accesses Neo4j only through the API. The API is the only database reader for the frontend/application-serving path; the loader is the only application writer and may read Neo4j for duplicate checks, reconciliation, and fingerprint verification. | Proposed | FR-029, FR-033, DR-06 |
| TR-ARCH-03 | Backend is one Python project containing three packages (`infonet_common`, `infonet_loader`, `infonet_api`) so one virtual environment serves setup (NFR-009). `infonet_api` must not import `infonet_loader`. | Proposed | NFR-009, NFR-011, FR-033 |
| TR-ARCH-04 | API and frontend dev servers bind to `127.0.0.1` by default. LAN/public exposure is out of scope. | Proposed | PRD §9.3, OQ-04 |
| TR-ARCH-05 | Entity types are described by a catalogue (labels, fields, required fields, display mapping) rather than scattered conditionals, so a new entity type or department is an additive change (Section 4.12). | Proposed | NFR-014, G-05 |
| TR-ARCH-06 | Not implemented in the MVP: authentication, admin editing, NLP extraction, chatbot/RAG, recommendations, multilingual content, other departments, live scraping, production deployment, Docker packaging of INFONET. | Proposed | FR-040–FR-047 |

### 2.5 Repository layout (Proposed)

```text
infonet/
├─ sit-kg-pipeline/            # Existing Stage 1 — copied in unchanged (location: TO-05)
├─ backend/
│  ├─ pyproject.toml
│  ├─ content/project_notes.json
│  ├─ src/infonet_common/      # catalogue, status taxonomy, settings
│  ├─ src/infonet_loader/      # validate, load, report
│  ├─ src/infonet_api/         # app, routers, queries, errors, schemas
│  └─ tests/                   # unit/, integration/, fixtures/
├─ frontend/
│  ├─ package.json, vite.config.ts, tailwind config
│  └─ src/                     # api/, components/, pages/, graph/, strings/, hooks/, types/
├─ docs/                       # 01-PRD.md, 02-TRD.md
├─ reports/                    # generated load reports and test records (not hand-edited)
├─ .env.example                # placeholders only
└─ .gitignore                  # includes .env
```

### 2.6 Technology choices

| Layer | Fixed by the brief | Supporting choices (Proposed; versions Open, TO-03) |
|---|---|---|
| Frontend | React + Vite + TypeScript + Tailwind CSS | `react-router-dom` for routing; Vitest + React Testing Library for tests; no global state library, no UI component framework. |
| Graph visualization | Cytoscape.js | Built-in layouts only (no extension packages). |
| Backend | Python + FastAPI | Uvicorn (server), Pydantic (bundled with FastAPI) for response models, `pytest` + FastAPI `TestClient` for tests. |
| Graph database | Neo4j | Official `neo4j` Python driver. Cypher limited to `MATCH`, `MERGE`, `UNWIND`, `WITH`, `SET`, `DETACH DELETE`, and `CREATE ... IF NOT EXISTS` DDL, to stay portable across versions (TO-01). |
| Data source | Stage-1 normalized output | Loader reads JSONL (typed, null-preserving) and uses CSV only as an independent cross-check. |
| Environment | Local; no paid hosting | `.env` file for configuration. |

---

## 3. End-to-End Data Flow

### 3.1 Flow diagram

```mermaid
sequenceDiagram
    autonumber
    actor DS as Data steward
    participant PL as Pipeline (Existing)
    participant LD as Loader (Planned)
    participant DB as Neo4j (Planned)
    participant API as FastAPI (Planned)
    participant UI as React UI (Planned)
    DS->>PL: run pipeline on recovery bundle
    PL-->>DS: 02_normalized files and run_manifest.json
    DS->>LD: validate (dry run)
    LD-->>DS: checks, reconciliation, warnings (no DB writes)
    DS->>LD: load
    LD->>DB: ensure constraints and indexes
    LD->>DB: begin write transaction
    LD->>DB: upsert nodes, observations, relationships, prune stale
    LD->>DB: read back counts and fingerprint inside transaction
    alt reconciliation passes
        LD->>DB: commit
        LD-->>DS: load report (counts, warnings)
    else any check fails
        LD->>DB: rollback
        LD-->>DS: error report, previous graph intact
    end
    UI->>API: GET /api/v1/...
    API->>DB: read-only query
    DB-->>API: rows
    API-->>UI: JSON with status and provenance
```

### 3.2 Flow steps

| Step | From → To | Content | Failure behavior |
|---|---|---|---|
| DF-01 | Recovery bundle → pipeline (**Existing**) | Raw derived CSV/JSONL and one HTML snapshot. | Pipeline raises `HashIntegrityError` and writes no output if the snapshot hash mismatches [Reported]. |
| DF-02 | Pipeline → `out/` (**Existing**) | `02_normalized/{entities,relationships,source_observations}` as `.jsonl` + `.csv`; `03_reports/{validation_report.md,run_manifest.json}`. | Out of MVP scope; re-run the pipeline. |
| DF-03 | `out/` → loader | JSONL files + manifest + CSV cross-check. | Any fatal validation check stops the loader before any database write (Section 5.3). |
| DF-04 | Loader → Neo4j | Idempotent upsert keyed on pipeline IDs, in one write transaction, with in-transaction reconciliation. | Mismatch or driver error → rollback; previous graph unchanged (Section 5.7). |
| DF-05 | Loader → report | Counts, checks, warnings, preserved-uncertainty summary, fingerprint. | Report-write failure after commit → distinct exit code; load is not undone. |
| DF-06 | Neo4j → API | Parameterized read-only Cypher through read-access sessions. | Database down → `503 DATABASE_UNAVAILABLE`; empty database → `503 DATA_NOT_LOADED`. |
| DF-07 | API → UI | JSON in a consistent shape with raw and display status fields, provenance, related groups. | UI shows explicit error, empty, or loading state (FR-036). |
| DF-08 | Refresh | Re-run pipeline → loader `validate` → loader `load`. Never edit the graph by hand. | DR-06; changes to HOD/conflict status follow DQ-06 (Phase 2). |

### 3.3 Lineage

`SIT CSE page (HTML snapshot, SHA-256 3607b50f…7234a9) → recovery bundle → Stage-1 pipeline v0.1.0 → 02_normalized → [Planned] loader → [Planned] Neo4j → [Planned] API → [Planned] UI`. The caveats in Section 8.6 apply at every step downstream of the bundle.

---
## 4. Neo4j Data Model

### 4.1 Model overview

```mermaid
flowchart TD
    subgraph ENT["Graph entities - label :Entity plus a type label"]
        P["Person x59 (47 faculty, 12 support)"]
        D["Department x1"]
        L["Laboratory x14"]
        G["Program x7 (two share conflict_group PROG-CONFLICT-001)"]
    end
    P -->|"AFFILIATED_WITH (inferred) x59"| D
    D -->|"HAS_LABORATORY (inferred) x14"| L
    D -->|"OFFERS_PROGRAM (inferred) x7"| G

    subgraph OBS["Source observations - label :SourceObservation, NO edges"]
        H["HodClaim x1 (unverified)"]
        C["ProgramConflict x1 (unresolved)"]
    end

    subgraph META["Run metadata - no edges"]
        R["PipelineRun x1 (singleton)"]
    end
```

The counts in the diagram are the current expected values (Section 1.6); they are not constraints in code.

### 4.2 Node labels

| Neo4j labels | Pipeline source | ID prefix [Verified] | Role |
|---|---|---|---|
| `:Entity:Department` | `entities/departments` | `DEPT-` | Hub entity. |
| `:Entity:Person` | `entities/people` | `DERIVED-PERSON-` | Faculty and support staff (distinguished by `person_category`). |
| `:Entity:Laboratory` | `entities/laboratories` | `DERIVED-LAB-` | Name-only entities. |
| `:Entity:Program` | `entities/programs` | `DERIVED-PROG-` | Program records, including both evening-program records. |
| `:SourceObservation:HodClaim` | `source_observations/hod_claims` | `DERIVED-HOD-CLAIM-` | Unverified source claim; never an edge. |
| `:SourceObservation:ProgramConflict` | `source_observations/program_conflicts` | `PROG-CONFLICT-` | Preserved conflict record. |
| `:PipelineRun` | `03_reports/run_manifest.json` (+ loader output) | `PIPELINE-RUN-CURRENT` (loader-defined, singleton) | Provenance of the loaded data (FR-035, DR-07). |

Code must not parse IDs to determine type. Type comes from labels.

### 4.3 Node properties

Property names equal the pipeline field names (snake_case). "Req" means the key must be present and non-null in that record type's actual input schema (loader check V05). Optional properties are stored only when non-null (TD-05). Status is not a universal required field: Department has no status fields and receives the display-only `not_recorded` mapping at the API/UI layer.

**Department**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id` | string | Yes | Pipeline ID, preserved. |
| `name` | string | Yes | |
| `description` | string | Yes | Shown verbatim as source text (FR-003, DQ-08). |
| `source_url` | string | Yes | Page-level source (EN-05). |
| `content_hash` | string | Yes | Snapshot SHA-256. |

No status properties exist in the pipeline output for Department (EN-01); none are added.

**Person**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id`, `name` | string | Yes | |
| `role_title` | string | Yes | Verbatim. Never normalized (FR-008). |
| `person_category` | string | Yes | Professor / Associate Professor / Assistant Professor / Support Staff in the current data. |
| `directory_category` | string | Yes | Plural directory heading (e.g., "Assistant Professors"). |
| `resume_url` | string | **No** | Absent for 12 support staff. Stored exactly as recorded (DR-09). |
| `department_id` | string | Yes | Kept for fidelity; the relationship is authoritative for the graph. |
| `department_link_status`, `extraction_status` | string | Yes | Raw status values (Section 4.7). |
| `source_url`, `source_section`, `source_evidence`, `content_hash` | string | Yes | `source_section` is `faculty` for all 59 [Verified]. |

**Laboratory**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id`, `name` | string | Yes | |
| `department_id` | string | Yes | |
| `department_link_status`, `extraction_status` | string | Yes | |
| `extraction_method`, `source_section` | string | Yes | e.g., `explicit_laboratory_names_sentence_split`, "Infrastructure & Facilities". |
| `source_url`, `content_hash` | string | Yes | No `source_evidence` field exists for laboratories; do not synthesize evidence text. `source_url` is the page-level source URL, not a record-specific URL. |

**Program**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id`, `name`, `level` | string | Yes | `level` ∈ UG / PG / Research in the current data. |
| `intake` | string | **No** | Raw string (e.g., `"06"`). |
| `intake_count` | integer | **No** | Absent when `intake` is blank. |
| `duration` | string | **No** | Absent for the Ph.D. record. |
| `conflict_group` | string | **No** | Present on exactly the two evening-program records. |
| `department_id`, `department_link_status`, `extraction_status` | string | Yes | |
| `extraction_method`, `source_section`, `source_evidence`, `source_url`, `content_hash` | string | Yes | |

**HodClaim**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id`, `claim_type`, `claim_status` | string | Yes | `claim_status` = `source_claim_needs_independent_verification`. |
| `claim_promoted_to_relationship` | boolean | Yes | Must be `false` (V11). |
| `person_name`, `role_title` | string | Yes | Claimed name and role text. |
| `department_id`, `source_section`, `source_evidence`, `source_url`, `content_hash` | string | Yes | |

**ProgramConflict**

| Property | Type | Req | Notes |
|---|---|---|---|
| `id`, `program_name`, `resolution_status` | string | Yes | `resolution_status` = `unresolved_preserved_both`. |
| `conflicting_entity_ids` | list of string | Yes | The two Program IDs. |
| `conflicting_fields_json` | string | Yes | **Loader-serialized JSON** of the source `conflicting_fields` map (Neo4j properties cannot hold nested maps). Informational only (EN-02). |

**PipelineRun** (loader-defined; the only loader-added data)

| Property | Type | Notes |
|---|---|---|
| `id` | string | Constant `PIPELINE-RUN-CURRENT`. |
| `pipeline_version`, `run_at_utc`, `input_zip_name`, `input_zip_sha256`, `verified_snapshot_sha256` | string | Copied from `run_manifest.json`. |
| `source_page_url` | string | Taken from the Department record's `source_url` (EN-07). |
| `manifest_counts_json` | string | Manifest `counts` serialized as JSON. |
| `validation_errors`, `validation_warnings` | integer | From the manifest. |
| `fingerprint` | string | Deterministic graph fingerprint (Section 5.6). Stable across idempotent reloads. |
| `loader_version`, `neo4j_version` | string | Recorded for NFR-016. |
| `last_loaded_at` | string | UTC timestamp. The only property expected to change on an idempotent reload. |

### 4.4 Relationship types

| Type | Direction | Pipeline file | ID pattern [Verified] | Properties stored | Current count |
|---|---|---|---|---|---|
| `AFFILIATED_WITH` | `(:Person)→(:Department)` | `person_affiliated_with_department` | `REL-PERSON-DEPT-<person id>` | `id`, `relationship_type`, `confidence_status`, `source_url` | 59 |
| `HAS_LABORATORY` | `(:Department)→(:Laboratory)` | `department_has_laboratory` | `REL-DEPT-LAB-<lab id>` | same | 14 |
| `OFFERS_PROGRAM` | `(:Department)→(:Program)` | `department_offers_program` | `REL-DEPT-PROG-<program id>` | same | 7 |

Endpoint IDs (`person_id`, `laboratory_id`, `program_id`, `department_id`) locate the endpoints and are not stored on the relationship. `relationship_type` is stored as a property for fidelity and must equal the Neo4j type (V10).

**There is no `HOD_OF` (or any HOD-type) relationship, no faculty–laboratory, faculty–subject, or faculty–program relationship, and no relationship from or to a source observation or `PipelineRun`.** The relationship-type whitelist in `infonet_common` contains exactly the three types above.

### 4.5 Stable IDs and constraints

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-DATA-01 | The pipeline `id` is stored as `id` on every node and relationship and is never regenerated. | Proposed | DR-04 |
| TR-DATA-02 | Every entity node carries `:Entity` plus exactly one type label; observation nodes carry `:SourceObservation` plus one subtype label. Only `:Entity` nodes and the three whitelisted relationship types may appear in graph responses. | Proposed | FR-017, FR-031, DQ-03 |
| TR-DATA-03 | Uniqueness constraints are created where supported by the selected Neo4j baseline; loader checks V07/V09 and database read-back duplicate checks remain mandatory regardless. Existence constraints are **not** relied on (edition-dependent); required-field checks live in the loader. | Proposed | FR-028, NFR-007 |
| TR-DATA-04 | Null source values are stored as absent properties; the API returns them as explicit `null` and lists them in `missing_fields`. Nothing is defaulted, estimated, or filled. | Proposed | FR-014, FR-012, UX-07 |
| TR-DATA-05 | Provenance and status are stored as properties on the entity/relationship (`source_url`, `content_hash`, status fields). Provenance is **not** modeled as edges to a snapshot node, so the graph stays at the loaded 81 nodes and 80 edges. | Proposed | DR-02, FR-017, NFR-017 |
| TR-DATA-06 | The loader adds no property to entity, observation, or relationship records beyond `conflicting_fields_json`. All other loader-authored data lives on `PipelineRun`. | Proposed | DR-01, NFR-012 |

Constraint and index strategy (Neo4j version remains Open under TO-01). Select a supported Neo4j release before implementation and validate syntax against that release's official documentation. Use the following node-uniqueness constraints where supported; loader-side duplicate-ID checks and post-write read-back checks are mandatory even when a constraint is unavailable. Relationship-property uniqueness constraints are optional optimizations only and must be omitted on unsupported versions. No version or DDL is claimed as tested.

```cypher
CREATE CONSTRAINT entity_id          IF NOT EXISTS FOR (n:Entity)            REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT observation_id     IF NOT EXISTS FOR (n:SourceObservation) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT pipeline_run_id    IF NOT EXISTS FOR (n:PipelineRun)       REQUIRE n.id IS UNIQUE;
// Optional only: relationship-property uniqueness syntax/support varies by Neo4j version/edition.
// Add equivalent constraints only after confirming support in the selected version.
// Loader-side duplicate checks and database read-back reconciliation are always required.
```

### 4.6 Indexes

The dataset is tiny, so indexes are for tidiness, not performance. Constraints already create lookup indexes on `id`.

| Index | Purpose | Priority |
|---|---|---|
| `Person(name)`, `Laboratory(name)`, `Program(name)` (range) | Ordered listing and name lookups. | Could |
| `Person(person_category)`, `Program(level)` (range) | Filter queries. | Could |

Substring search uses `toLower(name) CONTAINS` without a text index; revisit only if NFR-001 measurements fail.

### 4.7 Status and provenance fields

Raw values are stored unchanged. The API maps each raw value to a **display code** through a single table in `infonet_common` (TD-07). The UI owns the human-readable labels (Section 8.9).

| Raw field → raw value | Display code | Applies to (current data) |
|---|---|---|
| `extraction_status` = `derived_from_saved_snapshot_needs_review` | `source_stated_needs_review` | 59 Person, 14 Laboratory, 7 Program |
| `department_link_status` = `inferred_from_cse_department_page_needs_review` (on entities) | `inferred_link` | 59 Person, 14 Laboratory, 7 Program |
| `confidence_status` = `inferred_from_cse_department_page_needs_review` (on relationships) | `inferred_link` | all 80 relationships |
| `claim_status` = `source_claim_needs_independent_verification` | `unverified_claim` | 1 HodClaim |
| `resolution_status` = `unresolved_preserved_both`, or non-null `conflict_group` | `conflicting` | 1 ProgramConflict, 2 Program |
| Field absent/null | `missing` (per field, via `missing_fields`) | Ph.D. intake/duration; 12 resume URLs |
| No status field exists on the record type | `not_recorded` | 1 Department (EN-01; TO-06) |
| Any raw value not in this table | `unmapped` (raw value shown as-is; loader warns) | none in current data |

No record may be assigned a "verified" display code (PRD §12.2).

### 4.8 How source observations are represented

| Observation | Representation | Association lookup (read time, no stored edge) |
|---|---|---|
| HOD claim | One `:SourceObservation:HodClaim` node. `claim_promoted_to_relationship` = `false`. | A Person is associated with a claim when `claim.person_name = person.name` **and** `claim.role_title = person.role_title` (exact match). The claim is also shown on the Department detail via `claim.department_id`. TD-09, EN-06. |
| Program conflict | One `:SourceObservation:ProgramConflict` node. Both Program nodes are retained, unmodified, with `conflict_group = <conflict id>`. | Members are the Program nodes whose `conflict_group = conflict.id`. The level/duration pairing is read from the members, not from `conflicting_fields_json` (EN-02). |

Representing observations as separate labeled nodes without edges keeps them out of every graph query by construction (TR-DATA-02).

### 4.9 Project-notes sidecar (Proposed, TD-10)

`backend/content/project_notes.json` is a small, reviewed, version-controlled file. It carries caveats that the normalized data cannot express (EN-08, OQ-03). It is **not** pipeline data and the UI labels it "Project note".

| Field | Meaning |
|---|---|
| `id` | `PN-nn`. |
| `kind` | `provenance_gap`, `program_provenance`, `summary_vs_table`, `inferred_links`. |
| `applies_to` | Selector: entity type, optionally a name match (e.g., `{type: Program, name: "Ph.D. in Computer Science and Engineering"}`), or `observation_type`. Never keyed by a hard-coded pipeline ID. |
| `text` | English note text. |
| `quotes` | Exact source phrases the note relies on (e.g., `"present intake of 240"`, `"three autonomous programs"`). A test asserts each occurs in the loaded Department `description`. |
| `source_refs` | Pointers: PRD section, `validation_report.md` caveat, `raw/*.jsonl` file name. |

Initial notes: PN-01 (faculty/HOD provenance gap: 0-byte raw files; applies to Person and HodClaim), PN-02 (Ph.D. record derived from the saved snapshot, absent from raw `programs.jsonl`), PN-03 (department description vs program table, OQ-03), PN-04 (all relationships inferred from page context). If a selector matches nothing at load time, the loader warns (V17) and does not fail.

### 4.10 Extension procedure (NFR-014)

To add an entity type or another department later: (1) add the type to the `infonet_common` catalogue (labels, field allow-list, required fields, display fields); (2) add the pipeline file mapping to the loader; (3) add a list endpoint that reuses the generic query helpers (detail already works through `/entities/{id}`); (4) add the type's graph style, strings, and list route in the frontend. No existing feature needs rewriting. Multiple departments additionally need a `department_id` filter on list/summary endpoints (not built; TD-23).

---

## 5. Import and Refresh Design

### 5.1 Inputs

All paths are relative to the pipeline output root (`INFONET_PIPELINE_OUT`, default `../sit-kg-pipeline/out`).

| Input | Path | Use |
|---|---|---|
| Entities (JSONL) | `02_normalized/entities/{departments,people,laboratories,programs}.jsonl` | Primary load source. |
| Relationships (JSONL) | `02_normalized/relationships/{person_affiliated_with_department,department_has_laboratory,department_offers_program}.jsonl` | Primary load source. |
| Source observations (JSONL) | `02_normalized/source_observations/{hod_claims,program_conflicts}.jsonl` | Primary load source. HOD remains an unverified observation, never a relationship. |
| Same files as CSV | same names, `.csv` (UTF-8 with BOM) | Independent cross-check only (V14). |
| Manifest | `03_reports/run_manifest.json` | Counts, hashes, version, run time. |
| Validation report | `03_reports/validation_report.md` | Presence check and report cross-reference; **not parsed** for data. |
| Project notes | `backend/content/project_notes.json` | Sidecar (Section 4.9). |

`01_raw_immutable/` and `00_input_copy/` are never opened by the loader (DR-05). A test checksums the input tree before and after a load (T-LOAD-11).

### 5.2 Loader interface (Proposed; names not yet implemented or verified)

| Command (placeholder) | Behavior |
|---|---|
| `infonet-load validate` | Runs checks V01–V17 only; no database access; exit non-zero on any fatal check. |
| `infonet-load load` | Runs `validate`, then loads. Options: `--input <path>`, `--report-dir <path>`, `--no-prune`, `--dry-run` (alias of `validate`). |
| `infonet-load report` | Prints the last stored `PipelineRun` summary and live counts (read-only). |

Exit codes: `0` success; `1` validation failed (nothing written); `2` database/load failed (rolled back); `3` loaded but report file not written.

### 5.3 Validation checks

Fatal checks stop the run before any database write. Warnings are reported and never hidden.

| ID | Check | Severity | Implements |
|---|---|---|---|
| V01 | Manifest exists, parses, and has all required keys (`counts`, `pipeline_version`, `run_at_utc`, `input_zip_sha256`, `verified_snapshot_sha256`). | Fatal | DQ-05 |
| V02 | Manifest `validation_errors` = 0 (fatal if > 0); `validation_warnings` > 0 is a warning. | Fatal / Warn | DQ-05 |
| V03 | Every input file exists, is UTF-8, and each JSONL line parses as one object. | Fatal | DQ-05 |
| V04 | Record count per file equals the manifest count (`departments`, `people`, `laboratories`, `programs`, `hod_claims`, `program_conflicts`, the three `relationship_*` counts); faculty and support-staff counts derived from `person_category` equal manifest `faculty` and `support_staff`. | Fatal | FR-028, NFR-007, DQ-05 |
| V05 | Required fields are present and non-null according to each type's actual schema in Section 4.3. Status fields are required only for types whose input schema defines them; Department is explicitly exempt because its source record has no `extraction_status` or `department_link_status`. No fields are fabricated to satisfy validation. | Fatal | DQ-05 |
| V06 | No field outside the per-type allow-list (fail-closed; protects against extra personal data). | Fatal | NFR-012, DR-08 |
| V07 | `id` unique within each file and across all entity files; relationship IDs unique. Repeat duplicate-ID checks during database read-back; database constraints are supplementary where supported. | Fatal | FR-028 |
| V08 | For status fields present in a record, known values map to display codes; an unknown value is allowed but warned and shown as `unmapped`. Absence is fatal only when that status field is required by the record type's actual input schema under V05. For Department, the API/UI maps absent status to display-only `not_recorded`. | Warn | NFR-008 |
| V09 | Referential integrity: every relationship endpoint exists; every entity `department_id` exists; each Person/Laboratory/Program has exactly one relationship to its department and the IDs agree. | Fatal | FR-028 |
| V10 | `relationship_type` ∈ whitelist (`AFFILIATED_WITH`, `HAS_LABORATORY`, `OFFERS_PROGRAM`) and matches its file. No other type is ever created. | Fatal | FR-017, FR-031, DQ-03 |
| V11 | Each HodClaim has `claim_promoted_to_relationship` = `false`. | Fatal | FR-031 |
| V12 | Conflict integrity: every `conflicting_entity_id` is a Program; each such Program has `conflict_group` = the conflict `id`; every non-null `conflict_group` has a conflict record. | Fatal | DQ-02, FR-015 |
| V13 | Every `content_hash` equals the manifest `verified_snapshot_sha256`. | Fatal | DR-07 |
| V14 | CSV cross-check: row counts equal; scalar columns equal after normalizing BOM, `""`↔null, and number formatting; list/map columns compared after JSON parsing when parseable, otherwise reported as "not cross-checked". | Fatal (scalars) | NFR-007 |
| V15 | All `source_url` values equal the Department `source_url`. | Warn | EN-05 |
| V16 | Each HodClaim matches exactly one Person by exact `person_name`/`role_title`; any Person whose `role_title` contains "HOD" must match a claim. | Warn | FR-008, FR-031 |
| V17 | Project-notes file parses; each `applies_to` selector resolves; each `quotes` entry occurs in the Department `description`. | Warn | DQ-08 |
| V18 | (load only) Neo4j reachable; server version recorded. | Fatal | NFR-016 |

Dataset-shape note (TD-23): if the manifest reports a department count other than 1, the loader warns; the MVP UI shows the first department and the API reports `department_count`.

### 5.4 Count reconciliation against the manifest

| Manifest key | Input rule (V04) | Database rule (in transaction, step L11) |
|---|---|---|
| `departments` | lines in `departments.jsonl` | count `:Department` |
| `people` | lines in `people.jsonl` | count `:Person` |
| `faculty` / `support_staff` | `person_category` ≠ / = `Support Staff` | same, over loaded Person nodes |
| `laboratories` | lines in `laboratories.jsonl` | count `:Laboratory` |
| `programs` | lines in `programs.jsonl` (both evening records counted) | count `:Program` |
| `hod_claims` | lines in `hod_claims.jsonl` | count `:HodClaim` |
| `program_conflicts` | lines in `program_conflicts.jsonl` | count `:ProgramConflict` |
| `relationship_person_affiliated_with_department` | lines in file | count `AFFILIATED_WITH` |
| `relationship_department_has_laboratory` | lines in file | count `HAS_LABORATORY` |
| `relationship_department_offers_program` | lines in file | count `OFFERS_PROGRAM` |

Additionally in the database: zero duplicate `id`s, zero relationship types outside the whitelist, zero `:Entity` nodes without exactly one relationship to a Department, and `fingerprint(database) = fingerprint(input)` (Section 5.6).

### 5.5.1 Loader ownership boundary and safe pruning

The loader owns only nodes it creates with the `:InfonetManaged` label and the three whitelisted relationship types between two `:InfonetManaged` endpoints. It must not use `DETACH DELETE`: deleting a managed node must never implicitly delete an unowned relationship. This marker is a Neo4j label, not a property added to a source record. All entity and source-observation nodes loaded by INFONET carry the marker; the loader-owned `PipelineRun` singleton carries it too. API graph responses continue to expose only `:Entity` nodes and the three approved relationship types, so the marker does not change the user-facing graph counts.

Before writing, the loader must detect ID collisions with existing nodes or relationships outside that managed scope and abort without modifying the database. Pruning must be type- and ownership-scoped; no global `DETACH DELETE` or deletion based solely on a matching ID is permitted. Before pruning, verify that every relationship incident to a managed node is one of the three approved relationship types and connects two managed nodes; if not, abort rather than risking deletion of an unrelated relationship. Delete stale approved relationships first, then delete stale managed nodes only after confirming they have no remaining relationships. Preflight validation and ownership checks happen before mutation. Upserts, scoped pruning, `PipelineRun` update, and in-transaction reconciliation occur in one write transaction; any failure rolls back the entire refresh. Schema DDL may run separately and idempotently, but must not mutate graph records. The project should use a dedicated Neo4j database for INFONET where the selected edition supports it; if a shared database is used, these ownership and collision safeguards are mandatory.

### 5.5 Load algorithm

| Step | Action |
|---|---|
| L1 | Resolve configuration from environment. |
| L2 | Run V01–V17. Any fatal → stop, write error report, exit `1`. |
| L3 | Connect (V18); record Neo4j version. |
| L4 | Ensure constraints and indexes with `IF NOT EXISTS` (schema operations run in their own transactions; idempotent). |
| L5 | Open **one explicit write transaction**. |
| L6 | Upsert entity nodes per type with `UNWIND` + `MERGE (n:InfonetManaged:Entity:<Type> {id: row.id}) SET n = row.props` (property **replace**, so a removed field cannot linger). Before adoption, fail if an existing node with a colliding ID is not marked `:InfonetManaged`; never take ownership of an unrelated node. |
| L7 | Upsert observation nodes with `:InfonetManaged:SourceObservation` and the subtype label. Fail on a colliding unmanaged ID. |
| L8 | Match endpoints only among `:InfonetManaged` nodes; `MERGE` each whitelisted relationship on its `id`; set its properties. Existing relationship-ID collisions outside the managed endpoint scope fail validation rather than being adopted. |
| L9 | Unless `--no-prune`, first verify that all relationships incident to managed nodes are approved types between two managed endpoints; otherwise abort. Delete stale relationships only from the three whitelisted types and only when both endpoints are `:InfonetManaged`. Then delete stale managed nodes only when they have no remaining relationships. Never use `DETACH DELETE`, never delete nodes/relationships lacking the managed marker, and never prune unrelated labels/types. `--no-prune` disables stale-data deletion. |
| L10 | Upsert the loader-owned `:InfonetManaged:PipelineRun` singleton (manifest fields, loader/Neo4j versions, fingerprint, `last_loaded_at`); fail if the singleton ID collides with an unmanaged node. |
| L11 | Read back counts, duplicate checks, relationship whitelist check, endpoint check, managed-scope checks, and the database fingerprint **inside the same transaction**. Any mismatch → raise → rollback. All validation and preflight collision checks complete before mutations; any transaction failure rolls back the refresh. |
| L12 | Commit. |
| L13 | Write the load report to `reports/loads/` (JSON and Markdown). |

### 5.6 Idempotency and duplicate prevention

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-LOAD-01 | Every write is keyed on the pipeline `id` through `MERGE`. Database uniqueness constraints are used where supported, but loader duplicate-ID checks, unmanaged-ID collision checks, and database read-back reconciliation are mandatory and do not depend on constraint availability. | Proposed | FR-028, SM-01 |
| TR-LOAD-02 | Re-running the loader on unchanged input yields zero created nodes, zero created relationships, unchanged counts, and an identical `fingerprint`. Only `last_loaded_at` changes. (Do not use "properties set" counters as the idempotency signal — `SET n = map` may report writes for unchanged values.) | Proposed | FR-028, US-12 |
| TR-LOAD-03 | The fingerprint is the SHA-256 of a canonical serialization (sorted by label then `id`, keys sorted, null fields omitted, relationship endpoints included) computed once from the input's storable projection and once from the database read-back. Equality proves that what was stored is what was read. | Proposed | NFR-007 |
| TR-LOAD-04 | The loader makes no value changes: no trimming, case-folding, deduplication, merging, or defaulting. The only transformations are null → absent and `conflicting_fields` → `conflicting_fields_json`. | Proposed | DR-01, DQ-02, 12.1 |
| TR-LOAD-05 | Unknown fields fail the load (V06); unknown status values load but warn and display as `unmapped` (V08). Uncertainty is never dropped. | Proposed | NFR-008, NFR-012 |
| TR-LOAD-06 | The loader reads input read-only and never writes under `out/`. | Proposed | DR-05 |
| TR-LOAD-07 | Refresh = re-run the pipeline, then `validate`, then `load`. There is no edit path into the graph. | Proposed | DR-06 |

### 5.7 Transaction and failure behavior

| Failure point | Outcome | Exit |
|---|---|---|
| Validation fatal (V01–V17) | No database connection used for writes; error report lists every failed check (collect all, don't stop at the first). | `1` |
| Neo4j unreachable or auth failure (L3) | Nothing written; message names the URI host and the error class, never the password. | `2` |
| Schema DDL failure (L4) | Stop; data transaction never starts. DDL is idempotent, so a retry is safe. | `2` |
| Driver/Cypher error during L6–L10 | Transaction rolls back; previous graph unchanged. | `2` |
| Reconciliation mismatch (L11) | Raise → rollback; report shows expected vs actual per metric. | `2` |
| Process killed mid-transaction | Neo4j discards the uncommitted transaction; previous graph unchanged. | — |
| Report write fails after commit (L13) | Load stands; message says the report was not written. | `3` |

### 5.8 Load report

Printed to stdout and saved as JSON and Markdown. It contains: run timestamp, loader/Neo4j/pipeline versions, input root, manifest values, a per-type table (manifest | input | database | created | pruned), the pass/fail table for V01–V18 and the in-transaction checks, all warnings, fingerprint, and a **preserved-uncertainty summary** (HOD claims, conflicts, evening-program records, Ph.D. missing fields, null resume URLs, relationships by display status).

Illustrative report excerpt (expected shape and expected current values — **not the output of an executed run**):

```text
INFONET LOAD REPORT  (illustrative)
pipeline 0.1.0  snapshot 3607b50f…7234a9
type                  manifest  input  database  created  pruned
Department                   1      1         1
Person                      59     59        59
  faculty / support      47 / 12   47 / 12   47 / 12
Laboratory                  14     14        14
Program                      7      7         7
HodClaim                     1      1         1
ProgramConflict              1      1         1
AFFILIATED_WITH             59     59        59
HAS_LABORATORY              14     14        14
OFFERS_PROGRAM               7      7         7
illustrative successful-run output only; never use as evidence of an executed run
preserved uncertainty: hod_claims=1 (unverified, no edge)  conflicts=1 (unresolved)
  evening-program records=2  programs missing intake/duration=1  persons without resume_url=12
  relationships by status: inferred_link=80
warnings: (list)
```

### 5.9 Loader never does

Hand-edit source records; dedupe or merge the two evening-program records; promote the HOD claim; infer faculty–laboratory, faculty–subject, or any other absent relationship; download or check resume URLs; make network requests; write under `out/`.

---
## 6. API Design

### 6.1 Conventions

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-API-01 | Base path `/api/v1`. JSON responses, UTF-8. Only `GET` (and automatic `HEAD`/`OPTIONS`) routes exist. | Proposed | FR-029, FR-033 |
| TR-API-02 | Three response shapes are used everywhere: **list** (`items`, `total`, `limit`, `offset`, optional `facets`), **detail** (`entity`, `status`, `provenance`, `related`, `observations`, `notes`), and **error** (Section 6.5). Field names are snake_case and, where a pipeline field exists, identical to it. | Proposed | FR-029 |
| TR-API-03 | Every entity and relationship in any response carries its stored raw status field(s) and a display code (Section 4.7), plus `source_url`. | Proposed | FR-030, FR-024, NFR-017 |
| TR-API-04 | Absent source values are returned as explicit `null`, and each entity lists them in `missing_fields`. The API never substitutes defaults or placeholder text; wording like "Not stated in source" is a UI string. | Proposed | FR-014, UX-07 |
| TR-API-05 | Every error uses the envelope in Section 6.5 with a stable `code`. | Proposed | FR-029, FR-036 |
| TR-API-06 | Read-only is enforced in layers (Section 6.6). | Proposed | FR-033, NFR-011 |
| TR-API-07 | All Cypher is parameterized (no string-built queries), runs in read-access sessions via `execute_read`, with a per-query timeout (default 5 s; TO-03). | Proposed | NFR-011 |
| TR-API-08 | Name search: lowercase the query, split on non-alphanumeric characters, require **every** token to be a substring of the lowercased name (TD-08). Results whose name contains the whole trimmed query contiguously rank first; ties sort by name. Titles ("Dr.", "Mrs.") therefore never block a match. | Proposed | FR-005, FR-011, R-11, SM-04 |
| TR-API-09 | Graph queries select only `:Entity` nodes and only relationship types in the whitelist, and the response reports the relationship types actually returned in `meta`. | Proposed | FR-017, FR-031, DQ-03 |
| TR-API-10 | `resume_url` is returned exactly as stored. The API makes no outbound request and adds no reachability field. | Proposed | FR-007, DR-09 |
| TR-API-11 | One request log line per request (method, path, status, duration); database errors are logged with class and a sanitized message. | Proposed | NFR-015 |

### 6.2 Shared objects

| Object | Fields |
|---|---|
| **Badge** | `code` (display code, Section 4.7), `source_field` (e.g., `extraction_status`), `raw_value` (stored value or `null`). |
| **EntitySummary** | `id`, `type` (`Department`/`Person`/`Laboratory`/`Program`), `name`, `attributes` (type-specific key fields), `missing_fields` (list of field names), `badges` (list of Badge), `department` (`{id, name}` or `null`). |
| **EntityRef** | `id`, `type`, `name`, `badges` — used inside related lists and graph nodes. |
| **RelatedGroup** | `relationship_type`, `direction` (`out`/`in` relative to the detail entity), `count`, `items` (list of `{entity: EntityRef, relationship: {id, confidence_status, status_code, source_url}}`). Full lists are returned (the largest is 59); pagination of related lists is not needed for the MVP. |
| **Provenance** | `source_url`, `source_url_scope` (`page` when it equals the loaded page URL, else `record`), `source_section`, `extraction_method`, `extraction_status`, `source_evidence`, `evidence_note` (`no_evidence_text_stored` or `null`), `content_hash`, `pipeline_id` (= `id`). Fields the record type lacks are `null`. |
| **Observation** | `observation_type` (`hod_claim`/`program_conflict`), `id`, `status_code`, `raw_status`, plus type-specific fields (Section 6.4). |
| **ProjectNote** | `id`, `kind`, `text`, `origin` (always `project_note`), `source_refs`. |

### 6.3 Endpoint list

| ID | Method | Path | Purpose | Parameters | Serves (PRD) |
|---|---|---|---|---|---|
| E-01 | GET | `/api/v1/health` | Liveness plus database/data-loaded status (always HTTP 200 so a script can read the reason). | — | NFR-015, NFR-009 |
| E-02 | GET | `/api/v1/summary` | Department, counts, data-status summary. | — | FR-001–003 |
| E-03 | GET | `/api/v1/about` | Pipeline/run metadata and scope statement inputs. | — | FR-035, DR-07 |
| E-04 | GET | `/api/v1/people` | People list, search, filters, sort. | `q`, `category`, `role_title`, `sort=name`, `order=asc\|desc`, `limit`, `offset` | FR-004–006, FR-009 |
| E-05 | GET | `/api/v1/laboratories` | Laboratory list and search. | `q`, `limit`, `offset` | FR-010, FR-011 |
| E-06 | GET | `/api/v1/programs` | Program list and filter, with conflict data. | `level` (`UG\|PG\|Research`), `q`, `limit`, `offset` | FR-013–016 |
| E-07 | GET | `/api/v1/entities/{id}` | Detail for **any** entity type (TD-11). | path `id` | FR-020, FR-023–027, FR-031 |
| E-08 | GET | `/api/v1/graph` | Whole graph: nodes, edges, meta (TD-12). | — | FR-017, FR-020–022 |
| E-09 | GET | `/api/v1/data-quality` | The five open data-quality items. | — | FR-032, DQ-08 |

Defaults: `limit` = 100, maximum 500, `offset` = 0. Filtering and pagination exist only on the three list endpoints. FastAPI also serves `/docs` and `/openapi.json` on the local machine for developers.

### 6.4 Endpoint details and response examples

Examples show the **shape**; values are taken from the current dataset and abbreviated with `…`. They are illustrative, not captured output.

**Department status exception (EN-01):** the Department input record has no `extraction_status` or `department_link_status`. Do not add either property to Neo4j or pretend it came from the source. The API may expose `not_recorded` as display metadata for Department, and the UI renders “No status recorded in pipeline output”. For Person, Laboratory, and Program, raw status values are returned and mapped as specified in Section 4.7.

**E-02 `GET /api/v1/summary`**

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

`faculty` = people whose `person_category` is not `Support Staff`; `support_staff` = those that are. The grouping lives in `infonet_common`; an unknown category is counted under `people` only and the loader warns.

**E-04 `GET /api/v1/people?q=sumathi`**

```json
{
  "items": [ {
    "id": "DERIVED-PERSON-3e943445fa58", "type": "Person", "name": "Dr. R Sumathi",
    "attributes": { "role_title": "Professor & HOD", "person_category": "Professor",
                    "directory_category": "Professors",
                    "resume_url": "https://sit.ac.in/wp-content/uploads/2026/03/Dr.-Sumathi.pdf" },
    "missing_fields": [],
    "badges": [ { "code": "source_stated_needs_review", "source_field": "extraction_status",
                  "raw_value": "derived_from_saved_snapshot_needs_review" },
                { "code": "inferred_link", "source_field": "department_link_status",
                  "raw_value": "inferred_from_cse_department_page_needs_review" },
                { "code": "unverified_claim", "source_field": "hod_claim",
                  "raw_value": "source_claim_needs_independent_verification" } ],
    "department": { "id": "DEPT-9d979a8ef1d6", "name": "Computer Science & Engineering" } } ],
  "total": 1, "limit": 100, "offset": 0,
  "facets": { "person_category": { "Professor": 1 }, "role_title": { "Professor & HOD": 1 } }
}
```

`facets` counts the `q`-matched set before `category`/`role_title` filters are applied, so filter counts stay visible. A support-staff item has `"resume_url": null` and `"missing_fields": ["resume_url"]`. The `unverified_claim` badge on a person comes from the read-time exact match (TD-09).

**E-06 `GET /api/v1/programs` (one evening-program item)**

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

`conflict` is `null` for non-conflicting programs. The Ph.D. item has `"intake": null, "intake_count": null, "duration": null` and `"missing_fields": ["intake", "intake_count", "duration"]`.

**E-07 `GET /api/v1/entities/{id}` (Person; abbreviated)**

```json
{
  "entity": { "id": "DERIVED-PERSON-3e943445fa58", "type": "Person", "name": "Dr. R Sumathi",
              "attributes": { "role_title": "Professor & HOD", "person_category": "Professor",
                              "directory_category": "Professors", "resume_url": "…", "department_id": "DEPT-9d979a8ef1d6" },
              "missing_fields": [], "absent_attributes": [] },
  "status": { "badges": [ "…as in E-04…" ] },
  "provenance": { "source_url": "https://sit.ac.in/…/", "source_url_scope": "page", "source_section": "faculty",
                  "extraction_method": null, "extraction_status": "derived_from_saved_snapshot_needs_review",
                  "source_evidence": "Dr. R Sumathi — Professor & HOD; Resume: …", "evidence_note": null,
                  "content_hash": "3607b50f…7234a9", "pipeline_id": "DERIVED-PERSON-3e943445fa58" },
  "related": [ { "relationship_type": "AFFILIATED_WITH", "direction": "out", "count": 1,
                 "items": [ { "entity": { "id": "DEPT-9d979a8ef1d6", "type": "Department", "name": "Computer Science & Engineering", "badges": [] },
                              "relationship": { "id": "REL-PERSON-DEPT-DERIVED-PERSON-3e943445fa58",
                                                "confidence_status": "inferred_from_cse_department_page_needs_review",
                                                "status_code": "inferred_link", "source_url": "https://sit.ac.in/…/" } } ] } ],
  "observations": [ { "observation_type": "hod_claim", "id": "DERIVED-HOD-CLAIM-1807df530108",
                      "status_code": "unverified_claim", "raw_status": "source_claim_needs_independent_verification",
                      "person_name": "Dr. R Sumathi", "role_title": "Professor & HOD",
                      "source_evidence": "Dr. R Sumathi — Professor & HOD; Resume: …",
                      "claim_promoted_to_relationship": false, "source_url": "https://sit.ac.in/…/" } ],
  "notes": [ { "id": "PN-01", "kind": "provenance_gap", "origin": "project_note", "text": "…", "source_refs": ["…"] } ]
}
```

Per-type differences: **Department** — `observations` holds the HodClaim (FR-031); `related` has three groups (`HAS_LABORATORY` out, `OFFERS_PROGRAM` out, `AFFILIATED_WITH` in); `status.badges` is empty and `provenance.extraction_status` is `null` (EN-01). **Laboratory** — `absent_attributes` lists `["equipment", "location", "in_charge", "description"]` (a static, documented list; these are attributes the PRD says must read "not available in dataset"); `provenance.source_evidence` is `null` with `evidence_note: "no_evidence_text_stored"`. **Program** — `observations` holds the ProgramConflict (with `members`) when `conflict_group` is set.

**E-08 `GET /api/v1/graph`**

```json
{
  "nodes": [ { "id": "DEPT-9d979a8ef1d6", "type": "Department", "name": "Computer Science & Engineering", "badge_codes": [] },
             { "id": "DERIVED-LAB-2be2f62090c9", "type": "Laboratory", "name": "Param Lab",
               "badge_codes": ["source_stated_needs_review", "inferred_link"] }, "…" ],
  "edges": [ { "id": "REL-DEPT-LAB-DERIVED-LAB-2be2f62090c9", "type": "HAS_LABORATORY",
               "source": "DEPT-9d979a8ef1d6", "target": "DERIVED-LAB-2be2f62090c9",
               "confidence_status": "inferred_from_cse_department_page_needs_review",
               "status_code": "inferred_link", "source_url": "https://sit.ac.in/…/" }, "…" ],
  "meta": { "node_count": 81, "edge_count": 80,
            "node_types": ["Department", "Laboratory", "Person", "Program"],
            "relationship_types": ["AFFILIATED_WITH", "HAS_LABORATORY", "OFFERS_PROGRAM"] }
}
```

`edge.source`/`edge.target` follow the stored direction. The type filter (FR-019) is applied in the browser; the endpoint takes no parameters.

**E-09 `GET /api/v1/data-quality`** — returns `items`: five objects, each `{id, kind, origin, title, summary, entity_refs, source_refs, details}`.

| Item | `kind` | `origin` | Built from |
|---|---|---|---|
| DQI-01 | `source_claim` | `pipeline_observation` | HodClaim node(s) (FR-031). |
| DQI-02 | `conflict` | `pipeline_observation` | ProgramConflict node(s) and their member Programs. |
| DQI-03 | `provenance_gap` | `project_note` | PN-01, PN-02. |
| DQI-04 | `inferred_links` | `project_note` + computed | Count of relationships by display code (80 inferred in current data) + PN-04. |
| DQI-05 | `summary_vs_table` | `project_note` | PN-03 plus, in `details`, the Department `description` and the Program records as stored. **No sum or reconciliation is computed** (OQ-03). |

**E-03 `GET /api/v1/about`** — `{pipeline_version, run_at_utc, input_zip_name, input_zip_sha256, verified_snapshot_sha256, source_page_url, last_loaded_at, loader_version, neo4j_version, scope: {coverage: "CSE department page only", language: "English", mode: "read-only"}}`. The scope strings are returned as keys the UI maps to text.

**E-01 `GET /api/v1/health`** — `{api: "up", database: "up"|"down", data_loaded: true|false}`.

### 6.5 Errors

```json
{ "error": { "code": "ENTITY_NOT_FOUND", "message": "No entity with id 'DERIVED-PERSON-0000'.", "details": { "id": "DERIVED-PERSON-0000" } } }
```

| HTTP | `code` | When |
|---|---|---|
| 404 | `ENTITY_NOT_FOUND` | Unknown `id` on E-07. |
| 404 | `NOT_FOUND` | Unknown path. |
| 405 | `METHOD_NOT_ALLOWED` | Any non-GET method on an existing path; `Allow` header preserved (FR-033). |
| 422 | `INVALID_PARAMETER` | Bad `level`, `order`, `limit`, `offset`; `details` names the parameter. |
| 503 | `DATABASE_UNAVAILABLE` | Neo4j unreachable, auth failure, or timeout. Logged with class and sanitized message. |
| 503 | `DATA_NOT_LOADED` | Database reachable but no `PipelineRun` node; message tells the operator to run the loader. |
| 500 | `INTERNAL_ERROR` | Anything unexpected; generic message, full trace in the log only. |

### 6.6 How every endpoint stays read-only (TR-API-06)

| Layer | Mechanism | Verified by |
|---|---|---|
| 1. Routing | Only `GET` handlers are registered; other methods on existing paths return 405. | T-API-16 enumerates the app's routes at test time and asserts every route is `GET`, and that POST/PUT/PATCH/DELETE return 405. |
| 2. Code isolation | `infonet_api` contains no write Cypher and does not import `infonet_loader`. | T-API-17 scans the package for `CREATE`, `MERGE`, `SET`, `DELETE`, `REMOVE`, `DROP`, `LOAD CSV`, `CALL` in query text and for the import. |
| 3. Session mode | All sessions are opened with read access and used only through `execute_read`; a write attempted inside one fails. | T-API-17 includes a negative test that a write through the API's session raises. |
| 4. CORS | Allowed methods limited to `GET, HEAD, OPTIONS`; allowed origins from configuration. | T-API-16. |
| 5. (Optional) Database role | A read-only Neo4j user for the API, if the chosen edition supports roles. Not assumed (TO-11). | — |

### 6.7 Query catalogue

| ID | Query intent |
|---|---|
| Q-01 | Counts by type, faculty/support split, relationship counts by status. |
| Q-02 | People list with search, filters, facets, sort, and each person's department. |
| Q-03 | Laboratory list with search and department. |
| Q-04 | Program list with filter, department, and conflict members. |
| Q-05 | Entity by `id` with labels, properties, outgoing/incoming related groups. |
| Q-06 | Observations for an entity: claims by exact name+role match (Person) or `department_id` (Department); conflicts by `conflict_group` (Program). |
| Q-07 | Whole graph (nodes, edges, meta). |
| Q-08 | `PipelineRun` metadata. |
| Q-09 | Data-quality item inputs. |

Two rules shown as specification (not application code):

```cypher
// Q-07: only entities, only whitelisted relationship types
MATCH (a:Entity)-[r]->(b:Entity) WHERE type(r) IN $allowed_relationship_types
RETURN r.id, type(r), a.id, b.id, r.confidence_status, r.source_url

// Q-06 (Person): association by exact match — read-time lookup, never an edge
MATCH (p:Person {id: $id})
OPTIONAL MATCH (c:HodClaim) WHERE c.person_name = p.name AND c.role_title = p.role_title
RETURN p, collect(c) AS claims
```

---
## 7. Frontend Structure

### 7.1 Requirements

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-FE-01 | React + Vite + TypeScript (strict mode) + Tailwind CSS single-page app in `frontend/`. Routing with `react-router-dom`. No global state library and no UI component framework. | Proposed | C-03, UX-01 |
| TR-FE-02 | Routes as in Section 7.2. Persistent top navigation lists Dashboard, People, Laboratories, Programs, Graph, plus Data Quality and About. On narrow screens the items wrap or scroll **inside the nav bar**; there is no hamburger menu, so each view is one tap away. | Proposed | FR-034, UX-01, UX-09 |
| TR-FE-03 | Search text, filters, sort, and the selected entity live in the URL query string, so a view is shareable and survives reload. | Proposed | FR-026, US-14 |
| TR-FE-04 | A single API client module issues all requests (Section 7.4). Components never call `fetch` directly. | Proposed | FR-029 |
| TR-FE-05 | Every data view implements loading, error, and empty states (Section 7.5). The graph view implements them as well. | Proposed | FR-036, UX-10 |
| TR-FE-06 | All user-facing text comes from `src/strings/en.ts` through a `useStrings()` hook backed by a context provider. English only. Text that originates in data (names, descriptions, evidence, project-note text) is content, not strings. | Proposed | FR-037, FR-038, NFR-018 |
| TR-FE-07 | Every status marker is a `StatusBadge` showing an icon **and** text (never color alone), with a tooltip explanation and a legend (Section 8.9). | Proposed | FR-030, UX-05, US-11 |
| TR-FE-08 | One `EntityDetail` component renders attributes, then status badges, then observations/notes, then evidence (provenance), then related entities (UX-04). It is hosted by a drawer (`?entity=<id>` on list and graph views) and by the full page `/entities/:id`. The drawer is a right-hand side panel at ≥ 1024 px and a full-screen sheet below that. | Proposed | FR-020, FR-023–FR-026, UX-04 |
| TR-FE-09 | Layout adapts at 360 / 768 / 1024 / 1280 px (Section 7.6). | Proposed | NFR-004, UX-09, US-13 |
| TR-FE-10 | Graph view per Section 7.7. | Proposed | FR-017–FR-022, UX-06 |
| TR-FE-11 | Every relationship visible in the graph is reachable without the graph: entity detail related lists on `/entities/:id` and the drawer (Section 7.8). | Proposed | NFR-006, FR-025 |
| TR-FE-12 | Resume URLs render through one `ResumeLink` component: `http`/`https` only; `target="_blank"` with `rel="noopener noreferrer"`; label "Resume (external source link — not checked by INFONET)"; the stored URL string is visible in detail view. Null renders "Not available in source" and no link. No text anywhere says a link is working or verified. | Proposed | FR-007, DR-09, R-12 |
| TR-FE-13 | Role text renders through one `RoleTitle` component. Whenever the text matches `\bHOD\b` or "Head of Department" (case-insensitive), it **always** appends the "Unverified source claim" badge, independently of the claim lookup (TD-19). | Proposed | FR-008, DQ-04 |
| TR-FE-14 | Accessibility baseline: semantic landmarks and headings; all directory functions keyboard-operable; visible focus; drawer/sheet traps focus and closes with Esc; status carried by text/icon; body-text contrast ≥ 4.5:1 checked with an automated tool; graph canvas has a text alternative and a list route. | Proposed | NFR-005, NFR-006 |
| TR-FE-15 | No UI element creates, edits, or deletes data; no form submits to the API. | Proposed | FR-033 |
| TR-FE-16 | An About view states the data source, snapshot hash, pipeline version, run date, load time, scope limits (CSE page only, English only, read-only, data under review) and lists planned features explicitly as "Planned". No unimplemented feature is presented as available. | Proposed | FR-035, UX-08, DQ-07, US-16 |
| TR-FE-17 | (Could) CSV download of the currently shown list, generated in the browser from the already-fetched items. | Proposed | FR-039 |

### 7.2 Routes and views

| Route | View | Query parameters | Content | PRD |
|---|---|---|---|---|
| `/` | Dashboard | — | Department name, counts, data-status summary (links to detail/DQ), description with source link. | FR-001–003 |
| `/people` | People directory | `q`, `category`, `role_title`, `sort`, `order`, `entity` | Search box, filters, list (name, role text, category, badges), drawer. | FR-004–009 |
| `/laboratories` | Laboratory directory | `q`, `entity` | Search, list (name, department link, badges), drawer. | FR-010–012 |
| `/programs` | Program directory | `level`, `q`, `entity` | List (name, level, intake, duration, badges), conflict banners, level filter, drawer. | FR-013–016 |
| `/graph` | Graph | `entity`, `focus` | Graph canvas, legend, type toggles, graph search, reset, drawer. | FR-017–022 |
| `/entities/:id` | Entity page | — | Full-page `EntityDetail`; the non-graph route to all relationships. | FR-023–026, NFR-006 |
| `/data-quality` | Data Quality (Should) | — | The five items DQI-01..05. | FR-032 |
| `/about` | About (Should) | — | Run/provenance metadata, scope, planned features. | FR-035 |
| `*` | Not found | — | Message and link to Dashboard. | — |

### 7.3 Components

| Component | Responsibility |
|---|---|
| `AppShell`, `NavBar` | Layout, landmarks, persistent navigation. |
| `StringsProvider`, `useStrings` | External text resource (TR-FE-06). |
| `LoadingState`, `ErrorState`, `EmptyState` | Shared state displays; `ErrorState` maps API error codes to messages and offers Retry. |
| `SearchBox`, `FilterSelect` | URL-bound inputs with a 250 ms debounce. |
| `EntityList`, `EntityRow` / `EntityCard` | Table on ≥ 768 px, stacked cards below. |
| `StatusBadge`, `StatusLegend` | Icon + text markers with tooltips; legend of all markers. |
| `NotStated` | Renders "Not stated in source" or "Not available in dataset" for missing values. |
| `RoleTitle`, `ResumeLink` | TR-FE-13, TR-FE-12. |
| `ConflictBanner` | Shows both conflicting records side by side with "unresolved". |
| `SourceClaimCard` | "Source claim — not independently verified" item (HOD). |
| `ProvenanceBlock` | Source URL (labeled as recorded page source), section, extraction method/status, evidence text or "no evidence text stored", abbreviated hash with expand. |
| `RelatedEntityList` | Groups from `related`; each item links to its entity (`?entity=` in drawer context, `/entities/:id` on the page) and shows its relationship's status badge. |
| `EntityDetail`, `DetailDrawer`, `EntityPage` | Detail rendering and its two hosts. |
| `DashboardStats`, `DataStatusSummary` | Counts and flag summary. |
| `DataQualityItem`, `AboutPanel` | DQI items; run metadata and scope. |
| `GraphCanvas`, `GraphControls`, `GraphLegend`, `GraphSearch`, `EdgeInfo` | Cytoscape host and controls (Section 7.7). |

### 7.4 API client

| Aspect | Design |
|---|---|
| Module | `src/api/client.ts`: `apiGet<T>(path, params, signal)`. Typed response interfaces in `src/api/types.ts`, hand-written to mirror Section 6. |
| Base URL | `VITE_API_BASE_URL`, default `/api/v1`. In development Vite proxies `/api` to `http://127.0.0.1:8000`, so the browser makes same-origin calls; CORS is still configured on the API for direct use (TO-03). |
| Errors | Throws `ApiError {code, message, status, details}` parsed from the error envelope; network failure → `NETWORK_ERROR`; unparsable body → `PARSE_ERROR`. |
| Cancellation | Every request takes an `AbortSignal`; a newer search cancels the previous one. |
| Data hook | `useApi(fetcher, deps)` returns a discriminated union: `loading`, `error`, or `success`. "Empty" is derived by the page from `total === 0`. Previous data stays visible while refetching, with an "Updating…" indicator. |

### 7.5 Loading, error, and empty states

| State | Trigger | Display |
|---|---|---|
| Loading | Request in flight, no data yet. | Skeleton/spinner with text. Never a blank screen. |
| Error — network | Backend not running. | "Cannot reach the INFONET API" with Retry. |
| Error — `DATABASE_UNAVAILABLE` | Neo4j down. | "The database is not available" with Retry. |
| Error — `DATA_NOT_LOADED` | Database empty. | "No data has been loaded yet" with the loader hint for the data steward. |
| Error — `ENTITY_NOT_FOUND` | Bad deep link. | "This entity does not exist in the loaded data" with a link back. |
| Error — other | 4xx/5xx. | Generic message with the error `code`. |
| Empty — no results | Search/filter yields `total === 0`. | "No people match 'xyz'" (or labs/programs) with a Clear action. |
| Empty — no data | `total === 0` with no filters. | "The dataset contains no records of this type." |
| Graph | Same states; empty graph shows the empty message instead of a canvas. | Same as above. |

### 7.6 Responsive behavior

| Width | Behavior |
|---|---|
| 360 px (phone) | Single column; nav wraps inside its bar; lists as cards; detail as full-screen sheet with Back; graph full width with legend collapsed behind a toggle and controls wrapping. |
| 768 px (tablet) | Lists as tables; filters inline; detail still a full-screen sheet. |
| 1024 px | Detail becomes a right-hand side panel. |
| 1280 px (laptop) | Content in a max-width container; **no horizontal page scroll**. Wide content scrolls only inside its own container. |

### 7.7 Graph interaction (Cytoscape.js)

| ID | Design | Implements |
|---|---|---|
| G-01 | `GraphCanvas` builds Cytoscape elements from E-08 only (`buildElements(apiGraph)`, a pure, unit-tested function). The client never creates nodes or edges. | FR-017, FR-031 |
| G-02 | Node types are distinguished by **shape and color**: Department (large hexagon), Laboratory (rounded rectangle), Program (diamond), Person (small circle). Legend lists all four. | FR-017, UX-05 |
| G-03 | All edges currently carry display code `inferred_link` and are drawn **dashed**; the legend has an entry "Inferred link". A solid style is reserved for a future verified status and is unused in the MVP. | FR-022, FR-030 |
| G-04 | Layout: built-in `concentric`, Department at the center, Laboratories and Programs on an inner ring, Persons on the outer ring; no animation, so the initial view is deterministic. Persons are small and unlabeled by default. Fallback: `cose` (TO-12 tracks tuning). | UX-06, R-08 |
| G-05 | Labels: Department, Laboratory, Program always labeled; Person labels appear on hover, selection, search match, or when zoomed in past a font-size threshold. | UX-06 |
| G-06 | Tap node → select it, set `?entity=<id>`, open the drawer. Tap background → clear selection. | FR-020 |
| G-07 | Tap edge → `EdgeInfo` shows relationship type, raw `confidence_status`, display label, and source URL. (Should) | FR-022 |
| G-08 | Hover node → highlight its neighbors and dim the rest. | UX-06 |
| G-09 | Type toggles (Person, Laboratory, Program) hide/show nodes by type on the client; connected edges follow automatically. A caption reports visible node/edge counts (e.g., 81/80; with Person hidden: 22 nodes). (Should) | FR-019, US-06 |
| G-10 | Zoom, pan, and node dragging use Cytoscape defaults; **Reset view** restores the initial layout, fit, and clears selection in one action. (Should) | FR-018 |
| G-11 | Graph search: typing a name lists matching nodes; choosing one highlights and centers it and opens the drawer. (Should) | FR-021 |
| G-12 | The canvas container has `role="img"` and an `aria-label` summarizing counts, and the page offers a link "Browse these relationships as a list" to `/entities/<department id>`. Keyboard users can search and select nodes through G-11 results. | NFR-005, NFR-006 |
| G-13 | The initial view shows all nodes returned (81 in current data). Any default subset must be user-controllable and stated on screen. | FR-017 |

### 7.8 Accessible non-graph route to the same relationships

`/entities/:id` renders `EntityDetail` full-page with `RelatedEntityList`. The department's page lists 14 laboratories, 7 programs, and 59 people; each person, laboratory, and program page lists its department. Since the graph contains only these relationships, every edge in the graph appears as a link on at least one such page. T-INT-01 verifies this for every edge in the loaded data (NFR-006).

---

## 8. Data Quality and Provenance Behavior

### 8.1 Requirements

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-DQ-01 | The HOD item is shown only as an **unverified source claim** (Section 8.2). | Proposed | FR-008, FR-031, DQ-03, DQ-04 |
| TR-DQ-02 | No HOD-type edge exists in the database, the API graph response, or the UI. | Proposed | FR-031, DQ-03 |
| TR-DQ-03 | Both evening-program records exist unmodified and are displayed together with an "unresolved" conflict banner; no view picks a value (Section 8.3). | Proposed | FR-015, DQ-02, US-05 |
| TR-DQ-04 | The department-description vs program-table discrepancy is shown as stated on both sides, without reconciliation (Section 8.4). | Proposed | FR-032, DQ-08, OQ-03 |
| TR-DQ-05 | All current relationships display as inferred (Section 8.5). | Proposed | FR-022, FR-030 |
| TR-DQ-06 | No relationship, attribute, or value that is absent from the loaded data is created, inferred, or displayed — including faculty–laboratory, faculty–subject, faculty–program, lab equipment/location/in-charge, emails, phones. | Proposed | FR-012, FR-017, NFR-012, 12.1 |
| TR-DQ-07 | Missing values display as "Not stated in source" (or "Not available in dataset" for attributes the dataset does not model); never blank or "N/A". | Proposed | FR-014, UX-07 |
| TR-DQ-08 | Provenance caveats are shown from the project-notes sidecar and labeled as project notes (Section 8.6). | Proposed | DQ-07, FR-032 |
| TR-DQ-09 | Resume URLs are displayed as recorded and never described as reachable (TR-FE-12). | Proposed | FR-007, DR-09 |

### 8.2 HOD claim (unverified source claim)

| Where | Presentation |
|---|---|
| People list and Person detail for the matching person | Role text exactly as stored (`Professor & HOD`) via `RoleTitle`, always with the "Unverified source claim" badge; the detail view also shows the claim card. |
| Department detail | Separate card "Source claim — not independently verified" with claimed name, claimed role text, evidence text, source link, and the caption "Not a confirmed relationship; not shown in the graph." |
| Dashboard / Data Quality | Count of unverified claims; DQI-01 links to the claim. |
| **Never** | A graph edge; a node label or subtitle saying HOD; the phrase "Head of Department" or "HOD" as a fact without the qualifier. |

**Guards:** loader V10/V11 (T-LOAD-06); `type(r) IN whitelist` and `meta.relationship_types` (T-API-11); `RoleTitle` defensive qualifier (TD-19; T-UI-04 scans the rendered text of every view for an unqualified HOD); `SourceClaimCard` (T-UI-10).

### 8.3 Evening-program conflict

| Where | Presentation |
|---|---|
| Program list | Both records appear as normal rows (7 in total; count unchanged). Each carries a `ConflictBanner` listing **both** observations — "UG · 3 years" and "PG · 2 years" — with the text "unresolved" and links to each record. The pairing is read from the member records, never from `conflicting_fields_json` (EN-02). |
| Level filter | UG shows the UG record and PG shows the PG record, each still with its banner. |
| Program detail (either record) | Same banner plus the raw `conflict_group`. |
| Graph | Both nodes exist; each carries the `conflicting` badge in its detail panel. (A dotted outline on the two nodes is a Could.) |
| Data Quality | DQI-02 shows the conflict with both member records. |
| **Never** | Deduplicating, merging, choosing, ordering one above the other as "correct", or showing a single level or duration for the program. |

### 8.4 Department description vs program table (OQ-03)

DQI-05 shows two panels side by side: the Department `description` exactly as stored, and the seven Program records exactly as stored (name, level, intake, duration). A project note (PN-03) states that the relationship between the phrases "three autonomous programs" / "present intake of 240" and the table is not established by the data. The note's quoted phrases are tested against the loaded description (V17, T-API-20) so it cannot silently drift from the data. No total, sum, or "reconciled" value is computed anywhere.

### 8.5 Inferred relationships

All 80 current relationships display as **Inferred link · needs review**: dashed in the graph with a legend entry; selecting an edge shows `confidence_status` and source (FR-022); each item in a related list shows its relationship badge; the dashboard shows "relationships inferred" as `relationships_inferred` of `relationships_total` from E-02. Nothing is labeled "verified".

### 8.6 Provenance caveats preserved

| Caveat | Where preserved |
|---|---|
| Raw `faculty.jsonl` and `hod_claims.jsonl` are 0 bytes; the 47 faculty and the HOD claim come from an ad hoc extraction of the saved snapshot (EN-08). | PN-01; DQI-03; shown on Person and HodClaim detail; About. |
| The Ph.D. record exists only in the snapshot-derived table, not in raw `programs.jsonl` (EN-08). | PN-02; shown on that Program's detail; DQI-03. |
| All records trace to one saved snapshot of one page (EN-05). | `source_url_scope = page` label; About; `content_hash` shown in detail. |
| Laboratories come from splitting one sentence; names only. | `extraction_method` shown in provenance; `absent_attributes` shown as "Not available in dataset". |
| No record is independently verified. | Badge taxonomy has no "verified" code; About states "data under review". |
| Resume URLs are unverified. | TR-FE-12 label; no reachability claim. |

### 8.7 Forbidden constructs and their enforcement

| Forbidden | Enforcement |
|---|---|
| Any HOD-type edge | V10, V11; relationship whitelist; T-LOAD-06, T-API-11 |
| Faculty–lab, faculty–subject, faculty–program, or any relationship type not in the loaded data | V10; whitelist; T-API-11 (displayed types == types in the pipeline files) |
| Client-created nodes or edges | G-01; T-UI-07 |
| Merged or deduplicated program records | TR-LOAD-04; T-LOAD-06; T-API-09 |
| Stored or displayed emails, phones, or other extra personal fields | V06; M-09 |
| A "verified" badge | Taxonomy has no such code; T-UI-09 |
| Reachability claims for URLs | TR-FE-12; T-UI-03 |

### 8.8 Missing and absent values

| Case | Display |
|---|---|
| Ph.D. intake and duration | "Not stated in source" for each field. |
| 12 support-staff resume URLs | "Not available in source"; no link. |
| Laboratory equipment, location, in-charge, description | Listed under "Not available in dataset". |
| Department status fields (EN-01) | "No status recorded in pipeline output" (TO-06). |

### 8.9 Status marker wording (English, in `src/strings/en.ts`)

| Code | Label | Icon (decorative, paired with text) | Tooltip |
|---|---|---|---|
| `source_stated_needs_review` | Source-stated · needs review | document with question mark | Extracted from the saved SIT CSE page snapshot; not independently verified. |
| `inferred_link` | Inferred link · needs review | dashed link | This connection is inferred from page context, not from an explicit link on the site. |
| `unverified_claim` | Unverified source claim | flag | Stated on the source page; not independently verified and not shown as a relationship. |
| `conflicting` | Conflicting · unresolved | two arrows | The source gives different values. Both are shown; none is chosen. |
| `missing` | Not stated in source | dash in a box | The source has no value for this field. |
| `not_recorded` | No status recorded | dotted circle | The pipeline output carries no status field for this record type. |
| `unmapped` | Unrecognised status | question mark | Shown as stored: *raw value*. |

The legend (`StatusLegend`) lists every row; it is reachable from every view that shows badges.

---
## 9. Security and Privacy

### 9.1 Requirements

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-SEC-01 | All configuration comes from environment variables loaded from a local `.env`. `.env` is git-ignored; `.env.example` is committed with placeholders only. | Proposed | NFR-011 |
| TR-SEC-02 | No credential, token, or connection secret appears in committed files, test fixtures, logs, reports, or error responses. | Proposed | NFR-011 |
| TR-SEC-03 | No write endpoint exists; the layered read-only mechanism of Section 6.6 applies. | Proposed | FR-033, NFR-011 |
| TR-SEC-04 | The API and the dev server bind to `127.0.0.1`; CORS allows only configured origins and `GET`/`HEAD`/`OPTIONS`. The MVP is not exposed to a LAN or the internet. | Proposed | OQ-04, PRD §9.3 |
| TR-SEC-05 | Cypher is parameterized only; query parameters are validated by type, enum, and range (`limit` ≤ 500, `level` ∈ UG/PG/Research, `order` ∈ asc/desc). | Proposed | NFR-011 |
| TR-SEC-06 | No personal data beyond the dataset is added or displayed: the loader rejects unknown fields (V06); the UI renders only API fields; no email or phone field exists anywhere. | Proposed | NFR-012, DR-08 |
| TR-SEC-07 | The UI uses React's default escaping and never `dangerouslySetInnerHTML`. Resume URLs render as links only for `http`/`https`; external links use `rel="noopener noreferrer"`. | Proposed | FR-007 |
| TR-SEC-08 | Logs and error responses never contain credentials. Connection errors name the host and error class only. Unexpected errors return a generic message; details stay in the log. | Proposed | NFR-011, NFR-015 |
| TR-SEC-09 | Dependency lockfiles are committed. A dependency audit (`pip` / `npm` audit tools) is a Could before the final demo. | Proposed | — |
| TR-SEC-10 | Until the display-permission question (OQ-04, TO-08) is settled, the app is shown only to the team and guide, on local machines. | Assumption | OQ-04, A-02, R-07 |

### 9.2 Configuration variables (Proposed names)

| Variable | Used by | Default / example | Notes |
|---|---|---|---|
| `INFONET_NEO4J_URI` | loader, API | `bolt://localhost:7687` | Default is an assumption; confirm for the chosen install (TO-01). |
| `INFONET_NEO4J_USER` | loader, API | `neo4j` | |
| `INFONET_NEO4J_PASSWORD` | loader, API | *(no default)* | Set only in local `.env`. Never committed. |
| `INFONET_NEO4J_DATABASE` | loader, API | `neo4j` | |
| `INFONET_PIPELINE_OUT` | loader | `../sit-kg-pipeline/out` | Read-only input root. |
| `INFONET_API_HOST` / `INFONET_API_PORT` | API | `127.0.0.1` / `8000` | |
| `INFONET_CORS_ORIGINS` | API | `http://localhost:5173` | Comma-separated. Dev-server port is a default to verify. |
| `INFONET_QUERY_TIMEOUT_S` | API | `5` | |
| `INFONET_LOG_LEVEL` | loader, API | `INFO` | |
| `VITE_API_BASE_URL` | frontend | `/api/v1` | Public value only; never put secrets in `VITE_*` variables. |
| `INFONET_TEST_NEO4J_*`, `INFONET_TEST_ALLOW_WIPE` | tests | *(unset)* | Integration tests only; see Section 10.2. |

Loader and API share one Neo4j user (Community-style single-user setup is assumed; TD-20). A separate read-only role for the API is used only if the chosen edition supports it (TO-11).

---

## 10. Testing Strategy and Traceability

### 10.1 Levels and tools

| Level | Tool | Scope |
|---|---|---|
| Pipeline (**Existing**) | `pytest` (in `sit-kg-pipeline/`) | Existing suite, 30 test functions counted statically. **Not executed by the PRD or TRD author. No pass result is claimed.** |
| Loader / API unit | `pytest`, FastAPI `TestClient` | Validation rules, catalogue mapping, query helpers, error envelope, route read-only checks. |
| Backend integration | `pytest -m integration` against a real local Neo4j | Loader → database → API with the real pipeline output and with small fixtures. |
| Frontend unit/component | Vitest + React Testing Library, API mocked at the client boundary | Components, states, text rules, graph element building. |
| Manual | Written checklists M-01…M-12 | Rendering, responsive, browsers, keyboard, setup guide, demo. |

An optional browser end-to-end tool (TO-15) is a Could; the plan does not depend on it.

### 10.2 Test data and environment

| Item | Design |
|---|---|
| Real data | The current `out/02_normalized` + manifest (the dataset of PRD §3.3). |
| Fixture bundles | A small synthetic pipeline-output directory (e.g., 3 people, 2 labs, 2 programs including a conflicting pair, 1 claim) used to prove counts are **not hard-coded**, plus deliberately broken variants (count mismatch, missing field, unknown field, dangling relationship, bad claim flag, CSV disagreement). |
| Database isolation | Neo4j Community-style installs have one user database, so integration tests need either a **dedicated second local instance/port** or the dev database with explicit consent: tests wipe data only when `INFONET_TEST_ALLOW_WIPE=1` and the target URI is the configured test URI (TD-22, TO-04). Unit tests need no database. |
| Environment record | CPU, RAM, OS, browser versions, Python, Node, Neo4j versions are recorded in the test report (NFR-016, TO-02). |

### 10.3 Test catalogue

**Completion rule:** automated tests and manual checks tied to PRD Must requirements are MVP blockers. Checks tied only to Should/Could requirements, optional graph polish, expanded browser coverage, and provisional performance targets are non-blocking unless the PRD priority is explicitly raised. A test row is a plan until executed; do not mark it passing without captured output.

**Pipeline**

| ID | Check | Implements |
|---|---|---|
| T-PIPE-01 | Execute the existing pipeline test suite (`pytest -q` in `sit-kg-pipeline/`, per its README) and paste the actual output and result into the test record. Status today: **not executed**. | NFR-010, SM-09 |

**Loader (`pytest`)**

| ID | Check | Implements |
|---|---|---|
| T-LOAD-01 | Loading the real output yields database counts equal to every manifest count (Section 5.4). | FR-028, NFR-007 |
| T-LOAD-02 | Loading twice yields zero created nodes/relationships on the second run, identical counts, identical `fingerprint`; no duplicate `id`. | FR-028, SM-01, US-12 |
| T-LOAD-03 | An input whose record count differs from the manifest fails with exit `1`, reports the metric, and writes nothing. | DQ-05 |
| T-LOAD-04 | A record missing a field required by its actual type-specific schema fails and writes nothing; the real Department record loads without invented status fields, and its API/UI status maps to `not_recorded`. A missing status field remains fatal only for types where that field is required. | DQ-05 |
| T-LOAD-05 | A relationship pointing to an unknown ID fails and writes nothing. | FR-028 |
| T-LOAD-06 | After load: 1 HodClaim with `claim_promoted_to_relationship=false`; 1 ProgramConflict; both evening-program Program nodes present with identical `conflict_group`; **zero** relationship types outside the three whitelisted; no HOD-type relationship. A fixture with a promoted claim or unknown relationship type fails. | NFR-008, DQ-02, DQ-03, FR-031 |
| T-LOAD-07 | Every record in every JSONL file equals its CSV counterpart under V14 normalization. (Stronger than the PRD's 10-record sample.) | NFR-007 |
| T-LOAD-08 | A record with an extra field (e.g., `email`) fails (V06). | NFR-012, DR-08 |
| T-LOAD-09 | A failure injected after upserts but before commit leaves the previous graph byte-identical (same fingerprint). | DQ-05, FR-028 |
| T-LOAD-10 | Every pipeline `id` appears unchanged as a node or relationship `id`; type is derived from labels, not from IDs. | DR-04 |
| T-LOAD-11 | The input tree has identical checksums before and after a load. | DR-05 |
| T-LOAD-12 | A CSV that disagrees with its JSONL (one scalar changed) fails (V14). | NFR-007 |
| T-LOAD-13 | Seed unrelated nodes/relationships in the test database; load and prune INFONET data; verify unrelated records remain byte-for-byte unchanged. An unmanaged node/relationship with a colliding ID causes a clean abort before graph mutation. | FR-028, NFR-007 |

**API (`pytest`, `TestClient`, seeded database)**

| ID | Check | Implements |
|---|---|---|
| T-API-01 | `/summary` counts equal the manifest counts for the real data and change correctly for a fixture dataset. | FR-001, FR-002 |
| T-API-02 | `/people` returns 59 unique people, each with name, role text, category. | FR-004 |
| T-API-03 | Search: `sumathi` → Dr. R Sumathi only; `akshatha` → Dr. Akshatha Y; `dr sumathi` finds Sumathi; a non-matching string → `total: 0`. Ten people sampled by a fixed rule (every 6th by name order) each return the correct person first when searched by name. | FR-005, R-11, SM-04 |
| T-API-04 | Category facets/filters equal 4 / 5 / 38 / 12; a filter combined with `q` narrows correctly. | FR-006 |
| T-API-05 | `resume_url` equals the stored value for the 47 people who have one and is `null` with `resume_url` in `missing_fields` for the 12 who do not. | FR-007 |
| T-API-06 | Dr. R Sumathi's `role_title` is exactly `Professor & HOD`, her badges include `unverified_claim`, and her detail `observations` holds the HodClaim. | FR-008, FR-031 |
| T-API-07 | `/laboratories` returns 14; `computer centre` returns 3; each has a department; laboratory attributes contain only stored fields; `absent_attributes` is present. | FR-010–012 |
| T-API-08 | `/programs` returns 7; M.Tech has `intake_count` 6 and `intake` `"06"`; Ph.D. has null intake/duration with them in `missing_fields`. | FR-013, FR-014 |
| T-API-09 | Both evening-program items carry `conflict` with both members (UG/3 years, PG/2 years) and `raw_status` `unresolved_preserved_both`; the total stays 7. | FR-015, DQ-02 |
| T-API-10 | `level=UG` → 4, `PG` → 2, `Research` → 1. | FR-016 |
| T-API-11 | `/graph` returns 81 nodes and 80 edges for the real data; `meta.relationship_types` equals the set of types in the pipeline relationship files; no node has an observation label; no edge type contains "HOD". | FR-017, FR-031, DQ-03 |
| T-API-12 | For **every** entity ID in the loaded data, `/entities/{id}` returns `status`, `provenance` (with `source_url` and `content_hash`), and `related`; fields a record type lacks are explicit `null`. | FR-023, FR-024, NFR-017 |
| T-API-13 | Department detail has related groups of 14 / 7 / 59; a laboratory's detail relates to the department. | FR-025 |
| T-API-14 | Every entity and every relationship in any response includes its raw status field(s) and a display code. | FR-030 |
| T-API-15 | Unknown `id` → 404 `ENTITY_NOT_FOUND` in the error envelope. | FR-029 |
| T-API-16 | The route table contains only `GET` routes; POST/PUT/PATCH/DELETE on every route → 405 `METHOD_NOT_ALLOWED`; CORS methods limited. | FR-033, NFR-011 |
| T-API-17 | Static scan of `infonet_api` finds no write Cypher keywords and no import of `infonet_loader`; a write attempted through the API's read session raises. | FR-033 |
| T-API-18 | With the database stopped (or mis-configured), endpoints return 503 `DATABASE_UNAVAILABLE`, `/health` reports `database: down`, and a readable log line is emitted. | NFR-015, FR-036 |
| T-API-19 | `/about` values equal the manifest (pipeline 0.1.0, run time as recorded, hash). | FR-035 |
| T-API-20 | `/data-quality` returns five items; each PN quote occurs in the Department `description`; item DQI-05 contains no computed total. | FR-032, DQ-08 |
| T-API-21 | All list endpoints share the list shape and all detail/error responses their shapes (schema assertions). | FR-029 |
| T-API-22 | Scripted timing (~20 requests of people search): record p95 against the **provisional** 500 ms target. Report only; not a gate until TO-14 is settled. | NFR-001 |

**Frontend (Vitest + RTL)**

| ID | Check | Implements |
|---|---|---|
| T-UI-01 | Dashboard renders counts from the mocked API response; a different mocked dataset changes the numbers (no hard-coded values). | FR-001 |
| T-UI-02 | People list renders rows; search updates results; no-match shows the empty message. | FR-004, FR-005, FR-036 |
| T-UI-03 | `ResumeLink`: stored URL, `target="_blank"`, `rel` contains `noopener`; null → "Not available in source" and no anchor; non-`http(s)` scheme is text, not a link; no rendered text claims a link is verified/working. | FR-007 |
| T-UI-04 | `RoleTitle` always adds the unverified qualifier to HOD text; a scan of the rendered text of every view (list, detail, department, graph drawer, data quality) finds no unqualified "HOD"/"Head of Department". | FR-008, DQ-04 |
| T-UI-05 | Laboratory detail shows only fields present in the API payload and lists absent attributes as "Not available in dataset". | FR-012 |
| T-UI-06 | Programs: "Not stated in source" for missing intake/duration; `ConflictBanner` shows both observations and "unresolved" on list and detail; no single resolved value anywhere. | FR-013–015, NFR-008 |
| T-UI-07 | `buildElements` yields exactly the API's nodes and edges (no extras); legend present; a node tap handler sets the `entity` parameter; Cytoscape exercised headless. | FR-017, FR-020 |
| T-UI-08 | `EntityDetail` order is attributes → status → observations/notes → evidence → related; evidence text or "no evidence text stored"; abbreviated hash expands to the full value; related items navigate; opening a URL with `?entity=<id>` shows that entity. | FR-023–027, UX-04 |
| T-UI-09 | Each status code renders icon + text + tooltip; legend lists all; no "verified" marker exists. | FR-030, UX-05 |
| T-UI-10 | Department detail renders `SourceClaimCard` (claimed name/role/evidence, "not independently verified"); graph fixture contains no HOD edge. | FR-031 |
| T-UI-11 | Navigation exposes all views from every route. | FR-034 |
| T-UI-12 | With the client mocked to reject (network error, 503 codes, 404), each view shows its specific error state; loading shown during fetch. | FR-036 |
| T-UI-13 | All visible labels come from `strings/en.ts`; a test provider with altered strings changes every label; no non-English strings are shipped. | FR-037, FR-038 |
| T-UI-14 | `RelatedEntityList` renders every item in every group as a link. | NFR-006 |

**Integration (`pytest -m integration`, real Neo4j + loader + API)**

| ID | Check | Implements |
|---|---|---|
| T-INT-01 | Load the real output, then for **every** edge from `/graph` confirm the source entity's detail related lists include the target (and vice versa). | NFR-006, FR-025 |
| T-INT-02 | Reload twice; `/summary`, `/graph`, and a sample of `/entities/{id}` are identical across runs. | SM-01, FR-028 |
| T-INT-03 | Smoke script: `/health` → `/summary` counts equal manifest → people search → an entity detail. Also used in the demo checklist. | NFR-009, SM-08 |

**Security**

| ID | Check | Implements |
|---|---|---|
| T-SEC-01 | Repository scan: `.env` untracked; no password/token patterns in tracked files; `.env.example` holds placeholders only. | NFR-011 |

**Manual checks**

| ID | Check | Implements |
|---|---|---|
| M-01 | **Must portion:** in the selected supported browser, graph renders the 81 entity nodes / 80 edges and node selection opens the required detail. **Optional Should/Could portion:** cross-browser checks, drag/reset/type toggle polish, and provisional render-time measurement. | FR-017, FR-018, FR-019, NFR-002, NFR-013 |
| M-02 | One example of each status type is visible with marker and tooltip: source-stated, inferred link, unverified claim, conflicting, missing. | FR-030 |
| M-03 | At 1280 px width every view has no horizontal page scroll. | NFR-004 |
| M-04 | At 768 and 360 px: navigation, people search, detail sheet usable. (Should; non-blocking for MVP unless priority is raised.) | NFR-004, US-13 |
| M-05 | Keyboard-only run of search, filter, open detail, navigate related; automated contrast check on body text. (Should; non-blocking for MVP unless priority is raised.) | NFR-005 |
| M-06 | A team member other than the guide's author follows Section 11 on a machine; every gap found is fixed in the guide; machine recorded. | NFR-009, NFR-016 |
| M-07 | Run the demo flow (Section 11.5) end to end; log result. | SM-08, PRD §17 |
| M-08 | Spot-check five displayed values against stored fields. | SM-07, NFR-017 |
| M-09 | Review UI and API: no create/edit/delete path; no field beyond the dataset. | FR-033, NFR-012 |
| M-10 | Record CPU, RAM, OS, browser, Python, Node, Neo4j versions. | NFR-016 |
| M-11 | With an unreachable resume URL (or offline), the INFONET page remains fully usable. | FR-007 |
| M-12 | Review all UI text and docs: no unimplemented feature described as available; planned items marked "Planned". | UX-08, PRD §17 |

### 10.4 Coverage of every Must requirement

| PRD Must requirement | Automated | Manual |
|---|---|---|
| FR-001 | T-API-01, T-UI-01 | — |
| FR-004 | T-API-02, T-UI-02 | — |
| FR-005 | T-API-03, T-UI-02, T-INT-03 | — |
| FR-007 | T-API-05, T-UI-03 | M-11 |
| FR-008 | T-API-06, T-UI-04 | — |
| FR-010 | T-API-07 | — |
| FR-012 | T-API-07, T-UI-05 | M-09 |
| FR-013, FR-014 | T-API-08, T-UI-06 | — |
| FR-015 | T-API-09, T-UI-06, T-LOAD-06 | — |
| FR-017 | T-API-11, T-UI-07 | M-01 |
| FR-020 | T-UI-07 | M-01 |
| FR-023 | T-API-12, T-UI-08 | — |
| FR-024 | T-API-12, T-UI-08 | M-08 |
| FR-025 | T-API-13, T-UI-08, T-UI-14, T-INT-01 | — |
| FR-028 | T-LOAD-01, T-LOAD-02, T-LOAD-09, T-INT-02 | — |
| FR-029 | T-API-15, T-API-16, T-API-21 | — |
| FR-030 | T-API-14, T-UI-09 | M-02 |
| FR-031 | T-LOAD-06, T-API-11, T-UI-10 | — |
| FR-033 | T-API-16, T-API-17 | M-09 |
| FR-034 | T-UI-11 | — |
| FR-036 | T-UI-12, T-API-18 | — |
| FR-038 | T-UI-13 | M-12 |
| NFR-004 (laptop) | — | M-03 |
| NFR-006 | T-UI-14, T-INT-01 | — |
| NFR-007 | T-LOAD-01, T-LOAD-07, T-LOAD-12 | — |
| NFR-008 | T-LOAD-06, T-API-09, T-UI-06, T-UI-10 | — |
| NFR-009 | T-INT-03 | M-06 |
| NFR-010 | T-PIPE-01 | test record (Section 10.5) |
| NFR-011 | T-API-16, T-API-17, T-SEC-01 | — |
| NFR-012 | T-LOAD-08 | M-09 |
| NFR-017 | T-API-12 | M-08 |

### 10.5 Test record (NFR-010, SM-03)

A single table kept in `reports/test-record.md` and filled only from executed runs.

| Requirement | Test / check ID | Actual result | Date | Environment | Output reference |
|---|---|---|---|---|---|
| *(one row per Must requirement and per test)* | | *(blank until executed)* | | | |

The pipeline row (T-PIPE-01) stays "not executed" until the real `pytest` output is captured. No regression or pass claim is made before that.

### 10.6 Provisional performance checks

NFR-001 and NFR-002 remain **provisional** until the environment is selected (TO-01, TO-02, TO-14): T-API-22 records p95 for ~20 people-search requests; M-01 records graph render time (median of 5); UI search-to-render time is read from browser developer tools. Results are recorded with the machine specification; none is asserted here.

---

## 11. Local Setup and Demo Procedure

> **Status of commands.** None of the commands below has been executed by the TRD author. Pipeline commands are quoted from the pipeline README **[Reported]**. All other commands are **placeholders** that depend on files not yet written; mark each as verified in the test record only after running it.

### 11.1 Prerequisites

| Prerequisite | Version / note |
|---|---|
| OS | Windows 11 is the pipeline's documented target [Reported]; the demo machine is **Open** (TO-02). |
| Python | 3.10+ [Reported by the pipeline README]; exact version Open (TO-03). |
| Node.js + npm | A current LTS release; exact version Open (TO-03). |
| Neo4j | Edition/version **Open** (TO-01). Before implementation, select a maintained release that supports the documented Cypher syntax, official Python driver compatibility, transactions, and node uniqueness constraints. Relationship-property uniqueness constraints are optional and must be omitted if unsupported. Install method (native Community vs a Docker container for the database only) Open (TO-13). Check the chosen version's documentation for its required Java runtime. No version is claimed as tested. |
| Git, a browser | Chrome, Edge, or Firefox (NFR-013). |

### 11.2 Environment configuration

1. Copy `.env.example` to `.env` (placeholder step).
2. Set `INFONET_NEO4J_PASSWORD` and confirm `INFONET_NEO4J_URI`.
3. Confirm `INFONET_PIPELINE_OUT` points at the existing `out/`. The pipeline need not be re-run: the committed `out/` is the MVP input (A-01, A-07).

### 11.3 Commands (placeholders — UNVERIFIED)

| Step | Command | Status |
|---|---|---|
| Pipeline (optional re-run) | `cd sit-kg-pipeline` → `py -3 -m venv .venv` → `.venv\Scripts\Activate.ps1` → `pip install -r requirements.txt` → `python run_pipeline.py --input data\00_input\sit-kg-scraper-recovery-bundle.zip --output out` | [Reported] |
| Pipeline tests | `pytest -q` (inside `sit-kg-pipeline`) | [Reported]; **result not recorded** (T-PIPE-01) |
| Backend env | `cd backend` → `py -3 -m venv .venv` → activate → `pip install -e ".[dev]"` | UNVERIFIED placeholder |
| Validate | `infonet-load validate` | UNVERIFIED placeholder |
| Load | `infonet-load load` | UNVERIFIED placeholder |
| Start API | `uvicorn infonet_api.main:app --host 127.0.0.1 --port 8000` | UNVERIFIED placeholder |
| Frontend | `cd frontend` → `npm install` → `npm run dev` | UNVERIFIED placeholder |
| Backend tests | `pytest` / `pytest -m integration` | UNVERIFIED placeholder |
| Frontend tests | `npm test` | UNVERIFIED placeholder |

POSIX-shell equivalents (`python3 -m venv`, `source .venv/bin/activate`) are expected to work but are unverified.

### 11.4 Startup order and health checks

| Order | Start | Health check |
|---|---|---|
| 1 | Neo4j | Database reachable on the configured URI (use the install's own status/browser tool). |
| 2 | Loader `validate`, then `load` | Load report shows all checks PASS; counts equal manifest. |
| 3 | API | `GET /api/v1/health` → `{api: up, database: up, data_loaded: true}`. |
| 4 | API data check | `GET /api/v1/summary` counts equal the load report. |
| 5 | Frontend | Open the dev-server URL (default `http://localhost:5173`, to verify); the Dashboard shows the same counts. |

T-INT-03 automates checks 3–4.

### 11.5 Demo flow (about 8 minutes)

| # | Action | Expected | Shows |
|---|---|---|---|
| 1 | Show the loader report (or re-run `validate`). | Counts equal manifest; preserved-uncertainty summary. | UC-08, US-12 |
| 2 | Open the Dashboard. | 47 faculty, 12 support staff, 14 labs, 7 programs; data-status summary. | FR-001, FR-002 |
| 3 | People → search "sumathi". | One result with role text and "Unverified source claim". Open it: claim card, stored resume link labeled as external and unchecked. | US-01, US-09 |
| 4 | Filter "Support Staff". | 12 records; resume shows "Not available in source". | US-02 |
| 5 | Laboratories → open "Param Lab" → follow the department link. | Department page lists 14 labs, 7 programs, 59 people. | US-03, US-07 |
| 6 | Programs → evening program. | Two records, conflict banner with UG/3 years and PG/2 years, "unresolved". Ph.D. shows "Not stated in source". | US-04, US-05 |
| 7 | Graph. | 81 nodes / 80 dashed edges; toggle Person off (22 nodes); tap a node; drawer opens. | US-06 |
| 8 | Data Quality. | The five items, including description vs program table. | FR-032 |
| 9 | About. | Snapshot hash, pipeline version, scope, "Planned" list. | US-16 |
| 10 | Stop the API; reload a page. | Clear error state, not a blank screen. | FR-036 |

### 11.6 Reset

To return to a clean state: stop the API; re-run `infonet-load load` (it prunes stale data and is idempotent). Do not edit the database by hand (DR-06).

---

## 12. Error Handling, Logging, and Troubleshooting

### 12.1 Requirements

| ID | Requirement | Status | Implements |
|---|---|---|---|
| TR-OPS-01 | Backend logging uses the standard `logging` module with timestamp, level, logger name, and message; level from `INFONET_LOG_LEVEL`. | Proposed | NFR-015 |
| TR-OPS-02 | The API logs one line per request (method, path, status, ms) and logs database errors with exception class and a sanitized message. | Proposed | NFR-015 |
| TR-OPS-03 | Injecting a database-down condition produces a logged, human-readable error and a UI error state. | Proposed | NFR-015, FR-036 |
| TR-OPS-04 | The loader logs each step (L1–L13) and each check (V01–V18) with its result, and writes the report of Section 5.8 on success and on failure. | Proposed | FR-028, NFR-009 |
| TR-OPS-05 | `/health` always answers with machine-readable component status so a script or person can see which part is down. | Proposed | NFR-009 |
| TR-OPS-06 | The frontend maps every error code of Section 6.5 to a specific message and logs the code to the browser console in development. No telemetry is sent anywhere. | Proposed | FR-036 |

### 12.2 Troubleshooting

| Symptom | Likely cause | Check / fix |
|---|---|---|
| UI shows "Cannot reach the INFONET API" | API not running, wrong port, or proxy mismatch. | Check `/api/v1/health` directly; confirm `INFONET_API_PORT` and Vite proxy target. |
| API returns `DATABASE_UNAVAILABLE` | Neo4j stopped, wrong URI/credentials. | Start Neo4j; verify `INFONET_NEO4J_*`; read the API log (class and host are logged, not the password). |
| API returns `DATA_NOT_LOADED` | Loader not run, or run against another database. | Run `infonet-load load`; confirm `INFONET_NEO4J_DATABASE`. |
| Loader exits `1` with a count mismatch | `out/` was regenerated or edited so JSONL and manifest disagree. | Read the report; re-run the pipeline cleanly; never edit files by hand. |
| Loader exits `1` on unknown field | Pipeline output gained a field (e.g., after a pipeline change). | Review the field; if legitimate, add it to the catalogue deliberately (a code change), never bypass V06. |
| Loader exits `2` after reconciliation failure | Concurrent writer or a bug. | Previous graph is intact (rollback); inspect the report; re-run. |
| Loader exits `3` | Report directory not writable. | Fix permissions; the load itself succeeded. |
| Browser console shows a CORS error | Origin not in `INFONET_CORS_ORIGINS` and direct API calls used. | Add the origin, or use the dev proxy. |
| Graph area blank | Request failed, or the container had zero height when Cytoscape initialized. | Check Network tab; confirm container height styling; use "Reset view". |
| Search feels slow | Large response or slow database. | Record T-API-22; check Neo4j log; consider the text index (Section 4.6). |
| Port already in use | Another process on 8000 or 5173. | Change `INFONET_API_PORT` / the dev-server port and update CORS and proxy settings. |
| Unknown status shown as "Unrecognised status" | Pipeline emitted a status not in the mapping table. | Review the value; extend the mapping deliberately (Section 4.7). |

---
## 13. Implementation Sequence

Small vertical slices; each ends with something demonstrable. S2 is the first end-to-end thread (database → API → browser).

```mermaid
flowchart LR
    S0["S0 Skeleton + pipeline test record"] --> S1["S1 Neo4j + loader"]
    S1 --> S2["S2 First end-to-end: API + UI shell + people list"]
    S2 --> S3["S3 People complete + entity detail"]
    S3 --> S4["S4 Laboratories, programs, provenance, related"]
    S4 --> S5["S5 Dashboard, About, Data Quality"]
    S4 --> S6["S6 Graph"]
    S5 --> S7["S7 Hardening, docs, demo"]
    S6 --> S7
    S7 --> S8["S8 Optional backlog"]
```

| Slice | Scope | Depends on | Practical acceptance | PRD |
|---|---|---|---|---|
| **S0** Skeleton and baseline | Repo layout (Section 2.5); `.gitignore`, `.env.example`; pipeline copied in unchanged; **execute the pipeline test suite and record the real result**; start the test record; record machine spec. | — | Repo skeleton exists; `reports/test-record.md` holds the pipeline test output exactly as produced (pass or fail); M-10 recorded. | NFR-010, NFR-016, SM-09 |
| **S1** Neo4j and loader | Install Neo4j (TO-01, TO-13); `infonet_common` catalogue; loader checks V01–V18, load steps L1–L13, report; fixtures including broken variants. | S0; TO-01, TO-04 | T-LOAD-01…12 pass; the real output loads; a second run creates nothing and keeps the fingerprint; report counts equal the manifest. | FR-028, NFR-007, DQ-02, DQ-05 |
| **S2** First vertical slice | FastAPI app, settings, error envelope, `/health`, people list endpoint, read-only guards; Vite + TS + Tailwind app, `AppShell`/`NavBar`, strings module, API client, `useApi`, state components; People list page against the real API. | S1 | Browser lists 59 people from the live API; stopping the API shows an error state; T-API-15…18 and T-UI-11/12/13 pass. | FR-004, FR-029, FR-033–034, FR-036–038, NFR-011 |
| **S3** People complete | Search (TR-API-08), category/role filters and facets, sort, `/entities/{id}`, `EntityDetail` (drawer + page), `ResumeLink`, `RoleTitle`, `StatusBadge` + legend, URL state. | S2 | "sumathi" → one result with the unverified qualifier; resume link behaves per TR-FE-12; T-API-02…06, T-UI-02/03/04 pass. | FR-005–009, FR-026, FR-008, FR-030 |
| **S4** Labs, programs, provenance | Laboratory and program endpoints and pages; `ConflictBanner`; `ProvenanceBlock`; related lists; `absent_attributes`; project-notes loading (V17). | S3 | Param Lab → department → a program in ≤ 2 clicks; evening-program conflict shown with both values; Ph.D. "Not stated in source"; T-API-07…14, T-UI-05/06/08/09/14 pass. | FR-010–016, FR-023–025, FR-027, FR-030 |
| **S5** Dashboard, About, Data Quality | `/summary`, `/about`, `/data-quality`; `DashboardStats`, `SourceClaimCard` on the department; Data Quality and About views. | S4 | Dashboard counts equal the manifest; department shows the unverified HOD claim; five DQ items listed; T-API-01/19/20, T-UI-01/10 pass. | FR-001–003, FR-031, FR-032, FR-035, DQ-07, DQ-08 |
| **S6** Graph | `/graph`; `buildElements`; `GraphCanvas` with legend, tap → drawer; then (Should) type toggles, reset, graph search, edge info. | S4 | 81 nodes / 80 dashed edges render; tapping a node opens its detail; T-API-11, T-UI-07, T-INT-01 pass; M-01 recorded. | FR-017–022, NFR-006, UX-06 |
| **S7** Hardening and documentation | Responsive pass; accessibility pass; integration tests T-INT-01…03; timing T-API-22; browser smoke; setup guide followed by a second team member (M-06); demo flow run (M-07); scope-wording review (M-12); complete test record. | S5, S6 | PRD §17 checklist satisfied for all Must items; demo run without failure at least once after the last guide fix. | NFR-004, NFR-005, NFR-009, NFR-010, NFR-013, SM-08 |
| **S8** Optional | CSV export (FR-039); dependency audit; browser e2e (TO-15); separate resume-URL availability check (DV-01, outside the app). | S7 | Only if time remains; each is independent. | FR-039, DV-01 |

**If time is short (OQ-05, TO-09):** S0–S5 plus the Must parts of S6 and S7 are the minimum. Drop in this order: S8; graph extras (FR-018/019/021/022); Data Quality and About views (FR-032, FR-035 — but the HOD claim card, FR-031, stays); phone-width polish; filters and facets. Data-integrity requirements (FR-008, 012, 014, 015, 030, 031; NFR-007, 008, 017) are never dropped.

---

## 14. Technical Decisions

### 14.1 Decision register (Proposed / Assumption)

| ID | Decision | Status | Why |
|---|---|---|---|
| TD-01 | One Python project with three packages (`infonet_common`, `infonet_loader`, `infonet_api`); one virtual environment. | Proposed | Simplest setup (NFR-009) while keeping the API unable to import write code. |
| TD-02 | Load from JSONL; use CSV only as an independent cross-check. | Proposed | JSONL preserves nulls and types; CSV adds an independent check on fidelity. |
| TD-03 | Preserve pipeline IDs as `id`; derive entity type from labels, never from ID prefixes. | Proposed | DR-04; prefixes are not a contract. |
| TD-04 | Shared `:Entity` label plus a type label; observations as `:SourceObservation` nodes with no edges; provenance as properties, not edges. | Proposed | Keeps graph queries and the 81/80 graph exact; makes an HOD edge structurally impossible. |
| TD-05 | Null → absent property; API returns explicit `null` and `missing_fields`. | Proposed | Neo4j cannot store null; "missing is not zero". |
| TD-06 | Replace-semantics upsert, prune of stale managed data, one transaction, in-transaction reconciliation, deterministic fingerprint. | Proposed | Idempotent refresh without manual deletes; mismatch rolls back. |
| TD-07 | Map raw statuses to display codes once in `infonet_common`; API returns raw value and code; UI owns labels. | Proposed | One source of truth; text externalized. |
| TD-08 | Name search: all tokens must be substrings of the lowercased name; whole-query matches rank first. | Proposed | Honorific-tolerant superset of substring match (R-11). |
| TD-09 | Associate the HOD claim with a person by exact `person_name` + `role_title` match at read time; store no edge or foreign key. | Proposed | The claim has no person ID (EN-06); an edge would promote a claim to a fact. |
| TD-10 | Reviewed project-notes sidecar for caveats the data cannot express; labeled "Project note". | Proposed | EN-08, OQ-03; avoids editing records. |
| TD-11 | One `/entities/{id}` detail endpoint for all types; typed list endpoints. | Proposed | The graph and related lists need type-agnostic detail. |
| TD-12 | Whole-graph endpoint with no parameters; type toggles on the client. | Proposed | 81 nodes; no round trips; simplest. |
| TD-13 | Cytoscape built-in `concentric` layout; shape + color per type; dashed inferred edges; Person labels on demand. | Proposed | Deterministic, legible hub-and-spoke (UX-06). |
| TD-14 | URL query string as view state; no global state library. | Proposed | Shareable and reloadable (FR-026); less code. |
| TD-15 | `EntityDetail` hosted by a drawer (`?entity=`) and by `/entities/:id`. | Proposed | UX-04 plus a non-graph relationship route (NFR-006). |
| TD-16 | Single error envelope with stable codes. | Proposed | Consistent UI error handling (FR-036). |
| TD-17 | Read-only enforced in five layers (Section 6.6). | Proposed | FR-033 must be provable. |
| TD-18 | UI strings via a provider/hook over `en.ts`. | Proposed | FR-037 acceptance (altered-string test locale). |
| TD-19 | `RoleTitle` always qualifies HOD text regardless of claim lookup. | Proposed | Fail-safe for FR-008/DQ-04. |
| TD-20 | Loader and API share one local Neo4j user. | Assumption | Community-style single-user setup; revisit under TO-11. |
| TD-21 | Unknown fields fail the load; unknown status values load, warn, and display as `unmapped`. | Proposed | NFR-012 (no extra personal data) without dropping uncertainty. |
| TD-22 | Integration tests use a dedicated test instance, or wipe only with an explicit flag. | Proposed | Protects the demo database. |
| TD-23 | MVP assumes one department; if the manifest reports otherwise the loader warns and the API reports `department_count`. | Assumption | Scope is CSE only; avoids hard-coding counts. |

### 14.2 Open decisions

None of these blocks starting S0; the "needed by" column says when each is needed.

| ID | Open question | Proposed default | Needed by | Related PRD |
|---|---|---|---|---|
| TO-01 | Neo4j edition and version for the demo. Performance thresholds stay provisional until selected. | Latest stable Community-style release the team can install; Cypher kept portable (Section 2.6). Record via `PipelineRun.neo4j_version`. | Start of S1 | OQ-12, A-03, NFR-016 |
| TO-02 | Which machine is the demo/measurement baseline? | The team's primary demo laptop; specs recorded by M-10. | Before any timing is recorded | OQ-12, NFR-016 |
| TO-03 | Exact versions of Python, Node, React, Vite, Tailwind (including its major version), FastAPI, Neo4j driver, Cytoscape; API query timeout; dev-proxy/CORS values. | Pin whatever is installed at S0 in lockfiles; defaults in Section 9.2. | S0 | C-04 |
| TO-04 | How to isolate integration-test data (second local instance vs guarded wipe). | Second local instance if feasible; otherwise guarded wipe (TD-22). | S1 | NFR-007 |
| TO-05 | Where `sit-kg-pipeline/` lives relative to the app repo (copy, sibling folder, or submodule). | Copy unchanged into the repo root. | S0 | DR-05 |
| TO-06 | How the Department detail should read, given that its record carries no status fields (EN-01). | Show "No status recorded in pipeline output"; do not invent a "needs review" status. The PRD owner may prefer to amend §12.2. | Before S5 | FR-023, FR-030 |
| TO-07 | Which optional relationship-property uniqueness constraints are supported by the selected Neo4j version/edition? | Decide after TO-01 by checking official documentation; omit unsupported syntax. This does not block implementation because loader duplicate-ID checks and database read-back reconciliation are mandatory regardless. | S1 | FR-028 |
| TO-08 | Permission to display staff names, roles, and resume URLs (OQ-04). | Local use by team and guide only. | Before any demo beyond team and guide | OQ-04, A-02 |
| TO-09 | Weeks remaining and review milestones (OQ-05). | Build S0–S5 and the Must parts of S6/S7 first; apply the cut order in Section 13. | Before planning S6/S7 | OQ-05, C-01 |
| TO-10 | Search scope (OQ-09). | Keyword/name search only (FR-042 stays Won't). | S2 | OQ-09 |
| TO-11 | Can the API use a read-only database role? | Not assumed; rely on the other four read-only layers. | S1 | NFR-011 |
| TO-12 | Graph layout tuning and fallback if `concentric` is cramped (e.g., `cose`). | Start with `concentric` (TD-13). | S6 | UX-06, R-08 |
| TO-13 | How Neo4j is installed on student machines (native vs Docker for the database only). Docker would not be part of INFONET's deliverable. | Native install; Docker-for-database as the documented fallback. | S1 | R-10, FR-047 |
| TO-14 | Final performance thresholds. | Keep NFR-001/002 provisional until TO-01/TO-02 are fixed. | After TO-01/02 | NFR-001, NFR-002 |
| TO-15 | Browser end-to-end automation. | Not required; manual checks suffice (Could). | S7 | NFR-013 |

---

## 15. Requirement Traceability

"Design" points to the TRD section or technical requirement. "Tests" lists automated tests and manual checks from Section 10. **No test result is claimed anywhere in this document.**

### 15.1 Functional requirements

| PRD ID | Priority | Design | Tests / checks |
|---|---|---|---|
| FR-001 | Must | E-02; TR-FE-02; §7.2 | T-API-01, T-UI-01 |
| FR-002 | Should | E-02 `data_status`; `DashboardStats` | T-API-01, T-UI-01 |
| FR-003 | Should | E-02 `department.description`; §7.2 | T-API-01, T-UI-01 |
| FR-004 | Must | E-04; `EntityList` | T-API-02, T-UI-02 |
| FR-005 | Must | TR-API-08; TD-08 | T-API-03, T-UI-02, T-INT-03 |
| FR-006 | Should | E-04 filters and `facets` | T-API-04 |
| FR-007 | Must | TR-API-10; TR-FE-12; TR-DQ-09 | T-API-05, T-UI-03, M-11 |
| FR-008 | Must | TR-FE-13; TR-DQ-01; TD-09; TD-19 | T-API-06, T-UI-04 |
| FR-009 | Could | E-04 `sort`/`order` | T-API-02 (extend if built) |
| FR-010 | Must | E-05 | T-API-07 |
| FR-011 | Should | E-05 `q`; TR-API-08 | T-API-07 |
| FR-012 | Must | TR-DATA-04; `absent_attributes`; TR-DQ-06 | T-API-07, T-UI-05, M-09 |
| FR-013 | Must | E-06 | T-API-08, T-UI-06 |
| FR-014 | Must | TR-DATA-04; TR-DQ-07 | T-API-08, T-UI-06 |
| FR-015 | Must | TR-DQ-03; `conflict` object; `ConflictBanner` | T-API-09, T-UI-06, T-LOAD-06 |
| FR-016 | Should | E-06 `level` | T-API-10 |
| FR-017 | Must | TR-API-09; TR-FE-10; G-01–G-04; G-13 | T-API-11, T-UI-07, M-01 |
| FR-018 | Should | G-10 | M-01 |
| FR-019 | Should | G-09 | M-01 |
| FR-020 | Must | G-06; TR-FE-08 | T-UI-07, M-01 |
| FR-021 | Should | G-11 | M-01 |
| FR-022 | Should | G-03; G-07; TR-DQ-05 | M-01, M-02 |
| FR-023 | Must | E-07; TR-FE-08 | T-API-12, T-UI-08 |
| FR-024 | Must | `Provenance`; `ProvenanceBlock` | T-API-12, T-UI-08, M-08 |
| FR-025 | Must | `RelatedGroup`; TR-FE-11 | T-API-13, T-UI-08, T-UI-14, T-INT-01 |
| FR-026 | Should | TR-FE-03; TD-15 | T-UI-08, M-07 |
| FR-027 | Could | `ProvenanceBlock` hash expand | T-UI-08 |
| FR-028 | Must | §5; TR-LOAD-01–07 | T-LOAD-01, T-LOAD-02, T-LOAD-09, T-INT-02 |
| FR-029 | Must | §6; TR-API-01–11 | T-API-15, T-API-16, T-API-21 |
| FR-030 | Must | §4.7; TR-API-03; TR-FE-07; §8.9 | T-API-14, T-UI-09, M-02 |
| FR-031 | Must | TR-DQ-01, TR-DQ-02; `SourceClaimCard`; §8.2 | T-LOAD-06, T-API-11, T-UI-10 |
| FR-032 | Should | E-09; DQI-01…05 | T-API-20 |
| FR-033 | Must | TR-API-06; TR-SEC-03; TR-FE-15 | T-API-16, T-API-17, M-09 |
| FR-034 | Must | TR-FE-02 | T-UI-11 |
| FR-035 | Should | E-03; TR-FE-16 | T-API-19 |
| FR-036 | Must | TR-FE-05; §7.5 | T-UI-12, T-API-18 |
| FR-037 | Should | TR-FE-06; TD-18 | T-UI-13 |
| FR-038 | Must | TR-FE-06 | T-UI-13, M-12 |
| FR-039 | Could | TR-FE-17 | none until built |
| FR-040–FR-047 | Won't | TR-ARCH-06 | M-12 |

### 15.2 Non-functional requirements

| PRD ID | Priority | Design | Tests / checks |
|---|---|---|---|
| NFR-001 | Should (provisional) | TR-API-07; §10.6 | T-API-22 |
| NFR-002 | Should (provisional) | G-04; §10.6 | M-01 |
| NFR-003 | Could | No technical requirement; informal check outside the build | — |
| NFR-004 | Must (laptop) / Should (phone) | TR-FE-09; §7.6 | M-03, M-04 |
| NFR-005 | Should | TR-FE-14 | M-05 |
| NFR-006 | Must | TR-FE-11; G-12; §7.8 | T-UI-14, T-INT-01 |
| NFR-007 | Must | §5.4; TR-LOAD-03 | T-LOAD-01, T-LOAD-07, T-LOAD-12 |
| NFR-008 | Must | TR-DQ-01–05; TR-LOAD-05 | T-LOAD-06, T-API-09, T-UI-06, T-UI-10 |
| NFR-009 | Must | §11; TR-OPS-05 | M-06, T-INT-03 |
| NFR-010 | Must | §10 | T-PIPE-01; §10.5 test record |
| NFR-011 | Must | §9; TR-API-06 | T-API-16, T-API-17, T-SEC-01 |
| NFR-012 | Must | TR-SEC-06; V06 | T-LOAD-08, M-09 |
| NFR-013 | Should | §7 (standard web APIs only) | M-01 |
| NFR-014 | Should | TR-ARCH-05; §4.10 | Design review against §4.10 |
| NFR-015 | Should | TR-OPS-01–03 | T-API-18 |
| NFR-016 | Should | §10.2; M-10 | M-10 |
| NFR-017 | Must | `Provenance`; TR-API-03 | T-API-12, M-08 |
| NFR-018 | Should | TR-FE-06 | T-UI-13 |

### 15.3 Data, data-quality, and UX requirements

| PRD ID | Design | Tests / checks |
|---|---|---|
| DR-01 | §5.3; TR-LOAD-04 | T-LOAD-01 |
| DR-02 | TR-DATA-05 | T-API-12, T-API-14 |
| DR-03 | §4.8 | T-LOAD-06 |
| DR-04 | TR-DATA-01; TD-03 | T-LOAD-10 |
| DR-05 | TR-LOAD-06 | T-LOAD-11 |
| DR-06 | TR-LOAD-07; §5.5 | T-API-16, M-09 |
| DR-07 | `PipelineRun`; E-03 | T-API-19 |
| DR-08 | V06; TR-SEC-06 | T-LOAD-08 |
| DR-09 | TR-API-10; TR-FE-12 | T-UI-03 |
| DQ-01 | §4.7; §8.9 | T-UI-09, M-02 |
| DQ-02 | TR-DQ-03; TR-LOAD-04 | T-LOAD-06, T-API-09 |
| DQ-03 | TR-DQ-02 | T-LOAD-06, T-API-11 |
| DQ-04 | TR-FE-13 | T-UI-04 |
| DQ-05 | V01–V17; §5.7 | T-LOAD-03, T-LOAD-04, T-LOAD-05, T-LOAD-09 |
| DQ-06 | Phase 2; not an MVP deliverable | — |
| DQ-07 | TR-FE-16; §8.6 | M-12, T-API-19 |
| DQ-08 | §8.4; PN-03; DQI-05 | T-API-20 |
| UX-01, UX-02 | TR-FE-02; §7.2 (`/` is the Dashboard) | T-UI-11 |
| UX-03 | `SearchBox` on directories; G-11 | T-UI-02, M-01 |
| UX-04 | TR-FE-08 | T-UI-08 |
| UX-05 | TR-FE-07 | T-UI-09 |
| UX-06 | G-04, G-05, G-09 | M-01 |
| UX-07 | TR-DQ-07; TR-API-04 | T-UI-05, T-UI-06 |
| UX-08 | TR-FE-16 | M-12 |
| UX-09 | TR-FE-09 | M-03, M-04 |
| UX-10 | TR-FE-05 | T-UI-12 |
| DV-01 (resume-URL availability) | Not implemented in the MVP; any result must be stored separately from source records (DR-09) | — |

### 15.4 Success metrics and open questions

| PRD ID | Treatment |
|---|---|
| SM-01 | T-LOAD-02, T-INT-02 |
| SM-02 | T-LOAD-06, T-API-09, T-UI-06, T-UI-10 |
| SM-03 | §10.4 and §10.5 |
| SM-04 | T-API-03 (ten sampled names) |
| SM-05 | Optional informal check; no technical requirement |
| SM-06 | T-API-22, M-01 (provisional) |
| SM-07 | M-08 |
| SM-08 | M-07, T-INT-03 |
| SM-09 | T-PIPE-01 |
| OQ-01, OQ-02, OQ-03 | §8.2, §8.3, §8.4 (unresolved, non-blocking) |
| OQ-04 | TO-08, TR-SEC-10 |
| OQ-05 | TO-09; §13 cut order |
| OQ-06 | Outside this TRD (presentation text); M-12 reviews UI/docs wording |
| OQ-07 | Snapshot frozen: the committed `out/` is the MVP input (§11.2) |
| OQ-08 | Hub-and-spoke graph retained as decided: §4.1, G-04, TR-DQ-06 |
| OQ-09 | TO-10 |
| OQ-10 | Category from `person_category`; role text always shown (TR-FE-13 and §4.3) |
| OQ-11 | Ph.D. record included with "Not stated in source" fields and PN-02 |
| OQ-12 | TO-01, TO-02, TO-14 |
| OQ-13 | Not a technical decision (PRD approver) |
| OQ-14 | Outside the MVP (DV-01) |

### 15.5 User stories, use cases, and needs

| Story | Via | Tests / checks |
|---|---|---|
| US-01 | FR-004, 005, 007, 024 | T-API-03, T-UI-02, T-UI-03 |
| US-02 | FR-006 | T-API-04 |
| US-03 | FR-010, 012, 025 | T-API-07, T-UI-08 |
| US-04 | FR-013, 014 | T-API-08, T-UI-06 |
| US-05 | FR-015 | T-API-09, T-UI-06 |
| US-06 | FR-017, 019, 020 | T-API-11, T-UI-07, M-01 |
| US-07 | FR-025 | T-UI-08, T-INT-01 |
| US-08 | FR-024 | T-API-12, T-UI-08, M-08 |
| US-09 | FR-008, 031 | T-API-06, T-UI-04, T-UI-10 |
| US-10 | FR-001 (Must); FR-002, 003 (Should) | T-API-01, T-UI-01 |
| US-11 | FR-030 | T-UI-09, M-02 |
| US-12 | FR-028, NFR-007 | T-LOAD-01, T-LOAD-02 |
| US-13 | NFR-004 | M-04 |
| US-14 | FR-026 | T-UI-08 |
| US-15 | FR-005, 017, 023 | T-API-03, T-UI-07, T-UI-08 |
| US-16 | FR-035, 038 | T-API-19, M-12 |

Use cases UC-01–UC-09 are covered through their functional requirements: UC-01 (FR-004, 005, 007, 024), UC-02 (FR-006), UC-03 (FR-010, 024), UC-04 (FR-013–015), UC-05 (FR-017, 019, 020, 025), UC-06 (FR-031), UC-07 (FR-001, 002), UC-08 (FR-028, NFR-007; Section 5), UC-09 (NFR-004; Section 11.5). Needs UN-01–UN-09 trace through the same requirements exactly as in PRD §10.1; this TRD adds no new user needs.


---

## Revision Summary (2026-10-25)

- Made V05 type-aware: Department is validated against its actual schema, with `not_recorded` used only as API/UI display metadata.
- Clarified that the API is read-only for browser requests while the loader may read Neo4j for preflight checks and reconciliation; the loader remains the only application writer and the browser never connects directly to Neo4j.
- Defined an explicit `:InfonetManaged` ownership boundary, preflight collision failures, and narrowly scoped stale-data pruning with transaction rollback. Added T-LOAD-13 for unrelated-data preservation and unmanaged ID collisions.
- Made relationship-property uniqueness constraints optional and version-dependent; loader duplicate checks and database read-back reconciliation remain mandatory. Neo4j version remains unresolved and no commands are claimed tested.
- Aligned provenance caveats, HOD/conflict preservation, missing laboratory evidence, page-level source URLs, and unverified resume links.
- Distinguished Must-completion tests from non-blocking Should/Could refinements and preserved the pipeline test suite as not executed.
