# ExaCC Migration Governance Domain Rules

This reference defines the business semantics of the two Excel workbooks and
the required reconciliation logic.

## Workbook Roles

1. **Workbook 1 (`exacc_governance.xlsx`) — Governance Master**:
   Tracks every Oracle `Source Istance` -> ExaCC migration record, associated
   `Application` (`REFI Code`, `Nome Sigla Servizio / Progetto`), ownership,
   planning wave/date, migration status, and post-migration
   decommissioning/disassociation status.
2. **Workbook 2 (`exacc_inventory.xlsx`) — Primary Migration Bookings**:
   Tracks the **booked migrations for Primary instances** (`prenotazioni`).
   Maps to Workbook 1 via `data/column_mapping.csv`:
   - `Source Istance` <-> `Source Oracle Sid`
   - `Source Hostname` <-> `Source Cluster Name`
   - `REFI Code` <-> `App Name`
   - `Nome Sigla Servizio / Progetto` <-> `App Description`
   - `Ambiente` <-> `Env Name`
   - `Migration Date` <-> `Migration Date`

## Instance Classification from `Notes`

Derive deterministic classification fields from the `Notes` column (trimmed,
case-insensitive prefix matching):

| Rule (`Notes` pattern) | Classification (`scope_category`) | ExaCC Target? | Required Lifecycle |
| :--- | :--- | :--- | :--- |
| Starts with `PRE OBSO` | `PRE_OBSO` | No | Handled by obsolescence program (excluded from ExaCC). |
| Starts with `secret` | `SECRET` | No | Excluded from migration (ExaCC does not support Secret). |
| Starts with `Unused` | `UNUSED` | No | Declared unused; not migrated to ExaCC, must be decommissioned. |
| Otherwise | `IN_SCOPE` | Yes (if Primary) | Standard ExaCC migration governance. |

### Primary vs Secondary Role (`instance_role`)

Derived from `Notes` (e.g., mentions `Primaria`/`Primary` vs `Secondaria`/`Secondary`,
optionally referencing the linked primary SID such as `primaria: <SID>`):

- **`PRIMARY` (`Primaria`)**: Eligible for ExaCC migration (when `IN_SCOPE`) and
  expected to be booked in Workbook 2.
- **`SECONDARY` (`Secondaria`)**: **Not migrated**; decommissioned **only
  after its corresponding Primary instance has been migrated** (`Status Activity`
  completed). Track secondary decommissioning eligibility against its primary's
  status.

## Ownership, Applications & Environments

- **Production COE**: `ITP AP-COE` (and specific sub-team `ITP AP-COE TEAM`).
- **Application Owner**: `TRIBE-UNIT-COE` (and `TRIBE-UNIT-COE Resp`).
- **Application Details**: `Application`, `REFI Code`, `Nome Sigla Servizio / Progetto`.
- **Environments (`Ambiente`)**: `PROD`, `QUAL`, `INTEGR`.
- **Shared Instances & Disassociation**: A single `Source Istance` may be
  associated with multiple applications (multiple rows). Therefore, after
  migration, `Status dismissione` tracks either:
  - **Decommissioning (`Dismissione`)**: instance can be shut down completely.
  - **Disassociation (`Disassociazione`)**: application is detached from the
    instance while the instance remains active for other applications.

## Planning & Status Lifecycle

- `Month`: Planned migration **wave** before a concrete date is fixed.
- `Migration Date`: Concrete scheduled migration date once fixed (with optional
  `Replan Date` if rescheduled).
- `Status Activity`: Whether the migration activity is completed or in progress.
- `Status dismissione`: Post-migration decommissioning or disassociation phase.

## Reconciliation View (`Conciliazione`) Rules

Compare Workbook 1 (Governance) and Workbook 2 (Bookings) using normalized join
keys (`Source Istance` = `Source Oracle Sid`, `REFI Code` = `App Name`,
`Ambiente` = `Env Name`, plus verifying `Source Hostname` = `Source Cluster Name`):

1. **`ALIGNED`**: In-scope `PRIMARY` in Workbook 1 matched in Workbook 2 with
   matching `Migration Date` and cluster/host metadata.
2. **`MISMATCH`**: Matched in both workbooks, but one or more mapped fields
   differ (especially `Migration Date` or `Source Hostname`/`Source Cluster Name`).
3. **`MISSING_BOOKING`**: In-scope `PRIMARY` in Workbook 1 not yet present in
   Workbook 2 (booking needed).
4. **`OUT_OF_SCOPE_BOOKED`**: Present in Workbook 2, but classified in Workbook 1
   as `PRE_OBSO`, `SECRET`, `UNUSED`, or `SECONDARY` (anomaly — should not be
   booked for ExaCC migration).
5. **`ORPHAN_BOOKING`**: Present in Workbook 2 with no matching governance row
   in Workbook 1.
6. **`NOT_APPLICABLE`**: Excluded (`PRE_OBSO`, `SECRET`, `UNUSED`) or `SECONDARY`
   rows in Workbook 1 that are correctly absent from Workbook 2.
