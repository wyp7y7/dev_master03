"""鉴权依赖：JWT Bearer 解析当前用户 + 角色权限校验"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User
from .security import decode_access_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    """必须携带有效 JWT，否则 401；账号被禁用也返回 401。"""
    if not creds or not creds.credentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="未提供认证令牌")
    sub = decode_access_token(creds.credentials, settings.SECRET_KEY, settings.JWT_ALGORITHM)
    if not sub:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="令牌无效或已过期")
    user = db.get(User, int(sub))
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    if not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="账号已被禁用")
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User | None:
    """公开接口使用：有合法令牌且账号有效返回用户，否则返回 None。"""
    if not creds or not creds.credentials:
        return None
    sub = decode_access_token(creds.credentials, settings.SECRET_KEY, settings.JWT_ALGORITHM)
    if not sub:
        return None
    user = db.get(User, int(sub))
    if not user or not user.is_active:
        return None
    return user


def require_role(roles: list[str]):
    """权限装饰器工厂：仅允许指定角色访问，否则 403。

    用法：
        @router.delete("/x", dependencies=[Depends(require_role(["admin"]))])
        # 或需要当前用户对象时作为依赖参数：
        def handler(current_user: User = Depends(require_role(["admin", "editor"]))):
            ...
    """
    allowed = set(roles)

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.value not in allowed:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                detail=f"权限不足：需要角色 {', '.join(roles)}",
            )
        return current_user

    return _checker
