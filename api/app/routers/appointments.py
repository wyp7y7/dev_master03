"""预约 / 询盘：公共提交（含验证码） + 后台筛选 / 状态变更 / 导出 CSV（RBAC）"""
import csv
import io
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..audit import record_log
from ..database import get_db
from ..deps import require_role  # 本路由只做 RBAC；提交预约 / 上传参考图为公开接口，不依赖 get_current_user
from ..mail import notify_appointment
from ..storage import save_references

router = APIRouter(prefix="/api", tags=["预约 · 询盘"])

_STATUSES = {"pending": "待处理", "processing": "处理中", "done": "已完成"}

_APPT_VIEW_ROLES = ["admin", "editor", "viewer"]      # 可查看/导出预约
_APPT_EDIT_ROLES = ["admin", "editor"]                # 可变更状态/备注


@router.post("/appointments/reference", summary="上传预约参考图（公开，最多 5 张）")
async def upload_reference(files: list[UploadFile] = File(...)):
    """
    前端先在预约表单上传参考图，拿到返回的 url 列表，再随预约 JSON 一起提交。
    响应示例：{ "urls": ["/static/references/ref_xxx.jpg"] }
    """
    urls = save_references(files, max_count=5)
    return {"urls": urls}


@router.post("/appointments", response_model=schemas.AppointmentOut, status_code=201, summary="提交预约 / 询盘（公开）")
def create_appointment(req: schemas.AppointmentCreate, db: Session = Depends(get_db)):
    """
    请求示例（JSON）：
    POST /api/appointments
    {
      "type": "预约量体",
      "name": "林女士",
      "phone": "13800000000",
      "wechat": "lin_design",
      "scene": "婚礼",
      "expected_date": "2026-10-01",
      "budget": "10-20万",
      "message": "想要真丝缎面主纱",
      "reference_images": ["/static/references/ref_xxx.jpg"]
    }
    """
    obj = models.Appointment(
        type=req.type,
        name=req.name,
        phone=req.phone,
        wechat=req.wechat,
        scene=req.scene,
        expected_date=req.expected_date,
        budget=req.budget,
        message=req.message,
        reference_images=req.reference_images,
        status="pending",
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    notify_appointment(obj)
    return obj


@router.get("/appointments", response_model=list[schemas.AppointmentOut], summary="预约列表（后台，可筛选）")
def list_appointments(
    type: str | None = None,
    status: str | None = None,
    scene: str | None = None,
    q: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_APPT_VIEW_ROLES)),
):
    query = db.query(models.Appointment)
    if type:
        query = query.filter(models.Appointment.type == type)
    if status:
        query = query.filter(models.Appointment.status == status)
    if scene:
        query = query.filter(models.Appointment.scene == scene)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (models.Appointment.name.like(like)) | (models.Appointment.phone.like(like))
        )
    if date_from:
        query = query.filter(models.Appointment.created_at >= date_from)
    if date_to:
        query = query.filter(models.Appointment.created_at <= date_to)
    return query.order_by(models.Appointment.created_at.desc()).all()


@router.put("/appointments/{aid}/status", response_model=schemas.AppointmentOut, summary="变更预约状态 / 备注（后台）")
def update_status(
    aid: int,
    req: schemas.AppointmentStatusUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_APPT_EDIT_ROLES)),
):
    obj = db.get(models.Appointment, aid)
    if not obj:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="预约不存在")
    obj.status = req.status
    if req.note is not None:
        obj.note = req.note
    db.commit()
    db.refresh(obj)
    record_log(db, current_user, "status", "appointment", aid, f"状态变更为 {_STATUSES.get(req.status, req.status)}")
    return obj


@router.get("/appointments/export", summary="导出预约 CSV（后台）")
def export_appointments(
    type: str | None = None,
    status: str | None = None,
    scene: str | None = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(_APPT_VIEW_ROLES)),
):
    """导出当前筛选结果为 CSV（UTF-8 BOM，Excel 友好）。"""
    query = db.query(models.Appointment)
    if type:
        query = query.filter(models.Appointment.type == type)
    if status:
        query = query.filter(models.Appointment.status == status)
    if scene:
        query = query.filter(models.Appointment.scene == scene)
    rows = query.order_by(models.Appointment.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "类型", "姓名", "手机", "微信", "意向场合", "期望日期", "预算", "状态", "备注", "留言", "提交时间"])
    for r in rows:
        writer.writerow([
            r.id, r.type, r.name, r.phone, r.wechat or "", r.scene or "",
            r.expected_date.isoformat() if r.expected_date else "",
            r.budget or "", _STATUSES.get(r.status, r.status), r.note or "",
            r.message or "", r.created_at.isoformat() if r.created_at else "",
        ])
    record_log(db, current_user, "export", "appointment", None, "导出预约 CSV")
    return Response(
        content=output.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=appointments.csv"},
    )
