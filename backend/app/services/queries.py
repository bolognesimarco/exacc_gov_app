from __future__ import annotations

import sqlite3
from typing import Any

from app.data.store import ExcelSnapshotStore
from app.schemas.common import FilterOptionsResponse, PaginatedResponse
from app.schemas.dashboard import (
    BreakdownItem,
    DashboardKPIs,
    ReconciliationCounts,
    ScopeBreakdown,
)
from app.schemas.governance import GovernanceRecord
from app.schemas.lifecycle import (
    DecommissionReadiness,
    LifecycleResponse,
    SecondaryLifecycleItem,
    SharedInstanceItem,
    UnusedLifecycleItem,
)
from app.schemas.reconciliation import (
    ReconciliationItem,
    ReconciliationResponse,
    ReconciliationStatus,
    ReconciliationSummary,
)

SORTABLE_GOV_COLUMNS: dict[str, str] = {
    "record_id": "record_id",
    "application": "application",
    "source_instance": "source_instance",
    "ambiente": "ambiente",
    "month": "month",
    "migration_date": "migration_date",
    "replan_date": "replan_date",
    "status_activity": "status_activity",
    "status_dismissione": "status_dismissione",
    "itp_ap_coe": "itp_ap_coe",
    "tribe_unit_coe": "tribe_unit_coe",
    "scope_category": "scope_category",
    "instance_role": "instance_role",
}


def _row_to_governance(row: sqlite3.Row) -> GovernanceRecord:
    d = dict(row)
    d.pop("row_id", None)
    d.pop("join_key", None)
    d["is_shared_instance"] = bool(d.get("is_shared_instance", 0))
    return GovernanceRecord(**d)


def _norm(val: str | None) -> str:
    return (val or "").strip().upper()


