#!/usr/bin/env python3
"""Independent validation of normalized/clubs/v1 against the untouched source package. Read-only."""
import json, csv, re, sys, os, hashlib
SRC = "/home/claude/src/sit_zip/sit-clubs-data/sit-clubs-data"; LEG = "/home/claude/src/clubs_zip/clubs/clubs"
OUT = "/home/claude/work/normalized/clubs/v1"
J = lambda p: json.load(open(p, encoding="utf-8"))
norm = lambda s: re.sub(r"[^a-z0-9]+", "", s.lower())
res = []  # (check, ok, detail)
def chk(name, ok, detail=""): res.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

O = J(f"{OUT}/organizations.json")["records"]; E = J(f"{OUT}/events.json")["records"]; P = J(f"{OUT}/people.json")["records"]
R = J(f"{OUT}/relationships.json"); S = J(f"{OUT}/source_observations.json")["records"]
so = J(f"{SRC}/entities/clubs.json"); se = J(f"{SRC}/entities/events.json"); sp = J(f"{SRC}/entities/people.json")
sr = J(f"{SRC}/relationships/relationships.json"); sobs = J(f"{SRC}/source_observations/source_observations.json")
sd = J(f"{SRC}/entities/departments.json"); sc = J(f"{SRC}/entities/categories.json"); leg = J(f"{LEG}/clubs.json")
allrels = R["relationships"] + R["candidate_relationships_not_for_import"]

# 1-2 unique IDs
eids = [r["id"] for r in O + E + P]
chk("Unique Entity IDs (orgs+events+people)", len(eids) == len(set(eids)), f"{len(eids)} ids")
sids = [r["id"] for r in S]
chk("Unique SourceObservation IDs", len(sids) == len(set(sids)), f"{len(sids)} ids")
chk("Entity IDs disjoint from SourceObservation IDs", not (set(eids) & set(sids)))
chk("Relationship IDs unique", len({r["id"] for r in allrels} | {f["id"] for f in R["folded_into_properties"]}) == 17)
# labels
chk("All entity records carry Entity+InfonetManaged+specific label",
    all(r["labels"][:2] == ["Entity", "InfonetManaged"] and len(r["labels"]) == 3 for r in O + E + P))
chk("Org labels = Organization only (no duplicate org node types)", all(r["labels"][2] == "Organization" for r in O))
chk("properties.id equals record id", all(r["properties"]["id"] == r["id"] for r in O + E + P + S))
# 3 endpoints
oi, ei, pi = {r["id"] for r in O}, {r["id"] for r in E}, {r["id"] for r in P}
di = {d["id"] for d in sd}; ci = {c["id"] for c in sc}
bad = []
for r in allrels:
    for side in ("from", "to"):
        i, l = r[side]["id"], r[side]["label"]
        if not ((l == "Organization" and i in oi) or (l == "Event" and i in ei) or (l == "Person" and i in pi) or (l == "Department" and i in di)): bad.append((r["id"], side, i, l))
for f in R["folded_into_properties"]:
    if f["legacy_from_id"] not in oi or f["legacy_to_id"] not in ci: bad.append((f["id"], "folded"))
chk("Relationship endpoints valid (orgs/events/people in files; departments in source departments.json; categories in source categories.json)", not bad, str(bad))
chk("No relationship points at a Department in the existing-Neo4j ID set (DEPT-*)", all(not r["to"]["id"].startswith("DEPT-") for r in allrels if r["to"]["label"] == "Department"))
# 4 events -> orgs
evbad = [e["id"] for e in E if e["organization_id"] is not None and e["organization_id"] not in oi]
chk("Event->Organization references valid", not evbad, str(evbad))
org_rel = {(r["from"]["id"], r["to"]["id"]) for r in R["relationships"] if r["type"] == "ORGANIZES_EVENT"}
chk("Every event with organization_id has exactly one ORGANIZES_EVENT edge, none without", all(((e["organization_id"], e["id"]) in org_rel) == (e["organization_id"] is not None) for e in E)
    and len(org_rel) == sum(e["organization_id"] is not None for e in E))
