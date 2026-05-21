from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings

router = APIRouter()
settings = get_settings()


@router.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    """Lightweight upload metadata endpoint.

    Real analysis goes through /api/analyse which streams SSE. This route exists
    so the frontend can pre-flight a file (size, type) before kicking off the
    long-running pipeline.
    """
    if file.size and file.size > settings.max_file_size_mb * 1024 * 1024:
        raise HTTPException(
            413, f"File exceeds {settings.max_file_size_mb}MB limit"
        )

    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ("csv", "xlsx", "xls", "json"):
        raise HTTPException(415, "Unsupported file type. Use CSV, XLSX, or JSON.")

    return {
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": file.size,
        "extension": ext,
    }