def _compute_reconciliation_items(conn: sqlite3.Connection) -> list[ReconciliationItem]:
    gov_rows = [dict(r) for r in conn.execute("SELECT * FROM governance ORDER BY row_id").fetchall()]
    inv_rows = [dict(r) for r in conn.execute("SELECT * FROM inventory ORDER BY row_id").fetchall()]

    inv_by_key: dict[str, list[dict[str, Any]]] = {}
    for inv in inv_rows:
        inv_by_key.setdefault(inv["join_key"], []).append(inv)

    matched_inv_row_ids: set[int] = set()
    items: list[ReconciliationItem] = []

    for gov in gov_rows:
        key = gov["join_key"]
        candidates = inv_by_key.get(key, [])
        matched_inv: dict[str, Any] | None = candidates[0] if candidates else None
        if matched_inv is not None:
            matched_inv_row_ids.add(matched_inv["row_id"])

        scope = gov["scope_category"]
        role = gov["instance_role"]
        discrepancies: list[str] = []

        if matched_inv is not None:
            if scope != "IN_SCOPE" or role == "SECONDARY":
                status: ReconciliationStatus = "OUT_OF_SCOPE_BOOKED"
                reason = (
                    f"Istanza {role}" if role == "SECONDARY" else f"Scope escluso ({scope})"
                )
                discrepancies.append(f"Prenotata su Excel 2 ma non migrabile: {reason}")
            else:
                gov_effective_date = gov["replan_date"] or gov["migration_date"]
                inv_date = matched_inv["migration_date"]
                if (gov_effective_date or "") != (inv_date or ""):
                    if gov["replan_date"] and gov["migration_date"] == inv_date:
                        discrepancies.append(
                            f"Replan Date non recepita in booking: governance replan={gov['replan_date']} vs booking={inv_date or 'vuota'}"
                        )
                    else:
                        discrepancies.append(
                            f"Migration Date diversa: governance={gov_effective_date or 'vuota'} vs booking={inv_date or 'vuota'}"
                        )

                if _norm(gov["source_hostname"]) != _norm(matched_inv["source_cluster_name"]):
                    discrepancies.append(
                        f"Cluster/Hostname diverso: governance={gov['source_hostname'] or 'vuoto'} vs booking={matched_inv['source_cluster_name'] or 'vuoto'}"
                    )

                if _norm(gov["nome_sigla_servizio"]) != _norm(matched_inv["app_description"]):
                    discrepancies.append(
                        f"Descrizione app diversa: governance='{gov['nome_sigla_servizio'] or ''}' vs booking='{matched_inv['app_description'] or ''}'"
                    )

                status = "MISMATCH" if discrepancies else "ALIGNED"
        else:
            if scope == "IN_SCOPE" and role != "SECONDARY":
                status = "MISSING_BOOKING"
                discrepancies.append("Primaria in scope non ancora presente su Excel 2 (Prenotazioni)")
            else:
                status = "NOT_APPLICABLE"

        items.append(
            ReconciliationItem(
                status=status,
                discrepancies=discrepancies,
                record_id=gov["record_id"],
                application=gov["application"],
                gov_source_instance=gov["source_instance"],
                gov_source_hostname=gov["source_hostname"],
                gov_refi_code=gov["refi_code"],
                gov_app_description=gov["nome_sigla_servizio"],
                gov_ambiente=gov["ambiente"],
                gov_migration_date=gov["migration_date"],
                gov_replan_date=gov["replan_date"],
                gov_month=gov["month"],
                gov_status_activity=gov["status_activity"],
                gov_itp_ap_coe=gov["itp_ap_coe"],
                gov_tribe_unit_coe=gov["tribe_unit_coe"],
                scope_category=scope,
                instance_role=role,
                inv_source_oracle_sid=matched_inv["source_oracle_sid"] if matched_inv else None,
                inv_source_cluster_name=matched_inv["source_cluster_name"] if matched_inv else None,
                inv_app_name=matched_inv["app_name"] if matched_inv else None,
                inv_app_description=matched_inv["app_description"] if matched_inv else None,
                inv_env_name=matched_inv["env_name"] if matched_inv else None,
                inv_migration_date=matched_inv["migration_date"] if matched_inv else None,
            )
        )

    # Orphan bookings present only in Excel 2
    for inv in inv_rows:
        if inv["row_id"] in matched_inv_row_ids:
            continue
        items.append(
            ReconciliationItem(
                status="ORPHAN_BOOKING",
                discrepancies=["Prenotazione presente in Excel 2 ma non censita in Excel 1 (Governance)"],
                inv_source_oracle_sid=inv["source_oracle_sid"],
                inv_source_cluster_name=inv["source_cluster_name"],
                inv_app_name=inv["app_name"],
                inv_app_description=inv["app_description"],
                inv_env_name=inv["env_name"],
                inv_migration_date=inv["migration_date"],
            )
        )

    return items


