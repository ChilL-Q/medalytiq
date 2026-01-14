from pathlib import Path
from typing import Iterable, List
from uuid import uuid4

from fastapi import UploadFile

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


async def save_uploads(files: Iterable[UploadFile]) -> List[Path]:
    """Persist incoming uploads to disk for downstream processing."""
    stored: List[Path] = []
    for upload in files:
        if not upload.filename:
            continue

        safe_name = Path(upload.filename).name
        target = UPLOAD_DIR / f"{uuid4().hex}_{safe_name}"

        data = await upload.read()
        target.write_bytes(data)
        stored.append(target)

    return stored


async def remove_files(paths: Iterable[Path]) -> None:
    """Best-effort cleanup for temporary files."""
    for path in paths:
        try:
            path.unlink(missing_ok=True)
        except Exception:
            # Ignore cleanup errors; these are temp files.
            continue
