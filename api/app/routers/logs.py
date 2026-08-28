"""操作日志（只读，后台，RBAC：admin/editor）"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..deps import get_current_user, require_role

router = APIRouter(prefix="/api", tags=["操作日志"])


@router.get("/logs", response_model=list[schemas.OperationLogOut], summary="操作日志列表（后台，只读）")
def list_logs(
    user_id: int | None = None,
    action: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    """
    示例：GET /api/logs?action=delete&limit=20
    返回按时间倒序的操作记录，含操作人 / 动作 / 对象 / 时间。
    """
    q = db.query(models.OperationLog)
    if user_id is not None:
        q = q.filter(models.OperationLog.user_id == user_id)
    if action:
        q = q.filter(models.OperationLog.action == action)
    return q.order_by(models.OperationLog.created_at.desc()).limit(limit).offset(offset).all()
