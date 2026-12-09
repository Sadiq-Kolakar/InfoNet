#!/usr/bin/env python3
import json, csv, os
OUT = "/home/claude/work/normalized/clubs/v1"; T = "/home/claude/work/normalized/clubs/tools"
J = lambda p: json.load(open(p, encoding="utf-8"))
O = J(f"{OUT}/organizations.json")["records"]; V = J(f"{T}/validation_results.json"); SUMS = J(f"{T}/source_checksums.json")
R = J(f"{OUT}/relationships.json")
props = [o["properties"] for o in O]
def filled(k):
    return sum(1 for p in props if p[k] not in (None, [], ""))
fields = ["canonical_name","aliases","short_description","detailed_description","department_affiliation_evidence","establishment_year","operational_status","status_evidence","official_email","phone","official_website","social_instagram","social_linkedin","social_other","focus_areas","activities"]
fc = "\n".join(f"| `{k}` | {filled(k)} / 40 |" for k in fields)
vt = "\n".join(f"| {r['result']} | {r['check']}{(' — '+r['detail']) if r['result']=='FAIL' else ''} |" for r in V["checks"])

dq = f"""# Data Quality Report — INFONET Clubs, normalized v1

Generated 2026-11-29 from the research snapshot accessed 2026-11-24. Original source files were not modified (SHA-256 checksums recorded in `normalization_change_log.md`). No Neo4j connection was made and no Cypher was executed.

**Posture:** staging data, not production truth. Nothing below was inferred; every unknown stays unknown.

## 1. Record counts (before → after)

| Item | Before (source) | After (v1) | Note |
|---|---|---|---|
| Legacy directory entries (`clubs/clubs`) | 39 rows / 38 unique names | 39 rows mapped (41 rows in `legacy_id_mapping.csv`) | Script Ink has 2 legacy IDs (12, 27) → 1 canonical ID; +2 structured-only rows (NSS, NCC) |
| Organizations | 40 | 40 `Organization` records | 26 club, 12 professional_student_chapter, 2 student_organization |
| Events | 10 | 10 `Event` records | 1 (Medini) has no organization |
| People | 1 | 1 staging record, **0 import-eligible** | Person-node creation deferred |
| Relationships | 17 | 10 evidenced + 4 quarantined candidates + 3 folded into properties = 17 | See `relationships.json` |
| Source observations | 6 | 6 | IDs and nested observations preserved |
| Categories (`cat_*`) | 4 | 0 nodes; kept as `category` / `category_id` properties | Per proposed model |
| Departments | 2 | 2 external references, 0 nodes created | Neither exists in Neo4j |
| New IDs generated | — | **0** | All IDs are the existing structured IDs |

## 2. Unresolved issues (all remain open — none silently resolved)

1. **Script Ink — two categories.** Listed under Technical and Cultural. Stored as ONE organization (`sit_org_script_ink`), `category = multiple_categories_pending_review`, `category_id = null`, both observations kept in `category_observations`, `verification_status = conflicting_sources`. Both legacy IDs (12, 27) map to it. The placeholder string must never be turned into a category.
2. **Student chapters: counter says 10, 12 names listed.** All 12 chapter organizations carry flag `student_chapter_counter_mismatch_10_listed_vs_12_names`; the counter observation (`conflicting_sources`) is preserved. No chapter was dropped or merged to force a match.
3. **Robotics club vs CORSIT.** One organization (`sit_org_robotics_club`); canonical name "Club of Robotics, SIT (CORSIT)" and alias list preserved; flagged `alias_mapping_unconfirmed…`. Not counted twice.
4. **Directory inclusion ≠ operational.** All 40 organizations: `operational_status = unknown`, `status_evidence = null`.
5. **Dr. Ashwin K. N.** CV evidence of ICI and ASCE coordinator roles; `current_role_status = not_confirmed_current`, `official_but_outdated`, no academic year. Role edges are quarantined; no Person node is to be created from this alone.
6. **No individual profiles for most organizations.** 39 of 40 flagged `no_individual_official_profile_found` (only CORSIT has one).
7. **Medini.** Kept only as `organizer_name_as_source` on `evt_medini_autodesk_2023`; no Organization node, no ORGANIZES_EVENT edge.
8. **No invented data.** Dates, venues, contacts, coordinators, department links are exactly as in source (see validation).

### Additional issues found in this audit
- **EEE ≠ ECE.** The one evidenced department link (CORSIT → *Electrical & Electronics* Engineering) must not be mapped to `DEPT-ece-sit` (*Electronics & Communication*). EEE and Civil Engineering have no known Neo4j node.
- **ICI / ASCE → Civil Engineering** is inferred from the CV role context, not from a chapter page (`needs_manual_review`). Quarantined; the evidence text is retained as `department_affiliation_evidence`.
- **Legacy relationship direction.** `CLUB_HAS_FACULTY_COORDINATOR` reads Club→Person but was stored Person→Club. Normalized to Person→Organization (`HAS_ROLE_IN`).
- **One-way source reference.** `src_eee_department` listed the Robotics Club but the organization did not reference it back. Reconciled (documented in the change log). It is *not* added to the CORSIT department edge's evidence — a decision left to you.
- **Weak department sources.** EEE's `official_source` is the lab page; Civil's is a faculty CV PDF.
- **Zero evidenced links to CSE / ECE / ISE.** No club has department evidence for any department already in Neo4j. For CSE-scoped views, organizations will not hang off the CSE department node via evidence; do not add such edges on assumption.
- **NSS / NCC** come from the campus page, not the directory, and are absent from the legacy data.
- **Legacy display names** differ in case/punctuation from structured names (e.g. "TAR – Racing Club" vs "TAR- Racing Club"); structured names kept.
- Legacy `website` is the directory URL for every row, not an organization site; not copied to `official_website`.

## 3. Field completeness (40 organizations)

| Field | Populated |
|---|---|
{fc}

Contact, establishment-year and status-evidence fields are empty for all 40 organizations. Empty fields are retained, not removed.

## 4. Validation results — {V['passed']}/{V['total']} passed, {V['failed']} failed

Run by `tools/validate_v1.py` (independent of the build script; also tested with injected defects, which it caught).

| Result | Check |
|---|---|
{vt}

**Validation failures:** {'none' if V['failed']==0 else str(V['failed'])}.

Limits of validation: it proves structural integrity and fidelity to the source package. It cannot prove the source facts are true or current — they are an unverified research snapshot.

## 5. Manual review
23 rows in `manual_review_required.csv`: the 8 original rows (`MR-S*`) plus 15 from this audit (`MR-A*`).
"""
open(f"{OUT}/data_quality_report.md", "w", encoding="utf-8").write(dq)

