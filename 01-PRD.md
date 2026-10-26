# INFONET — Product Requirements Document (PRD)

**INFONET — College Information Management System**
*A Multilingual College Knowledge Graph for Information Management*

Siddaganga Institute of Technology (SIT), Tumakuru, Karnataka, India
Department of Computer Science and Engineering (CSE)

---

## 1. Document Purpose, Version, and Status

### 1.1 Purpose

This PRD defines what INFONET should be, for whom, and how success will be judged. It separates the **long-term vision** (from the first-review presentation) from a **realistic initial MVP** grounded in the data and code that actually exist today. It is the input to the next document, `02-TRD.md`. It deliberately contains no source code, schemas, database scripts, mockups, or deployment configuration.

### 1.2 Document control

| Field | Value |
|---|---|
| Document | `01-PRD.md` |
| Version | 0.3 (consistency pass; supersedes 0.2) |
| Date | 2026-10-25 |
| Status | **DRAFT — not frozen.** Awaiting the PRD-freeze decisions in Section 18.1. The HOD claim, the evening-program conflict, and the department-text discrepancy are deliberately left unresolved and do **not** block the MVP. |
| Project team (from `Mini_Updated.pptx`, slide 1) | Sharadhi H N (1SI24CS163), Sadiq B K (1SI24CS147), Sandesh L B (1SI24CS150), Shubham Patil (1SI24CS170) |
| Project guide (from slide 1) | Dr. Srinivas K, Dept. of CSE, SIT, Tumakuru (designation left blank in the presentation) |
| Approvals | **None recorded.** No stakeholder, guide, or institutional approval is claimed anywhere in this document. |
| Revision |  v0.3 resolves final consistency issues around provisional search timing, record-level provenance wording, and the status of environment selection. See the Revision Summary at the end. |

### 1.3 How to read statement types

To keep evidence separate from intent, the document tags statements where it matters:

| Tag | Meaning |
|---|---|
| **[Verified]** | Checked directly against the supplied artifacts (`Mini_Updated.pptx`, `sit-kg-pipeline.zip`) while writing this PRD. |
| **[Reported]** | Stated in an artifact's own documentation (e.g., the pipeline README) but not independently re-executed or re-derived by the PRD author. |
| **[Proposed]** | A decision or requirement proposed by this PRD; not yet confirmed. |
| **[Assumption]** | Believed true for planning; needs confirmation (Section 15). |
| **[Open]** | Unresolved; recorded in Section 18. |

### 1.4 What was inspected

- `Mini_Updated.pptx` — 15 slides (introduction, literature survey, limitations, problem statement, objectives, architecture diagram, applications, technology list, 12-week plan, conclusion, references). Text and the architecture image on slide 9 were read.
- `sit-kg-pipeline.zip` — README, source modules (`pipeline.py`, `normalize.py`, `validation.py`, `hashing.py`, `io_utils.py`, `report.py`), test files, the bundled input zip, and a previously generated `out/` directory (raw-immutable extract, normalized entities/relationships/source observations, validation report, run manifest). Row counts and field values quoted below were recomputed from the CSV/JSONL outputs. The 30 test functions were counted statically; **the test suite was not executed** by the PRD author. This PRD therefore makes **no claim that the tests pass**; the implementation team must execute them and record the actual result (NFR-010, SM-09).

---

## 2. Executive Summary

Information about a college — people, departments, laboratories, programs, clubs, events, learning materials — usually lives in separate places even though it is highly connected. INFONET proposes a college-level **knowledge graph** that makes those connections explorable through a web interface, eventually in English, Kannada, and Hindi, with NLP-assisted extraction and administrator maintenance.

**Where the project actually stands.** The only implemented artifact is a Python **normalization pipeline** (Stage 1). It converts a salvaged scrape of one saved HTML snapshot of the SIT CSE department page into validated entity, relationship, and source-observation files. **[Verified]** its output contains 1 department, 59 people (47 faculty + 12 support staff), 14 laboratories, 7 program records (6 distinct program names), 1 unverified Head-of-Department claim, and 1 preserved program conflict. Neo4j, FastAPI, React, the graph UI, multilingual UI, NLP extraction, and authentication are **not implemented**.

**What the MVP is.** A local, read-only, English-language web application for exploring the CSE dataset: a dashboard, searchable people directory, laboratory directory, program directory, an interactive graph, and an entity detail panel with source evidence. Its defining product principle is **honest data presentation**: every inferred link, unverified claim, conflict, and missing value is shown as such, never silently resolved.

**An important honest observation.** Because every relationship in the current data connects an entity to the single CSE department node, the MVP graph is a **hub-and-spoke structure** (81 nodes, 80 edges, calculated from the verified counts). Its value is therefore in exploration, provenance, and data-quality transparency, plus a proven foundation that scales — not in rich multi-hop discovery. Richer relationships (faculty↔labs, faculty↔subjects, clubs↔events) require data that does not exist yet (Section 16).

**What is deferred.** Chatbot/RAG, recommendations, large-scale scraping, NLP automation, full multilingual content, authentication/admin workflows, other departments, and production deployment — each with a reconsideration phase in Section 16.

---

## 3. Project Background and Problem Statement

### 3.1 Background

The presentation (slides 2, 6, 7) states that colleges maintain information on departments, faculty, subjects, laboratories, clubs, events, and study resources in separate places, and that existing educational knowledge-graph work tends to focus on specific subjects, learning applications, or recommendations with limited, hard-to-extend data scope. It identifies a research gap: an integrated college-level graph linking academic and extracurricular information (slide 5).

### 3.2 Problem statement

Someone who wants to know "who works in CSE, what labs and programs does the department have, and how do they relate?" must currently read a long department web page. That page mixes roles, labs, and programs in prose, tabs, and tables; it offers no relationship view; and nothing on it indicates which facts are firmly established versus inferred from page layout.

INFONET addresses this by structuring the information as connected entities and exposing it through search, directories, and a graph — while keeping the uncertainty in the underlying data visible.

### 3.3 Current data situation **[Verified unless tagged]**

| Aspect | Finding |
|---|---|
| Source coverage | Every normalized record traces to **one** saved HTML snapshot of the CSE department page (`https://sit.ac.in/best-engineering-college-in-bangalore-for-computer-science/`), identified by SHA-256 `3607b50f…7234a9`. The pipeline reports a hash-integrity check against this value **[Reported]**. |
| Normalized entities | 1 department, 59 people, 14 laboratories, 7 program records. |
| Normalized relationships | 59 person→department, 14 department→laboratory, 7 department→program. All carry `confidence_status = inferred_from_cse_department_page_needs_review`. |
| Review status of records | All 59 people carry `extraction_status = derived_from_saved_snapshot_needs_review`; every entity has `department_link_status = inferred_…_needs_review`. No record in the dataset is marked independently verified. |
| Provenance gap | In the bundle's `raw-original.zip`, `faculty.jsonl` and `hod_claims.jsonl` are 0 bytes. The 47 faculty records and the HOD claim were derived by an ad hoc extraction from the HTML snapshot; no parser code in the bundle reproduces them **[Reported by the pipeline's validation report; 0-byte files confirmed]**. |
| Raw vs. derived program rows | Raw `programs.jsonl` has 6 records; the normalized set has 7. The extra record is the Ph.D. row, which has no counterpart in raw `programs.jsonl` and therefore rests on the snapshot-derived extraction only. |
| Laboratories | Raw `laboratories.jsonl` holds 1 record whose text is a sentence listing fourteen lab names; the 14 laboratory entities were produced by splitting that sentence. Lab entities carry **name only** (no equipment, location, in-charge, or description attributes). |
| Resume URLs | 47 of 59 people records carry a stored resume URL; none of the 12 support-staff records does. The bundle describes these as source URLs, not downloaded or verified content. **No URL destination has been checked** by the PRD author, and the pipeline makes no network requests **[Reported]**. Availability is unknown. |
| Other departments | Raw `department_candidates.jsonl` lists 17 *proposed* department candidates (incl. CSE) and `page_observations.jsonl` lists 30 page-fetch observations (24 department pages, 2 homepage, 2 department-listing, 2 blocked by robots rules). **Only CSE was normalized.** No other department has entities in the normalized output. |
| Missing attributes | No email or phone numbers for people; no research interests, subjects taught, or publications; no lab-to-person or person-to-program relationships; no subjects/courses; no clubs, events, or study resources. |

### 3.4 Known uncertainty (must be preserved, not resolved)

1. **Evening program conflict.** "B.E. Computer Science and Engineering (Evening Program for Working Professionals)" appears twice: under **UG** with intake 18 and duration **3 years**, and under **PG** with intake 18 and duration **2 years**. Both records are kept, share `conflict_group = PROG-CONFLICT-001`, and the conflict record has `resolution_status = unresolved_preserved_both`.
2. **Unverified HOD claim.** "Dr. R Sumathi" is labeled "Professor & HOD" in the page's faculty directory. The pipeline stores this as a source observation (`claim_status = source_claim_needs_independent_verification`, `claim_promoted_to_relationship = False`). No HOD relationship exists in the graph data.
3. **Department summary vs. program table.** The department description text says the department "currently offers three autonomous programs" with a "present intake of 240", while the program table lists several program records (e.g., 240 + 60 + 60 UG seats in three B.E. rows, plus evening, M.Tech, and Ph.D. rows). The relationship between these statements is **not established** by the data and is recorded as an open question (OQ-03); the MVP must display both as stated and must not reconcile them.
4. **Inferred department links.** Person/lab/program-to-department links are inferred from page context, not from an explicit structural link on the site.

