from __future__ import annotations

import hashlib
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import openpyxl

from app.data.classifier import classify_notes

EXCEL_ERROR_TOKENS = {"#REF!", "#N/A", "#VALUE!", "#DIV/0!", "#NAME?", "#NUM!"}

# Canonical Excel 1 header -> SQLite column name (with optional fallback aliases)
GOVERNANCE_COLUMNS: list[tuple[str, str, tuple[str, ...]]] = [
    ("ID", "record_id", ()),
    ("Application", "application", ()),
    ("Source Istance", "source_instance", ("Source Instance",)),
    ("Source Hostname", "source_hostname", ()),
    ("Target Instance", "target_instance", ()),
    ("Target Hostname", "target_hostname", ()),
    ("Obsolescenza", "obsolescenza", ()),
    ("Tibco", "tibco", ()),
    ("Datastage", "datastage", ()),
    ("REFI Code", "refi_code", ()),
    ("Nome Sigla Servizio / Progetto", "nome_sigla_servizio", ()),
    ("Ambiente", "ambiente", ()),
    ("Prod/No prod", "prod_no_prod", ()),
    ("Porta", "porta", ()),
    ("CIAT_Continuity_Level", "ciat_continuity_level", ()),
    ("CIAT_Confidentiality", "ciat_confidentiality", ()),
    ("TRIBE-UNIT-COE", "tribe_unit_coe", ()),
    ("TRIBE-UNIT-COE Resp", "tribe_unit_coe_resp", ()),
    ("ITP AP-COE", "itp_ap_coe", ()),
    ("ITP AP-COE Resp", "itp_ap_coe_resp", ()),
    ("ITP AP-COE TEAM", "itp_ap_coe_team", ()),
    ("ITP AP-COE TEAM Resp", "itp_ap_coe_team_resp", ()),
    ("Responsabile Applicativo", "responsabile_applicativo", ()),
    ("Migration Date", "migration_date", ()),
    ("Replan Date", "replan_date", ()),
    ("DRY RUN", "dry_run", ()),
    ("Status Activity", "status_activity", ()),
    ("Month", "month", ()),
    ("Notes", "notes", ()),
    ("Change Produzione", "change_produzione", ()),
    ("Macro Categoria", "macro_categoria", ()),
    ("Richiesta dismissione", "richiesta_dismissione", ()),
    ("Status dismissione", "status_dismissione", ()),
    ("Email mandata", "email_mandata", ()),
    ("Richiesta flussi", "richiesta_flussi", ()),
    ("Apertura flussi", "apertura_flussi", ()),
    ("CFT", "cft", ()),
    ("Confermata", "confermata", ()),
]

INVENTORY_COLUMNS: list[tuple[str, str, tuple[str, ...]]] = [
    ("Source Oracle Sid", "source_oracle_sid", ()),
    ("Source Cluster Name", "source_cluster_name", ()),
    ("App Name", "app_name", ()),
    ("App Description", "app_description", ()),
    ("Env Name", "env_name", ()),
    ("Migration Date", "migration_date", ()),
]

DATE_SQL_COLS = {"migration_date", "replan_date"}


class ExcelValidationError(Exception):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


@dataclass(frozen=True)
class DataSnapshot:
    version: str
    loaded_at: datetime
    db_path: Path
    governance_rows: int
    inventory_rows: int
    governance_file: str
    inventory_file: str
    warnings: list[str]


def _normalize_header(raw: Any) -> str:
    if raw is None:
        return ""
    return " ".join(str(raw).strip().split()).lower()


def _parse_date(val: Any, context: str, warnings: list[str]) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()
    text = str(val).strip()
    if not text or text.upper() in EXCEL_ERROR_TOKENS:
        if text.upper() in EXCEL_ERROR_TOKENS:
            warnings.append(f"{context}: Excel formula error token '{text}' coerced to null")
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text[:10], fmt).date().isoformat()
        except ValueError:
            continue
    warnings.append(f"{context}: unparseable date '{text}' coerced to null")
    return None


def _parse_text(val: Any, context: str, warnings: list[str]) -> str | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.date().isoformat()
    if isinstance(val, date):
        return val.isoformat()
    if isinstance(val, float) and val.is_integer():
        text = str(int(val))
    else:
        text = str(val).strip()
    if not text:
        return None
    if text.upper() in EXCEL_ERROR_TOKENS:
        warnings.append(f"{context}: Excel formula error token '{text}' coerced to null")
        return None
    return text


