# INFONET — Database Design

**Version:** 1.0-draft  
**Date:** 2026-10-26  
**Status:** Implementation baseline; reconcile with the live database before release  
**Depends on:** `PRD.md` (the revised PRD in the current workspace), `02-TRD-revised.md`, `03-System-Design-reviewed.md`, `04-API-Specification-reviewed.md`, and the verified Neo4j Desktop session.

## 1. Purpose

This document defines the Neo4j graph used by the INFONET CSE-only MVP. It distinguishes the original normalized pipeline snapshot from the current live database, which has a user-confirmed HOD relationship added manually. The Stage-1 pipeline must remain unchanged. Any additional confirmed fact must be represented as an explicit, version-controlled project override and applied by the separate loader—not silently inserted into Stage-1 normalization.

## 2. Current observed baseline

The user ran the CSV loads and count queries in Neo4j Desktop 2.3.0 against the local `neo4j` database. Reported results:

| Item | Live count / value |
|---|---:|
| Department entities | 1 |
| Person entities | 59 |
| Laboratory entities | 14 |
| Program entities | 7 |
| **Entity nodes** | **81** |
| `AFFILIATED_WITH` | 59 |
| `HAS_LABORATORY` | 14 |
| `OFFERS_PROGRAM` | 7 |
| `IS_HOD_OF` | 1 |
| **All relationships** | **81** |

The original normalized CSV snapshot contains 81 entity records and 80 relationship records. The extra live relationship is `(:Person)-[:IS_HOD_OF]->(:Department)` for Dr. R. Sumathi. It was added after the user stated that she is the new HOD and confirmed the resulting query output. This is **user-confirmed project information**, not independent verification from an official institutional source. Preserve that distinction in API/UI provenance.

The database counts above are user-reported query results, not an independently executed audit by this document's author. Re-run the verification queries in §9 before treating them as a release check.

## 3. Graph scope and ownership

### 3.1 Entity nodes

Every application-managed entity has labels `:InfonetManaged:Entity` plus exactly one type label:

- `:Department`
- `:Person`
- `:Laboratory`
- `:Program`

Entity IDs are copied exactly from the normalized data. Do not derive type from ID prefixes. Required unique constraint:

```cypher
CREATE CONSTRAINT infonet_entity_id IF NOT EXISTS
FOR (n:Entity) REQUIRE n.id IS UNIQUE;
```

### 3.2 Relationship allow-list

| Type | Direction | Current count | Meaning / provenance |
|---|---|---:|---|
| `AFFILIATED_WITH` | Person → Department | 59 | Inferred from CSE page context; needs review |
| `HAS_LABORATORY` | Department → Laboratory | 14 | Inferred from CSE page context; needs review |
| `OFFERS_PROGRAM` | Department → Program | 7 | Inferred from CSE page context; needs review |
| `IS_HOD_OF` | Person → Department | 1 | Current HOD assertion; user-confirmed on 2026-10-26, not independently source-verified |

Only these four relationship types are eligible for the current application graph. Relationship ownership is established by the approved type and both endpoints being `:InfonetManaged`; Neo4j relationships cannot receive labels. Do not use a fictitious relationship ownership label.

### 3.3 Auxiliary records

The pipeline design describes `HodClaim`, `ProgramConflict`, and `PipelineRun` as auxiliary nodes, not graph entities. If they are present in the loaded graph, they must not be counted as `:Entity` nodes or included in the Cytoscape graph response. Preserve the original HOD source claim as an observation if the pipeline supplies it; the new user-confirmed current-HOD relationship does not retroactively make that source claim independently verified. Preserve the unresolved evening-program conflict and both program records.

## 4. Entity properties

Use normalized field names in `snake_case`; do not invent fields or fill missing values. Optional absent values are represented as `null` in API responses and included in `missing_fields` where specified.

### Department

Known core fields: `id`, `name`, `description`, `source_url`, `content_hash`. The current ID observed in Neo4j is `DEPT-9d979a8ef1d6`; name is `Computer Science & Engineering`. `source_url` is page-level provenance. Do not add `extraction_status` or `department_link_status` to the stored Department node because the normalized Department record does not contain them. API/UI may expose display-only `not_recorded` metadata.

### Person