def _compute_lifecycle(conn: sqlite3.Connection, version: str) -> LifecycleResponse:
    gov_rows = [dict(r) for r in conn.execute("SELECT * FROM governance ORDER BY row_id").fetchall()]

    # Index primaries by (source_instance, ambiente) and fallback by source_instance
    primary_by_sid_env: dict[tuple[str, str], dict[str, Any]] = {}
    primary_by_sid: dict[str, dict[str, Any]] = {}
    for g in gov_rows:
        sid = _norm(g["source_instance"])
        env = _norm(g["ambiente"])
        if g["instance_role"] != "SECONDARY" and sid:
            primary_by_sid_env.setdefault((sid, env), g)
            primary_by_sid.setdefault(sid, g)

    secondaries: list[SecondaryLifecycleItem] = []
    unused_items: list[UnusedLifecycleItem] = []
    shared_groups: dict[tuple[str, str], list[dict[str, Any]]] = {}

    for g in gov_rows:
        if g["instance_role"] == "SECONDARY":
            p_sid = _norm(g["linked_primary_sid"])
            env = _norm(g["ambiente"])
            primary = primary_by_sid_env.get((p_sid, env)) or primary_by_sid.get(p_sid)
            p_status = primary["status_activity"] if primary else None
            dism_low = (g["status_dismissione"] or "").strip().lower()

            readiness: DecommissionReadiness
            if dism_low in ("dismesso", "disassociazione completata", "completed"):
                readiness = "DONE"
            elif "in corso" in dism_low:
                readiness = "IN_PROGRESS"
            elif (p_status or "").strip().lower() == "completed":
                readiness = "READY"
            else:
                readiness = "BLOCKED_BY_PRIMARY"

            secondaries.append(
                SecondaryLifecycleItem(
                    record_id=g["record_id"],
                    application=g["application"],
                    source_instance=g["source_instance"],
                    ambiente=g["ambiente"],
                    itp_ap_coe=g["itp_ap_coe"],
                    itp_ap_coe_team=g["itp_ap_coe_team"],
                    tribe_unit_coe=g["tribe_unit_coe"],
                    status_dismissione=g["status_dismissione"],
                    richiesta_dismissione=g["richiesta_dismissione"],
                    notes=g["notes"],
                    linked_primary_sid=g["linked_primary_sid"],
                    primary_record_id=primary["record_id"] if primary else None,
                    primary_status_activity=p_status,
                    primary_migration_date=(
                        (primary["replan_date"] or primary["migration_date"]) if primary else None
                    ),
                    readiness=readiness,
                )
            )

        if g["scope_category"] == "UNUSED":
            unused_items.append(
                UnusedLifecycleItem(
                    record_id=g["record_id"],
                    application=g["application"],
                    source_instance=g["source_instance"],
                    ambiente=g["ambiente"],
                    itp_ap_coe=g["itp_ap_coe"],
                    tribe_unit_coe=g["tribe_unit_coe"],
                    month=g["month"],
                    richiesta_dismissione=g["richiesta_dismissione"],
                    status_dismissione=g["status_dismissione"],
                    notes=g["notes"],
                )
            )

        if g["is_shared_instance"] or "disassoc" in (g["status_dismissione"] or "").lower():
            k = (g["source_instance"] or "UNKNOWN", g["ambiente"] or "UNKNOWN")
            shared_groups.setdefault(k, []).append(g)

    shared_instances: list[SharedInstanceItem] = []
    for (sid, env), grp in sorted(shared_groups.items()):
        apps = sorted({r["application"] or r["refi_code"] or "N/A" for r in grp})
        shared_instances.append(
            SharedInstanceItem(
                source_instance=sid,
                ambiente=env,
                shared_app_count=len(apps),
                applications=apps,
                records=[
                    {
                        "record_id": r["record_id"],
                        "application": r["application"],
                        "refi_code": r["refi_code"],
                        "status_activity": r["status_activity"],
                        "status_dismissione": r["status_dismissione"],
                        "migration_date": r["replan_date"] or r["migration_date"],
                        "notes": r["notes"],
                    }
                    for r in grp
                ],
            )
        )

    return LifecycleResponse(
        dataset_version=version,
        secondaries=secondaries,
        unused_items=unused_items,
        shared_instances=shared_instances,
    )