def _compute_combined_sha256(path1: Path, path2: Path) -> str:
    h = hashlib.sha256()
    for p in (path1, path2):
        with p.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
    return h.hexdigest()[:16]


def _read_sheet_rows(
    path: Path,
    column_specs: list[tuple[str, str, tuple[str, ...]]],
    label: str,
    warnings: list[str],
) -> list[dict[str, str | None]]:
    if not path.is_file():
        raise ExcelValidationError([f"{label}: file not found at '{path}'"])

    try:
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:
        raise ExcelValidationError([f"{label}: failed to open workbook ({exc})"]) from exc

    try:
        if not wb.sheetnames:
            raise ExcelValidationError([f"{label}: workbook contains no sheets"])
        ws = wb[wb.sheetnames[0]]
        row_iter = ws.iter_rows(values_only=True)
        try:
            raw_headers = next(row_iter)
        except StopIteration:
            raise ExcelValidationError([f"{label}: sheet '{ws.title}' is empty"]) from None

        header_idx: dict[str, int] = {}
        for idx, h in enumerate(raw_headers):
            norm = _normalize_header(h)
            if norm and norm not in header_idx:
                header_idx[norm] = idx

        col_map: dict[str, int] = {}
        missing: list[str] = []
        for canonical_header, sql_col, aliases in column_specs:
            candidates = (canonical_header, *aliases)
            found_idx: int | None = None
            for cand in candidates:
                norm_cand = _normalize_header(cand)
                if norm_cand in header_idx:
                    found_idx = header_idx[norm_cand]
                    break
            if found_idx is None:
                missing.append(canonical_header)
            else:
                col_map[sql_col] = found_idx

        if missing:
            raise ExcelValidationError(
                [f"{label}: missing required columns in sheet '{ws.title}': {', '.join(missing)}"]
            )

        parsed_rows: list[dict[str, str | None]] = []
        for row_num, raw_row in enumerate(row_iter, start=2):
            if raw_row is None or all(
                v is None or (isinstance(v, str) and not v.strip()) for v in raw_row
            ):
                continue

            record: dict[str, str | None] = {}
            for sql_col, idx in col_map.items():
                raw_val = raw_row[idx] if idx < len(raw_row) else None
                ctx = f"{label}[row {row_num}].{sql_col}"
                if sql_col in DATE_SQL_COLS:
                    record[sql_col] = _parse_date(raw_val, ctx, warnings)
                else:
                    record[sql_col] = _parse_text(raw_val, ctx, warnings)
            parsed_rows.append(record)

        return parsed_rows
    finally:
        wb.close()