---

## 4. Product Vision and Goals

### 4.1 Long-term vision (preserved from the presentation)

A unified, college-level knowledge graph at SIT connecting faculty, departments, subjects, laboratories, clubs, events, extracurricular activities, and study resources; with meaningful relationships among them; an interactive web interface; access in English, Kannada, and Hindi; NLP-assisted extraction of entities and relationships from institutional text; and administrative capabilities for maintaining the information. Neo4j is the intended graph database; React, FastAPI, and Python the intended stack.

> The long-term vision is a direction, not a first-release promise. Nothing in it is claimed as delivered.

### 4.2 MVP vision

> "A student or visitor can open INFONET on a laptop, find any CSE faculty or staff member, laboratory, or program, see how they connect in a graph, and always see where each fact came from and how much it can be trusted."

### 4.3 Goals

| ID | Goal | Layer |
|---|---|---|
| G-01 | Make the CSE dataset findable: search and browse people, labs, and programs in under a few interactions. | MVP |
| G-02 | Make relationships visible and navigable through an interactive graph. | MVP |
| G-03 | Make data trustworthiness visible: provenance, inferred links, unverified claims, conflicts, and gaps are first-class in the UI. | MVP |
| G-04 | Establish a reproducible path from pipeline output to a Neo4j graph to a working application, demonstrable locally. | MVP |
| G-05 | Keep the architecture extensible to more departments, entity types, and languages. | MVP design principle / Future |
| G-06 | Multilingual (English, Kannada, Hindi) access to the same knowledge. | Future |
| G-07 | NLP-assisted extraction from institutional text. | Future |
| G-08 | Administrator maintenance of institutional information. | Future |
| G-09 | College-wide coverage (other departments, subjects, clubs, events, study resources). | Future |

### 4.4 Non-goals for the MVP

Answering natural-language questions with generated text, recommending anything to anyone, editing data in the UI, authenticating users, or covering any department other than CSE.

---

## 5. Target Users and User Personas

### 5.1 User groups

| Group | MVP status | Rationale |
|---|---|---|
| **Students** (current or prospective, looking for faculty, labs, programs) | **Primary MVP user** | Slide 10 centers student use; the data directly answers their questions. |
| **Visitors / public** (parents, applicants, external collaborators) | **Primary MVP user** | The data comes from a public page; needs are similar to students' but with less context. |
| **Faculty members** | **Secondary MVP user** | Can use the directory and graph; the dataset has no research-interest or subject data, so benefit is limited today. |
| **Project evaluators** (guide, review panel) | **MVP stakeholder / demo audience** | They judge the project; their needs shape the demo path and the data-transparency features. (Not a product persona in the long term.) |
| **Data steward** (a project team member who runs the pipeline and loads the graph) | **MVP operator (non-end-user)** | Needs reproducible load and count reconciliation. |
| **Administrators** (college staff maintaining content) | **Future** | Slides 8, 10, 11 envision this; requires authentication/RBAC and write workflows, deferred. |

### 5.2 Illustrative personas

*These are fictional composites to guide design. They are not based on user research. [Assumption]*

| Persona | Description | Main goals | Pain point today |
|---|---|---|---|
| **Student ("Second-year CSE student")** | Needs to find a specific faculty member's role and resume, and wants to know what labs the department has. | Find a person fast; see the department's labs. | Must scan a long page with tabbed directories. |
| **Visitor ("Prospective applicant's parent")** | Wants to know which B.E. programs CSE offers, intake, and duration. | Compare programs; understand the evening program. | Program information is in a table and prose; conflicting details are not flagged. |
| **Faculty member** | Curious how the department's units and people are represented. | Browse the department's structure. | No relationship view exists. |
| **Evaluator** | Reviewing the mini-project; needs to see what is real and what is planned. | Confirm the data is genuine, sourced, and honestly labeled. | Graph demos often hide data-quality issues. |
| **Data steward (team member)** | Maintains the pipeline-to-graph load. | Reload data and confirm nothing was lost or silently changed. | Manual import is error-prone. |

---

## 6. User Needs and Key Use Cases

### 6.1 User needs

| ID | Need | Users |
|---|---|---|
| UN-01 | Find a faculty or staff member and see their role. | Student, Visitor, Faculty |
| UN-02 | See which laboratories the department has. | Student, Visitor |
| UN-03 | See which academic programs the department offers, with level, intake, and duration where known. | Student, Visitor |
| UN-04 | Understand how people, labs, programs, and the department are connected. | All |
| UN-05 | Know how reliable a displayed fact is: inferred, unverified, conflicting, or missing. | All; Evaluator especially |
| UN-06 | Get a quick overview of the department and its dataset. | All |
| UN-07 | See the source of any displayed fact and be able to check it. | Evaluator, Student, Data steward |
| UN-08 | Use the application comfortably on a laptop (and acceptably on a phone) during a demonstration. | All |
| UN-09 | Reload pipeline output into the graph and confirm correctness. | Data steward |

### 6.2 Key use cases

| ID | Use case | Needs |
|---|---|---|
| UC-01 | Look up a person by name, see role, department, resume link, and source evidence. | UN-01, UN-07 |
| UC-02 | Filter the people directory by category (Professor / Associate Professor / Assistant Professor / Support Staff). | UN-01 |
| UC-03 | Browse laboratories and open one to see its department link and source. | UN-02, UN-07 |
| UC-04 | Browse programs; view the evening-program conflict clearly shown with both observations. | UN-03, UN-05 |
| UC-05 | Explore the graph, filter by entity type, click a node, and navigate to related entities. | UN-04 |
| UC-06 | Inspect the HOD claim and see that it is an unverified source claim, not a confirmed fact. | UN-05, UN-07 |
| UC-07 | View the dashboard for counts and a summary of open data-quality flags. | UN-06, UN-05 |
| UC-08 | Reload pipeline output into Neo4j and verify counts match the pipeline manifest. | UN-09 |
| UC-09 | Run the demonstration on a laptop, optionally viewed on a phone-width screen. | UN-08 |

---

## 7. Functional Requirements

**Priority legend (for the MVP):** **Must** = required for MVP completion; **Should** = important, include unless time-constrained; **Could** = desirable if capacity remains; **Won't** = explicitly excluded from the MVP.

All acceptance criteria are written to be testable against the dataset described in Section 3.3. Counts such as 59 or 14 reflect the *current* verified dataset; the requirement is that the UI matches the loaded data (not that numbers are hard-coded).

**Right-sizing note (v0.2).** *Must* is reserved for the core: dashboard counts, the three directories, basic name search, the graph with node-to-detail navigation, entity detail with source provenance, explicit uncertainty/conflict indicators, a read-only API, a repeatable Neo4j import, and a reproducible local demo. Data-integrity requirements stay *Must*. Convenience, polish, and extra evaluation work are *Should* or *Could*, and may be dropped without failing the MVP. Performance and usability thresholds are **provisional** until the reference environment and remaining time are confirmed (OQ-05, OQ-12).

### 7.1 Dashboard

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-001 | The dashboard shall show the department name and counts of faculty, support staff, laboratories, and program records, computed from the loaded graph data. | Must | UN-06: quick overview. | With the current dataset, the dashboard displays 47 faculty, 12 support staff, 14 laboratories, and 7 program records, and these equal the counts in `run_manifest.json`. After loading a different test dataset, the numbers change accordingly (no hard-coding). | FR-028, FR-029 |
| FR-002 | The dashboard shall show a data-status summary: number of records flagged as inferred, number of unverified claims, number of conflicts. | Should | UN-05: trust at a glance (the core uncertainty display is already required by Must FR-015, FR-030, FR-031). | The panel shows 1 unverified claim and 1 conflict, and the count of inferred links (80 relationships with inferred status in the current dataset). Items link to the relevant detail view where one exists. | FR-023–FR-026 |
| FR-003 | The dashboard shall present the department description and a link to the source page. | Should | UN-06, UN-07. | The description text matches the `description` field of the department record, and the source link opens the recorded `source_url`. | FR-029 |

