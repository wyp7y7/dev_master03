"""鉴权：登录 / 当前用户 / 修改密码（JWT，RBAC）"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/admin", tags=["鉴权"])


@router.post("/login", response_model=schemas.TokenResponse, summary="登录")
def login(req: schemas.LoginRequest, db: Session = Depends(get_db)):
    """
    请求示例：
    POST /api/admin/login
    { "username": "admin", "password": "tpadmin123" }

    响应示例：
    {
      "access_token": "<jwt>",
      "token_type": "bearer",
      "user": { "id": 1, "username": "admin", "role": "admin" }
    }
    """
    user = db.query(models.User).filter(models.User.username == req.username).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="账号已被禁用，请联系管理员")
    # 更新最后登录时间
    user.last_login = datetime.now(timezone.utc)
    db.commit()
    token = create_access_token(
        user.id,
        settings.ACCESS_TOKEN_EXPIRE_MINUTES,
        settings.SECRET_KEY,
        settings.JWT_ALGORITHM,
        extra={"role": user.role.value},  # JWT 携带 role，满足 RBAC
    )
    record_log(db, user, "login", "user", user.id, f"用户登录：{user.username}")
    return schemas.TokenResponse(
        access_token=token,
        user=schemas.LoginUser(id=user.id, username=user.username, role=user.role.value),
    )


@router.get("/me", response_model=schemas.MeOut, summary="当前登录用户信息")
def me(current_user: models.User = Depends(get_current_user)):
    """返回当前 JWT 对应的用户资料，供前端菜单/权限判断使用。"""
    return current_user


@router.post("/change-password", summary="修改密码（本人）")
def change_password(
    req: schemas.ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    请求示例：
    POST /api/admin/change-password
    Authorization: Bearer <jwt>
    { "old_password": "tpadmin123", "new_password": "newPass123" }

    响应示例：{ "ok": true, "message": "密码已更新" }
    """
    if not verify_password(req.old_password, current_user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="原密码不正确")
    current_user.password_hash = hash_password(req.new_password)
    db.commit()
    record_log(db, current_user, "change_password", "user", current_user.id, "修改密码")
    return {"ok": True, "message": "密码已更新"}
