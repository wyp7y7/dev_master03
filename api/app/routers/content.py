"""内容管理（content_block）+ 客户故事（stories，RBAC）"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import get_current_user, get_optional_user, require_role

router = APIRouter(prefix="/api", tags=["内容管理"])


# ---------------- 内容区块 ----------------
@router.get("/content/{page_key}", response_model=list[schemas.ContentBlockOut], summary="读取页面内容（公共）")
def get_content(page_key: str, db: Session = Depends(get_db)):
    """
    示例：GET /api/content/home
    返回该页面下全部区块（按 sort_order 排序）。
    """
    return (
        db.query(models.ContentBlock)
        .filter(models.ContentBlock.page_key == page_key)
        .order_by(models.ContentBlock.sort_order)
        .all()
    )


@router.put("/content/{page_key}", response_model=list[schemas.ContentBlockOut], summary="更新页面内容（后台，按 section_key upsert）")
def update_content(
    page_key: str,
    blocks: list[schemas.ContentBlockUpsert],
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    """
    请求示例：
    PUT /api/content/home
    [
      {"section_key": "hero", "title": "一人一版", "content": "织就东方气韵", "images": ["/static/uploads/hero.jpg"]},
      {"section_key": "craft", "title": "匠心工艺", "content": "..."}
    ]
    按 (page_key, section_key) 存在则更新、不存在则创建。
    """
    for b in blocks:
        existing = (
            db.query(models.ContentBlock)
            .filter(models.ContentBlock.page_key == page_key, models.ContentBlock.section_key == b.section_key)
            .first()
        )
        data = b.model_dump(exclude_unset=True)
        if existing:
            for k, v in data.items():
                setattr(existing, k, v)
        else:
            db.add(models.ContentBlock(page_key=page_key, **data))
    db.commit()
    record_log(db, current_user, "update", "content", None, f"更新页面 {page_key}")
    return get_content(page_key, db)


# ---------------- 客户故事 ----------------
@router.get("/stories", response_model=list[schemas.StoryOut], summary="客户故事列表（公共）")
def list_stories(db: Session = Depends(get_db), current_user: models.User | None = Depends(get_optional_user)):
    q = db.query(models.CustomerStory)
    if current_user is None:
        q = q.filter(models.CustomerStory.status == "online")
    return q.order_by(models.CustomerStory.sort_order).all()


@router.get("/stories/{sid}", response_model=schemas.StoryOut, summary="客户故事详情（公共）")
def get_story(sid: int, db: Session = Depends(get_db)):
    obj = db.get(models.CustomerStory, sid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="客户故事不存在")
    return obj


@router.post("/stories", response_model=schemas.StoryOut, status_code=201, summary="新建客户故事（后台）")
def create_story(
    req: schemas.StoryCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = models.CustomerStory(**req.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "create", "story", obj.id, f"新建客户故事 {obj.title}")
    return obj


@router.put("/stories/{sid}", response_model=schemas.StoryOut, summary="更新客户故事（后台）")
def update_story(
    sid: int,
    req: schemas.StoryUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.CustomerStory, sid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="客户故事不存在")
    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "update", "story", sid, f"更新客户故事 {obj.title}")
    return obj


@router.delete("/stories/{sid}", summary="删除客户故事（后台）")
def delete_story(
    sid: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.CustomerStory, sid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="客户故事不存在")
    db.delete(obj)
    db.commit()
    record_log(db, current_user, "delete", "story", sid, f"删除客户故事 {obj.title}")
    return {"ok": True}