### 7.2 People directory (faculty and staff)

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-004 | The system shall list all people records with name, role title as stated in the source, and category. | Must | UN-01. | The list contains 59 entries (47 faculty + 12 support staff) with no duplicates; each row shows name, role title, and category. | FR-029 |
| FR-005 | The system shall provide name search over people (case-insensitive substring match). | Must | UN-01: finding a person quickly. | Searching "sumathi" returns Dr. R Sumathi; "akshatha" returns Dr. Akshatha Y; a string matching no record shows an explicit "no results" state; results appear without a page reload and, as a **provisional** target, within 1 second on the team's recorded demo machine (NFR-001). | FR-004 |
| FR-006 | The system shall filter people by category (Professor, Associate Professor, Assistant Professor, Support Staff) and by role title. | Should | UC-02 (basic name search, FR-005, already meets the core need). | Category filter counts equal the pipeline distribution: 4 Professor (incl. the record labeled "Professor & HOD"), 5 Associate Professor, 38 Assistant Professor, 12 Support Staff. Combining a filter with a search narrows results correctly. | FR-004 |
| FR-007 | The system shall display each person's **stored** resume URL as an external link where one exists, and an explicit "Not available in source" indicator where none is stored. The link shall be labeled as an external source link, shall open in a new tab, and the application shall not state or imply that the destination is reachable or has been verified. If a destination is unavailable, INFONET itself shall remain fully usable. | Must | UN-01, UN-05: no silent gaps; honest about unverified links. | The 47 people with a stored URL show a link whose target equals the stored value; the 12 support-staff records show the indicator and no link. Links open in a new tab with `noopener`. No UI text claims a link has been checked. A test using a deliberately unreachable URL shows the INFONET page unaffected. URL availability checking is a **separate** validation activity (DV-01, Section 12.4). | FR-004 |
| FR-008 | The system shall display the person's role title exactly as extracted from the source, without normalizing "HOD" into a confirmed designation. | Must | Avoids converting an unverified claim into fact. | The record for Dr. R Sumathi displays the stated role text together with the unverified-claim indicator (FR-024); no UI element anywhere calls her "Head of Department" without that qualification. | FR-024 |
| FR-009 | The system shall allow sorting the people list by name. | Could | Convenience. | Selecting sort orders the list alphabetically (A→Z and Z→A) for all 59 entries. | FR-004 |

### 7.3 Laboratory directory

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-010 | The system shall list all laboratories with their names and linked department. | Must | UN-02. | The list shows exactly 14 laboratories, including (for example) "Param Lab", "Linux Lab", and "Abdul Kalam Lab", each linked to the CSE department. | FR-029 |
| FR-011 | The system shall provide name search over laboratories. | Should | UN-02. | Searching "computer centre" returns the three entries whose names contain it (Bhaskara, Aryabhata, Rohini); a non-matching query shows a "no results" state. | FR-010 |
| FR-012 | The laboratory view shall show only attributes present in the data and shall not display invented details (equipment, location, in-charge). Absent attributes shall be indicated as not available in the dataset. | Must | Prevents invented data. | In a review of every laboratory detail view, all displayed attribute values are traceable to a field in the loaded record; reviewers find zero fabricated fields. | FR-023 |

### 7.4 Academic program directory

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-013 | The system shall list all program records with name, level (UG/PG/Research), intake, and duration as stated. | Must | UN-03. | The list shows 7 records. For "B.E. Computer Science and Engineering" it shows UG, intake 240, 4 years; for "M.Tech. – Computer Science and Engineering" it shows PG, intake 6 (stored as "06" in the source), 2 years. | FR-029 |
| FR-014 | Missing program attributes shall be displayed as "Not stated in source". | Must | UN-05. | The Ph.D. record shows "Not stated in source" for both intake and duration (these fields are blank in the data). | FR-013 |
| FR-015 | The two evening-program records shall be displayed together with a visible conflict indicator showing both observations (UG / 3 years and PG / 2 years) and the text "unresolved". The UI shall not choose a value. | Must | UN-05: preserve uncertainty; UC-04. | On the program list and on each of the two records' detail views, the conflict banner is present and lists both values; no view shows a single resolved duration or level for the evening program. | FR-025 |
| FR-016 | The system shall filter programs by level. | Should | UN-03. | Filtering by UG shows 4 records, PG shows 2, Research shows 1 (counts from the current dataset; the evening program appears under both UG and PG because both conflicting records exist). | FR-013 |

### 7.5 Knowledge graph exploration

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-017 | The system shall render an interactive graph of supported entity types (Department, Person, Laboratory, Program) and their relationships from the loaded data. The MVP baseline is the existing **hub-and-spoke** structure; no relationship type absent from the loaded data (e.g., faculty–laboratory, faculty–subject) shall be created or displayed. | Must | G-02, UN-04. | The full graph renders 81 nodes and 80 edges for the current dataset (or a clearly stated, user-controllable subset), with nodes visually distinguished by entity type and a legend. An automated check confirms that the set of displayed relationship types equals the set present in the loaded data. | FR-028, FR-029 |
| FR-018 | The graph shall support zoom and pan, and should also support node dragging (or equivalent) and a "reset view" control. | Should | Usability; zoom/pan are expected defaults of the chosen graph library, so effort is low but they are not independently mandatory. | Each control produces the expected effect in a manual test; reset returns to the initial layout in one action. | FR-017 |
| FR-019 | The user shall be able to show/hide entity types in the graph. | Should | Reduces clutter (59 person nodes dominate). | Hiding "Person" removes all 59 person nodes and their edges; showing it restores them. | FR-017 |
| FR-020 | Selecting a graph node shall open the entity detail panel for that entity. | Must | UC-05. | Clicking any of the 81 nodes opens a panel whose title equals the node's name. | FR-017, FR-021 |
| FR-021 | The graph shall support focusing on a node from search (type a name, graph centers/highlights it). | Should | Links directory and graph. | Searching "Param Lab" in the graph search highlights that node and centers it in the viewport. | FR-017 |
| FR-022 | The graph shall display edges' confidence status (inferred) via a distinct visual encoding and a legend entry, and edge selection shall show the relationship's status and source. | Should | UN-05 (node/edge status is also required by Must FR-030). | All 80 edges render in the "inferred – needs review" style; selecting an edge shows its `confidence_status` and source URL. | FR-017 |

### 7.6 Entity detail and navigation

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-023 | The detail panel shall show the entity's available attributes and a status badge drawn from the status taxonomy (Section 12.2). | Must | UN-05. | For each of the four entity types, the panel shows every non-empty field defined for that type; the badge matches the stored statuses. | FR-029 |
| FR-024 | The detail panel shall show source evidence: the recorded source URL, source-section/provenance information, extraction status, and stored evidence text where it exists (people and programs). | Must | UN-07; Slide 1/5 emphasis on trusted, structured information. | For Dr. Akshatha Y, the panel shows the recorded source URL, section "faculty", the stored evidence text "Dr. Akshatha Y — Assistant Professor; Resume: …", and the extraction status. For laboratories (which have no evidence-text field), the panel shows the available section and extraction-method information and states that no evidence text is stored. If a record has only a shared page-level source URL rather than a record-specific URL, the UI labels it as the recorded page source; it does not invent a more specific URL. URL reachability is not implied. | FR-023 |
| FR-025 | The detail panel shall list related entities, each navigable in one click (e.g., from a laboratory to the department; from the department to its labs, programs, and people). | Must | UN-04, G-02. | From Param Lab, one click reaches the CSE department; from the department, the related lists show 14 labs, 7 programs, 59 people; clicking an item opens its detail panel. | FR-023 |
| FR-026 | Each entity detail view shall have a shareable URL (deep link) that reopens the same entity. | Should | Demo reliability; sharing. | Copying the URL of an open detail view into a new browser tab opens the same entity. | FR-023 |
| FR-027 | The detail panel shall show the stored source-snapshot identifier (content hash, abbreviated) and make the full value available. | Could | UN-07 for evaluators/data steward. | The abbreviated hash shown matches the first 8 characters of the record's `content_hash`; the full value is visible on expansion. | FR-023 |

### 7.7 Data-quality presentation

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-028 | **Graph load.** The project shall provide a repeatable procedure to load the pipeline's normalized output into Neo4j and report loaded counts. | Must | G-04, UN-09. | After a load of the current output, reported counts equal: 1 department, 59 people, 14 laboratories, 7 programs, 59 + 14 + 7 relationships; re-running the load does not create duplicates. | Pipeline output (exists); **Neo4j importer (not implemented)** |
| FR-029 | **Read-only API.** The backend shall expose read-only endpoints sufficient for FR-001 to FR-027: summaries, list/search of each entity type, entity detail with relationships and evidence, and graph data. | Must | Required to connect UI and database. | Each UI feature is served by an API call; every endpoint returns a documented error for an unknown ID; no endpoint modifies data. | **FastAPI app (not implemented)**; FR-028 |
| FR-030 | The system shall visually mark every record and relationship that is **inferred, unverified, conflicting, or incomplete** using the taxonomy in Section 12.2 and shall explain each marker on hover/tap or in a legend. | Must | G-03. | Automated test: every entity and relationship returned by the API includes its stored status fields. Manual check: one example of each status type present in the data (source-stated/needs review, inferred link, unverified claim, conflicting, missing) is displayed with its marker, and a legend defines all markers. A full walk-through of all 81 nodes and 80 edges is not required. | FR-023 |
| FR-031 | The HOD claim shall be presented on the department detail as a separate "Source claim — not independently verified" item showing the claimed name, the claimed role text, and its evidence; **no HOD relationship edge shall appear in the graph.** | Must | Core data-integrity rule. | Department detail shows one claim item for Dr. R Sumathi labeled unverified; the graph contains zero edges of an HOD type; a repository test asserts this. | FR-023 |
| FR-032 | The program conflict shall be presented on a "Data quality" view that lists each open item (1 HOD claim, 1 program conflict, 1 provenance gap note, the inferred-link note, the department-text vs program-table note) with source references. | Should | UN-05, evaluator needs. | The view lists all five items above; each has a description and a pointer to the supporting record or report. | FR-030, FR-031 |
| FR-033 | The system shall be read-only: no user interface path shall create, edit, or delete data. | Must | Avoids unreviewed data changes; keeps scope realistic. | Review of UI and API shows no create/update/delete action; API write attempts (POST/PUT/PATCH/DELETE on data endpoints) return a method-not-allowed response. | FR-029 |

