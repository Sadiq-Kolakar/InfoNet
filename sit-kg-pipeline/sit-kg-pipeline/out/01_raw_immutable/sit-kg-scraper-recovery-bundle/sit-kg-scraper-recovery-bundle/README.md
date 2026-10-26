# SIT CSE scraper recovery bundle

This bundle salvages the existing successful live crawl and derives usable records from the saved CSE HTML snapshot. It is not a replacement for the scraper project or a claim of complete coverage.

## Contents
- `source/raw-original.zip`: original raw JSONL and run manifests, copied without modification.
- `source/<hash>.html`: saved CSE department page snapshot.
- `derived/*.jsonl`: structured UTF-8 JSON Lines exports.
- `derived/*.csv`: spreadsheet-friendly exports (UTF-8 with BOM).
- `reports/data_quality.md`: counts, caveats, and review notes.

## Recommended starting point
Open `derived/faculty.csv`, `derived/laboratories.csv`, and `derived/programs.csv`. Review `department_link_status` and `extraction_status` before graph import. Do not treat inferred relationships or the HOD claim as independently verified.
