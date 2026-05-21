from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Analysis

router = APIRouter()


@router.get("/history")
async def list_history(
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    if limit < 1 or limit > 200:
        raise HTTPException(400, "limit must be between 1 and 200")

    stmt = (
        select(Analysis)
        .order_by(Analysis.created_at.desc())
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": r.id,
            "filename": r.filename,
            "row_count": r.row_count,
            "column_count": r.column_count,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/history/{analysis_id}")
async def get_history_item(
    analysis_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    row = await db.get(Analysis, analysis_id)
    if row is None:
        raise HTTPException(404, "Analysis not found")
    return {
        "id": row.id,
        "filename": row.filename,
        "row_count": row.row_count,
        "column_count": row.column_count,
        "result": row.result_json,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }
