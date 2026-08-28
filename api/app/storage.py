"""本地图片上传 / 删除（Nginx 静态目录，MVP）"""
import os
import uuid

from fastapi import HTTPException

from .config import settings

ALLOWED_IMAGE_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5MB


def _persist(file, dest_dir: str, url_prefix: str, prefix: str):
    mime = file.content_type or ""
    ext = ALLOWED_IMAGE_MIME.get(mime)
    if not ext:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型：{mime or '未知'}")
    data = file.file.read()
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=400, detail="文件大小超过 5MB 上限")
    os.makedirs(dest_dir, exist_ok=True)
    fname = f"{prefix}_{uuid.uuid4().hex}{ext}"
    with open(os.path.join(dest_dir, fname), "wb") as f:
        f.write(data)
    url = f"{settings.STATIC_URL}/{url_prefix}/{fname}"
    return url, fname, len(data), mime


def save_media(file):
    """媒体库（作品图 / 品牌图 / 客户故事图）"""
    return _persist(file, settings.UPLOAD_DIR, "uploads", "m")


def save_references(files, max_count: int = 5):
    """预约参考图（公开，限制数量）"""
    return [
        _persist(f, settings.REFERENCE_DIR, "references", "ref")[0]
        for f in (files or [])[:max_count]
    ]


def delete_file_by_url(url: str) -> None:
    if not url or not url.startswith(settings.STATIC_URL + "/"):
        return
    rel = url[len(settings.STATIC_URL) + 1 :]
    path = os.path.join(settings.STATIC_ROOT, rel)
    try:
        if os.path.isfile(path):
            os.remove(path)
    except OSError:
        pass
