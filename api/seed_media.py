# seed_media.py - 批量恢复媒体库（扫描 uploads/ 目录，插入 media 表）
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import Media

# uploads 目录路径
UPLOADS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "uploads")

# 图片分类映射（根据文件名前缀或目录结构，这里统一归为"作品图"）
CATEGORY = "作品图"

def get_file_info(filepath):
    """获取文件大小和MIME类型（简化版）"""
    size = os.path.getsize(filepath)
    ext = os.path.splitext(filepath)[1].lower()
    mime_map = {
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.webp': 'image/webp',
        '.gif': 'image/gif'
    }
    mime = mime_map.get(ext, 'application/octet-stream')
    return size, mime

def main():
    db = SessionLocal()
    try:
        # 检查 uploads 目录是否存在
        if not os.path.exists(UPLOADS_DIR):
            print(f"❌ 目录不存在: {UPLOADS_DIR}")
            return
        
        # 获取所有图片文件
        files = [f for f in os.listdir(UPLOADS_DIR) 
                 if os.path.isfile(os.path.join(UPLOADS_DIR, f)) 
                 and f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif'))]
        
        if not files:
            print("⚠️ uploads 目录下没有图片文件")
            return
        
        print(f"📁 找到 {len(files)} 个图片文件")
        
        inserted = 0
        skipped = 0
        
        for filename in files:
            # 检查是否已存在（按 URL 去重）
            url = f"/static/uploads/{filename}"
            existing = db.query(Media).filter(Media.url == url).first()
            if existing:
                print(f"⏭️ 已存在，跳过: {filename}")
                skipped += 1
                continue
            
            filepath = os.path.join(UPLOADS_DIR, filename)
            size, mime = get_file_info(filepath)
            
            media = Media(
                category=CATEGORY,
                filename=filename,
                url=url,
                size=size,
                mime=mime,
                created_at=datetime.now()
            )
            db.add(media)
            inserted += 1
            print(f"✅ 插入: {filename} ({size} bytes)")
        
        db.commit()
        print(f"\n📊 总结：新增 {inserted} 条，跳过 {skipped} 条（已存在）")
        
    except Exception as e:
        db.rollback()
        print(f"❌ 失败: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()