### 7.8 Application shell, language, and sources

| ID | Description | Priority | Rationale / benefit | Acceptance criterion | Dependencies |
|---|---|---|---|---|---|
| FR-034 | The application shall provide navigation among the Dashboard, People, Laboratories, Programs, and Graph views. A Data Quality view (FR-032) and an About view (FR-035) shall be added to the navigation when implemented. | Must | UN-06, UN-08. | Each of the five views is reachable from every other in at most one click/tap from the main navigation. | — |
| FR-035 | The About view shall state the data source (URL), snapshot hash, pipeline version, run date, the scope limit ("CSE department page only"), and that the data is under review. | Should | UN-07; honesty to users. | About shows values matching `run_manifest.json` (pipeline version 0.1.0, run date as recorded) and the scope statement. | Manifest availability in API |
| FR-036 | The application shall present empty, loading, and error states for the list, search, and detail views (Must), and for the graph view (Should). | Must | Reliability in demonstration. | With the backend stopped, the list, search, and detail views show an error message (not a blank screen); a search with no matches shows a "no results" state. | — |
| FR-037 | All user-facing text shall be kept in an external resource so a language can be added without changing component logic. | Should | G-05, G-06: prepares for Kannada/Hindi. | The English strings reside in a single resource file/module; a test locale with altered strings changes all visible labels. | — |
| FR-038 | The UI shall be provided in English only for the MVP. | Must | Realistic scope. | The shipped UI contains English text only; no partial Kannada or Hindi text is presented as supported. | — |
| FR-039 | The current-view result list (people, laboratories, or programs) may be downloaded as a CSV file. | Could | Convenience. | The downloaded CSV row count equals the number of items shown after filters. | FR-004, FR-010, FR-013 |

### 7.9 Explicitly excluded (priority "Won't" for the MVP)

| ID | Capability | Priority | Reason | Reconsider in |
|---|---|---|---|---|
| FR-040 | Kannada and Hindi user interface and content translation | Won't | No translated content or reviewed glossary exists; machine translation of names and roles would add unverified content. FR-037 only prepares for it. | Phase 2–3 |
| FR-041 | NLP-based entity/relationship extraction (spaCy or similar) | Won't | No text corpus beyond one page; pipeline is rule-based extraction. | Phase 3 |
| FR-042 | Natural-language search, chatbot, or RAG | Won't | Requires NLP, evaluation, and a larger dataset; risk of fabricated answers. | Phase 4 |
| FR-043 | Recommendations or predictive analytics | Won't | No behavioral or curriculum data. | Phase 4+ |
| FR-044 | Web scraping or crawling inside the application | Won't | Pipeline already consumes a saved bundle; raw data notes two robots-blocked pages. | Phase 2 (as a separate, reviewed step) |
| FR-045 | User authentication, roles, administrator editing | Won't | Read-only MVP; slide 11 lists JWT/RBAC for the long term. | Phase 3 |
| FR-046 | Other departments, subjects, clubs, events, study resources | Won't | No normalized data exists. | Phase 2–3 |
| FR-047 | Production deployment, Docker packaging, institution-wide integration | Won't | MVP environment is local. | Phase 4 |

---

## 8. Non-Functional Requirements

| ID | Category | Requirement | Measurable criterion | Priority |
|---|---|---|---|---|
| NFR-001 | Performance (provisional) | List and search interactions shall respond quickly for the current dataset size. | **Provisional target:** API response ≤ 500 ms (p95) and UI result update ≤ 1 s for people search on the team's recorded demo machine (NFR-016), measured by a simple scripted run of ~20 requests. Thresholds are to be confirmed or revised once the reference environment is fixed (OQ-12). No formal load testing is required. | Should |
| NFR-002 | Performance (provisional) | The graph view shall load within a bounded time. | **Provisional target:** an interactive graph of 81 nodes/80 edges is rendered within 3 s (median of 5 runs) on the recorded demo machine; to be confirmed or revised with OQ-12. | Should |
| NFR-003 | Usability (provisional) | A first-time user can complete core tasks without instruction. | **Provisional, optional:** in an informal check with at least 3 volunteers outside the team, ≥ 80% complete each task in Section 14.2 unaided. Skipped if time does not allow; recorded as a known gap. | Could |
| NFR-004 | Responsiveness | The interface shall be usable at laptop and phone widths. | At 1280 px width, all views are usable with no horizontal page scroll (**Must**). At 768 px and 360 px, a manual checklist of navigation, people search, and the detail view passes (**Should**). | Must (laptop); Should (phone) |
| NFR-005 | Accessibility | Core functions shall be keyboard-operable; text shall be readable. | All directory features (search, filter, open detail, navigate) are operable with keyboard only; text/background contrast meets WCAG 2.1 AA (4.5:1) for body text, checked with an automated tool. | Should |
| NFR-006 | Accessibility | Graph information shall also be available without the graph. | Every relationship visible in the graph is also reachable through the detail panel's related-entities list (FR-025). | Must |
| NFR-007 | Data integrity | The loaded graph shall faithfully reflect pipeline output. | Automated reconciliation after load: counts per entity/relationship type equal pipeline manifest counts; field values for a 10-record sample equal the CSV values. | Must |
| NFR-008 | Data integrity | Uncertainty shall never be silently dropped. | Automated test: loaded data contains the HOD claim and the conflict group; UI/API tests confirm both surface (FR-015, FR-031). | Must |
| NFR-009 | Reproducibility | The local setup and demo shall be documented and repeatable. | A written guide covers installing dependencies, importing pipeline output into Neo4j, starting backend and frontend, and a demo script. At least one team member other than its author follows the guide on a machine; any gap found is fixed in the guide. No step-count limit is imposed. | Must |
| NFR-010 | Testability | Data-integrity and API behavior shall be covered by automated tests; each remaining Must requirement by an automated test or a written manual check. The implementation team shall **execute** the existing pipeline test suite (30 test functions counted statically; not executed by the PRD author) and record the actual result before any regression claim is made. | A recorded table (requirement → test or manual check → actual result) and the captured output of the pipeline test run. No result is asserted in this PRD. | Must |
| NFR-011 | Security | The MVP API shall not allow data modification and shall not store secrets in the repository. | Write-method requests rejected (FR-033); repository scan finds no credentials; database credentials supplied via environment configuration. | Must |
| NFR-012 | Privacy | The system shall display only information already present in the source data, with no added personal data. | No email, phone, or other personal fields are added beyond the dataset; reviewer confirms. | Must |
| NFR-013 | Compatibility | The UI shall work in current stable versions of Chrome, Edge, and Firefox. | Manual smoke test of the six views in each browser passes. | Should |
| NFR-014 | Maintainability | Source code shall be organized so that adding a new entity type or department does not require rewriting existing features (detailed design in TRD). | Documented extension procedure; a reviewer can trace where a new entity type would be added. | Should |
| NFR-015 | Observability | Backend errors shall be logged with enough detail to diagnose a failed demonstration. | Injecting a database-down condition produces a logged, human-readable error and a UI error state. | Should |
| NFR-016 | Environment | The machine and software versions used for demonstrations and for any timing shall be recorded. | CPU, RAM, OS, browser, Python, Node, and Neo4j versions are written in the test report. (Pipeline README targets Windows 11 and Python 3.10+.) | Should |
| NFR-017 | Provenance | Every displayed entity shall expose its source reference, traceable to a stored field. | Automated test: every entity-detail API response includes source URL and status fields, and the detail view renders them. An optional manual spot check of ~5 values maps each to a record field. | Must |
| NFR-018 | Localization readiness | UI strings shall be externalized (see FR-037). | As FR-037. | Should |

---

## 9. MVP Scope and Out-of-Scope Features

### 9.1 Evaluation of the nine candidate capabilities

