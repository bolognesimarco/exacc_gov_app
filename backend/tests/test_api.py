from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import INV_HEADERS, make_xlsx_bytes


def test_health_and_metadata(client: TestClient) -> None:
    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["status"] == "ok"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ready"
    assert body["governance_rows"] == 10
    assert body["inventory_rows"] == 6

    meta = client.get("/api/v1/metadata")
    assert meta.status_code == 200
    assert meta.json()["dataset_version"] == body["dataset_version"]


def test_health_ready_503_when_files_missing(tmp_path: Path) -> None:
    settings = Settings(
        excel_1_path=tmp_path / "missing1.xlsx",
        excel_2_path=tmp_path / "missing2.xlsx",
        snapshot_dir=tmp_path / "snaps",
        admin_api_key="k",
    )
    app = create_app(settings)
    with TestClient(app) as c:
        assert c.get("/health/live").status_code == 200
        assert c.get("/health/ready").status_code == 503
        assert c.get("/api/v1/governance").status_code == 503


def test_governance_preserves_leading_zeros_and_filters(client: TestClient) -> None:
    res = client.get("/api/v1/governance", params={"record_id": "0001"})
    assert res.status_code == 200
    items = res.json()["items"]
    assert len(items) == 10
    first = items[0]
    assert first["record_id"] == "0001"
    assert first["refi_code"] == "00101"

    # Shared instances filter
    shared = client.get("/api/v1/governance", params={"shared_only": True})
    assert shared.status_code == 200
    assert shared.json()["total"] == 2
    assert all(i["is_shared_instance"] is True for i in shared.json()["items"])

    # Invalid sort column rejected with 422
    bad_sort = client.get("/api/v1/governance", params={"sort_by": "DROP TABLE"})
    assert bad_sort.status_code == 422

    # Single record detail
    detail = client.get("/api/v1/governance/0001")
    assert detail.status_code == 200
    assert detail.json()["source_instance"] == "ORCLPR1"
    assert client.get("/api/v1/governance/DOES-NOT-EXIST").status_code == 404


def test_reconciliation_all_states(client: TestClient) -> None:
    res = client.get("/api/v1/reconciliation")
    assert res.status_code == 200
    data = res.json()
    summary = data["summary"]
    assert summary["aligned"] == 3            # ORCLPR1 + 2 shared ORCLSH1
    assert summary["mismatch"] == 1           # ORCLPR2 date mismatch
    assert summary["missing_booking"] == 1    # ORCLQU1
    assert summary["out_of_scope_booked"] == 1  # ORCLOB1 (PRE_OBSO)
    assert summary["orphan_booking"] == 1     # ORCLORPH
    assert summary["not_applicable"] == 4     # 2 secondaries + 1 secret + 1 unused

    mismatches = client.get("/api/v1/reconciliation", params={"status": "MISMATCH"})
    assert mismatches.status_code == 200
    assert mismatches.json()["total"] == 1
    assert "Migration Date" in mismatches.json()["items"][0]["discrepancies"][0]


def test_lifecycle_secondaries_unused_and_shared(client: TestClient) -> None:
    res = client.get("/api/v1/lifecycle")
    assert res.status_code == 200
    body = res.json()
    sec_by_id = {s["record_id"]: s for s in body["secondaries"]}
    assert sec_by_id["0004"]["readiness"] == "READY"
    assert sec_by_id["0005"]["readiness"] == "BLOCKED_BY_PRIMARY"
    assert len(body["unused_items"]) == 1
    assert len(body["shared_instances"]) == 1
    assert body["shared_instances"][0]["source_instance"] == "ORCLSH1"


def test_dashboard_kpis(client: TestClient) -> None:
    res = client.get("/api/v1/dashboard/kpis")
    assert res.status_code == 200
    kpi = res.json()
    assert kpi["total_records"] == 10
    assert kpi["in_scope_primaries"] == 5
    assert kpi["migrated_completed"] == 2
    assert kpi["secondaries_ready_to_decommission"] == 1
    assert kpi["secondaries_blocked_by_primary"] == 1
    assert kpi["unused_pending_decommission"] == 1
    assert kpi["scope_breakdown"]["pre_obso"] == 1
    assert kpi["scope_breakdown"]["secret"] == 1
    assert kpi["scope_breakdown"]["unused"] == 1


def test_admin_auth_and_atomic_rollback_on_malformed_upload(client: TestClient) -> None:
    # Missing key -> 401
    assert client.post("/api/v1/admin/reload").status_code == 401

    headers = {"X-Admin-Api-Key": "test-secret-key"}
    initial_version = client.get("/api/v1/metadata").json()["dataset_version"]

    # Valid reload
    reloaded = client.post("/api/v1/admin/reload", headers=headers)
    assert reloaded.status_code == 200
    assert reloaded.json()["metadata"]["dataset_version"] == initial_version

    # Malformed Excel (missing required columns) -> 422 and previous snapshot remains active
    bad_xlsx = make_xlsx_bytes(["WrongCol1", "WrongCol2"], [["a", "b"]])
    bad_upload = client.post(
        "/api/v1/admin/upload",
        headers=headers,
        files={"inventory_file": ("bad.xlsx", bad_xlsx, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert bad_upload.status_code == 422
    assert client.get("/api/v1/metadata").json()["dataset_version"] == initial_version

    # Valid inventory upload -> swaps snapshot cleanly
    good_inv = make_xlsx_bytes(
        INV_HEADERS,
        [["ORCLPR1", "host-1", "00101", "Alpha Service", "PROD", "2026-05-10"]],
    )
    ok_upload = client.post(
        "/api/v1/admin/upload",
        headers=headers,
        files={"inventory_file": ("inv_new.xlsx", good_inv, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
    )
    assert ok_upload.status_code == 200
    assert ok_upload.json()["metadata"]["inventory_rows"] == 1
    assert ok_upload.json()["metadata"]["dataset_version"] != initial_version


def test_openapi_schema_generates(client: TestClient) -> None:
    res = client.get("/openapi.json")
    assert res.status_code == 200
    assert "/api/v1/reconciliation" in res.json()["paths"]