chk("Org source_event_ids match ORGANIZES_EVENT edges", all(all((o["id"], ev) in org_rel for ev in o.get("source_event_ids", [])) for o in O))
chk("Medini event has no organization and no ORGANIZES_EVENT edge; Medini is not an Organization",
    next(e for e in E if e["id"] == "evt_medini_autodesk_2023")["organization_id"] is None and not any("medini" in o["id"].lower() or "medini" in o["properties"]["name"].lower() for o in O))
# 5 source refs
refs = []
for r in O + E + P:
    for s in r["properties"]["source_ids"]:
        if s not in sids: refs.append((r["id"], s))
for r in allrels + R["folded_into_properties"]:
    for s in r.get("properties", r).get("source_observation_ids", []):
        if s not in sids: refs.append((r["id"], s))
for s in S:
    for o in s["properties"]["associated_organization_ids"]:
        if o not in oi: refs.append((s["id"], o))
chk("All source observation references resolve", not refs, str(refs))
chk("Every org/event has >=1 source reference", all(r["properties"]["source_ids"] for r in O + E))
asc = {s["id"]: set(s["properties"]["associated_organization_ids"]) for s in S}
chk("Org.source_ids and SourceObservation.associated_organization_ids are mutually consistent", all((o["id"] in asc[s]) == (s in o["properties"]["source_ids"]) for o in O for s in asc))
ev_obs_ok = all((e["properties"]["source_ids"][0], e["properties"]["source_observation_field"]) in {(s["id"], ob["field"]) for s in sobs for ob in s["observations"]} for e in E)
chk("Event source_observation_field exists in cited source", ev_obs_ok)
# 6 duplicates
names = [norm(o["properties"]["name"]) for o in O]
chk("No duplicate canonical organizations (normalized names)", len(names) == len(set(names)))
al = {}
for o in O:
    for a in [o["properties"]["name"], o["properties"]["canonical_name"], *o["properties"]["aliases"]]:
        if a: al.setdefault(norm(a), set()).add(o["id"])
chk("No name/alias collides across different organizations", all(len(v) == 1 for v in al.values()), str({k: v for k, v in al.items() if len(v) > 1}))
chk("Script Ink is exactly one organization", sum(1 for o in O if norm(o["properties"]["name"]) == "scriptink") == 1)
# 7 no loss
chk("Org count 40 == source 40", len(O) == len(so) == 40)
chk("Event count 10 / person 1 / source obs 6 preserved", len(E) == len(se) == 10 and len(P) == len(sp) == 1 and len(S) == len(sobs) == 6)
chk("All 17 source relationship IDs accounted for", {r["id"] for r in allrels} | {f["id"] for f in R["folded_into_properties"]} == {r["id"] for r in sr})
chk("All source org/event/person/source IDs retained verbatim", {o["id"] for o in so} == oi and {e["id"] for e in se} == ei and {p["id"] for p in sp} == pi and {s["id"] for s in sobs} == set(sids))
chk("No new IDs generated (all output entity IDs exist in source)", set(eids) == {o["id"] for o in so} | {e["id"] for e in se} | {p["id"] for p in sp})
# field round-trip
direct = ["name","category","organization_kind","short_description","detailed_description","establishment_year","operational_status","status_evidence","official_email","phone","official_website","focus_areas","activities","verification_status","notes","canonical_name","category_observations"]
diffs = []
om = {o["id"]: o["properties"] for o in O}
for s in so:
    p = om.get(s["id"])
    if p is None:
        diffs.append((s["id"], "MISSING_IN_OUTPUT")); continue
    for k in direct:
        if s.get(k) != p[k]: diffs.append((s["id"], k, s.get(k), p[k]))
    if (s.get("aliases") or []) != p["aliases"]: diffs.append((s["id"], "aliases"))
    if s["department_affiliation"] != p["department_affiliation_evidence"]: diffs.append((s["id"], "dept"))
    sl = s["social_links"]
    if (sl["instagram"], sl["linkedin"], sl["other"]) != (p["social_instagram"], p["social_linkedin"], p["social_other"]): diffs.append((s["id"], "social"))
    if not set(s["source_ids"]) <= set(p["source_ids"]): diffs.append((s["id"], "source_ids"))
