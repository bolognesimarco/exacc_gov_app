from __future__ import annotations

import logging
import shutil
import sqlite3
import tempfile
import threading
from pathlib import Path

from app.core.config import Settings
from app.data.loader import DataSnapshot, ExcelValidationError, build_sqlite_snapshot

logger = logging.getLogger(__name__)


class ExcelSnapshotStore:
    """Thread-safe immutable snapshot store with atomic blue/green hot-swap."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = threading.RLock()
        self._current: DataSnapshot | None = None
        self._last_error: str | None = None

    @property
    def current(self) -> DataSnapshot | None:
        with self._lock:
            return self._current

    @property
    def last_error(self) -> str | None:
        with self._lock:
            return self._last_error

    @property
    def is_ready(self) -> bool:
        return self.current is not None

    def reload(self, strict: bool = True) -> DataSnapshot | None:
        """Build a new snapshot from configured Excel paths and atomically swap."""
        try:
            new_snap = build_sqlite_snapshot(
                excel_1_path=self._settings.excel_1_path,
                excel_2_path=self._settings.excel_2_path,
                snapshot_dir=self._settings.snapshot_dir,
            )
        except Exception as exc:
            msg = str(exc)
            logger.error("Failed to reload Excel snapshot: %s", msg)
            with self._lock:
                self._last_error = msg
            if strict:
                raise
            return None

        self._swap(new_snap)
        return new_snap

    def upload_and_swap(
        self,
        governance_bytes: bytes | None,
        inventory_bytes: bytes | None,
    ) -> DataSnapshot:
        """Validate uploaded .xlsx payload(s) off-to-the-side before replacing files and swapping."""
        if governance_bytes is None and inventory_bytes is None:
            raise ExcelValidationError(["At least one Excel file must be uploaded"])

        for label, payload in (
            ("governance_file", governance_bytes),
            ("inventory_file", inventory_bytes),
        ):
            if payload is not None:
                if len(payload) > self._settings.max_upload_mb * 1024 * 1024:
                    raise ExcelValidationError(
                        [f"{label}: exceeds max size of {self._settings.max_upload_mb} MB"]
                    )
                if not payload.startswith(b"PK\x03\x04"):
                    raise ExcelValidationError(
                        [f"{label}: invalid .xlsx file (missing ZIP signature)"]
                    )

        with tempfile.TemporaryDirectory(prefix="exacc_upload_") as tmp_dir:
            tmp = Path(tmp_dir)
            if governance_bytes is not None:
                cand_1 = tmp / "exacc_governance.xlsx"
                cand_1.write_bytes(governance_bytes)
            else:
                cand_1 = self._settings.excel_1_path

            if inventory_bytes is not None:
                cand_2 = tmp / "exacc_inventory.xlsx"
                cand_2.write_bytes(inventory_bytes)
            else:
                cand_2 = self._settings.excel_2_path

            # Validate and materialize snapshot BEFORE touching persisted Excel files
            new_snap = build_sqlite_snapshot(
                excel_1_path=cand_1,
                excel_2_path=cand_2,
                snapshot_dir=self._settings.snapshot_dir,
            )

            # Persist validated files atomically where configured
            if governance_bytes is not None:
                self._atomic_write_file(self._settings.excel_1_path, cand_1)
            if inventory_bytes is not None:
                self._atomic_write_file(self._settings.excel_2_path, cand_2)

        self._swap(new_snap)
        return new_snap

    def _atomic_write_file(self, dest: Path, src: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        staged = dest.with_suffix(dest.suffix + ".tmp")
        shutil.copy2(src, staged)
        staged.replace(dest)

    def _swap(self, new_snap: DataSnapshot) -> None:
        with self._lock:
            old_snap = self._current
            self._current = new_snap
            self._last_error = None
        logger.info(
            "Swapped Excel snapshot version=%s gov_rows=%d inv_rows=%d warnings=%d",
            new_snap.version,
            new_snap.governance_rows,
            new_snap.inventory_rows,
            len(new_snap.warnings),
        )
        if old_snap and old_snap.db_path != new_snap.db_path:
            old_snap.db_path.unlink(missing_ok=True)

    def open_readonly_connection(self) -> tuple[sqlite3.Connection, DataSnapshot]:
        snap = self.current
        if snap is None:
            raise RuntimeError("Dataset snapshot is not loaded")
        conn = sqlite3.connect(f"file:{snap.db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        return conn, snap

    def close(self) -> None:
        with self._lock:
            snap = self._current
            self._current = None
        if snap:
            snap.db_path.unlink(missing_ok=True)
