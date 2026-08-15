"""FastAPI 应用入口（lifespan 初始化外部客户端 + 挂路由）"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.lifespan import lifespan
from app.api.routers import (
    closed_loop,
    dashboard,
    dataflow,
    decisions,
    docs,
    import_stream,
    imports,
    integrations,
    meta,
    metrics,
    opportunities,
    orders,
    product_settings,
    products,
    reports,
    sku_topic,
    stores,
    suggestions,
    topics,
    voices,
)


def create_app() -> FastAPI:
    app = FastAPI(title="eshop-analyst", version="0.1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(meta.router)
    app.include_router(voices.router)
    app.include_router(topics.router)
    app.include_router(opportunities.router)
    app.include_router(suggestions.router)
    app.include_router(closed_loop.router)
    app.include_router(reports.router)
    app.include_router(dashboard.router)
    # V2-M1 F1 多店铺管理
    app.include_router(stores.router)
    # V2-M1 F3 数据录入
    app.include_router(imports.router)
    # V2-M6 导入任务 SSE 进度流
    app.include_router(import_stream.router)
    app.include_router(orders.router)
    # V2-M5 SKU×主题 退货归因报表
    app.include_router(sku_topic.router)
    app.include_router(dataflow.router)
    # V2-M2 F5 商品页
    app.include_router(products.router)
    # V2-M2 F6 体验度量
    app.include_router(metrics.router)
    # V2-M1 F4 技术文档
    app.include_router(docs.router)
    # V2-M4 F11 优先级决策
    app.include_router(decisions.router)
    # V2-M4 F12 OA 对接 + 对外接口
    app.include_router(integrations.router)
    # V2-M4 F2 产品统计时间跨度
    app.include_router(product_settings.router)

    return app


app = create_app()