| # | Candidate capability | Verdict | Supported by data? | Notes / dependency |
|---|---|---|---|---|
| 1 | CSE information dashboard | **In MVP** (FR-001–003) | Yes: counts, description, flags. | Needs API. |
| 2 | Searchable faculty/staff directory | **In MVP** (FR-004–009) | Yes: 59 people with role, category; 47 stored resume URLs (destinations not verified). | No emails, phones, research interests exist. |
| 3 | Laboratory directory | **In MVP** (FR-010–012), **limited** | Names only (14). | Richer lab details require new data. |
| 4 | Academic program directory with available attributes | **In MVP** (FR-013–016) | Yes: 7 records; Ph.D. missing intake/duration; one conflict. | No subjects or curricula. |
| 5 | Interactive knowledge graph | **In MVP** (FR-017–022), **hub-and-spoke** | 81 nodes, 80 edges, all via the department. | Needs Neo4j loader + API. **Baseline retained:** the hub-and-spoke structure. Richer exploration (multi-hop discovery) is *planned* and depends on obtaining and validating additional relationship data; none is invented here. |
| 6 | Entity detail panel with attributes and evidence | **In MVP** (FR-023–027) | Yes: evidence text for people and programs; section/method for labs. | Department evidence is URL/hash only. |
| 7 | Presentation of missing/inferred/conflicting/unverified information | **In MVP** (FR-030–032) | Yes: statuses already stored. | Core differentiator. |
| 8 | Navigation between related entities | **In MVP** (FR-025) | Yes, but all paths pass through the department. | — |
| 9 | Usable, responsive interface for a local demo | **In MVP** (NFR-004, FR-034, FR-036) | n/a | Phone support is *Should*. |

### 9.2 In scope

- Read-only English web application over the CSE dataset (Section 7).
- Neo4j-backed graph loaded from the pipeline's normalized output.
- FastAPI read-only API.
- Data-status transparency features.
- Local development and demonstration environment.

### 9.3 Out of scope for the MVP

Everything marked **Won't** in Section 7.9, and additionally: editing or correcting data; accounts; analytics on user behavior; mobile native apps; hosting on a public server; integration with SIT systems; any department other than CSE; any content not present in the pipeline output.

### 9.4 Dependencies for planned (not yet available) capabilities

| Planned capability | Depends on |
|---|---|
| Rich lab pages (equipment, location, in-charge) | New data source for labs; possibly lab-to-person data. |
| Faculty research interests, subjects taught, publications | Data not on the scraped page; additional pages/documents and extraction. |
| Faculty–laboratory, faculty–subject, faculty–club, or other relationships | Source data that actually states them, obtained and validated. None exists in the current dataset; none shall be invented or inferred for display. |
| Resume-URL availability status | A separate validation run (DV-01, Section 12.4); requires network access, which the pipeline does not use. |
| Verified HOD relationship | Independent verification and an explicit team decision (OQ-01). |
| Resolved evening-program record | Authoritative source (OQ-02). |
| Other departments | Normalizing the 17 *proposed* department candidates (Phase 2); robots-blocked pages need a permitted path. |
| Multilingual UI/content | Reviewed translations of labels and content (Phase 2–3). |

---

### 9.5 Graph scope statement

The MVP graph is the current hub-and-spoke graph: one Department node, with Person, Laboratory, and Program nodes each linked to it (81 nodes, 80 edges, all links *inferred*). Its value in the MVP is visual orientation, navigation to detail, and transparent provenance. The MVP shall not add synthetic relationships to make the graph look richer. Richer graph exploration is a Phase 2 outcome that depends on obtaining and validating additional data (Section 16).

## 10. User Stories and Acceptance Criteria

Acceptance criteria below are scenario-level and complement the FR-level criteria in Section 7.

| ID | Priority | User story | Acceptance criteria | FRs |
|---|---|---|---|---|
| US-01 | Must | As a **student**, I want to search for a faculty member by name, so that I can quickly see their role and resume link. | Given the people view, when I type "sumathi", then exactly one result (Dr. R Sumathi) appears; the provisional target is within 1 s on the recorded demo machine (NFR-001), subject to confirmation under OQ-12. Selecting it shows role text, the stored resume URL as an unverified external link, and source evidence. | FR-004, 005, 007, 024 |
| US-02 | Should | As a **student**, I want to filter people by designation, so that I can see only Assistant Professors or only support staff. | Where the Should-level category filter (FR-006) is implemented, selecting "Assistant Professor" shows 38 results; selecting "Support Staff" shows 12. | FR-006 |
| US-03 | Must | As a **visitor**, I want to see all laboratories of the department, so that I understand the department's facilities. | The laboratory view lists 14 labs; each opens a detail view linking to the CSE department. | FR-010, 012, 025 |
| US-04 | Must | As a **visitor**, I want to see all programs with level, intake, and duration, so that I can compare what is offered. | The program view lists 7 records; blank values show "Not stated in source". | FR-013, 014 |
| US-05 | Must | As a **visitor**, I want to be warned when program information is conflicting, so that I do not rely on a wrong duration. | Both evening-program records appear with a conflict banner showing 3 years (UG) and 2 years (PG); no single value is presented as correct. | FR-015 |
| US-06 | Must | As a **student**, I want to explore the department's connections in a graph, so that I can see how people, labs, and programs relate. | The graph view renders 81 nodes with a legend; clicking a node opens its detail; the Should-level filter FR-019, if implemented, leaves 22 nodes when "Person" is hidden (1 department + 14 labs + 7 programs). | FR-017, 019, 020 |
| US-07 | Must | As a **student**, I want to jump from an entity to related entities, so that I can navigate without searching again. | From Param Lab → CSE department → a program in ≤ 2 clicks, with each step opening the correct detail panel. | FR-025 |
| US-08 | Must | As an **evaluator**, I want to see the source of any displayed fact, so that I can judge whether the data is genuine. | For every entity, the detail panel shows the recorded source URL and source-section/provenance information available for that record; it does not invent a record-specific URL where only the shared CSE page URL is stored. For people and programs, it also shows stored evidence text. The source URL is presented as the recorded source reference; link reachability is not guaranteed. | FR-024 |
| US-09 | Must | As an **evaluator**, I want the HOD information shown as an unverified claim, so that the project is honest about what it knows. | Department detail shows one claim labeled "not independently verified"; the graph has no HOD edge. | FR-008, 031 |
| US-10 | Must | As a **visitor**, I want a quick overview of the department, so that I can decide what to explore. | Dashboard shows the counts matching the data (Must) and, where implemented, the department description (FR-003) and the number of open data-quality items (FR-002) (both Should). | FR-001 (Must); FR-002, 003 (Should) |
| US-11 | Must | As any **user**, I want a clear explanation of the status markers, so that I understand what "inferred" and "unverified" mean. | A legend defines every marker; markers are explained on hover/tap. | FR-030 |
| US-12 | Must | As a **data steward**, I want to load the pipeline output into Neo4j and see a count report, so that I can confirm nothing was lost. | The load report lists counts equal to the pipeline manifest; a second run yields no duplicates. | FR-028, NFR-007 |
| US-13 | Should | As a **student on a phone**, I want the app to remain usable on a narrow screen, so that I can show it to others during the demo. | At 360 px width, navigation, people search, and a detail view are usable without horizontal scrolling. | NFR-004 |
| US-14 | Should | As a **visitor**, I want a link to a specific faculty or lab page, so that I can share it. | Opening a copied entity URL in a new tab loads that entity. | FR-026 |
| US-15 | Should | As a **faculty member**, I want to browse the department's structure, so that I can see how my entry appears. | I can locate my name via search and graph and see my role, resume link, and department link. | FR-005, 017, 023 |
| US-16 | Should | As an **evaluator**, I want to know what the application cannot do yet, so that I do not mistake planned features for delivered ones. | The About view states the scope limit (CSE only, English only, read-only) and lists planned features as "planned". | FR-035, 038 |

### 10.1 Traceability (need → requirement → story)

| Need | Functional requirements | Stories |
|---|---|---|
| UN-01 | FR-004–009 | US-01, 02, 15 |
| UN-02 | FR-010–012 | US-03 |
| UN-03 | FR-013–016 | US-04, 05 |
| UN-04 | FR-017–022, 025 | US-06, 07 |
| UN-05 | FR-002, 008, 014, 015, 022, 030–032 | US-05, 09, 11 |
| UN-06 | FR-001–003, 034 | US-10 |
| UN-07 | FR-003, 024, 027, 035 | US-08, 16 |
| UN-08 | NFR-004, FR-034, 036 | US-13 |
| UN-09 | FR-028, NFR-007, NFR-009 | US-12 |

Every *Must* FR above maps to at least one need; FR-033 (read-only), FR-036 (states), and FR-038 (English-only) are scope-protection requirements traced to the goals G-03/G-04 rather than a user need.

---

## 11. High-Level Data Requirements and Source Provenance

### 11.1 Entity and relationship scope for the MVP

| Entity | Source | Count **[Verified]** | Key attributes available |
|---|---|---|---|
| Department | `entities/departments` | 1 (CSE) | name, description, source URL, content hash |
| Person (faculty and support staff) | `entities/people` | 59 (47 faculty + 12 support) | name, role title, directory category, person category, resume URL (47 of 59), source section, source evidence, statuses |
| Laboratory | `entities/laboratories` | 14 | name, department link, extraction method, section, statuses |
| Program | `entities/programs` | 7 records (6 distinct names) | name, level, intake, duration, source section, evidence, conflict group |

| Relationship | File | Count |
|---|---|---|
| Person affiliated with Department | `relationships/person_affiliated_with_department` | 59 |
| Department has Laboratory | `relationships/department_has_laboratory` | 14 |
| Department offers Program | `relationships/department_offers_program` | 7 |