def query_governance_records(
    store: ExcelSnapshotStore,
    *,
    search: str | None = None,
    ambiente: str | None = None,
    itp_ap_coe: str | None = None,
    itp_ap_coe_team: str | None = None,
    tribe_unit_coe: str | None = None,
    month: str | None = None,
    status_activity: str | None = None,
    status_dismissione: str | None = None,
    scope_category: str | None = None,
    instance_role: str | None = None,
    shared_only: bool = False,
    sort_by: str = "record_id",
    sort_dir: str = "asc",
    limit: int = 50,
    offset: int = 0,
) -> PaginatedResponse[GovernanceRecord]:
    conn, snap = store.open_readonly_connection()
    try:
        clauses: list[str] = []
        params: list[Any] = []

        if search and search.strip():
            like = f"%{search.strip()}%"
            clauses.append(
                "("
                "record_id LIKE ? OR application LIKE ? OR source_instance LIKE ? OR "
                "source_hostname LIKE ? OR target_instance LIKE ? OR refi_code LIKE ? OR "
                "nome_sigla_servizio LIKE ? OR notes LIKE ? OR itp_ap_coe_team LIKE ? OR "
                "responsabile_applicativo LIKE ?"
                ")"
            )
            params.extend([like] * 10)

        for col, val in (
            ("ambiente", ambiente),
            ("itp_ap_coe", itp_ap_coe),
            ("itp_ap_coe_team", itp_ap_coe_team),
            ("tribe_unit_coe", tribe_unit_coe),
            ("month", month),
            ("status_activity", status_activity),
            ("status_dismissione", status_dismissione),
            ("scope_category", scope_category),
            ("instance_role", instance_role),
        ):
            if val and val.strip():
                clauses.append(f"{col} = ?")
                params.append(val.strip())

        if shared_only:
            clauses.append("is_shared_instance = 1")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sort_col = SORTABLE_GOV_COLUMNS.get(sort_by, "record_id")
        direction = "DESC" if sort_dir.lower() == "desc" else "ASC"

        total = conn.execute(
            f"SELECT COUNT(*) FROM governance {where_sql}", params
        ).fetchone()[0]

        rows = conn.execute(
            f"SELECT * FROM governance {where_sql} ORDER BY {sort_col} {direction}, row_id ASC LIMIT ? OFFSET ?",
            [*params, limit, offset],
        ).fetchall()

        return PaginatedResponse[GovernanceRecord](
            items=[_row_to_governance(r) for r in rows],
            total=total,
            limit=limit,
            offset=offset,
            dataset_version=snap.version,
        )
    finally:
        conn.close()


def query_governance_by_id(store: ExcelSnapshotStore, record_id: str) -> GovernanceRecord | None:
    conn, _ = store.open_readonly_connection()
    try:
        row = conn.execute(
            "SELECT * FROM governance WHERE record_id = ?", (record_id,)
        ).fetchone()
        return _row_to_governance(row) if row else None
    finally:
        conn.close()


def query_filter_options(store: ExcelSnapshotStore) -> FilterOptionsResponse:
    conn, snap = store.open_readonly_connection()
    try:
        def distinct_vals(col: str) -> list[str]:
            rows = conn.execute(
                f"SELECT DISTINCT {col} FROM governance WHERE {col} IS NOT NULL AND TRIM({col}) != '' ORDER BY {col} ASC"
            ).fetchall()
            return [str(r[0]) for r in rows]

        return FilterOptionsResponse(
            ambienti=distinct_vals("ambiente"),
            itp_ap_coes=distinct_vals("itp_ap_coe"),
            itp_ap_coe_teams=distinct_vals("itp_ap_coe_team"),
            tribe_unit_coes=distinct_vals("tribe_unit_coe"),
            months=distinct_vals("month"),
            status_activities=distinct_vals("status_activity"),
            status_dismissioni=distinct_vals("status_dismissione"),
            scope_categories=distinct_vals("scope_category"),
            instance_roles=distinct_vals("instance_role"),
            macro_categorie=distinct_vals("macro_categoria"),
            dataset_version=snap.version,
        )
    finally:
        conn.close()


