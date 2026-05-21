import httpx
import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse

from app.agents.orchestrator import run_pipeline
from app.config import get_settings
from app.middleware.rate_limit import limiter
from app.parsers.csv_parser import parse_csv
from app.parsers.json_parser import parse_json
from app.parsers.xlsx_parser import parse_xlsx

router = APIRouter()
settings = get_settings()


def _parse_upload(contents: bytes, filename: str) -> pd.DataFrame:
    ext = (filename or "").rsplit(".", 1)[-1].lower()
    if ext == "csv":
        return parse_csv(contents)
    if ext in ("xlsx", "xls"):
        return parse_xlsx(contents)
    if ext == "json":
        return parse_json(contents)
    raise HTTPException(415, "Unsupported file type. Use CSV, XLSX, or JSON.")


@router.post("/analyse")
@limiter.limit("10/hour")
async def analyse(
    request: Request,
    file: UploadFile | None = File(None),
    url: str | None = Form(None),
    filename: str = Form("upload"),
):
    if not file and not url:
        raise HTTPException(400, "Provide either a file or a URL")

    if file is not None:
        if file.size and file.size > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(
                413, f"File exceeds {settings.max_file_size_mb}MB limit"
            )
        contents = await file.read()
        if len(contents) > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(
                413, f"File exceeds {settings.max_file_size_mb}MB limit"
            )
        df = _parse_upload(contents, file.filename or filename)
    else:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(url)  # type: ignore[arg-type]
        if resp.status_code >= 400:
            raise HTTPException(400, f"Failed to fetch URL: HTTP {resp.status_code}")
        if len(resp.content) > settings.max_file_size_mb * 1024 * 1024:
            raise HTTPException(
                413, f"Remote file exceeds {settings.max_file_size_mb}MB limit"
            )
        derived = url.rsplit("/", 1)[-1] if url else filename  # type: ignore[union-attr]
        df = _parse_upload(resp.content, derived or "url.csv")

    if len(df) == 0:
        raise HTTPException(400, "Dataset is empty")

    if len(df) > settings.max_rows:
        raise HTTPException(
            413, f"Dataset exceeds {settings.max_rows:,} rows limit"
        )

    return StreamingResponse(
        run_pipeline(df),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
