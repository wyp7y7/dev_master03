"""Pydantic 请求 / 响应模型"""
from datetime import datetime, date
from typing import Optional, Any

from pydantic import BaseModel, ConfigDict, Field


# ============ 鉴权 ============
class LoginRequest(BaseModel):
    username: str
    password: str


class LoginUser(BaseModel):
    """登录后随 token 返回的精简用户信息（供前端动态菜单使用）。"""
    id: int
    username: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: LoginUser


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, description="新密码至少 6 位")


# ============ 用户管理（RBAC） ============
class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, description="用户名 3-50 位")
    password: str = Field(min_length=6, description="初始密码至少 6 位")
    role: str = Field(pattern="^(admin|editor|viewer)$", description="角色：admin/editor/viewer")
    department_id: Optional[int] = Field(default=None, description="所属部门 ID，可空")


class UserUpdate(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(admin|editor|viewer)$")
    is_active: Optional[bool] = None
    department_id: Optional[int] = Field(default=None, description="所属部门 ID，可空；传 null 表示未分配")


class PasswordReset(BaseModel):
    new_password: str = Field(min_length=6, description="新密码至少 6 位")


class UserOut(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class MeOut(BaseModel):
    id: int
    username: str
    role: str
    is_active: bool
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    last_login: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 部门管理（树形，parent_id=0 为顶级） ============
class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120, description="部门名称")
    parent_id: int = Field(default=0, description="上级部门 ID，0 表示顶级")
    leader: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    sort_order: int = 0
    status: Optional[bool] = True


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    parent_id: Optional[int] = None
    leader: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[bool] = None


class DepartmentOut(BaseModel):
    id: int
    name: str
    parent_id: int = 0
    parent_name: Optional[str] = None
    leader: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    sort_order: int = 0
    status: bool = True
    level: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 系列 ============
class SeriesBase(BaseModel):
    name: str
    slug: str
    scene: Optional[str] = None
    cover: Optional[str] = None
    description: Optional[str] = None
    sort_order: int = 0
    status: str = "online"


class SeriesCreate(SeriesBase):
    pass


class SeriesUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    scene: Optional[str] = None
    cover: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[str] = None


class SeriesOut(SeriesBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# ============ 作品 ============
class WorkBase(BaseModel):
    series_id: Optional[int] = None
    name: str
    scene: Optional[str] = None
    fabric: Optional[str] = None
    craft_highlights: Optional[list[str]] = None
    images: Optional[list[str]] = None
    sort_order: int = 0
    status: str = "online"


class WorkCreate(WorkBase):
    pass


class WorkUpdate(BaseModel):
    series_id: Optional[int] = None
    name: Optional[str] = None
    scene: Optional[str] = None
    fabric: Optional[str] = None
    craft_highlights: Optional[list[str]] = None
    images: Optional[list[str]] = None
    sort_order: Optional[int] = None
    status: Optional[str] = None


class WorkOut(WorkBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 预约 / 询盘 ============
class AppointmentCreate(BaseModel):
    type: str = Field(pattern="^(定制询盘|预约量体|预约试穿)$", description="预约类型")
    name: str = Field(min_length=1, max_length=80)
    phone: str = Field(min_length=5, max_length=40)
    wechat: Optional[str] = None
    scene: Optional[str] = None
    expected_date: Optional[date] = None
    budget: Optional[str] = None
    message: Optional[str] = None
    reference_images: Optional[list[str]] = None


class AppointmentOut(BaseModel):
    id: int
    type: str
    name: str
    phone: str
    wechat: Optional[str] = None
    scene: Optional[str] = None
    expected_date: Optional[date] = None
    budget: Optional[str] = None
    message: Optional[str] = None
    reference_images: Optional[Any] = None
    status: str
    note: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


class AppointmentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(pending|processing|done)$")
    note: Optional[str] = None


# ============ 客户故事 ============
class StoryBase(BaseModel):
    title: str
    client_name: Optional[str] = None
    cover: Optional[str] = None
    content: Optional[str] = None
    images: Optional[list[str]] = None
    sort_order: int = 0
    status: str = "online"


class StoryCreate(StoryBase):
    pass


class StoryUpdate(BaseModel):
    title: Optional[str] = None
    client_name: Optional[str] = None
    cover: Optional[str] = None
    content: Optional[str] = None
    images: Optional[list[str]] = None
    sort_order: Optional[int] = None
    status: Optional[str] = None


class StoryOut(StoryBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 内容管理 ============
class ContentBlockUpsert(BaseModel):
    section_key: str
    title: Optional[str] = None
    content: Optional[str] = None
    images: Optional[list[str]] = None
    sort_order: Optional[int] = None


class ContentBlockOut(BaseModel):
    id: int
    page_key: str
    section_key: str
    title: Optional[str] = None
    content: Optional[str] = None
    images: Optional[Any] = None
    sort_order: Optional[int] = None
    updated_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 媒体图库 ============
class MediaOut(BaseModel):
    id: int
    category: str
    filename: str
    url: str
    size: Optional[int] = None
    mime: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ============ 站点设置 ============
class SiteSettingsUpdate(BaseModel):
    settings: dict[str, str]


class SiteSettingsOut(BaseModel):
    settings: dict[str, str]


# ============ 操作日志 ============
class OperationLogOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    action: str
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    detail: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)