| Source observation | File | Count |
|---|---|---|
| HOD claim | `source_observations/hod_claims` | 1 |
| Program conflict | `source_observations/program_conflicts` | 1 |

Person role-title distribution (from `people.csv`): Assistant Professor 38, Instructor 8, Associate Professor 5, Professor 3, Professor & HOD 1, Computer Operator 2, System Manager 1, "Support Staff" 1. Supporting staff (12) = Instructor 8 + Computer Operator 2 + System Manager 1 + "Support Staff" 1.

> All people records have `source_section = faculty` even for support staff; the support/faculty split relies on `person_category`.

### 11.2 Data requirements

| ID | Requirement |
|---|---|
| DR-01 | The MVP shall use the pipeline's `02_normalized` output as its only data input. No other data shall be added to the graph without a recorded source. |
| DR-02 | The graph shall retain, for every entity and relationship, its source URL and status fields. |
| DR-03 | HOD claims and program conflicts shall be stored and retrievable as source observations, distinct from verified relationships. (Storage form is a TRD decision.) |
| DR-04 | Entity identifiers from the pipeline (e.g., `DEPT-…`, `DERIVED-PERSON-…`) shall be preserved so records can be traced back to pipeline output. |
| DR-05 | The raw, immutable evidence (`01_raw_immutable`) shall not be modified by the application or loader. |
| DR-06 | Data refreshes shall be performed by re-running the pipeline and reloading, not by hand-editing the graph. |
| DR-07 | Source snapshot hash, pipeline version, and run time shall be recorded and viewable (FR-035). |
| DR-08 | No email addresses or phone numbers shall be added. (The page contains ~20 e-mail addresses outside the department directory, intentionally excluded by the pipeline **[Reported]**.) |
| DR-09 | Resume URLs shall be stored and displayed exactly as recorded. Any availability-check results (DV-01) shall be stored separately and shall not alter the source URL record. |

### 11.3 Provenance chain

`sit.ac.in CSE page (HTML snapshot, SHA-256 3607b50f…) → recovery bundle (derived CSV/JSONL) → Stage-1 normalization pipeline (v0.1.0) → normalized entities/relationships/observations → [planned] Neo4j → [planned] API → [planned] UI`

Provenance caveats are in Section 3.3 and Section 12.

---

## 12. Data Quality, Uncertainty, and Conflict-Handling Requirements

### 12.1 Principles

1. **Preserve, don't pick.** When sources conflict, show all observations and mark them unresolved.
2. **Claims are not facts.** An unverified claim never becomes a relationship or a confirmed label without an explicit, recorded human decision.
3. **Missing is not zero.** Missing values are shown as missing.
4. **Inferred is labeled.** Links derived from page context are labeled as inferred.
5. **Show the source.** Every fact shows where it came from.
6. **Never guess to improve appearance.** Gaps are not filled by estimation or external knowledge.

### 12.2 Status taxonomy for display **[Proposed]**

| Display status | Meaning | Where it applies in the current data |
|---|---|---|
| **Source-stated, needs review** | Value stated in the saved snapshot and extracted by the pipeline; not independently verified. | All 59 people, 14 labs, 7 programs, 1 department record (`*_needs_review` statuses). |
| **Inferred link** | Relationship derived from page context, not from an explicit link on the site. | All 80 relationships. |
| **Unverified claim** | A statement kept as a source observation, not promoted to a graph fact. | HOD claim (Dr. R Sumathi). |
| **Conflicting** | Two or more observations disagree and are unresolved. | Both evening-program records. |
| **Missing / not stated** | Field blank or absent in the source. | Ph.D. intake/duration; 12 support-staff resume links; lab attributes; emails/phones. |

> No record in the current dataset can honestly carry a "Verified" badge. A "Verified" status shall be introduced only after a documented verification decision (Phase 2).

### 12.3 Requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| DQ-01 | The application shall show the statuses in 12.2 in the UI wherever the underlying data carries them. | See FR-030 criterion. |
| DQ-02 | The application shall not auto-correct, deduplicate, or merge the two evening-program records. | Both records exist in the loaded data and the UI; counts remain 7. |
| DQ-03 | The application shall not render any "HOD of" relationship. | No such edge in the graph (FR-031 test). |
| DQ-04 | The application shall not show a person's HOD label without the unverified qualifier. | See FR-008. |
| DQ-05 | The loader shall fail loudly (not silently continue) if input record counts differ from the pipeline manifest or if required status fields are missing. | Test with a modified input: loader reports an error and loads nothing, or reports the discrepancy explicitly. |
| DQ-06 | Any future change of status (e.g., verifying the HOD claim) shall be recorded with who decided, when, and on what evidence. | Documented as a Phase 2 requirement; not an MVP deliverable. |
| DQ-07 | Documents/UI shall distinguish what the pipeline extracted from what the project asserts. | About/Data Quality views state: "Derived from a single saved page; under review." |
| DQ-08 | The department's descriptive text shall be shown as source text, and discrepancies with the structured program records shall be noted (OQ-03), not corrected. | Data Quality view lists the discrepancy as an open item. |

### 12.4 Separate validation activity: resume-URL availability (DV-01) **[Proposed]**

| Item | Definition |
|---|---|
| Purpose | Learn which of the 47 stored resume URLs currently resolve. Kept separate from MVP functionality (FR-007 does not depend on it). |
| Priority | Should (data-steward activity). Not a condition for MVP completion. |
| Method (high level) | A one-off, polite check run outside the pipeline and application (the pipeline makes no network requests), recording outcome and date per URL in a separate report. |
| Constraints | Must not modify the source records (DR-09); must respect the site's access rules and avoid unnecessary load. |
| Use of results | Informational. Displaying link status in the UI is a *Could* enhancement and would require labeling with the check date. |

---

## 13. High-Level User Experience Requirements

*(Wireframes and visual design are out of scope for this PRD.)*

| ID | Requirement |
|---|---|
| UX-01 | **Information architecture:** five primary views (Dashboard, People, Laboratories, Programs, Graph) reachable from persistent navigation, plus a Data Quality view and an About view (both *Should*). |
| UX-02 | **Entry point:** the landing view is the Dashboard, giving counts and data-status summary. |
| UX-03 | **Search first:** search is visible on directory views and the graph view; results show the matched name and category. |
| UX-04 | **Detail panel:** consistent across entity types; attributes first, then status, then evidence, then related entities. A side panel on wide screens and a full-screen sheet on narrow screens. |
| UX-05 | **Status markers:** icon plus text (not color alone) for each status in 12.2, with a legend. |
| UX-06 | **Graph legibility:** with 59 person nodes around one hub, the default view should prevent unreadable overlap (e.g., via type filtering and grouped layout); exact technique is a TRD decision. |
| UX-07 | **Language and tone:** plain English; missing data phrased as "Not stated in source" or "Not available in dataset", not as blank or "N/A". |
| UX-08 | **Honest scope messaging:** planned features (Kannada, Hindi, other departments, clubs, events) are never displayed as available. If shown at all, they are labeled "Planned". |
| UX-09 | **Responsive behavior:** layout adapts at 360/768/1280 px (NFR-004). |
| UX-10 | **Feedback:** loading indicators and clear error text (FR-036). |

---

## 14. Success Metrics and Evaluation Criteria

Targets are **[Proposed]**. Performance and usability thresholds are **provisional** until the reference environment and remaining time are confirmed (OQ-05, OQ-12). Evaluation effort should stay proportionate to a local student demonstration.

### 14.1 Metrics

| ID | Metric | Target | Measurement |
|---|---|---|---|
| SM-01 | Data load fidelity | 100% of pipeline record counts reproduced in Neo4j; 0 duplicates after re-load | Automated reconciliation (NFR-007) |
| SM-02 | Uncertainty preservation | 100% (1 of 1 HOD claim, 1 of 1 conflict) surfaced and unresolved in UI | Automated + manual check |
| SM-03 | Requirement coverage | Every Must FR and Must NFR is covered by an automated test or a written manual check, with the actual result recorded | Traceability table (NFR-010) |
| SM-04 | Search success | Searching each of 10 sampled people names returns the correct person as the top result in 10/10 cases | Scripted test |
| SM-05 | Task completion (unaided) — *provisional, Could* | ≥ 80% across tasks in an informal check with ≥ 3 non-team volunteers | Informal observation; skipped if time is short |
| SM-06 | Search/graph performance — *provisional, Should* | Per NFR-001 and NFR-002 | Simple timed runs on the recorded demo machine |
| SM-07 | Provenance spot-check — *Should* | 5/5 sampled displayed values traceable to source fields (in addition to the automated check in NFR-017) | Manual audit |
| SM-08 | Demo reliability — *Should* | Full demo script runs end-to-end without failure at least once after the final setup-guide fix; three consecutive runs is a stretch goal | Rehearsal log |
| SM-09 | Existing pipeline regression | The implementation team executes the existing pipeline test suite (30 test functions counted statically) and records the actual result; any failure is documented. **No pass result is claimed in this PRD.** | Captured pytest output |

### 14.2 Usability task set (for NFR-003 / SM-05)

