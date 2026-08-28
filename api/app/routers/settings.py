"""站点设置（键值对，公共读取 + 后台编辑，RBAC：更新限 admin）"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import get_current_user, require_role

router = APIRouter(prefix="/api", tags=["站点设置"])


@router.get("/settings", response_model=schemas.SiteSettingsOut, summary="读取站点设置（公共）")
def get_settings(db: Session = Depends(get_db)):
    """
    响应示例：
    { "settings": { "brand_name": "云栖高定", "address": "广州市黄浦区…", "phone": "…", "email": "…", "wechat": "…", "xiaohongshu": "…", "weibo": "…", "instagram": "…", "copyright": "© …", "icp": "沪ICP备…号" } }
    """
    rows = db.query(models.SiteSetting).all()
    return {"settings": {r.key: r.value for r in rows}}


@router.put("/settings", response_model=schemas.SiteSettingsOut, summary="更新站点设置（后台，admin 专属）")
def update_settings(
    req: schemas.SiteSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """
    请求示例：
    PUT /api/settings
    { "settings": { "phone": "021-12345678", "address": "上海市黄浦区…" } }
    仅更新传入的 key，其余保持不变。
    """
    for k, v in req.settings.items():
        row = db.query(models.SiteSetting).filter(models.SiteSetting.key == k).first()
        if row:
            row.value = v
        else:
            db.add(models.SiteSetting(key=k, value=v))
    db.commit()
    record_log(db, current_user, "update", "setting", None, "更新站点设置")
    return get_settings(db)
