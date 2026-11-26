---
name: excel-as-database
description: >-
  Design, implement, and debug the read-only data layer that loads 2 Excel
  (.xlsx) workbooks as a queryable relational database with periodic reload or
  upload. Use this skill when mapping Excel sheets/columns, writing cross-file
  joins, normalizing messy spreadsheet values, building atomic hot-reload
  snapshots, or configuring Excel storage sources.
---

# Excel-as-Database Skill (2 Read-Only Workbooks)

Use this skill whenever designing or modifying how the backend reads, validates,
indexes, queries, or reloads the 2 Excel workbooks.

## Core Architecture: Immutable Read-Only Snapshots

Never read `.xlsx` files on every HTTP request. Instead, treat the 2 workbooks
as **immutable point-in-time snapshots** loaded into a fast embedded SQL engine:

1. **Parse** both workbooks using `python-calamine` (via `polars`/`pandas`) or
   `openpyxl(read_only=True, data_only=True)` for formula results.
2. **Normalize & Validate** every sheet against an explicit schema contract
   (required sheet names, normalized `snake_case` columns, forced string IDs,
   date parsing, and cross-workbook key integrity warnings/errors).
3. **Materialize into an Embedded SQL Engine**:
   - **Recommended**: **SQLite** (stdlib, zero extra C++ bloat, easy read-only
     file or `:memory:` per snapshot, indexed joins) or **DuckDB** (ideal for
     larger sheets and analytical aggregations/joins).
   - Create explicit indexes on join keys and primary filter columns.
4. **Atomic Blue/Green Hot-Swap**:
   - Build the new `DataSnapshot` completely off to the side.
   - Only after **both** workbooks pass validation, atomically swap the active
     snapshot reference under a lock (`threading.RLock`).
   - On validation failure, **keep serving the previous valid snapshot** and
     return/log a structured list of errors (file, sheet, row/column, reason).

See [references/excel-engine-patterns.md](./references/excel-engine-patterns.md)
for the snapshot swap pattern, normalization checklist, and multi-worker notes,
and [references/domain-rules.md](./references/domain-rules.md) for the ExaCC
migration governance semantics (`Notes` classification, Primary/Secondary rules,
shared instances, and reconciliation states).

## Mandatory Excel Hygiene Rules

- **Preserve Leading Zeros on IDs/Codes**: Always read identifier columns (codes,
  fiscal/account IDs, zip codes, ticket IDs) as strings (`dtype=str`), never let
  the Excel parser auto-cast them to floats (`"00123"` -> `123.0`).
- **Formula Values Only**: Always read cached formula values (`data_only=True`),
  never raw `=VLOOKUP(...)` strings. Reject or flag cells containing Excel errors
  (`#REF!`, `#N/A`, `#VALUE!`, `#DIV/0!`).
- **Whitespace & Empty Rows**: Strip leading/trailing whitespace from headers
  and string cells; drop fully empty trailing rows/columns common in edited `.xlsx`.
- **Canonical Column Mapping**: Map raw human headers (e.g., `"Nome Cliente "`)
  explicitly to stable internal SQL column names (`customer_name`) in one central
  schema registry so header casing/spacing tweaks do not break APIs.
- **Snapshot Fingerprinting**: Compute a combined SHA-256 hash (`dataset_version`)
  and `loaded_at` UTC timestamp across both Excel files and expose them via API
  metadata and HTTP `ETag` headers if appropriate.
- **Pluggable Source Loader (`ExcelSource`)**: Keep file retrieval behind an
  interface so the app works identically with:
  - Local / mounted volume files (Docker volume, NFS, dev `data/` folder).
  - Periodic upload endpoint (validating `.xlsx` extension, max file size, ZIP
    magic bytes, and atomic write to staging path before reload).
  - Future cloud object storage (S3 / GCS / Azure Blob / OCI Object Storage).

## Verification Steps

1. Inspect real sample workbooks (if available) to record exact sheet names,
   header rows, join keys, and nullable columns before writing loader code.
2. Write unit tests using synthetic `.xlsx` fixtures covering:
   - Normal load + cross-workbook `JOIN` query.
   - Leading-zero ID preservation, dates, and trailing empty rows.
   - Missing required column / corrupted file -> reload rejected and previous
     snapshot remains intact.
