"""FastAPI 应用入口"""
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse


class NoCacheStaticFiles(StaticFiles):
    """静态资源加上 no-store 头，防止浏览器缓存 HTML（避免改版后仍显示旧界面）。"""

    def file_response(self, full_path, stat_result, scope, status_code=200):
        response = super().file_response(full_path, stat_result, scope, status_code)
        response.headers.update(
            {
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            }
        )
        return response

from .config import settings
from .database import Base, engine
from . import models  # 确保模型已注册到 Base.metadata
from .routers import appointments, auth, content, departments, logs, media, settings as settings_router, users, works
from .seed import ensure_initial_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
    ensure_initial_data()
    yield


app = FastAPI(title="TP高定工坊 后台 API", version="1.0.0", lifespan=lifespan)

# CORS
if settings.CORS_ORIGINS == ["*"]:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# 静态资源：/static -> static/（含 uploads/ 与 references/）
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.REFERENCE_DIR, exist_ok=True)
app.mount(settings.STATIC_URL, NoCacheStaticFiles(directory=settings.STATIC_ROOT), name="static")

# 路由
for r in (
    auth.router,
    works.router,
    content.router,
    appointments.router,
    media.router,
    settings_router.router,
    logs.router,
    users.router,
    departments.router,
):
    app.include_router(r)


@app.get("/")
def root():
    return {"name": "TP高定工坊 API", "version": "1.0.0", "docs": "/docs"}


# 前台官网单文件首页：通过 /index.html（或 /static/index.html）访问
_FRONTEND_INDEX = os.path.abspath(
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "index.html")
)
_NO_CACHE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
    "Pragma": "no-cache",
    "Expires": "0",
}


@app.get("/index.html", include_in_schema=False)
def serve_frontend_index():
    """前台官网首页（单文件 index.html，与后台 admin.html 同口径，由 static/index.html 提供）。"""
    return FileResponse(
        _FRONTEND_INDEX,
        media_type="text/html; charset=utf-8",
        headers=_NO_CACHE_HEADERS,
    )
