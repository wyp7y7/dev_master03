"""操作日志写入辅助"""
from sqlalchemy.orm import Session

from .models import OperationLog


def record_log(
    db: Session,
    operator,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
    detail: str | None = None,
) -> None:
    """记录一条操作日志并提交。operator 为当前 User 实例（可为 None）。"""
    entry = OperationLog(
        user_id=operator.id if operator else None,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
    )
    db.add(entry)
    db.commit()
