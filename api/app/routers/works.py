"""作品 · 系列管理（公共读取 + 后台增删改，RBAC）"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import get_current_user, get_optional_user, require_role

router = APIRouter(prefix="/api", tags=["作品 · 系列"])


# ---------------- 系列 ----------------
@router.get("/series", response_model=list[schemas.SeriesOut], summary="系列列表（公共）")
def list_series(db: Session = Depends(get_db), current_user: models.User | None = Depends(get_optional_user)):
    q = db.query(models.Series)
    if current_user is None:
        q = q.filter(models.Series.status == "online")
    return q.order_by(models.Series.sort_order).all()


@router.post("/series", response_model=schemas.SeriesOut, status_code=201, summary="新建系列（后台）")
def create_series(
    req: schemas.SeriesCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    if db.query(models.Series).filter(models.Series.slug == req.slug).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="slug 已存在")
    obj = models.Series(**req.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "create", "series", obj.id, f"新建系列 {obj.name}")
    return obj


@router.put("/series/{sid}", response_model=schemas.SeriesOut, summary="更新系列（后台）")
def update_series(
    sid: int,
    req: schemas.SeriesUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.Series, sid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="系列不存在")
    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "update", "series", sid, f"更新系列 {obj.name}")
    return obj


@router.delete("/series/{sid}", summary="删除系列（后台）")
def delete_series(
    sid: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.Series, sid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="系列不存在")
    db.delete(obj)
    db.commit()
    record_log(db, current_user, "delete", "series", sid, f"删除系列 {obj.name}")
    return {"ok": True}


# ---------------- 作品 ----------------
@router.get("/works", response_model=list[schemas.WorkOut], summary="作品列表（公共）")
def list_works(
    scene: str | None = None,
    series_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: models.User | None = Depends(get_optional_user),
):
    """
    公共读取默认只返回上架(status=online)作品；后台登录后可传 status 查看全部。
    示例：GET /api/works?scene=婚礼
    """
    q = db.query(models.Work)
    if scene:
        q = q.filter(models.Work.scene == scene)
    if series_id is not None:
        q = q.filter(models.Work.series_id == series_id)
    if current_user is None:
        q = q.filter(models.Work.status == "online")
    return q.order_by(models.Work.sort_order).all()


@router.get("/works/{wid}", response_model=schemas.WorkOut, summary="作品详情（公共）")
def get_work(wid: int, db: Session = Depends(get_db)):
    obj = db.get(models.Work, wid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="作品不存在")
    return obj


@router.post("/works", response_model=schemas.WorkOut, status_code=201, summary="新建作品（后台）")
def create_work(
    req: schemas.WorkCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = models.Work(**req.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "create", "work", obj.id, f"新建作品 {obj.name}")
    return obj


@router.put("/works/{wid}", response_model=schemas.WorkOut, summary="更新作品（后台）")
def update_work(
    wid: int,
    req: schemas.WorkUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.Work, wid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="作品不存在")
    for k, v in req.model_dump(exclude_unset=True).items():
        setattr(obj, k, v)
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "update", "work", wid, f"更新作品 {obj.name}")
    return obj


@router.delete("/works/{wid}", summary="删除作品（后台）")
def delete_work(
    wid: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin", "editor"])),
):
    obj = db.get(models.Work, wid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="作品不存在")
    db.delete(obj)
    db.commit()
    record_log(db, current_user, "delete", "work", wid, f"删除作品 {obj.name}")
    return {"ok": True}
