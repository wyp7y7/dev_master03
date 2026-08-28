"""用户管理（多用户 + RBAC + 部门关联，仅 admin 可访问）

约束（对应需求）：
- admin 账号不可被删除或禁用（角色 / 状态不可改）；
- 至少保留一个 admin（因 admin 不可被删除/降级，初始管理员恒在）；
- 用户可关联部门（department_id，可空），支持按部门筛选。
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import get_current_user, require_role
from ..security import hash_password

router = APIRouter(prefix="/api/users", tags=["用户管理"])


def _dept_map(db: Session) -> dict[int, str]:
    return {d.id: d.name for d in db.query(models.Department).all()}


def _user_out(u: models.User, dept_map: dict[int, str]) -> schemas.UserOut:
    return schemas.UserOut(
        id=u.id, username=u.username, role=u.role.value, is_active=u.is_active,
        department_id=u.department_id,
        department_name=dept_map.get(u.department_id) if u.department_id else None,
        created_at=u.created_at, updated_at=u.updated_at, last_login=u.last_login,
    )


def _check_dept(db: Session, dept_id: int | None) -> None:
    if dept_id and not db.get(models.Department, dept_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="部门不存在")


@router.get("", response_model=list[schemas.UserOut], summary="用户列表（admin，可按部门筛选）")
def list_users(
    department_id: int | None = Query(default=None, description="按部门筛选"),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """列出全部后台用户（不含密码哈希），可按 department_id 筛选。"""
    q = db.query(models.User)
    if department_id is not None:
        q = q.filter(models.User.department_id == department_id)
    users = q.order_by(models.User.id).all()
    dm = _dept_map(db)
    return [_user_out(u, dm) for u in users]


@router.post("", response_model=schemas.UserOut, status_code=201, summary="新建用户（admin）")
def create_user(
    req: schemas.UserCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """
    请求示例：
    POST /api/users
    { "username": "editor_lin", "password": "lin123456", "role": "editor", "department_id": 2 }
    """
    if db.query(models.User).filter(models.User.username == req.username).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="用户名已存在")
    _check_dept(db, req.department_id)
    role = models.RoleEnum(req.role)
    obj = models.User(
        username=req.username,
        password_hash=hash_password(req.password),
        role=role,
        is_active=True,
        department_id=req.department_id,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "create", "user", obj.id, f"新建用户 {obj.username}（{role.value}）")
    return _user_out(obj, _dept_map(db))


@router.put("/{uid}", response_model=schemas.UserOut, summary="更新角色 / 状态 / 部门（admin）")
def update_user(
    uid: int,
    req: schemas.UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """
    请求示例：
    PUT /api/users/2
    { "role": "viewer", "is_active": true, "department_id": 3 }
    """
    target = db.get(models.User, uid)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="用户不存在")
    # admin 账号不可修改角色或状态（部门允许调整）
    if (req.role is not None or req.is_active is not None) and target.role.value == "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="管理员账号不可修改角色或状态")
    if req.role is not None:
        target.role = models.RoleEnum(req.role)
    if req.is_active is not None:
        target.is_active = req.is_active
    if "department_id" in req.model_fields_set:      # 显式传 null 表示清空部门
        _check_dept(db, req.department_id)
        target.department_id = req.department_id
    db.commit()
    db.refresh(target)
    record_log(db, current_user, "update", "user", uid, f"更新用户 {target.username}（{target.role.value}）")
    return _user_out(target, _dept_map(db))


@router.post("/{uid}/reset-password", summary="重置密码（admin）")
def reset_password(
    uid: int,
    req: schemas.PasswordReset,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """
    请求示例：
    POST /api/users/2/reset-password
    { "new_password": "newPass123" }
    """
    target = db.get(models.User, uid)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="用户不存在")
    target.password_hash = hash_password(req.new_password)
    db.commit()
    record_log(db, current_user, "change_password", "user", uid, f"重置用户 {target.username} 密码")
    return {"ok": True, "message": "密码已重置"}


@router.delete("/{uid}", summary="删除用户（admin）")
def delete_user(
    uid: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """
    约束：
    - 不可删除自己（避免误操作锁死）；
    - 管理员账号不可删除。
    """
    target = db.get(models.User, uid)
    if not target:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="用户不存在")
    if target.id == current_user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="不能删除当前登录账号")
    if target.role.value == "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="管理员账号不可删除")
    db.delete(target)
    db.commit()
    record_log(db, current_user, "delete", "user", uid, f"删除用户 {target.username}")
    return {"ok": True}
