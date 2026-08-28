"""部门管理（仅 admin 可访问；树形结构，parent_id=0 表示顶级）

约束（对应需求）：
- 仅 admin 可见 / 可操作（菜单与接口双重门禁）。
- 首次启动由 seed 创建顶级部门「总公司」。
- 顶级部门（parent_id=0）不可删除；存在子部门或仍有下属用户时不可删除。
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import require_role

router = APIRouter(prefix="/api/departments", tags=["部门管理"])


def _depth(dept: models.Department, by_id: dict[int, models.Department], cap: int = 10) -> int:
    d, n = dept.parent_id, 0
    while d and d in by_id and n < cap:
        n += 1
        d = by_id[d].parent_id
    return n


def _to_out(db: Session, d: models.Department, level: int = 0) -> schemas.DepartmentOut:
    parent = db.get(models.Department, d.parent_id) if d.parent_id else None
    return schemas.DepartmentOut(
        id=d.id, name=d.name, parent_id=d.parent_id,
        parent_name=parent.name if parent else None,
        leader=d.leader, phone=d.phone, email=d.email,
        sort_order=d.sort_order, status=d.status,
        created_at=d.created_at, updated_at=d.updated_at, level=level,
    )


@router.get("", response_model=list[schemas.DepartmentOut], summary="部门列表（树形，含父级名称与层级）")
def list_departments(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    """平铺返回全部部门，按 parent_id / sort_order / id 排序；附 parent_name 与层级 level（用于前端缩进）。"""
    depts = db.query(models.Department).order_by(
        models.Department.parent_id, models.Department.sort_order, models.Department.id
    ).all()
    by_id = {d.id: d for d in depts}
    return [
        schemas.DepartmentOut(
            id=d.id, name=d.name, parent_id=d.parent_id,
            parent_name=by_id[d.parent_id].name if d.parent_id in by_id else None,
            leader=d.leader, phone=d.phone, email=d.email,
            sort_order=d.sort_order, status=d.status,
            created_at=d.created_at, updated_at=d.updated_at,
            level=_depth(d, by_id),
        )
        for d in depts
    ]


@router.post("", response_model=schemas.DepartmentOut, status_code=201, summary="新建部门（admin）")
def create_department(
    req: schemas.DepartmentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    if req.parent_id:
        if not db.get(models.Department, req.parent_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="父级部门不存在")
    obj = models.Department(
        name=req.name, parent_id=req.parent_id or 0,
        leader=req.leader or "", phone=req.phone or "", email=req.email or "",
        sort_order=req.sort_order or 0, status=req.status if req.status is not None else True,
    )
    db.add(obj)
    db.flush()
    db.refresh(obj)
    record_log(db, current_user, "create", "department", obj.id, f"新建部门 {obj.name}")
    return _to_out(db, obj)


@router.put("/{did}", response_model=schemas.DepartmentOut, summary="更新部门（admin）")
def update_department(
    did: int,
    req: schemas.DepartmentUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    d = db.get(models.Department, did)
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="部门不存在")
    if req.parent_id is not None:
        if req.parent_id == did:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="父级部门不能是自身")
        if req.parent_id and not db.get(models.Department, req.parent_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, detail="父级部门不存在")
        d.parent_id = req.parent_id
    if req.name is not None:
        d.name = req.name
    if req.leader is not None:
        d.leader = req.leader
    if req.phone is not None:
        d.phone = req.phone
    if req.email is not None:
        d.email = req.email
    if req.sort_order is not None:
        d.sort_order = req.sort_order
    if req.status is not None:
        d.status = req.status
    db.commit()
    db.refresh(d)
    record_log(db, current_user, "update", "department", did, f"更新部门 {d.name}")
    return _to_out(db, d)


@router.delete("/{did}", summary="删除部门（admin）")
def delete_department(
    did: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(["admin"])),
):
    d = db.get(models.Department, did)
    if not d:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="部门不存在")
    if d.parent_id == 0:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="顶级部门（总公司）不可删除")
    if db.query(models.Department).filter_by(parent_id=d.id).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="请先删除其子部门")
    if db.query(models.User).filter_by(department_id=d.id).first():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="该部门下仍有用户，无法删除")
    db.delete(d)
    db.commit()
    record_log(db, current_user, "delete", "department", did, f"删除部门 {d.name}")
    return {"ok": True}
