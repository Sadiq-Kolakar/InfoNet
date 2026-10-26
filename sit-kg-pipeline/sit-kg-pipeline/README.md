# SIT CSE Knowledge Graph — Stage 1: Normalization Pipeline

Turns the uploaded "recovery bundle" (a prior scraper run's salvaged CSE
department data) into validated, separated **entities**, **relationships**, and
**source observations**, with automated tests and a validation report.

**What this is NOT**: a scraper (it makes zero network requests), a Neo4j
importer, or a frontend/backend. Those are later stages.

## What's in this folder

```
sit-kg-pipeline/
  run_pipeline.py              <- run this
  requirements.txt
  src/sitkg_pipeline/          <- the pipeline source code
  tests/                       <- pytest suite (30 tests)
  data/00_input/                <- your original uploaded bundle, included as-is
  out/                          <- a real run's output, already generated and included
```

## Requirements

- Windows 11
- Python 3.10+ (the `py` launcher that ships with the official Windows installer)
- No internet access needed — the pipeline only reads the bundled zip

## Exact PowerShell commands

Open PowerShell, `cd` into the extracted project folder, then:

```powershell
cd sit-kg-pipeline

# create and activate a virtual environment
py -3 -m venv .venv
.venv\Scripts\Activate.ps1

# install the one dev dependency (pytest). The pipeline itself uses
# only the Python standard library at runtime.
pip install -r requirements.txt

# run the pipeline against your bundled recovery data
python run_pipeline.py --input data\00_input\sit-kg-scraper-recovery-bundle.zip --output out

# run the automated tests
pytest -q
```

If PowerShell blocks the activation script with an execution-policy error, run
this once in an **admin** PowerShell window, then retry:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Running `python run_pipeline.py` with no arguments also works — it defaults to
the bundled input and writes to `.\out`.

## What you get

- `out/00_input_copy/` — your original upload, copied verbatim (never modified).
- `out/01_raw_immutable/` — the bundle extracted as-is, including the nested
  `raw-original.zip` extracted too. Nothing under here is written to by any
  later stage.
- `out/02_normalized/entities/` — `departments`, `people`, `laboratories`,
  `programs`, each as matching `.jsonl` and `.csv` (UTF-8 with BOM, opens
  cleanly in Excel).
- `out/02_normalized/relationships/` — `person_affiliated_with_department`,
  `department_has_laboratory`, `department_offers_program`. Edges only — no
  embedded entity data, so the graph structure is explicit.
- `out/02_normalized/source_observations/` — `hod_claims` (kept separate from
  relationships; never promoted to a graph edge) and `program_conflicts` (the
  Evening Program UG/PG duration disagreement, preserved not reconciled).
- `out/03_reports/validation_report.md` — **start here**. Real counts, real
  validation issues (there are currently zero errors/warnings), and every known
  data-quality caveat, including ones this pipeline newly surfaced.
- `out/03_reports/run_manifest.json` — machine-readable run metadata (input
  hash, verified snapshot hash, counts, timestamp).

## Not done yet (by design, out of scope for this stage)

- No Neo4j importer / graph database.
- No frontend or backend application.
- No live scraping of sit.ac.in or any other site — this pipeline only reads
  the bundle you already uploaded.
- No reconciliation of the HOD claim or the evening-program duration conflict —
  both are preserved as unresolved, clearly flagged source observations for you
  to review and decide on explicitly.

## Re-running

`out/` is overwritten (not merged) on every `run_pipeline.py` invocation, so
re-running is always safe. The pipeline is deterministic: re-running against
the same input produces byte-identical normalized output (verified by
`tests/test_pipeline_integration.py::test_pipeline_is_idempotent`).