Known fields include `id`, `name`, `role_title`, `person_category`, `directory_category`, `department_id`, `department_link_status`, `extraction_status`, `source_url`, `source_section`, `source_evidence`, `content_hash`; `resume_url` is optional and returned exactly as stored. Current HOD person: `id = DERIVED-PERSON-3e943445fa58`, `name = Dr. R Sumathi` (the live node's stored value). Preserve role-title text; do not rewrite it as the source of truth for current HOD status.

### Laboratory

Known fields include `id`, `name`, `department_id`, `department_link_status`, `extraction_status`, `extraction_method`, `source_section`, `source_url`, `content_hash`. The current dataset does not provide equipment, location, in-charge, description, or `source_evidence`; do not synthesize them.

### Program

Known fields include `id`, `name`, `level`, `department_id`, `department_link_status`, `extraction_status`, `extraction_method`, `source_section`, `source_evidence`, `source_url`, `content_hash`; optional fields include raw `intake`, integer `intake_count`, `duration`, and `conflict_group`. Keep the two evening-program records separate. Preserve the Ph.D. row's absent fields as missing; do not fill them from guesses.

## 5. HOD assertion: explicit override and provenance

The current HOD relationship is a deliberate project-level override because the normalized CSV relationship set does not include it. To make database rebuilds deterministic, introduce a version-controlled file such as `backend/config/relationship_overrides.json` (or a shared root `config/relationship_overrides.json`, chosen once by the implementation team) with a record conceptually equivalent to:

```json
{
  "id": "OVERRIDE-IS-HOD-OF-DERIVED-PERSON-3e943445fa58-DEPT-9d979a8ef1d6",
  "type": "IS_HOD_OF",
  "source_id": "DERIVED-PERSON-3e943445fa58",
  "target_id": "DEPT-9d979a8ef1d6",
  "status": "current",
  "confirmation_source": "user_confirmed",
  "confirmed_on": "2026-10-26",
  "independent_source_verified": false
}
```

This example is a proposed configuration schema, not a claim that the file already exists. The loader must validate the source and target IDs, allow only explicitly declared override types, apply the override idempotently, and fail the load if either endpoint is missing. It must preserve the original pipeline files unchanged. The live relationship should receive a deterministic `id` during reconciliation; the manually created relationship currently may not have one, so migration logic must match the existing endpoint pair/type and set the ID rather than creating a duplicate.

Do not label the relationship `verified` or claim an official source. In UI, present “Current HOD — user-confirmed; not independently source-verified” until an official source is recorded.

## 6. Constraints, indexes, and data integrity

- Required: uniqueness constraint on `:Entity(id)`.
- Relationship IDs must be deterministic and stable; if the selected Neo4j edition/version supports relationship property uniqueness constraints, use one. Regardless, loader validation must detect duplicate relationship IDs and duplicate endpoint/type combinations where prohibited.
- Do not assume a relationship constraint is supported by the installed Neo4j version without checking. Provide a tested fallback using loader-side duplicate detection and read-back validation.
- Never delete or prune unmanaged nodes or relationships. A loader may reconcile only `:InfonetManaged` nodes and approved relationships whose endpoints are both managed.
- Use transactions for each logical load/reconciliation phase. A failure must be reported and must not be represented as a successful load.
- The API uses read-only sessions/transactions; only the dedicated loader writes.

## 7. Reconciliation rules

1. Read the exact normalized files and manifest produced by Stage-1; do not change Stage-1.
2. Validate input fields, IDs, endpoints, duplicate IDs, required fields, and manifest counts before writing.
3. Upsert entities and approved CSV relationships idempotently.
4. Apply the explicit HOD override after endpoint validation.
5. Preserve observations and conflict metadata according to the reviewed TRD/System Design; never create an HOD relationship merely because an old `HodClaim` exists.
6. Read back and reconcile expected entity and relationship counts, property fingerprints, and override state.
7. Only prune stale INFONET-managed data after validation succeeds and only inside the ownership boundary.
8. Emit a load report with input hashes, counts, validation issues, loader version, Neo4j version, and result. No successful report if any blocking validation failed.

## 8. Queries for live verification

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

HOD relationship and provenance:

```cypher
MATCH (p:InfonetManaged:Person)-[r:IS_HOD_OF]->(d:InfonetManaged:Department)
RETURN p.id, p.name, d.id, d.name, properties(r) AS relationshipProperties;
```

No disconnected entities:

```cypher
MATCH (n:InfonetManaged:Entity)
WHERE NOT (n)--()
RETURN n.id, labels(n);
```

Expected current totals are 81 entity nodes; 59/14/7/1 for the four relationship types above; 81 total relationships; and zero disconnected entity nodes. Auxiliary nodes, if loaded, are excluded from entity counts.

## 9. Decisions required before release

- Choose and document the single location for `relationship_overrides.json`.
- Confirm the actual Neo4j version/edition and whether relationship uniqueness constraints are supported.
- Decide whether to use a dedicated database or consistently scope all queries to INFONET-managed records. The current Desktop instance has a local `neo4j` database; no claim is made here that database isolation is already configured.
- Update the API specification and shared relationship allow-list to include `IS_HOD_OF` before implementing the API graph endpoint.
- Keep the user-confirmed HOD assertion distinct from independent source verification.
