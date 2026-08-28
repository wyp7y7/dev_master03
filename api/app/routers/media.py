"""媒体图库：上传 / 列表 / 删除（含引用保护，RBAC：admin/editor）"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, status, UploadFile
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import get_current_user, require_role
from ..storage import delete_file_by_url, save_media

router = APIRouter(prefix="/api", tags=["媒体图库"])

_MEDIA_ROLES = ["admin", "editor"]


def _is_referenced(db: Session, url: str) -> bool:
    """检查某图片是否被作品 / 内容 / 客户故事 / 预约参考图引用（DB 无关实现）。"""
    checks = [
        (models.Work, "images"),
        (models.ContentBlock, "images"),
        (models.CustomerStory, "images"),
        (models.Appointment, "reference_images"),
    ]
    for cls, field in checks:
        for row in db.query(cls).yield_per(200):
            val = getattr(row, field)
            if isinstance(val, list) and url in val:
                return True
            if isinstance(val, str) and url in val:
                return True
    return False


@router.post("/media/upload", response_model=schemas.MediaOut, status_code=201, summary="上传媒体（后台）")
async def upload_media(
    category: str = Form(..., description="作品图 / 品牌图 / 客户故事图"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_MEDIA_ROLES)),
):
    """
    请求示例（multipart/form-data）：
    POST /api/media/upload
    category=作品图
    file=xxx.jpg
    响应示例：{ "id": 1, "category": "作品图", "filename": "m_xxx.jpg", "url": "/static/uploads/m_xxx.jpg", ... }
    """
    url, fname, size, mime = save_media(file)
    obj = models.Media(category=category, filename=fname, url=url, size=size, mime=mime)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "create", "media", obj.id, f"上传 {category}：{fname}")
    return obj


@router.get("/media", response_model=list[schemas.MediaOut], summary="媒体列表（后台）")
def list_media(
    category: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_MEDIA_ROLES)),
):
    q = db.query(models.Media)
    if category:
        q = q.filter(models.Media.category == category)
    return q.order_by(models.Media.created_at.desc()).all()


@router.delete("/media/{mid}", summary="删除媒体（后台，引用保护）")
def delete_media(
    mid: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_MEDIA_ROLES)),
):
    obj = db.get(models.Media, mid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="媒体不存在")
    if _is_referenced(db, obj.url):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="该图片已被作品 / 内容 / 客户故事引用，无法删除")
    delete_file_by_url(obj.url)
    db.delete(obj)
    db.commit()
    record_log(db, current_user, "delete", "media", mid, f"删除媒体 {obj.filename}")
    return {"ok": True}
