# Recovery dataset: data quality and limitations

## Source
- Saved CSE page snapshot: `3607b50f43219df9d38c87eb21a14c81e31995ad4b72f5b18c199e89277234a9.html`
- Source URL: https://sit.ac.in/best-engineering-college-in-bangalore-for-computer-science/
- Snapshot/content SHA-256 from filename: `3607b50f43219df9d38c87eb21a14c81e31995ad4b72f5b18c199e89277234a9`
- The original raw export is included unchanged as `source/raw-original.zip`. Derived records are separate and do not modify immutable raw evidence.

## Extracted counts
- Directory people: 59
- Faculty (excluding Support Staff tab): 47
- Support staff: 12
- Explicitly named laboratories: 14
- Academic program observations: 7
- HOD claims found in faculty role text: 1

## Caveats requiring review
- All derived records are linked to the CSE department by page context; this relationship is marked as inferred and should be reviewed before graph import.
- Faculty/directory names and role titles are extracted from public directory cards. Resume links are source URLs, not downloaded or verified CV content.
- The HOD entry is stored as a source claim because the page labels a person “HOD”; it is not independently verified.
- Laboratory names come only from the explicit “Department Laboratory Names are” sentence. Descriptive mentions of lab facilities were not turned into extra lab entities.
- Program rows preserve source section and source evidence. The evening program appears in both UG and PG tables with different durations; both observations are retained without reconciliation.
- Research table contains a Ph.D. program without an intake or duration; those fields remain blank.
- This is a best-effort recovery extraction from the saved snapshot, not a claim that every page or field on SIT was scraped.

## Suggested next steps
1. Review the CSVs before using them as canonical graph input.
2. Resolve department relationships and the HOD claim explicitly.
3. Keep this derived bundle separate from the original raw data; reruns should produce new derived versions rather than rewriting evidence.