sm = """# Neo4j Schema Mapping — INFONET Clubs v1

Compatibility analysis only. No database was contacted; no Cypher was run; the existing institutional schema is **not** changed. The existing schema was taken from the task description, not inspected live — verify against the real graph before import.

## 1. Labels

| Record file | Labels | Notes |
|---|---|---|
| organizations.json | `Entity`, `InfonetManaged`, `Organization` | `Organization` is **new** to the graph (existing: Entity, InfonetManaged, Department, Person, Laboratory, Program, Specialization, Facility, Institution, SourceObservation). Check it does not clash with how `Institution` is used. |
| events.json | `Entity`, `InfonetManaged`, `Event` | New label. |
| people.json | `Entity`, `InfonetManaged`, `Person` | Existing label; **import deferred** (see §4). |
| source_observations.json | `SourceObservation`, `InfonetManaged` | Assumption: existing nodes may use a different label set — confirm. |

Club vs chapter vs technical organization is kept in properties (`organization_kind`, `category`), not separate node types: `club` (26), `professional_student_chapter` (12), `student_organization` (2).

Constraints: `Entity.id` and `SourceObservation.id` already exist and are sufficient — all IDs are unique across the two groups. Suggested (not applied): a non-unique index on `Organization.name` and optionally `Event.name` for lookup. Never use names as identifiers.

## 2. Property mapping (source → node)

| Source field | Neo4j property | Handling |
|---|---|---|
| `id` | `id` | Unchanged (existing structured ID) |
| `name` | `name` | Source display name kept |
| `canonical_name` | `canonical_name` | Only CORSIT has one; others null (not copied from `name`) |
| `aliases` | `aliases` (list) | `[]` when none |
| `category` | `category` | Unchanged; Script Ink = `multiple_categories_pending_review` |
| *(derived 1:1)* | `category_id` | `cat_*` ID; null for Script Ink |
| `category_observations` | `category_observations` | Script Ink only |
| `organization_kind` | `organization_kind` | Unchanged |
| `short_/detailed_description` | same | Unchanged |
| `department_affiliation` | `department_affiliation_evidence` | **Renamed** — it is evidence text, not an asserted fact |
| *(from relationship status)* | `department_affiliation_status` | CORSIT `source_confirmed`; ICI/ASCE `needs_manual_review` |
| `establishment_year`, `operational_status`, `status_evidence` | same | `operational_status` = `unknown` ×40 |
| `official_email`, `phone`, `official_website` | same | Unchanged |
| `social_links.{instagram,linkedin,other}` | `social_instagram`, `social_linkedin`, `social_other` | **Flattened** (Neo4j has no nested maps) |
| `focus_areas`, `activities` | same (lists) | Unchanged |
| `verification_status`, `notes` | same | Unchanged |
| `source_ids` | `source_ids` (list) | Robotics gains `src_eee_department` (reconciliation) |
| `events` | → `ORGANIZES_EVENT` edges | Kept as `source_event_ids` in JSON for traceability |
| *(new)* | `review_flags`, `legacy_ids` | Open issues and legacy numeric IDs |

Null / empty values are kept in the JSON. Neo4j cannot store null, so import omits null properties; absence means **unknown**, never "none". Events additionally get `verification_status` derived from the cited source observation (events carried none) with its basis recorded, and `source_observation_field` for traceability. SourceObservation nested observations are serialized in `observations_json`; `observation_key` is a derived, deterministic key (not a node ID).

## 3. Relationship types

Existing: AFFILIATED_WITH, HAS_LABORATORY, OFFERS_PROGRAM, IS_HOD_OF, INSTITUTION_HAS_DEPARTMENT, HAS_FACILITY, SPECIALIZES_IN, OFFERS_SPECIALIZATION. **None matches the three needed semantics, so none is reused.**

| New type | Direction | Replaces (source) | Properties | Evidence required | Verification / status |
|---|---|---|---|---|---|
| `ORGANIZES_EVENT` | Organization → Event | `CLUB_ORGANIZES_EVENT` (9) | `id`, `legacy_type`, `verification_status`, `source_observation_ids`, `notes` | A source naming the organization as organizer of that event | All 9 `source_confirmed`. Not created when organizer is unestablished (Medini). |
| `ASSOCIATED_WITH_DEPARTMENT` | Organization → Department | `CLUB_ASSOCIATED_WITH_DEPARTMENT` (3) | above + `association_basis` | An official page tying the organization (not merely a person) to the department | CORSIT → EEE `source_confirmed` (lab listed under EEE; participation interdisciplinary). ICI/ASCE → Civil `needs_manual_review` → **quarantined**. |
| `HAS_ROLE_IN` | Person → Organization | `CLUB_HAS_FACULTY_COORDINATOR` (2) | above + `role_title`, `role_type`, `academic_year`, `date_context`, `current_status` | A source with role and period; "current" needs a current-year source | Both `official_but_outdated`, `not_confirmed_current` → **quarantined**. |

Why not `AFFILIATED_WITH` for organization→department: its existing meaning is unknown to this audit and it is likely an institutional/external affiliation; reusing it would blur semantics. `IS_HOD_OF` is a different role entirely.

Relationship IDs are kept as relationship property `id` (no relationship uniqueness constraint exists; consider one later). Each edge carries `import_blockers`; empty means no blocker found by this audit.

Category edges (`CLUB_BELONGS_TO_CATEGORY`, `ORGANIZATION_BELONGS_TO_CATEGORY`, 3 in source) are folded into `category`/`category_id`; listed in `relationships.json → folded_into_properties`.

Not emitted (needs an ID that is not in these files): Institution → Organization (e.g. `INSTITUTION_HAS_ORGANIZATION`), the natural link from SIT to its 40 organizations. Without it, organizations without events or department links are isolated nodes. Decide this with the real Institution node ID.

## 4. Schema compatibility concerns

1. **Departments.** EEE and Civil have no Neo4j node. Existing IDs follow `DEPT-…`; a new ID must be chosen deliberately (not guessed here). **EEE is not ECE.** Until resolved, `rel_corsit_department` has blocker `target_department_node_unresolved`.
2. **No evidenced link to CSE / ECE / ISE** for any organization.
3. **Person.** Ashwin K. N. may already exist as a Person node under a different ID; check before any create. Role edges stay quarantined.
4. **SourceObservation granularity** — per-source here; existing nodes may be per-observation. Also confirm whether they carry `InfonetManaged`. How entities link to SourceObservation nodes in the existing graph is unknown; this package keeps `source_ids` as a property and proposes no new relationship.
5. **`Organization` label and kind values** are new vocabulary; NSS/NCC kind `student_organization` needs confirmation.
6. **Dates** are strings at published precision (`2025-09`, `2025-05-20`); not converted to Neo4j `date`.
7. **Verification vocabulary** (`source_confirmed`, `official_but_outdated`, `secondary_source`, `conflicting_sources`, `needs_manual_review`, `not_found`) is carried through unchanged; check it against existing nodes.
8. **`source_confirmed` on an organization means "listed on an official page", not "currently operating".**

## 5. Appendix — folded / external reference data

**Categories (now properties):**

| `category_id` | `category` slug | Name | Source |
|---|---|---|---|
| cat_technical_club | technical_club | Technical Clubs | src_sit_clubs_directory |
| cat_cultural_club | cultural_club | Cultural Clubs | src_sit_clubs_directory |
| cat_student_chapter | student_chapter | Student Chapters | src_sit_clubs_directory |
| cat_independent_student_organization | independent_student_organization | Independent Student Organizations | src_sit_campus |

Category descriptions are preserved in the source `categories.json` and in `source_observations.json` (directory category descriptions).

**Departments (external references only; full records in `relationships.json → referenced_departments`):**

| Source ID | Name | Neo4j status |
|---|---|---|
| dept_electrical_electronics_engineering | Electrical & Electronics Engineering | No known node |
| dept_civil_engineering | Civil Engineering | No known node |

## 6. Rules for a later import stage (not performed here)
- Import only `relationships` with empty `import_blockers`, and only after blockers are cleared; never import `candidate_relationships_not_for_import`.
- Match on `Entity.id` / `SourceObservation.id`; never on names.
- Omit nulls; do not invent defaults for unknown values; do not default status to "active".
"""
open(f"{OUT}/neo4j_schema_mapping.md", "w", encoding="utf-8").write(sm)

