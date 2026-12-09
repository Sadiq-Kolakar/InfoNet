#!/usr/bin/env python3
"""INFONET club dataset normalization v1 -> JSON/CSV outputs (docs written by write_docs.py).
Reads source package read-only. No Neo4j connection. No Cypher executed."""
import json, csv, re, sys, os, hashlib

SRC = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/src/sit_zip/sit-clubs-data/sit-clubs-data"
LEG = sys.argv[2] if len(sys.argv) > 2 else "/home/claude/src/clubs_zip/clubs/clubs"
OUT = sys.argv[3] if len(sys.argv) > 3 else "/home/claude/work/normalized/clubs/v1"
GEN = "2026-11-29"
os.makedirs(OUT, exist_ok=True)

def jl(p): return json.load(open(p, encoding="utf-8"))
def jd(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False); f.write("\n")
def wcsv(name, header, rows):
    with open(os.path.join(OUT, name), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n"); w.writerow(header); w.writerows(rows)
def norm(s): return re.sub(r"[^a-z0-9]+", "", s.lower())
def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")

orgs_src = jl(f"{SRC}/entities/clubs.json")
events_src = jl(f"{SRC}/entities/events.json")
people_src = jl(f"{SRC}/entities/people.json")
depts_src = jl(f"{SRC}/entities/departments.json")
cats_src = jl(f"{SRC}/entities/categories.json")
rels_src = jl(f"{SRC}/relationships/relationships.json")
obs_src = jl(f"{SRC}/source_observations/source_observations.json")
legacy = jl(f"{LEG}/clubs.json")

CAT_BY_SLUG = {c["slug"]: c["id"] for c in cats_src}
rel_by_id = {r["id"]: r for r in rels_src}
LEG_TYPE_TO_SLUG = {"Technical": "technical_club", "Cultural": "cultural_club", "Student Chapter": "student_chapter"}

# ---------- legacy -> canonical mapping ----------
by_norm = {}
for o in orgs_src: by_norm.setdefault(norm(o["name"]), []).append(o)
legacy_map, legacy_ids_by_org = [], {}
for r in legacy:
    m = by_norm.get(norm(r["club_name"]), [])
    assert len(m) == 1, ("ambiguous/unmatched legacy", r)
    o = m[0]
    exact = r["club_name"] == o["name"]
    slug_leg = LEG_TYPE_TO_SLUG[r["club_type"]]
    if o["category"] == slug_leg: cons = "consistent"
    elif slug_leg in o.get("category_observations", []): cons = "conflict_both_categories_retained"
    else: cons = "INCONSISTENT"
    notes = []
    if not exact: notes.append(f"legacy name '{r['club_name']}' differs from structured display name '{o['name']}' (case/punctuation only); structured name kept")
    if o["id"] == "sit_org_script_ink": notes.append("Second legacy row for same organization; both legacy IDs map to ONE canonical ID; legacy category preserved in this row; see manual_review_required.csv")
    if o["id"] == "sit_org_robotics_club": notes.append("Robotics club / CORSIT alias mapping unconfirmed")
    legacy_map.append([r["club_id"], r["club_name"], r["club_type"], r["website"], r["description"], r["contact_details"],
        o["id"], o["name"], "exact_name" if exact else "normalized_name_match(case/punctuation)", "high",
        o["category"], cons, "; ".join(notes)])
    legacy_ids_by_org.setdefault(o["id"], []).append(int(r["club_id"]))
for o in orgs_src:
    if o["id"] not in legacy_ids_by_org:
        legacy_map.append(["", "", "", "", "", "", o["id"], o["name"], "no_legacy_counterpart", "n/a", o["category"], "n/a",
            "Present only in structured dataset (found on SIT campus page, not in legacy directory extract)"])
wcsv("legacy_id_mapping.csv",
     ["legacy_id","legacy_name","legacy_club_type","legacy_website","legacy_description","legacy_contact_details",
      "canonical_id","structured_display_name","mapping_method","mapping_confidence","structured_category","category_consistency","notes"], legacy_map)

# ---------- review flags ----------
CHAPTERS = [o["id"] for o in orgs_src if o["category"] == "student_chapter"]
def org_flags(o):
    f = []
    if o["id"] == "sit_org_script_ink": f.append("category_conflict_two_directory_categories")
    if o["id"] == "sit_org_robotics_club": f.append("alias_mapping_unconfirmed_robotics_club_vs_corsit")
    if o["id"] in ("sit_org_indian_concrete_institute_student_chapter", "sit_org_american_society_of_civil_engineers"):
        f += ["department_affiliation_unverified_cv_inferred", "faculty_coordinator_role_not_confirmed_current"]
    if o["id"] in CHAPTERS: f.append("student_chapter_counter_mismatch_10_listed_vs_12_names")
    if o["id"] != "sit_org_robotics_club": f.append("no_individual_official_profile_found")
    return f

# ---------- organizations ----------
dept_rel_status = {r["from_id"]: r["verification_status"] for r in rels_src if r["type"] == "CLUB_ASSOCIATED_WITH_DEPARTMENT"}
org_records = []
for o in orgs_src:
    src_ids = list(o["source_ids"]); notes = []
    for s in obs_src:  # reconcile one-directional source reference
        if o["id"] in s["associated_organization_ids"] and s["id"] not in src_ids:
            src_ids.append(s["id"])
            notes.append(f"source_ids extended with '{s['id']}': source observation lists this organization in associated_organization_ids but organization record did not reference it back (reconciliation, documented in normalization_change_log.md)")
    sl = o["social_links"]
    cid = CAT_BY_SLUG.get(o["category"])  # None for pending-review placeholder
    p = {
        "id": o["id"], "name": o["name"], "canonical_name": o.get("canonical_name"), "aliases": o.get("aliases") or [],
        "category": o["category"], "category_id": cid, "category_observations": o.get("category_observations"),
        "organization_kind": o["organization_kind"],
        "short_description": o["short_description"], "detailed_description": o["detailed_description"],
        "department_affiliation_evidence": o["department_affiliation"],
        "department_affiliation_status": dept_rel_status.get(o["id"]),
        "establishment_year": o["establishment_year"], "operational_status": o["operational_status"], "status_evidence": o["status_evidence"],
        "official_email": o["official_email"], "phone": o["phone"], "official_website": o["official_website"],
        "social_instagram": sl["instagram"], "social_linkedin": sl["linkedin"], "social_other": sl["other"],
        "focus_areas": o["focus_areas"], "activities": o["activities"],
        "verification_status": o["verification_status"], "notes": o.get("notes"),
        "source_ids": src_ids, "review_flags": org_flags(o), "legacy_ids": legacy_ids_by_org.get(o["id"], []),
    }
    rec = {"id": o["id"], "labels": ["Entity", "InfonetManaged", "Organization"], "properties": p}
    if o.get("events"): rec["source_event_ids"] = o["events"]
    if notes: rec["normalization_notes"] = notes
    org_records.append(rec)
org_counts = {}
for r in org_records:
    org_counts[r["properties"]["organization_kind"]] = org_counts.get(r["properties"]["organization_kind"], 0) + 1
jd("organizations.json", {"dataset": "infonet-clubs", "version": "v1", "generated_on": GEN, "record_type": "Organization",
    "count": len(org_records), "counts_by_organization_kind": org_counts,
    "null_handling": "Nulls and empty lists are retained here to preserve the source schema. At Neo4j import time, null properties are omitted (Neo4j cannot store null); omission must be read as 'unknown', never 'none'.",
    "records": org_records})

# ---------- events ----------
EVT_OBS = {
 "evt_corsit_roboexpo": ("src_corsit_profile", "events"), "evt_corsit_workshop": ("src_corsit_profile", "events"),
 "evt_corsit_robocor": ("src_corsit_profile", "events"), "evt_corsit_hackfest": ("src_corsit_profile", "events"),
 "evt_igbc_photography_2025": ("src_architecture_activities", "IGBC photography competition"),
 "evt_igbc_essay_2025": ("src_architecture_activities", "IGBC essay competition"),
 "evt_igbc_webinar_2025": ("src_architecture_activities", "IGBC webinar"),
 "evt_fsai_fire_safety_2024": ("src_architecture_activities", "FSAI technical session"),
 "evt_igbc_documentary_2023": ("src_architecture_activities", "IGBC documentary screening"),
 "evt_medini_autodesk_2023": ("src_architecture_activities", "Medini workshop"),
}
obs_lookup = {(s["id"], ob["field"]): ob for s in obs_src for ob in s["observations"]}
evt_records = []
for e in events_src:
    sid, fld = EVT_OBS[e["id"]]; ob = obs_lookup[(sid, fld)]
    flags = []
    if e["organization_id"] is None: flags.append("organizer_not_established_as_sit_organization")
    p = {"id": e["id"], "name": e["name"], "description": e["description"], "event_category": e["event_category"],
         "date_start": e["date_start"], "date_end": e["date_end"], "date_status": e["date_status"], "venue": e["venue"],
         "organizer_name_as_source": e.get("organizer_name_as_source"), "notes": e.get("notes"),
         "verification_status": ob["verification_status"], "verification_status_basis": f"derived from source observation '{sid}' field '{fld}' (event records carry no status of their own)",
         "source_ids": e["source_ids"], "source_observation_field": fld, "review_flags": flags}
    evt_records.append({"id": e["id"], "labels": ["Entity", "InfonetManaged", "Event"], "properties": p, "organization_id": e["organization_id"]})
jd("events.json", {"dataset": "infonet-clubs", "version": "v1", "generated_on": GEN, "record_type": "Event", "count": len(evt_records),
    "note": "Top-level 'organization_id' is the source foreign key; in the graph it is realised by ORGANIZES_EVENT (Organization -> Event). null = organizer not established. Dates kept at published precision (see date_status); no dates, venues or organizers inferred.",
    "records": evt_records})

# ---------- people ----------
ppl = []
for pr in people_src:
    p = {"id": pr["id"], "name": pr["name"], "current_role_status": pr["current_role_status"],
         "role_observations_json": json.dumps(pr["role_observations"], ensure_ascii=False),
         "source_ids": sorted({ro["source_id"] for ro in pr["role_observations"]}),
         "review_flags": ["role_not_confirmed_current", "person_node_creation_deferred", "existing_person_node_match_unresolved"]}
    ppl.append({"id": pr["id"], "labels": ["Entity", "InfonetManaged", "Person"], "properties": p,
        "node_creation_status": "deferred_pending_verification",
        "import_blockers": ["role_not_confirmed_current", "no_check_against_existing_neo4j_person_nodes"],
        "role_observations": pr["role_observations"]})
jd("people.json", {"dataset": "infonet-clubs", "version": "v1", "generated_on": GEN, "record_type": "Person", "count": len(ppl),
    "note": "Staging record retained so no source data is lost. It must NOT be imported as a Person node until a current-role source exists and the existing Person nodes have been checked. Name appears only in an official-but-outdated CV role observation.",
    "records": ppl})

# ---------- relationships ----------
dept_ids = {d["id"] for d in depts_src}
ORG_IDS = {o["id"] for o in orgs_src}; EVT_IDS = {e["id"] for e in events_src}; PER_IDS = {p["id"] for p in people_src}
def lbl(i):
    return "Organization" if i in ORG_IDS else "Event" if i in EVT_IDS else "Person" if i in PER_IDS else "Department" if i in dept_ids else "Category" if i in CAT_BY_SLUG.values() else "UNKNOWN"
role_by_org = {ro["organization_id"]: ro for pr in people_src for ro in pr["role_observations"]}
good, cand, folded = [], [], []
for r in rels_src:
    base = {"id": r["id"], "legacy_type": r["type"], "legacy_from_id": r["from_id"], "legacy_to_id": r["to_id"]}
    props = {"id": r["id"], "legacy_type": r["type"], "verification_status": r["verification_status"],
             "source_observation_ids": r["source_observation_ids"], "notes": r.get("notes")}
    t = r["type"]
    if t.endswith("BELONGS_TO_CATEGORY"):
        org = next(o for o in orgs_src if o["id"] == r["from_id"])
        folded.append({**base, "verification_status": r["verification_status"], "source_observation_ids": r["source_observation_ids"],
            "folded_into": "Organization.category / Organization.category_id",
            "preserved_value": {"category": org["category"], "category_id": r["to_id"]},
            "reason": "Category is modelled as a property (organization_kind/category) per the proposed model; no Category node type is created."})
        continue
    if t == "CLUB_ORGANIZES_EVENT":
        rec = {**props, "from": {"id": r["from_id"], "label": "Organization"}, "to": {"id": r["to_id"], "label": "Event"}, "type": "ORGANIZES_EVENT"}
        rec = {"id": r["id"], "type": "ORGANIZES_EVENT", "from": {"id": r["from_id"], "label": "Organization"}, "to": {"id": r["to_id"], "label": "Event"},
               "properties": props, "import_blockers": []}
        good.append(rec)
    elif t == "CLUB_ASSOCIATED_WITH_DEPARTMENT":
        confirmed = r["verification_status"] == "source_confirmed"
        props["association_basis"] = "official_page_lists_lab_under_department" if confirmed else "inferred_from_faculty_cv_role_context"
        rec = {"id": r["id"], "type": "ASSOCIATED_WITH_DEPARTMENT", "from": {"id": r["from_id"], "label": "Organization"},
               "to": {"id": r["to_id"], "label": "Department", "neo4j_node_status": "not_in_known_existing_department_ids"},
               "properties": props,
               "import_blockers": ["target_department_node_unresolved"] + ([] if confirmed else ["department_affiliation_not_explicitly_supported"])}
        (good if confirmed else cand).append(rec)
    elif t == "CLUB_HAS_FACULTY_COORDINATOR":
        ro = role_by_org[r["to_id"]]; pr = people_src[0]
        props.update({"role_title": ro["role"], "role_type": "faculty_coordinator", "academic_year": ro["academic_year"],
                      "date_context": ro["date_context"], "current_status": pr["current_role_status"]})
        rec = {"id": r["id"], "type": "HAS_ROLE_IN", "from": {"id": r["from_id"], "label": "Person"}, "to": {"id": r["to_id"], "label": "Organization"},
               "properties": props, "import_blockers": ["role_not_confirmed_current", "person_node_creation_deferred"],
               "normalization_notes": ["Legacy type name CLUB_HAS_FACULTY_COORDINATOR reads Club->Person but stored direction is Person->Club; direction kept as stored (Person -> Organization) and type renamed to match."]}
        cand.append(rec)
    else:
        raise SystemExit(f"unhandled relationship type {t}")
dept_block = [{**d, "neo4j_match_status": "no_existing_neo4j_department_id_known; existing known IDs are CSE, ECE, ISE only; do NOT map EEE to ECE"} for d in depts_src]
jd("relationships.json", {"dataset": "infonet-clubs", "version": "v1", "generated_on": GEN,
    "counts": {"source_relationships": len(rels_src), "relationships": len(good), "candidate_relationships_not_for_import": len(cand), "folded_into_properties": len(folded)},
    "note": "17 source relationships are fully accounted for: 'relationships' = evidenced, import-eligible by evidence (check import_blockers); 'candidate_relationships_not_for_import' = kept for traceability, NOT to be imported; 'folded_into_properties' = category edges converted to Organization.category/category_id.",
    "referenced_departments": dept_block,
    "relationships": good, "candidate_relationships_not_for_import": cand, "folded_into_properties": folded})

# ---------- source observations ----------
so = []
for s in obs_src:
    seen, dedup = {}, []
    for oid in s["associated_organization_ids"]:
        seen[oid] = seen.get(oid, 0) + 1
        if oid not in dedup: dedup.append(oid)
    nested, keys = [], set()
    for ob in s["observations"]:
        k = f"{s['id']}::{slug(ob['field'])}"; assert k not in keys; keys.add(k)
        nested.append({"observation_key": k, **ob})
    notes = [f"associated_organization_ids listed '{k}' {v} times in source; de-duplicated in properties (reason: Script Ink appears in two directory categories)" for k, v in seen.items() if v > 1]
    p = {"id": s["id"], "url": s["url"], "title": s["title"], "source_type": s["source_type"], "date_accessed": s["date_accessed"],
         "associated_organization_ids": dedup, "observations_json": json.dumps(s["observations"], ensure_ascii=False)}
    rec = {"id": s["id"], "labels": ["SourceObservation", "InfonetManaged"], "properties": p, "observations": nested}
    if notes: rec["normalization_notes"] = notes
    so.append(rec)
jd("source_observations.json", {"dataset": "infonet-clubs", "version": "v1", "generated_on": GEN, "record_type": "SourceObservation", "count": len(so),
    "note": "Granularity preserved: one record per source (existing IDs kept). Nested field-level observations are kept in 'observations' and serialised to 'observations_json' for Neo4j (no nested maps). observation_key is a deterministic derived key, not a node ID.",
    "records": so})

# ---------- manual review ----------
mr = []
src_rows = list(csv.reader(open(f"{SRC}/reports/manual_review_required.csv", encoding="utf-8-sig")))[1:]
for i, (rt, rid, issue, act) in enumerate(src_rows, 1):
    sev = "high" if i in (1, 5, 6, 7) else "medium"
    mr.append([f"MR-S{i:02d}", "source_report", sev, rt, rid, issue, act])
audit = [
 ("high","department","dept_electrical_electronics_engineering","EEE (Electrical & Electronics) is not ECE (Electronics & Communication). Existing Neo4j departments are CSE, ECE, ISE only; EEE has no known node.","Create/identify EEE Department node deliberately; never remap to DEPT-ece-sit."),
 ("high","department","dept_civil_engineering","Civil Engineering has no known Neo4j node and its only source is a faculty CV PDF.","Find an official department page before creating the node."),
 ("high","relationship","rel_ashwin_ici; rel_ashwin_asce","Legacy type CLUB_HAS_FACULTY_COORDINATOR reads Club->Person but stored direction is Person->Club.","Direction normalised to Person->Organization (HAS_ROLE_IN); confirm."),
 ("high","person","person_dr_ashwin_kn","Person node not to be created from CV-only role evidence; may already exist as a Person node in Neo4j under another ID.","Check existing Person nodes; obtain a current-year coordinator roster."),
 ("medium","organization","sit_org_robotics_club","src_eee_department lists Robotics Club under associated_organization_ids but the org record did not reference it back; org source_ids reconciled. It is also plausible extra evidence for rel_corsit_department (not added).","Decide whether to add src_eee_department to rel_corsit_department evidence."),
 ("medium","relationship","rel_corsit_department","Evidence is lab-under-EEE on the lab page; membership is described as interdisciplinary. Association is lab/club-level, not exclusive.","Confirm whether club-to-department edge is wanted."),
 ("medium","category","cat_*","Category nodes folded into Organization.category/category_id; 3 source category relationships converted (rel_robotics_category, rel_national_service_scheme_nss_category, rel_national_cadet_corps_ncc_category).","Confirm no Category node is wanted."),
 ("medium","organization","sit_org_script_ink","category value 'multiple_categories_pending_review' is a placeholder, not a real category; category_id is null.","Never create a category from this string; resolve with SIT."),
 ("medium","organization","sit_org_national_service_scheme_nss; sit_org_national_cadet_corps_ncc","Found on campus page only (not clubs directory); organization_kind 'student_organization' is the source's label; both are national programmes, not typical clubs. Not in legacy dataset.","Confirm kind and whether they belong in the clubs set."),
 ("medium","source_observation","all","Source observations are per-source with nested observations; existing SourceObservation nodes may be finer-grained, and may or may not carry InfonetManaged.","Compare with existing SourceObservation nodes before import."),
 ("low","organization","legacy names","Legacy names differ in case/punctuation (e.g. 'TAR – Racing Club' vs 'TAR- Racing Club'; 'Panthers Dance Crew' vs 'Panthers Dance crew'); structured display names kept.","Confirm preferred display names with SIT."),
 ("low","organization","all","Legacy 'website' (https://sit.ac.in/clubs/) is the directory URL, not an organization website; not copied to official_website.","None unless a club-specific site is found."),
 ("low","organization","sit_org_ieee_photonics_comsoc_society","Name combines 'Photonics' and 'ComSoc'; unclear whether one chapter or two. May bear on the 10 vs 12 chapter count.","Confirm with SIT; do not split or merge without evidence."),
 ("low","event","evt_corsit_roboexpo; evt_corsit_workshop; evt_corsit_robocor; evt_corsit_hackfest","No dates or venues published; left null.","Obtain dates from CORSIT or SIT."),
 ("low","event","evt_igbc_webinar_2025","Description names an external speaker; no Person node created.","None."),
]
for i, a in enumerate(audit, 1): mr.append([f"MR-A{i:02d}", "normalization_audit", *a])
wcsv("manual_review_required.csv", ["review_id","origin","severity","record_type","record_id","issue","recommended_action"], mr)

# ---------- checksums (for change log) ----------
sums = {}
for root in (SRC, LEG):
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            p = os.path.join(dp, f); sums[os.path.relpath(p, os.path.dirname(os.path.dirname(root)) if root == SRC else os.path.dirname(os.path.dirname(root)))] = hashlib.sha256(open(p, "rb").read()).hexdigest()
json.dump(sums, open(os.path.join(OUT, "..", "tools", "source_checksums.json"), "w"), indent=1)
print("built", len(org_records), len(evt_records), len(ppl), len(good), len(cand), len(folded), len(so), "legacy rows", len(legacy_map), "manual review", len(mr))
