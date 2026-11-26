from datetime import date
from io import BytesIO
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.data.loader import GOVERNANCE_COLUMNS, INVENTORY_COLUMNS
from app.main import create_app

GOV_HEADERS = [col for col, _, _ in GOVERNANCE_COLUMNS]
INV_HEADERS = [col for col, _, _ in INVENTORY_COLUMNS]


def _make_gov_row(overrides: dict) -> list:
    base = {h: "" for h in GOV_HEADERS}
    base.update(overrides)
    return [base[h] for h in GOV_HEADERS]


def _save_wb(path: Path, sheet: str, headers: list[str], rows: list[list]) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(headers)
    for r in rows:
        ws.append(r)
    wb.save(path)


def make_xlsx_bytes(headers: list[str], rows: list[list]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append(r)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.fixture()
def sample_workbooks(tmp_path: Path) -> tuple[Path, Path]:
    gov_path = tmp_path / "gov.xlsx"
    inv_path = tmp_path / "inv.xlsx"

    gov_rows = [
        _make_gov_row({
            "ID": "0001",
            "Application": "APP-A",
            "Source Istance": "ORCLPR1",
            "Source Hostname": "host-1",
            "Target Instance": "EXAPR1",
            "REFI Code": "00101",
            "Nome Sigla Servizio / Progetto": "Alpha Service",
            "Ambiente": "PROD",
            "Prod/No prod": "Prod",
            "TRIBE-UNIT-COE": "TRIBE-1",
            "ITP AP-COE": "COE-1",
            "ITP AP-COE TEAM": "TEAM-1",
            "Migration Date": date(2026, 5, 10),
            "Month": "2026-05",
            "Status Activity": "Completed",
            "Status dismissione": "Dismesso",
            "Notes": "Primaria - migrata ok",
        }),
        _make_gov_row({
            "ID": "0002",
            "Application": "APP-B",
            "Source Istance": "ORCLPR2",
            "Source Hostname": "host-2",
            "Target Instance": "EXAPR2",
            "REFI Code": "00102",
            "Nome Sigla Servizio / Progetto": "Beta Service",
            "Ambiente": "PROD",
            "Prod/No prod": "Prod",
            "TRIBE-UNIT-COE": "TRIBE-1",
            "ITP AP-COE": "COE-1",
            "ITP AP-COE TEAM": "TEAM-1",
            "Migration Date": date(2026, 6, 15),
            "Month": "2026-06",
            "Status Activity": "Planned",
            "Status dismissione": "Non avviata",
            "Notes": "Primaria - data diversa da booking",
        }),
        _make_gov_row({
            "ID": "0003",
            "Application": "APP-C",
            "Source Istance": "ORCLQU1",
            "Source Hostname": "host-3",
            "Target Instance": "EXAQU1",
            "REFI Code": "00103",
            "Nome Sigla Servizio / Progetto": "Gamma Service",
            "Ambiente": "QUAL",
            "Prod/No prod": "No prod",
            "TRIBE-UNIT-COE": "TRIBE-2",
            "ITP AP-COE": "COE-2",
            "ITP AP-COE TEAM": "TEAM-2",
            "Month": "2026-08",
            "Status Activity": "Planned",
            "Status dismissione": "Non avviata",
            "Notes": "Primaria - non ancora prenotata",
        }),
        _make_gov_row({
            "ID": "0004",
            "Application": "APP-A",
            "Source Istance": "ORCLSC1",
            "Source Hostname": "host-1",
            "REFI Code": "00101",
            "Nome Sigla Servizio / Progetto": "Alpha Service",
            "Ambiente": "PROD",
            "TRIBE-UNIT-COE": "TRIBE-1",
            "ITP AP-COE": "COE-1",
            "Status Activity": "Not Required",
            "Status dismissione": "Non avviata",
            "Notes": "Secondaria (primaria: ORCLPR1) - pronta per dismissione",
        }),
        _make_gov_row({
            "ID": "0005",
            "Application": "APP-B",
            "Source Istance": "ORCLSC2",
            "Source Hostname": "host-2",
            "REFI Code": "00102",
            "Nome Sigla Servizio / Progetto": "Beta Service",
            "Ambiente": "PROD",
            "TRIBE-UNIT-COE": "TRIBE-1",
            "ITP AP-COE": "COE-1",
            "Status Activity": "Not Required",
            "Status dismissione": "In attesa migrazione primaria",
            "Notes": "Secondaria (primaria: ORCLPR2) - bloccata",
        }),
        _make_gov_row({
            "ID": "0006",
            "Application": "APP-D",
            "Source Istance": "ORCLOB1",
            "Source Hostname": "host-4",
            "REFI Code": "00104",
            "Nome Sigla Servizio / Progetto": "Obso Service",
            "Ambiente": "INTEGR",
            "Status Activity": "Excluded",
            "Notes": "PRE OBSO - gestita da obsolescenza",
        }),
        _make_gov_row({
            "ID": "0007",
            "Application": "APP-E",
            "Source Istance": "ORCLSE1",
            "Source Hostname": "host-5",
            "REFI Code": "00105",
            "Nome Sigla Servizio / Progetto": "Secret Service",
            "Ambiente": "PROD",
            "Status Activity": "Excluded",
            "Notes": "secret - non supportata da exacc",
        }),
        _make_gov_row({
            "ID": "0008",
            "Application": "APP-F",
            "Source Istance": "ORCLUN1",
            "Source Hostname": "host-6",
            "REFI Code": "00106",
            "Nome Sigla Servizio / Progetto": "Unused Service",
            "Ambiente": "QUAL",
            "Status Activity": "To Decommission",
            "Status dismissione": "Non avviata",
            "Notes": "Unused - da dismettere",
        }),
        # Shared instance across 2 apps
        _make_gov_row({
            "ID": "0009",
            "Application": "APP-A",
            "Source Istance": "ORCLSH1",
            "Source Hostname": "host-7",
            "Target Instance": "EXASH1",
            "REFI Code": "00101",
            "Nome Sigla Servizio / Progetto": "Alpha Service",
            "Ambiente": "PROD",
            "Migration Date": date(2026, 4, 1),
            "Status Activity": "Completed",
            "Status dismissione": "Disassociazione completata",
            "Notes": "Primaria - condivisa",
        }),
        _make_gov_row({
            "ID": "0010",
            "Application": "APP-G",
            "Source Istance": "ORCLSH1",
            "Source Hostname": "host-7",
            "Target Instance": "EXASH1",
            "REFI Code": "00107",
            "Nome Sigla Servizio / Progetto": "Shared Service G",
            "Ambiente": "PROD",
            "Migration Date": date(2026, 7, 1),
            "Status Activity": "Planned",
            "Status dismissione": "Non avviata",
            "Notes": "Primaria - condivisa",
        }),
    ]

    inv_rows = [
        # Aligned with 0001
        ["ORCLPR1", "host-1", "00101", "Alpha Service", "PROD", date(2026, 5, 10)],
        # Date mismatch with 0002
        ["ORCLPR2", "host-2", "00102", "Beta Service", "PROD", date(2026, 6, 29)],
        # Anomaly: PRE OBSO booked by mistake
        ["ORCLOB1", "host-4", "00104", "Obso Service", "INTEGR", date(2026, 7, 10)],
        # Aligned shared apps
        ["ORCLSH1", "host-7", "00101", "Alpha Service", "PROD", date(2026, 4, 1)],
        ["ORCLSH1", "host-7", "00107", "Shared Service G", "PROD", date(2026, 7, 1)],
        # Orphan booking not in governance
        ["ORCLORPH", "host-9", "00999", "Orphan App", "PROD", date(2026, 9, 1)],
    ]

    _save_wb(gov_path, "Governance", GOV_HEADERS, gov_rows)
    _save_wb(inv_path, "Inventory", INV_HEADERS, inv_rows)
    return gov_path, inv_path


@pytest.fixture()
def client(sample_workbooks: tuple[Path, Path], tmp_path: Path):
    gov_path, inv_path = sample_workbooks
    settings = Settings(
        excel_1_path=gov_path,
        excel_2_path=inv_path,
        snapshot_dir=tmp_path / "snaps",
        admin_api_key="test-secret-key",
    )
    app = create_app(settings)
    with TestClient(app) as c:
        yield c