def query_reconciliation(
    store: ExcelSnapshotStore,
    *,
    status: str | None = None,
    ambiente: str | None = None,
    itp_ap_coe: str | None = None,
    tribe_unit_coe: str | None = None,
    search: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> ReconciliationResponse:
    conn, snap = store.open_readonly_connection()
    try:
        all_items = _compute_reconciliation_items(conn)
    finally:
        conn.close()

    # Summary reflects full dataset before status filter (or filtered by org/env)
    counts = {
        "ALIGNED": 0,
        "MISMATCH": 0,
        "MISSING_BOOKING": 0,
        "OUT_OF_SCOPE_BOOKED": 0,
        "ORPHAN_BOOKING": 0,
        "NOT_APPLICABLE": 0,
    }
    for it in all_items:
        counts[it.status] += 1

    filtered = all_items
    if status and status.strip():
        st = status.strip().upper()
        filtered = [i for i in filtered if i.status == st]
    if ambiente and ambiente.strip():
        env = ambiente.strip().upper()
        filtered = [
            i for i in filtered
            if _norm(i.gov_ambiente) == env or _norm(i.inv_env_name) == env
        ]
    if itp_ap_coe and itp_ap_coe.strip():
        coe = itp_ap_coe.strip().upper()
        filtered = [i for i in filtered if _norm(i.gov_itp_ap_coe) == coe]
    if tribe_unit_coe and tribe_unit_coe.strip():
        tr = tribe_unit_coe.strip().upper()
        filtered = [i for i in filtered if _norm(i.gov_tribe_unit_coe) == tr]
    if search and search.strip():
        q = search.strip().lower()
        filtered = [
            i for i in filtered
            if any(
                q in (v or "").lower()
                for v in (
                    i.record_id,
                    i.application,
                    i.gov_source_instance,
                    i.gov_refi_code,
                    i.gov_app_description,
                    i.inv_source_oracle_sid,
                    i.inv_app_name,
                    i.inv_app_description,
                )
            )
        ]

    total = len(filtered)
    page = filtered[offset : offset + limit]

    return ReconciliationResponse(
        items=page,
        total=total,
        limit=limit,
        offset=offset,
        summary=ReconciliationSummary(
            aligned=counts["ALIGNED"],
            mismatch=counts["MISMATCH"],
            missing_booking=counts["MISSING_BOOKING"],
            out_of_scope_booked=counts["OUT_OF_SCOPE_BOOKED"],
            orphan_booking=counts["ORPHAN_BOOKING"],
            not_applicable=counts["NOT_APPLICABLE"],
        ),
        dataset_version=snap.version,
    )


def query_lifecycle(store: ExcelSnapshotStore) -> LifecycleResponse:
    conn, snap = store.open_readonly_connection()
    try:
        return _compute_lifecycle(conn, snap.version)
    finally:
        conn.close()


def query_dashboard_kpis(store: ExcelSnapshotStore) -> DashboardKPIs:
    conn, snap = store.open_readonly_connection()
    try:
        total_records = conn.execute("SELECT COUNT(*) FROM governance").fetchone()[0]
        distinct_sids = conn.execute(
            "SELECT COUNT(DISTINCT UPPER(TRIM(source_instance))) FROM governance WHERE source_instance IS NOT NULL"
        ).fetchone()[0]
        shared_instances_count = conn.execute(
            "SELECT COUNT(DISTINCT UPPER(TRIM(source_instance)) || '|' || UPPER(TRIM(ambiente))) FROM governance WHERE is_shared_instance = 1"
        ).fetchone()[0]

        in_scope_primaries = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'IN_SCOPE' AND instance_role != 'SECONDARY'"
        ).fetchone()[0]
        in_scope_secondaries = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'IN_SCOPE' AND instance_role = 'SECONDARY'"
        ).fetchone()[0]
        pre_obso = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'PRE_OBSO'"
        ).fetchone()[0]
        secret = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'SECRET'"
        ).fetchone()[0]
        unused = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'UNUSED'"
        ).fetchone()[0]

        migrated_completed = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'IN_SCOPE' AND instance_role != 'SECONDARY' AND LOWER(TRIM(COALESCE(status_activity, ''))) = 'completed'"
        ).fetchone()[0]
        migrated_in_progress = conn.execute(
            "SELECT COUNT(*) FROM governance WHERE scope_category = 'IN_SCOPE' AND instance_role != 'SECONDARY' AND LOWER(TRIM(COALESCE(status_activity, ''))) = 'in progress'"
        ).fetchone()[0]
        migrated_planned = max(0, in_scope_primaries - migrated_completed - migrated_in_progress)
        completion_pct = round((migrated_completed / in_scope_primaries) * 100.0, 1) if in_scope_primaries else 0.0

        def group_breakdown(col: str, in_scope_only: bool = True) -> list[BreakdownItem]:
            where = "WHERE scope_category = 'IN_SCOPE' AND instance_role != 'SECONDARY'" if in_scope_only else ""
            rows = conn.execute(
                f"""
                SELECT
                    COALESCE(NULLIF(TRIM({col}), ''), 'N/A') AS label,
                    COUNT(*) AS total,
                    SUM(CASE WHEN LOWER(TRIM(COALESCE(status_activity, ''))) = 'completed' THEN 1 ELSE 0 END) AS completed,
                    SUM(CASE WHEN LOWER(TRIM(COALESCE(status_activity, ''))) = 'in progress' THEN 1 ELSE 0 END) AS in_progress,
                    SUM(CASE WHEN LOWER(TRIM(COALESCE(status_activity, ''))) NOT IN ('completed', 'in progress') THEN 1 ELSE 0 END) AS planned
                FROM governance
                {where}
                GROUP BY label
                ORDER BY label ASC
                """
            ).fetchall()
            return [
                BreakdownItem(
                    label=str(r["label"]),
                    total=int(r["total"]),
                    completed=int(r["completed"]),
                    in_progress=int(r["in_progress"]),
                    planned=int(r["planned"]),
                )
                for r in rows
            ]

        by_ambiente = group_breakdown("ambiente", in_scope_only=True)
        by_month = group_breakdown("month", in_scope_only=True)
        by_itp_coe = group_breakdown("itp_ap_coe", in_scope_only=True)
        by_tribe = group_breakdown("tribe_unit_coe", in_scope_only=True)

        recon_items = _compute_reconciliation_items(conn)
        rc = {
            "ALIGNED": 0,
            "MISMATCH": 0,
            "MISSING_BOOKING": 0,
            "OUT_OF_SCOPE_BOOKED": 0,
            "ORPHAN_BOOKING": 0,
            "NOT_APPLICABLE": 0,
        }
        for it in recon_items:
            rc[it.status] += 1

        lifecycle = _compute_lifecycle(conn, snap.version)
        sec_ready = sum(1 for s in lifecycle.secondaries if s.readiness == "READY")
        sec_blocked = sum(1 for s in lifecycle.secondaries if s.readiness == "BLOCKED_BY_PRIMARY")
        unused_pending = sum(
            1
            for u in lifecycle.unused_items
            if (u.status_dismissione or "").strip().lower() != "dismesso"
        )

        return DashboardKPIs(
            dataset_version=snap.version,
            total_records=total_records,
            distinct_source_instances=distinct_sids,
            shared_instances_count=shared_instances_count,
            in_scope_primaries=in_scope_primaries,
            migrated_completed=migrated_completed,
            migrated_in_progress=migrated_in_progress,
            migrated_planned=migrated_planned,
            completion_pct=completion_pct,
            secondaries_ready_to_decommission=sec_ready,
            secondaries_blocked_by_primary=sec_blocked,
            unused_pending_decommission=unused_pending,
            scope_breakdown=ScopeBreakdown(
                in_scope_primary=in_scope_primaries,
                in_scope_secondary=in_scope_secondaries,
                pre_obso=pre_obso,
                secret=secret,
                unused=unused,
            ),
            reconciliation_counts=ReconciliationCounts(
                aligned=rc["ALIGNED"],
                mismatch=rc["MISMATCH"],
                missing_booking=rc["MISSING_BOOKING"],
                out_of_scope_booked=rc["OUT_OF_SCOPE_BOOKED"],
                orphan_booking=rc["ORPHAN_BOOKING"],
                not_applicable=rc["NOT_APPLICABLE"],
            ),
            by_ambiente=by_ambiente,
            by_month=by_month,
            by_itp_coe=by_itp_coe,
            by_tribe=by_tribe,
        )
    finally:
        conn.close()
