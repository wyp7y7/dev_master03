"""SQLAlchemy ORM 模型（与 PRD §8.4 数据模型一一对应）"""
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Text, JSON, DateTime, Date, ForeignKey, func,
    Enum, Boolean,
)
from .database import Base


def _utcnow():
    return datetime.now(timezone.utc)


class RoleEnum(str, enum.Enum):
    """后台用户角色。admin 拥有全部权限，editor 负责内容运营，viewer 只读。"""
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class User(Base):
    """后台用户（多用户 + RBAC）"""
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum(RoleEnum), nullable=False, default=RoleEnum.VIEWER, index=True)
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Department(Base):
    """部门（树形结构；parent_id=0 表示顶级，首次启动播种「总公司」）"""
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, index=True)
    parent_id = Column(Integer, nullable=False, default=0, index=True)   # 0 = 顶级
    leader = Column(String(80), nullable=True)
    phone = Column(String(40), nullable=True)
    email = Column(String(120), nullable=True)
    sort_order = Column(Integer, default=0)
    status = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Series(Base):
    """系列 / 灵感集"""
    __tablename__ = "series"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    slug = Column(String(160), unique=True, nullable=False, index=True)
    scene = Column(String(40), nullable=True)          # 婚礼/红毯/晚宴/典礼/通用
    cover = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    sort_order = Column(Integer, default=0)
    status = Column(String(16), default="online", index=True)   # online/offline
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Work(Base):
    """作品 / 单品"""
    __tablename__ = "work"
    id = Column(Integer, primary_key=True, index=True)
    series_id = Column(Integer, ForeignKey("series.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(160), nullable=False)
    scene = Column(String(40), nullable=True, index=True)        # 婚礼/红毯/晚宴/典礼
    fabric = Column(String(120), nullable=True)
    craft_highlights = Column(JSON, nullable=True)               # ["手工珠绣","法式刺绣","立体剪裁"]
    images = Column(JSON, nullable=True)                         # ["/static/uploads/xxx.jpg", ...]
    status = Column(String(16), default="online", index=True)    # online/offline
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Appointment(Base):
    """预约 / 询盘"""
    __tablename__ = "appointment"
    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(20), nullable=False, index=True)        # 定制询盘/预约量体/预约试穿
    name = Column(String(80), nullable=False)
    phone = Column(String(40), nullable=False, index=True)
    wechat = Column(String(80), nullable=True)
    scene = Column(String(40), nullable=True, index=True)        # 婚礼/红毯/晚宴/典礼
    expected_date = Column(Date, nullable=True)
    budget = Column(String(40), nullable=True)
    message = Column(Text, nullable=True)
    reference_images = Column(JSON, nullable=True)               # ["/static/references/xxx.jpg", ...]
    status = Column(String(16), default="pending", index=True)   # pending/processing/done
    note = Column(Text, nullable=True)                           # 管理员内部备注
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CustomerStory(Base):
    """客户故事"""
    __tablename__ = "customer_story"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    client_name = Column(String(120), nullable=True)
    cover = Column(Text, nullable=True)
    content = Column(Text, nullable=True)
    images = Column(JSON, nullable=True)
    status = Column(String(16), default="online", index=True)    # online/offline
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class Media(Base):
    """媒体图库"""
    __tablename__ = "media"
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(40), nullable=False, index=True)    # 作品图/品牌图/客户故事图
    filename = Column(String(255), nullable=False)
    url = Column(Text, nullable=False)
    size = Column(Integer, nullable=True)
    mime = Column(String(80), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class ContentBlock(Base):
    """内容管理（按页面/区块存储结构化图文）"""
    __tablename__ = "content_block"
    id = Column(Integer, primary_key=True, index=True)
    page_key = Column(String(60), nullable=False, index=True)   # home/story/journey/contact
    section_key = Column(String(60), nullable=False, index=True)
    title = Column(String(200), nullable=True)
    content = Column(Text, nullable=True)
    images = Column(JSON, nullable=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class SiteSetting(Base):
    """站点设置（键值对）"""
    __tablename__ = "site_setting"
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(80), unique=True, nullable=False, index=True)
    value = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class OperationLog(Base):
    """操作日志（只读）"""
    __tablename__ = "operation_log"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=True, index=True)
    action = Column(String(40), nullable=False)                 # login/create/update/delete/status/export/change_password
    target_type = Column(String(40), nullable=True)
    target_id = Column(Integer, nullable=True)
    detail = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
