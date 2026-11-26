# Excel-as-Database Engine Reference Patterns

## Atomic Snapshot Swap Pattern (SQLite Example)

```python
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import sqlite3
import threading

@dataclass(frozen=True)
class DataSnapshot:
    version: str
    loaded_at: datetime
    db_path: Path          # Read-only SQLite file in temp dir (safe across threads/workers)
    row_counts: dict[str, int]

class ExcelSnapshotStore:
    def __init__(self, loader):
        self._loader = loader
        self._lock = threading.RLock()
        self._current: DataSnapshot | None = None

    @property
    def current(self) -> DataSnapshot | None:
        with self._lock:
            return self._current

    def reload(self) -> DataSnapshot:
        # 1. Parse, validate, and build a brand-new SQLite file in temp staging
        new_snapshot = self._loader.build_snapshot()
        # 2. Atomically swap pointer
        with self._lock:
            old_snapshot = self._current
            self._current = new_snapshot
        # 3. Clean up old snapshot file safely once superseded
        if old_snapshot and old_snapshot.db_path != new_snapshot.db_path:
            old_snapshot.db_path.unlink(missing_ok=True)
        return new_snapshot

    def open_readonly_connection(self) -> sqlite3.Connection:
        snap = self.current
        if snap is None:
            raise RuntimeError("Dataset snapshot is not loaded")
        # URI mode=ro guarantees queries can never mutate the snapshot
        conn = sqlite3.connect(f"file:{snap.db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        return conn
```

## Why a Read-Only Temp SQLite File Beats Pure `:memory:` in Containers

1. **Thread safety**: Each request opens a lightweight read-only connection
   (`mode=ro`) to the same immutable snapshot file without fighting over a single
   in-memory connection lock.
2. **Multi-worker consistency**: If you scale Uvicorn to multiple workers inside
   one container, a pure `:memory:` DB reloads only the worker that received
   `POST /admin/reload`. Writing a versioned snapshot file + updating a tiny
   `current_version.json` pointer on a shared temp volume (or running 1 async
   worker per container and scaling horizontally via container replicas) avoids
   split-brain data across workers.
3. **Zero partial states**: Building `snapshot_<sha>.db.tmp` and renaming it to
   `snapshot_<sha>.db` is atomic on POSIX filesystems.

## Periodic Reload Strategies (Cloud-Agnostic)

- **On-demand API trigger**: `POST /api/v1/admin/reload` re-reads from the
  configured source path / object storage if file hashes changed.
- **Upload + swap**: `POST /api/v1/admin/upload` accepts one or both `.xlsx`
  files (`multipart/form-data`), validates them together against cross-workbook
  join constraints, persists to the configured data volume, and swaps the snapshot.
- **Scheduled polling (optional)**: Background watcher checks file `mtime` /
  `ETag` every `RELOAD_POLL_INTERVAL_SECONDS` (disabled when set to `0`).

## Common Excel Edge Cases Checklist

- [ ] Header row is not always Row 1 (support configurable `header_row` per sheet).
- [ ] Merged cells in headers or group labels (handle explicitly or reject).
- [ ] Excel boolean strings (`"SI"`, `"NO"`, `"True"`, `1`, `0`) normalized consistently.
- [ ] Excel dates stored as serial floats vs `datetime` vs localized strings (`dd/mm/yyyy`).
- [ ] Duplicate primary keys within a workbook (fail validation or log deterministically).
- [ ] Orphan foreign keys between Workbook A and Workbook B (expose count in metadata).