1. Find a named faculty member and open their resume link.
2. List all laboratories.
3. Find the duration of the evening program (success = correctly reports that the data conflicts).
4. Find who the Head of Department is (success = correctly reports that it is an unverified claim).
5. From a laboratory, navigate to the department and then to one of its programs.
6. Show only support staff.

### 14.3 Evaluation approach

The team runs the scripted tests and rehearsals; an informal usability check with volunteers who are not on the team is optional (*Could*); results are written in a short test report that accompanies the final project documentation (slide 12, Week 12). The success criteria above evaluate the **MVP**, not the long-term vision.

---

## 15. Constraints, Assumptions, Dependencies, and Risks

### 15.1 Constraints

| ID | Constraint |
|---|---|
| C-01 | Student mini-project with a four-person team and a time-boxed plan (the presentation shows a 12-week plan; time remaining is unconfirmed, see OQ-05). |
| C-02 | Data limited to one saved CSE page snapshot; no network access in the pipeline. |
| C-03 | Proposed stack: React + Vite + TypeScript + Tailwind CSS; Cytoscape.js; Python + FastAPI; Neo4j; Git/GitHub; local environment **[Proposed]**. No additional database or alternative frontend framework unless documented. |
| C-04 | Existing pipeline documentation targets Windows 11 and Python 3.10+. |
| C-05 | No budget for hosted services is assumed. |

### 15.2 Assumptions

| ID | Assumption | Status |
|---|---|---|
| A-01 | The pipeline output in `out/` is the intended MVP data input and is current as of the manifest run (2026-10-25 UTC). | [Assumption] |
| A-02 | Public staff names and resume links from SIT's page may be displayed in a college project. | [Assumption] — see OQ-04 |
| A-03 | A Neo4j instance (Community edition or local) can be run on team machines. | [Assumption] — version to TRD |
| A-04 | A hub-and-spoke graph is acceptable as the MVP graph, with the limitation stated openly. | [Assumption] — adopted as the MVP baseline (Section 9.5); richer graphs depend on new data |
| A-05 | Display of role title text exactly as extracted is acceptable. | [Assumption] |
| A-06 | The evaluators value transparency about data quality. | [Assumption] |
| A-07 | The saved snapshot is not refreshed before the demo. | [Assumption] — proposed default: freeze the current snapshot for the MVP (non-blocking, OQ-07) |

### 15.3 Dependencies

| ID | Dependency | State |
|---|---|---|
| DEP-01 | Pipeline normalized output | **Exists.** The validation report states 0 errors / 0 warnings; 30 test functions were counted statically; the test-execution result is not yet recorded. |
| DEP-02 | Neo4j importer/loader | **Not implemented** |
| DEP-03 | FastAPI read-only API | **Not implemented** |
| DEP-04 | React application and Cytoscape.js graph view | **Not implemented** |
| DEP-05 | Test strategy and reference hardware | Not yet defined |
| DEP-06 | PRD-freeze decisions in Section 18.1 (OQ-04, OQ-05, OQ-09, OQ-13); environment selection OQ-12 is tracked for the TRD | Pending |

### 15.4 Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | Graph looks trivial (hub-and-spoke), underwhelming evaluators. | High | Medium | Emphasize provenance and data-quality transparency; present roadmap for richer relationships; keep graph filters and grouping usable. |
| R-02 | Data from one page is incomplete or stale; the page may change. | Medium | Medium | State scope in About; version-stamp data; no claims of completeness. |
| R-03 | Derived faculty/HOD records lack replayable parser provenance. | Certain (already true) | Medium | Label statuses; recommend a reproducible extractor in Phase 2. |
| R-04 | Team time overrun across three unimplemented layers (Neo4j, API, UI). | Medium–High | High | Strict priorities; Should/Could items droppable; vertical slice first (TRD). |
| R-05 | Presentation promises (e.g., past-tense conclusion slide, multilingual, NLP) set expectations the MVP cannot meet. | Medium | High | Section 18 asks the team to realign the presentation; About view states scope. |
| R-06 | Treating unverified information as fact (HOD, program durations). | Medium | High | FR-008, 015, 031; DQ rules. |
| R-07 | Using staff data without permission or with outdated roles. | Low–Medium | Medium | OQ-04; show source link and timestamp. |
| R-08 | Graph readability with ~59 person nodes. | Medium | Medium | FR-019, UX-06. |
| R-09 | Future scraping blocked by robots rules (2 pages blocked in raw observations). | Medium | Medium | Respect robots; seek institutional data access in Phase 2. |
| R-10 | Neo4j environment setup problems on student machines. | Medium | Medium | NFR-009, documented setup; TRD to define fallback. |
| R-11 | Name search inconsistencies (titles like "Dr."/"Mrs." in names). | Medium | Low | Search ignores honorifics or matches substring (verify in tests). |
| R-12 | Stored resume URLs may be unreachable, moved, or changed. | Medium | Low–Medium | FR-007 wording (no reachability claim); DV-01 as a separate check; INFONET unaffected by dead links. |

---

## 16. Future Roadmap and Phased Feature Expansion

| Phase | Theme | Candidate features | Preconditions |
|---|---|---|---|
| **MVP (this PRD)** | CSE exploration with transparency | Dashboard, directories, graph, detail panel, data-status views | Importer, API, UI (to build) |
| **Phase 2** | Data depth and verification | Verified-status workflow; resolve HOD and evening-program questions; reproducible extractor for faculty; richer lab data; subjects/courses; faculty↔lab/subject relationships (only where source data states them and they are validated — none exist today, so richer graph exploration depends on this work); resume-URL availability validation (DV-01) and refresh; additional departments (17 proposed candidates in raw data) | Authoritative sources; permissions; robots-compliant data access |
| **Phase 3** | Multilingual and extraction | English/Kannada/Hindi UI and content (reviewed translations, handling names, scripts); NLP-assisted extraction with human review (spaCy per slide 11); authentication, roles, administrator editing | Translation review process; annotated text corpus; security design |
| **Phase 4** | Intelligent access and deployment | Natural-language search; chatbot/RAG with source citation; recommendations; clubs, events, extracurriculars, learning resources; production deployment | Expanded data; evaluation of answer correctness; hosting and ops |

Deferred items to reconsider first: (1) verification workflow and additional departments (Phase 2, highest value), (2) Kannada/Hindi UI (Phase 3), (3) NLP extraction (Phase 3), (4) chatbot/RAG (Phase 4, only with cited sources).

---

## 17. MVP Completion Criteria

The MVP is complete when **all** of the following hold. *Should* and *Could* items are not required; any left unfinished are listed as known limitations.

- [ ] All **Must** functional requirements pass their acceptance criteria: FR-001, 004, 005, 007, 008, 010, 012, 013, 014, 015, 017, 020, 023, 024, 025, 028, 029, 030, 031, 033, 034, 036, 038.
- [ ] All **Must** non-functional requirements pass: NFR-004 (laptop width), 006, 007, 008, 009, 010, 011, 012, 017.
- [ ] The Neo4j load reconciliation (FR-028, NFR-007) matches the pipeline manifest counts exactly, and re-running it creates no duplicates.
- [ ] The HOD claim and the evening-program conflict appear as unresolved in the UI, and covering tests exist and have been executed.
- [ ] The implementation team has **executed** the existing pipeline test suite and recorded the actual result (failures, if any, documented). No regression success is claimed before this record exists.
- [ ] A test record (requirement → test or manual check → actual result) and the demo machine's specification are written down (NFR-010, NFR-016).
- [ ] The setup guide has been followed successfully by at least one team member other than its author (NFR-009).
- [ ] The demo script has been run end-to-end at least once without failure.
- [ ] No UI text or project document describes an unimplemented feature as available.
- [ ] The blocking decisions in Section 18.1 are resolved or recorded with an explicit default; OQ-04 (display permission) is settled before any demonstration beyond the team and guide.
- [ ] The presentation or report text is aligned with what has actually been built (OQ-06; recommended, non-blocking).

---

## 18. Open Questions and Decisions Requiring Confirmation

Questions are split by whether they genuinely affect architecture, scope, permissions, or implementation (**blocking**) or not (**non-blocking**).

### 18.1 Blocking decisions