chk("Org field-by-field round-trip vs source (no value changed or dropped)", not diffs, str(diffs[:5]))
ed = []
em = {e["id"]: e["properties"] for e in E}
for s in se:
    for k in ["name","description","event_category","date_start","date_end","date_status","venue","notes"]:
        if s.get(k) != em[s["id"]][k]: ed.append((s["id"], k))
    if s["source_ids"] != em[s["id"]]["source_ids"] or s.get("organizer_name_as_source") != em[s["id"]]["organizer_name_as_source"]: ed.append((s["id"], "src/organizer"))
chk("Event field-by-field round-trip vs source", not ed, str(ed))
chk("Person role observations preserved verbatim", P[0]["role_observations"] == sp[0]["role_observations"] and P[0]["properties"]["current_role_status"] == "not_confirmed_current")
so_ob = {s["id"]: s["observations"] for s in sobs}
chk("Source observations preserved verbatim (ignoring added observation_key)", all([{k: v for k, v in ob.items() if k != "observation_key"} for ob in s["observations"]] == so_ob[s["id"]] for s in S))
# legacy mapping
lm = list(csv.DictReader(open(f"{OUT}/legacy_id_mapping.csv", encoding="utf-8-sig")))
lids = [r["legacy_id"] for r in lm if r["legacy_id"]]
chk("All 39 legacy IDs mapped to an existing canonical ID", sorted(map(int, lids)) == [r["club_id"] for r in leg] and all(r["canonical_id"] in oi for r in lm))
chk("Legacy rows with no structured match = 0; structured-only rows = 2", sum(r["mapping_method"] == "no_legacy_counterpart" for r in lm) == 2 and len(lm) == 41)
chk("Script Ink: two legacy IDs -> one canonical", sorted(r["legacy_id"] for r in lm if r["canonical_id"] == "sit_org_script_ink") == ["12", "27"])
chk("No INCONSISTENT legacy category mapping", all(r["category_consistency"] != "INCONSISTENT" for r in lm))
# 8 unsupported dept / status / contacts / coordinators
deptp = [r for r in R["relationships"] if r["type"] == "ASSOCIATED_WITH_DEPARTMENT"]
chk("Import-track department edges are all source_confirmed (only CORSIT)", [r["id"] for r in deptp] == ["rel_corsit_department"] and all(r["properties"]["verification_status"] == "source_confirmed" for r in deptp))
chk("ICI/ASCE department + Ashwin role edges quarantined in candidate section", {r["id"] for r in R["candidate_relationships_not_for_import"]} == {"rel_ici_department","rel_asce_department","rel_ashwin_ici","rel_ashwin_asce"}
    and all(r["import_blockers"] for r in R["candidate_relationships_not_for_import"]))
chk("No dept evidence text on orgs other than CORSIT/ICI/ASCE; ICI/ASCE status = needs_manual_review",
    {o["id"] for o in O if o["properties"]["department_affiliation_evidence"]} == {"sit_org_robotics_club","sit_org_indian_concrete_institute_student_chapter","sit_org_american_society_of_civil_engineers"}
    and om["sit_org_indian_concrete_institute_student_chapter"]["department_affiliation_status"] == "needs_manual_review" == om["sit_org_american_society_of_civil_engineers"]["department_affiliation_status"])