ck = "\n".join(f"| `{k}` | `{v}` |" for k, v in sorted(SUMS.items()))
cl = f"""# Normalization Change Log — INFONET Clubs v1

Date: 2026-11-29. Inputs: `sit-clubs-data` (structured, accessed 2026-11-24) and `clubs/clubs` (legacy). Inputs were read as extracted copies; the two uploaded archives and the extracted files were not modified. The `sit-clubs-data` tree inside `clubs.zip` is byte-identical to `sit-clubs-data.zip`. The GitHub repository could not be fetched (rate limit); the uploaded archives were used instead.

## IDs
- All existing IDs retained verbatim (`sit_org_*`, `evt_*`, `person_*`, `rel_*`, `src_*`, `cat_*`, `dept_*`). **No new entity IDs created.**
- Legacy numeric IDs 1–39 mapped in `legacy_id_mapping.csv` by name match (case/punctuation-insensitive); each match was unique. Legacy 12 and 27 (Script Ink) → one ID.
- `observation_key` (`<source id>::<field slug>`) added inside nested source observations: deterministic, derived, not a node ID.

## Structural changes
1. Organizations: added labels (`Entity`, `InfonetManaged`, `Organization`); moved fields into a flat `properties` object.
2. `department_affiliation` → `department_affiliation_evidence` (+ `department_affiliation_status`).
3. `social_links` flattened to `social_instagram`, `social_linkedin`, `social_other`.
4. `aliases` null → `[]` (CORSIT only has aliases); `canonical_name` left null where source had none.
5. `category_id` added (1:1 from category slug); null for Script Ink.
6. `events` list on the Robotics club converted to graph edges; ID list kept as `source_event_ids`.
7. Relationship types renamed: `CLUB_ORGANIZES_EVENT` → `ORGANIZES_EVENT`; `CLUB_ASSOCIATED_WITH_DEPARTMENT` → `ASSOCIATED_WITH_DEPARTMENT`; `CLUB_HAS_FACULTY_COORDINATOR` → `HAS_ROLE_IN` (direction Person→Organization kept as stored; legacy type name implied the opposite). Original type kept as `legacy_type`.
8. Relationships split: 10 evidenced, 4 quarantined candidates (ICI/ASCE department; two Ashwin role edges), 3 category edges folded into properties. All 17 accounted for.
9. Events: added derived `verification_status` (from the cited source observation) with its basis; `organization_id` kept as source FK.
10. People: record kept as staging with `node_creation_status = deferred_pending_verification`; role observations preserved verbatim.
11. Source observations: one record per source (existing IDs); nested observations preserved; `associated_organization_ids` de-duplicated in properties (Script Ink listed twice), original recorded in `normalization_notes`.
12. Added `review_flags` and `legacy_ids` properties to organizations.

## Reconciliation (the only content-level edit)
- `sit_org_robotics_club.source_ids` extended with `src_eee_department`, because that source observation lists the club in `associated_organization_ids` but the club did not reference it back. Not added to any relationship's evidence.

## Not changed / deliberately not done
- No values altered or removed; no nulls filled; no categories chosen for Script Ink; no chapters dropped or merged; no aliases merged beyond what the source states; no department mapped to ECE/CSE/ISE; no Person node approved; no events dated; no organization status asserted.
- Original files untouched.

## Added helper files (outside the required ten)
`tools/build_v1.py`, `tools/validate_v1.py`, `tools/write_docs.py`, `tools/validation_results.json`, `tools/source_checksums.json` — to reproduce and audit the run.

## Source checksums (SHA-256, taken at build time)
| File | SHA-256 |
|---|---|
{ck}
"""
open(f"{OUT}/normalization_change_log.md", "w", encoding="utf-8").write(cl)
print("docs written")
