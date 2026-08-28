# seed_work_images.py - 批量导入作品图片（自动匹配）
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import Work

# 作品名称 → 图片URL列表的映射
WORK_IMAGES = {
    "云岫·婚裙": [
        "/static/uploads/m_29259fb0a1ee42d395746e635cb72078.jpg",
        "/static/uploads/m_22b008d39d0649d0aca9aa3310257d29.jpg",
        "/static/uploads/m_4fe80bda241e4b1e8c7afb86f67f1cdb.jpg"
    ],
    "月白·主婚纱": [
        "/static/uploads/m_740e6f9e2af8428ebcb8823894d848c5.jpg",
        "/static/uploads/m_0f5858300db64781884a1d4af45a3243.jpg",
        "/static/uploads/m_f46501c95509405799039a6a8ba3b6f5.jpg"
    ],
    "棠梨·修身礼服": [
        "/static/uploads/m_6cc723c7b23e44d7af9fcfe2691d52f5.jpg",
        "/static/uploads/m_475a25c805f942bf9a0c1cb03476b5cc.jpg",
        "/static/uploads/m_05ae5d19b7ac40b6b2f6920a02ac2580.jpg"
    ],
    "金缕·红毯礼服": [
        "/static/uploads/m_858e15c2db3945f7a9c8bdab8d6e797b.jpg",
        "/static/uploads/m_fe27e7d4681644b3b982f5ef14e43915.jpg",
        "/static/uploads/m_7de12dfb1da44bad963ed839b6ed5636.jpg"
    ],
    "朱颜·鱼尾长裙": [
        "/static/uploads/m_6647470aa1bc4a3c904c6aebe04d98a3.jpg",
        "/static/uploads/m_27f4daba14024ee5adb25da001bcc5da.jpg",
        "/static/uploads/m_4da62ef53c024f35a2ecdba19e247282.jpg"
    ],
    "流光·拖尾礼服": [
        "/static/uploads/m_01711897ac1844ba938d5f02a886ccfa.jpg",
        "/static/uploads/m_663c50a6dee1436ea60f919eac22e277.jpg",
        "/static/uploads/m_12b2e09ea9df49859d0e7353cbbaaadc.jpg"
    ],
    "墨兰·晚宴礼服": [
        "/static/uploads/m_8d0be14c94f644cfa6706399539f0cc2.jpg",
        "/static/uploads/m_22752da1aa5e4045822eb45c86e14a6c.jpg",
        "/static/uploads/m_bd6d2b2b39c34ba690ced28032c3c8c4.jpg"
    ],
    "青鸾·中式晚装": [
        "/static/uploads/m_5a95fb8f4bcb430cb834a3a20c2c70e5.jpg",
        "/static/uploads/m_583d7563954a48d285fd1b1e870b820d.jpg",
        "/static/uploads/m_78a8cd6d246841859ab06707eb47d973.jpg"
    ],
    "韶华·典礼长裙": [
        "/static/uploads/m_a47ef80602b444b8867cece5239650a3.jpg",
        "/static/uploads/m_97b7302320d9486dbbab082ac74e0ea2.jpg",
        "/static/uploads/m_0f887ead0973432ba54be59efe076ce5.jpg"
    ],
    "黛影·仪式礼服": [
        "/static/uploads/m_9690e4d679d642e691ab16c49e3d5722.jpg",
        "/static/uploads/m_542b0ef16d894242b87caf176f9d5383.jpg",
        "/static/uploads/m_0c8e76f8b0264e01a77d53c4f297f6bb.jpg"
    ],
}

def main():
    db = SessionLocal()
    try:
        updated = 0
        skipped = 0
        for name, images in WORK_IMAGES.items():
            work = db.query(Work).filter(Work.name == name).first()
            if not work:
                print(f"⚠️ 未找到作品: {name}")
                skipped += 1
                continue
            # 如果作品已有图片，跳过（避免覆盖手动添加的）
            if work.images and len(work.images) > 0:
                print(f"⏭️ 跳过（已有图片）: {name}")
                skipped += 1
                continue
            work.images = images
            updated += 1
            print(f"✅ 更新成功: {name} → {len(images)} 张图")
        db.commit()
        print(f"\n📊 总结：更新 {updated} 个作品，跳过 {skipped} 个")
    except Exception as e:
        db.rollback()
        print(f"❌ 失败: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    main()