chk("No org linked to existing Neo4j departments CSE/ECE/ISE", not any(i in str(R) for i in ("DEPT-9d979a8ef1d6","DEPT-ece-sit","DEPT-ise-sit")))
chk("operational_status is 'unknown' for all 40; none has status_evidence", all(p["operational_status"] == "unknown" and p["status_evidence"] is None for p in om.values()))
chk("No contact/email/phone/social/establishment year added (all as in source)", all(om[s["id"]][k] == v for s in so for k, v in (("official_email", s["official_email"]), ("phone", s["phone"]), ("establishment_year", s["establishment_year"]))))
chk("Only 3 orgs have official_website (CORSIT lab page, NSS/NCC campus page); legacy directory URL not copied", {i for i, p in om.items() if p["official_website"]} == {"sit_org_robotics_club","sit_org_national_service_scheme_nss","sit_org_national_cadet_corps_ncc"})
chk("No coordinator/role edge outside quarantined candidates", not any(r["type"] == "HAS_ROLE_IN" for r in R["relationships"]))
chk("Events: dates/venues identical to source (none invented); venue null for all 10", all(e["properties"]["venue"] is None for e in E))
# 11 unresolved issues not converted to facts
sk = om["sit_org_script_ink"]
chk("Script Ink: category stays pending, both observations kept, no category_id", sk["category"] == "multiple_categories_pending_review" and sk["category_id"] is None and sorted(sk["category_observations"]) == ["cultural_club","technical_club"] and sk["verification_status"] == "conflicting_sources")
chk("12 student chapters all flagged for 10-vs-12 counter discrepancy; count of chapter orgs = 12", sum("student_chapter_counter_mismatch_10_listed_vs_12_names" in p["review_flags"] for p in om.values()) == 12)
chk("Chapter counter observation (10, conflicting_sources) preserved", any(ob["field"] == "chapter_counter" and ob["observed_value"] == 10 and ob["verification_status"] == "conflicting_sources" for s in S for ob in s["observations"]))
chk("Robotics/CORSIT alias kept as alias with unconfirmed flag; no second org", "alias_mapping_unconfirmed_robotics_club_vs_corsit" in om["sit_org_robotics_club"]["review_flags"] and sum("corsit" in json.dumps(o).lower() for o in O) == 1)
chk("People: no Person node eligible for import", all(p["node_creation_status"] == "deferred_pending_verification" for p in P))
chk("Directory-only flag on all orgs except CORSIT", sum("no_individual_official_profile_found" in p["review_flags"] for p in om.values()) == 39)
# file/format checks
need = ["organizations.json","events.json","people.json","relationships.json","source_observations.json","legacy_id_mapping.csv","manual_review_required.csv"]
chk("Required data files exist and parse", all(os.path.exists(f"{OUT}/{n}") for n in need))
mrr = list(csv.DictReader(open(f"{OUT}/manual_review_required.csv", encoding="utf-8-sig")))
chk("manual_review_required.csv keeps all 8 source rows", sum(r["origin"] == "source_report" for r in mrr) == 8)
# source untouched
sums = J(f"{OUT}/../tools/source_checksums.json")
cur = {}
import hashlib
for root, base in ((SRC, os.path.dirname(os.path.dirname(SRC))), (LEG, os.path.dirname(os.path.dirname(LEG)))):
    for dp, _, fs in os.walk(root):
        for f in fs: cur[os.path.relpath(os.path.join(dp, f), base)] = hashlib.sha256(open(os.path.join(dp, f), "rb").read()).hexdigest()
chk("Source files unchanged since build (checksums)", cur == sums, f"{len(cur)} files")
fails = [r for r in res if r["result"] == "FAIL"]
json.dump({"total": len(res), "passed": len(res) - len(fails), "failed": len(fails), "checks": res}, open(f"{OUT}/../tools/validation_results.json", "w"), indent=1, ensure_ascii=False)
for r in res: print(r["result"], "-", r["check"], ("| " + r["detail"]) if r["result"] == "FAIL" else "")
print(f"\n{len(res)-len(fails)}/{len(res)} passed; {len(fails)} failed")
