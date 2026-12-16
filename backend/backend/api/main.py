"""知命 ZHIMING AI — FastAPI 应用入口。

模块化单体：所有业务边界独立成路由模块，数据模型共用一套。
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend import __version__
from backend.api.routers import (
    account,
    admin,
    auth,
    calc,
    calendar,
    chat,
    commerce,
    content,
    divination,
    fortune,
    growth,
    profiles,
    relationships,
    system,
)
from backend.core.config import settings
from backend.reports.service import router as reports_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # 数据结构通过 Alembic 迁移管理，应用启动不自动建表，避免生产误建。
    yield


app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description="中国本土 AI 命理与个人数字命理服务平台 API",
    lifespan=lifespan,
    docs_url="/docs" if not settings.is_production else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 简单内存滑窗限流：每 IP 每分钟 N 次（N=0 关闭）。单进程有效；多 worker 需换 Redis。
if settings.rate_limit_per_min > 0:
    import time as _time
    from collections import defaultdict, deque

    _hits: dict[str, deque] = defaultdict(deque)
    _LIMIT = settings.rate_limit_per_min
    _SKIP = {"127.0.0.1", "::1", "testclient", "localhost"}

    @app.middleware("http")
    async def _rate_limit(request: Request, call_next):
        ip = (request.client.host if request.client else "") or ""
        if settings.rate_limit_per_min > 0 and ip not in _SKIP and request.url.path.startswith(settings.api_prefix):
            now = _time.time()
            q = _hits[ip]
            while q and q[0] <= now - 60:
                q.popleft()
            if len(q) >= _LIMIT:
                return JSONResponse(status_code=429, content={"code": 429, "message": "请求过于频繁，请稍后再试"})
            q.append(now)
        return await call_next(request)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail:
        return JSONResponse(status_code=exc.status_code, content=detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.status_code, "message": str(detail)},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"code": 422, "message": "请求参数校验失败", "errors": exc.errors()},
    )


@app.get("/")
def root():
    return {
        "service": "zhiming-api",
        "version": __version__,
        "docs": "/docs",
        "ai_provider": settings.ai_provider,
        "payment_provider": settings.payment_provider,
    }


prefix = settings.api_prefix
app.include_router(system.router, prefix=prefix)
app.include_router(calendar.router, prefix=prefix)
app.include_router(content.router, prefix=prefix)
app.include_router(account.router, prefix=prefix)
app.include_router(auth.router, prefix=prefix)
app.include_router(profiles.router, prefix=prefix)
app.include_router(calc.router, prefix=prefix)
app.include_router(reports_router, prefix=prefix)
app.include_router(chat.router, prefix=prefix)
app.include_router(commerce.router, prefix=prefix)
app.include_router(relationships.router, prefix=prefix)
app.include_router(fortune.router, prefix=prefix)
app.include_router(divination.router, prefix=prefix)
app.include_router(growth.router, prefix=prefix)
app.include_router(admin.router, prefix=prefix)