| ID | Question / decision | Why it blocks | Proposed default if unanswered | Owner [Proposed] |
|---|---|---|---|---|
| OQ-04 | Is it acceptable to display staff names, role titles, and resume URLs from the public SIT page in this project? Is department/institutional permission needed? | Permissions and privacy; must be settled before any demonstration beyond the team and guide. | Local use by team and guide only until confirmed. | Guide / department |
| OQ-05 | How many weeks remain, and what are the review milestones? Is the 12-week plan on slide 12 still current? | Confirms that the right-sized Must list is achievable; may move Should items out. | Build the Must set first; treat Should/Could as optional. | Team + guide |
| OQ-09 | Does "search" mean keyword/name search only, or the natural-language search shown on the slide-9 architecture diagram? | Scope and API design. | Keyword/name search only (FR-042 stays *Won't*). | Team |
| OQ-12 | Which Neo4j edition/version and which demo machine define the baseline for performance targets? | Needed to finalize implementation environment and performance targets, but does not block drafting the TRD. | Record the actual environment in the TRD/implementation notes (NFR-016); keep targets provisional until selected. | Team |
| OQ-13 | Who is the approver of this PRD (and the guide's designation, blank on slide 1)? | Needed to freeze the document; no approvals are currently recorded. | PRD remains DRAFT. | Team |

### 18.2 Unresolved data questions that do **not** block the MVP

These remain unresolved unless authoritative evidence becomes available. The MVP shall display them as unresolved (FR-008, FR-015, FR-031, DQ-02, DQ-03, DQ-08).

| ID | Question | MVP handling |
|---|---|---|
| OQ-01 | Is "Dr. R Sumathi — Professor & HOD" correct? | Keep as an unverified claim; no HOD edge. |
| OQ-02 | What are the correct level and duration of the Evening Program (UG/3 years vs PG/2 years)? | Keep both records, flagged unresolved. |
| OQ-03 | How do the department description ("three autonomous programs", "present intake of 240") and the seven program records relate? | Show both as stated; do not reconcile. |

If authoritative evidence is later supplied, the change must be recorded (who, when, evidence — DQ-06), the pipeline re-run, and the graph reloaded; it is never made by hand-editing the graph.

### 18.3 Other non-blocking questions

| ID | Question | Default / status |
|---|---|---|
| OQ-06 | Should the presentation (conclusion slide uses past tense for Neo4j, NLP, and multilingual access) be revised to avoid overstating status? | Recommended; not blocking the build. |
| OQ-07 | Freeze the current snapshot or refresh before the final demo? | Freeze for the MVP; a refresh is a deliberate re-run and reload. |
| OQ-08 | Is a hub-and-spoke graph acceptable? | **Decided in review:** retained as the MVP baseline (Section 9.5); richer graphs depend on new, validated data. |
| OQ-10 | Group "Instructor", "Computer Operator", and "System Manager" under one "Support Staff" label? | Use the source's category, and always show the stated role title. |
| OQ-11 | Is the Ph.D. entry a "program" for this product (it has no intake/duration and is absent from raw `programs.jsonl`)? | Include it with its "Not stated in source" fields and provenance note. |
| OQ-14 | When, if ever, should the resume-URL availability check (DV-01) be run? | Optional, after the Must set; not a completion condition. |

---

## 19. Glossary and References to Supplied Artifacts

### 19.1 Glossary

| Term | Definition |
|---|---|
| **INFONET** | The project: a college information knowledge-graph system for SIT. |
| **Knowledge graph** | Data modeled as entities (nodes) and relationships (edges). |
| **Entity** | A thing represented in the graph: Department, Person, Laboratory, Program (MVP). |
| **Relationship** | A typed connection between two entities (e.g., a person affiliated with a department). |
| **Source observation** | A recorded statement from the source kept separate from graph facts (e.g., the HOD claim). |
| **Inferred link** | A relationship derived from page context rather than an explicit link. |
| **Unverified claim** | A statement not confirmed by an independent source. |
| **Conflict group** | An identifier tying together records whose attributes disagree (`PROG-CONFLICT-001`). |
| **Hub-and-spoke** | A graph shape where all relationships connect to one central node. |
| **Recovery bundle** | The salvaged scraper output (`sit-kg-scraper-recovery-bundle.zip`) that the pipeline reads. |
| **Snapshot** | The saved HTML page identified by its SHA-256 hash. |
| **MVP** | Minimum viable product: the first release defined in this document. |
| **PRD / TRD** | Product / Technical Requirements Document. |
| **FR / NFR / DR / DQ / DV / UX / US / UN / OQ** | IDs for functional / non-functional / data / data-quality / user-experience requirements, user stories, user needs, and open questions. |
| **CSE, SIT, VTU** | Computer Science and Engineering; Siddaganga Institute of Technology; Visvesvaraya Technological University. |

### 19.2 Supplied artifacts referenced

| Artifact | Used for |
|---|---|
| `Mini_Updated.pptx` | Vision, objectives, applications, technology list (slide 11), architecture diagram (slide 9), 12-week plan (slide 12), team details (slide 1), literature survey (slides 3–5, 14). |
| `sit-kg-pipeline/README.md` | Pipeline scope, output structure, "not done yet" list, determinism claim (reported). |
| `sit-kg-pipeline/out/03_reports/validation_report.md`, `run_manifest.json` | Counts, caveats, hash, version, run time. |
| `sit-kg-pipeline/out/02_normalized/**` | Entity, relationship, and observation records (counts and fields recomputed for this PRD). |
| `sit-kg-pipeline/out/01_raw_immutable/**` | Raw files (0-byte faculty/HOD, 6 raw programs, 1 raw laboratory record, 17 department candidates, 30 page observations). |
| `sit-kg-pipeline/src`, `tests` | Allow-lists and validation behavior; 30 test functions counted. |

### 19.3 Slide-to-PRD alignment note

| Presentation item | PRD treatment |
|---|---|
| Neo4j knowledge graph (slides 2, 7, 8) | MVP, planned. |
| English/Kannada/Hindi (slides 2, 7, 8, 10) | Future (Phase 3); English-only MVP with externalized strings. |
| NLP extraction with spaCy (slides 2, 8, 11, 12) | Future (Phase 3). |
| Learning resources, clubs, events (slides 8, 10) | Future (Phase 2–4). |
| Web interface for students, faculty, administrators (slide 8) | Students/visitors/faculty read-only in MVP; administrators Future. |
| JWT & RBAC, Docker (slide 11) | Deferred. |
| Natural-language search (slide 9) | Deferred (OQ-09). |
| Conclusion slide (slide 13) describes capabilities in the past tense | **Not supported by the supplied artifacts**; flagged in OQ-06. |

---

## Decisions Needing Human Confirmation Before Freezing This PRD

**Blocking before the PRD is frozen (Section 18.1):**

1. **Display permission (OQ-04):** confirm that showing staff names, roles, and resume URLs is acceptable.
2. **Time and milestones (OQ-05):** confirm the weeks remaining so the Must/Should split fits.
3. **Search scope (OQ-09):** confirm keyword/name search only.
4. **Approver (OQ-13):** name who signs off this PRD.

**Environment decision (OQ-12):** record the Neo4j edition/version and demo machine during TRD/implementation planning. This does not prevent drafting `02-TRD.md`; performance thresholds remain provisional until the environment is selected.

**Not blocking:** the HOD claim (OQ-01), the evening-program conflict (OQ-02), and the department-text discrepancy (OQ-03) stay unresolved unless authoritative evidence arrives. Other non-blocking items have defaults in Section 18.3.

---

## Revision Summary (v0.1 → v0.3)

| # | Review point | Change made |
|---|---|---|
| 1 | Right-size the MVP | Must FRs reduced from 27 to 23: FR-002, 006, 018, 022 downgraded to Should. Must NFRs reduced: NFR-001, 002 → Should (provisional), NFR-003 → Could, NFR-016 → Should; NFR-004, 009, 010, 017 criteria made lighter and more practical. Data-integrity requirements (FR-008, 012, 014, 015, 030, 031; NFR-007, 008, 017) kept Must. Data Quality view stays Should (FR-032); FR-034 now covers five views. SM-05, 07, 08 relaxed. |
| 2 | Resume-link wording | FR-007 rewritten: display the stored URL, label it as unverified, make no reachability claim, tolerate dead links. Added resume-URL row in 3.3, DR-09, risk R-12, and separate validation activity DV-01 (Section 12.4, OQ-14). |
| 3 | Testing status | Preserved "counted statically, not executed". Removed "tests still pass" wording from NFR-010, SM-09, DEP-01, and the completion checklist; the implementation team must execute the suite and record the actual result. |
| 4 | Graph scope | Hub-and-spoke retained; new Section 9.5; FR-017 forbids relationship types absent from the data; 9.4 and the roadmap state that richer graphs depend on obtaining and validating new data. |
| 5 | Blocking vs non-blocking | Section 18 split into blocking (OQ-04, 05, 09, 12, 13), unresolved-but-non-blocking data questions (OQ-01–03), and other non-blocking items. Final decision list updated. |
| 6 | Practical acceptance criteria | Provisional labels added to NFR-001/002/003, SM-05/06, Section 14 intro; FR-005 wording aligned; reduced audits and rehearsals. |
| 7 | Consistency | Completion checklist now lists exactly the Must FRs/NFRs; user stories carry priorities aligned to their FRs; navigation, UX-01, DEP-06, A-04, A-07, and roadmap aligned. Stack, English-only, CSE-only, read-only scope unchanged. |
| 8 | Evidence and uncertainty | HOD claim, evening-program conflict, and department-text discrepancy remain unresolved and non-blocking; source provenance remains a Must (FR-024, NFR-017). No unimplemented feature is described as completed. |
| 9 | Final consistency fixes (v0.3) | Marked the US-01 one-second search target as provisional; clarified that provenance displays only the source URL/section information actually stored and does not imply URL reachability; moved OQ-12 from a PRD-freeze blocker to a TRD/implementation environment decision while keeping performance targets provisional. |