def build_sqlite_snapshot(
    excel_1_path: Path,
    excel_2_path: Path,
    snapshot_dir: Path,
) -> DataSnapshot:
    """Parse & validate both Excel workbooks and materialize an immutable SQLite snapshot."""
    warnings: list[str] = []
    gov_rows = _read_sheet_rows(excel_1_path, GOVERNANCE_COLUMNS, "governance", warnings)
    inv_rows = _read_sheet_rows(excel_2_path, INVENTORY_COLUMNS, "inventory", warnings)

    if not gov_rows:
        raise ExcelValidationError(["governance: workbook has 0 data rows"])

    # Compute shared-instance counts across distinct applications per (source_instance, ambiente)
    instance_apps: dict[tuple[str, str], set[str]] = {}
    for r in gov_rows:
        sid = (r.get("source_instance") or "").strip().upper()
        env = (r.get("ambiente") or "").strip().upper()
        app = (r.get("application") or r.get("refi_code") or "").strip().upper()
        if sid:
            instance_apps.setdefault((sid, env), set()).add(app)

    snapshot_dir.mkdir(parents=True, exist_ok=True)
    version = _compute_combined_sha256(excel_1_path, excel_2_path)
    unique_suffix = uuid.uuid4().hex[:8]
    tmp_db_path = snapshot_dir / f"snapshot_{version}_{unique_suffix}.db.tmp"
    final_db_path = snapshot_dir / f"snapshot_{version}_{unique_suffix}.db"

    gov_sql_cols = [sql_col for _, sql_col, _ in GOVERNANCE_COLUMNS]
    derived_gov_cols = [
        "scope_category",
        "instance_role",
        "linked_primary_sid",
        "is_shared_instance",
        "shared_app_count",
        "join_key",
    ]
    all_gov_cols = gov_sql_cols + derived_gov_cols

    inv_sql_cols = [sql_col for _, sql_col, _ in INVENTORY_COLUMNS]
    all_inv_cols = inv_sql_cols + ["join_key"]

    conn = sqlite3.connect(tmp_db_path)
    try:
        cur = conn.cursor()
        gov_col_defs = ", ".join(
            f"{c} INTEGER" if c in ("is_shared_instance", "shared_app_count") else f"{c} TEXT"
            for c in all_gov_cols
        )
        cur.execute(
            f"CREATE TABLE governance (row_id INTEGER PRIMARY KEY AUTOINCREMENT, {gov_col_defs})"
        )

        inv_col_defs = ", ".join(f"{c} TEXT" for c in all_inv_cols)
        cur.execute(
            f"CREATE TABLE inventory (row_id INTEGER PRIMARY KEY AUTOINCREMENT, {inv_col_defs})"
        )

        gov_placeholders = ", ".join("?" for _ in all_gov_cols)
        gov_insert = f"INSERT INTO governance ({', '.join(all_gov_cols)}) VALUES ({gov_placeholders})"

        gov_values: list[tuple[Any, ...]] = []
        for idx, r in enumerate(gov_rows, start=1):
            if not r.get("record_id"):
                r["record_id"] = f"ROW-{idx:04d}"
            cls = classify_notes(r.get("notes"))
            sid_u = (r.get("source_instance") or "").strip().upper()
            env_u = (r.get("ambiente") or "").strip().upper()
            refi_u = (r.get("refi_code") or "").strip().upper()
            apps = instance_apps.get((sid_u, env_u), set())
            shared_count = len(apps)
            is_shared = 1 if shared_count > 1 else 0
            join_key = f"{sid_u}|{refi_u}|{env_u}"

            gov_values.append(
                tuple(r.get(c) for c in gov_sql_cols)
                + (
                    cls.scope_category,
                    cls.instance_role,
                    cls.linked_primary_sid,
                    is_shared,
                    shared_count,
                    join_key,
                )
            )
        cur.executemany(gov_insert, gov_values)

        inv_placeholders = ", ".join("?" for _ in all_inv_cols)
        inv_insert = f"INSERT INTO inventory ({', '.join(all_inv_cols)}) VALUES ({inv_placeholders})"

        inv_values: list[tuple[Any, ...]] = []
        for r in inv_rows:
            sid_u = (r.get("source_oracle_sid") or "").strip().upper()
            app_u = (r.get("app_name") or "").strip().upper()
            env_u = (r.get("env_name") or "").strip().upper()
            join_key = f"{sid_u}|{app_u}|{env_u}"
            inv_values.append(tuple(r.get(c) for c in inv_sql_cols) + (join_key,))
        cur.executemany(inv_insert, inv_values)

        # Indexes for fast filtering & reconciliation joins
        cur.execute("CREATE INDEX idx_gov_join_key ON governance(join_key)")
        cur.execute("CREATE INDEX idx_gov_scope ON governance(scope_category)")
        cur.execute("CREATE INDEX idx_gov_role ON governance(instance_role)")
        cur.execute("CREATE INDEX idx_gov_env ON governance(ambiente)")
        cur.execute("CREATE INDEX idx_gov_coe ON governance(itp_ap_coe)")
        cur.execute("CREATE INDEX idx_gov_tribe ON governance(tribe_unit_coe)")
        cur.execute("CREATE INDEX idx_gov_month ON governance(month)")
        cur.execute("CREATE INDEX idx_gov_src_inst ON governance(source_instance)")
        cur.execute("CREATE INDEX idx_inv_join_key ON inventory(join_key)")

        conn.commit()
    except Exception:
        conn.close()
        tmp_db_path.unlink(missing_ok=True)
        raise
    finally:
        conn.close()

    # Atomic rename on POSIX filesystem
    tmp_db_path.replace(final_db_path)

    return DataSnapshot(
        version=version,
        loaded_at=datetime.now(UTC),
        db_path=final_db_path,
        governance_rows=len(gov_rows),
        inventory_rows=len(inv_rows),
        governance_file=excel_1_path.name,
        inventory_file=excel_2_path.name,
        warnings=warnings,
    )
