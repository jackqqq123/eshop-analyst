"""docs 路由：技术文档功能（V2-M1 F4）

- GET /api/docs/data-schema：从 ORM 自动生成各表结构（字段/类型/枚举/说明）
- GET /api/docs/openapi.json：开放接口文档（FastAPI 内置 OpenAPI）
"""

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.models import Base

router = APIRouter(prefix="/api/docs", tags=["docs"])

# 关键枚举字段说明（ORM 无原生 enum，手工登记，配合数据结构文档）
ENUM_NOTES = {
    "stores.platform": ["tmall", "jd", "douyin", "other"],
    "stores.status": ["active", "disabled"],
    "store_members.role": ["product_manager", "department_manager", "store_manager", "operator"],
    "store_aliases.source": ["auto_import", "manual", "backfill_v2_m1"],
    "orders.refund_status": ["none(未退款)", "pending(退款中)", "refunded(退款成功)"],
    "voices.emotion_final": ["negative", "neutral", "positive"],
    "voices.voice_type": ["咨询", "问大家", "评价"],
    "voices.star_rating": ["1-5（评价类原声评分，咨询/问大家为 NULL）"],
    "products.specs": ["补充字段 JSON（规格/定位等人工编辑）"],
    "topics.status": ["pending", "confirmed", "manual"],
    "opportunities.status": ["pending", "confirmed"],
    "suggestions.status": ["draft", "reviewed", "approved", "implemented", "closed"],
    "suggestions.priority": ["P0", "P1", "P2"],
    "closed_loop_tasks.status": ["open", "in_progress", "done", "verified", "cancelled"],
}


def _type_str(t) -> str:
    s = str(t)
    # 简化显示
    return s


@router.get("/data-schema")
async def data_schema():
    """各表结构：从 ORM 自动生成"""
    tables = {}
    for name, table in Base.metadata.tables.items():
        cols = []
        for col in table.columns:
            enum = ENUM_NOTES.get(f"{name}.{col.name}")
            cols.append({
                "name": col.name,
                "type": _type_str(col.type),
                "nullable": col.nullable,
                "primary_key": bool(col.primary_key),
                "unique": bool(col.unique),
                "default": str(col.default.arg) if col.default is not None else None,
                "comment": col.comment or "",
                "enum": enum or None,
            })
        tables[name] = {
            "columns": cols,
            "indexes": [
                {
                    "name": ix.name,
                    "columns": list(ix.columns.keys()),
                    "unique": bool(ix.unique),
                }
                for ix in table.indexes
            ],
        }
    return {
        "generated_from": "SQLAlchemy ORM (app.models.Base.metadata)",
        "generated_at": None,
        "tables": tables,
    }


@router.get("/openapi.json")
async def openapi_json(request: Request):
    """复用 FastAPI 内置 OpenAPI 文档"""
    return JSONResponse(request.app.openapi())
