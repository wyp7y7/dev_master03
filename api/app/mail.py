"""邮件通知（MVP 占位实现，部署时启用真实 SMTP）"""
import smtplib
import ssl
from email.message import EmailMessage

from .config import settings
from .models import Appointment


def notify_appointment(appt: Appointment) -> None:
    """新的预约 / 询盘到达时通知管理员。MAIL_ENABLED=false 时仅打印占位。"""
    if not settings.MAIL_ENABLED:
        print(f"[邮件占位] 收到新的{appt.type}：{appt.name} / {appt.phone}")
        return
    try:
        msg = EmailMessage()
        msg["Subject"] = f"[TP高定工坊] 新{appt.type}：{appt.name}"
        msg["From"] = settings.MAIL_FROM
        msg["To"] = settings.MAIL_TO
        msg.set_content(
            f"类型：{appt.type}\n"
            f"姓名：{appt.name}\n"
            f"手机：{appt.phone}\n"
            f"微信：{appt.wechat or '-'}\n"
            f"意向场合：{appt.scene or '-'}\n"
            f"期望日期：{appt.expected_date or '-'}\n"
            f"预算：{appt.budget or '-'}\n"
            f"留言：{appt.message or '-'}"
        )
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(settings.MAIL_HOST, settings.MAIL_PORT, context=context) as s:
            s.login(settings.MAIL_USER, settings.MAIL_PASSWORD)
            s.send_message(msg)
    except Exception as e:  # 邮件失败不影响预约入库
        print(f"[邮件发送失败] {e}")
