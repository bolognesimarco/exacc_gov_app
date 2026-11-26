from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.api.deps import get_store, verify_admin_key
from app.data.loader import ExcelValidationError
from app.data.store import ExcelSnapshotStore
from app.schemas.common import DatasetMetadata, ReloadResponse

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(verify_admin_key)],
)


def _validate_xlsx_filename(file: UploadFile, field: str) -> None:
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": f"{field}: only .xlsx files are accepted", "errors": [f"{field}: invalid extension"]},
        )


@router.post("/reload", response_model=ReloadResponse)
def reload_workbooks(store: ExcelSnapshotStore = Depends(get_store)) -> ReloadResponse:
    try:
        snap = store.reload(strict=True)
    except ExcelValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Excel validation failed; previous snapshot remains active", "errors": exc.errors},
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"message": f"Reload failed: {exc}", "errors": [str(exc)]},
        ) from exc

    assert snap is not None
    return ReloadResponse(
        status="reloaded",
        metadata=DatasetMetadata(
            dataset_version=snap.version,
            loaded_at=snap.loaded_at,
            governance_rows=snap.governance_rows,
            inventory_rows=snap.inventory_rows,
            governance_file=snap.governance_file,
            inventory_file=snap.inventory_file,
            warnings=snap.warnings,
        ),
    )


@router.post("/upload", response_model=ReloadResponse)
async def upload_workbooks(
    governance_file: UploadFile | None = File(default=None),
    inventory_file: UploadFile | None = File(default=None),
    store: ExcelSnapshotStore = Depends(get_store),
) -> ReloadResponse:
    if governance_file is None and inventory_file is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "Provide governance_file and/or inventory_file", "errors": ["No files uploaded"]},
        )

    gov_bytes: bytes | None = None
    inv_bytes: bytes | None = None

    if governance_file is not None:
        _validate_xlsx_filename(governance_file, "governance_file")
        gov_bytes = await governance_file.read()
    if inventory_file is not None:
        _validate_xlsx_filename(inventory_file, "inventory_file")
        inv_bytes = await inventory_file.read()

    try:
        snap = store.upload_and_swap(gov_bytes, inv_bytes)
    except ExcelValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": "Uploaded Excel validation failed; previous snapshot remains active",
                "errors": exc.errors,
            },
        ) from exc

    return ReloadResponse(
        status="uploaded",
        metadata=DatasetMetadata(
            dataset_version=snap.version,
            loaded_at=snap.loaded_at,
            governance_rows=snap.governance_rows,
            inventory_rows=snap.inventory_rows,
            governance_file=snap.governance_file,
            inventory_file=snap.inventory_file,
            warnings=snap.warnings,
        ),
    )
