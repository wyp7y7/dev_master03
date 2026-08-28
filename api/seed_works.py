# seed_works.py - 批量导入示例作品（追加模式，不会重复插入）
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import Work

WORKS = [
    {"name": "云岫·婚裙", "scene": "婚礼", "fabric": "真丝缎", "craft_highlights": ["手工珠绣", "法式刺绣", "立体剪裁"]},
    {"name": "月白·主婚纱", "scene": "婚礼", "fabric": "欧根纱", "craft_highlights": ["法式刺绣", "立体剪裁"]},
    {"name": "棠梨·修身礼服", "scene": "婚礼", "fabric": "蕾丝", "craft_highlights": ["手工珠绣", "立体剪裁"]},
    {"name": "金缕·红毯礼服", "scene": "红毯", "fabric": "塔夫绸", "craft_highlights": ["手工金线刺绣", "钉珠"]},
    {"name": "朱颜·鱼尾长裙", "scene": "红毯", "fabric": "真丝绒", "craft_highlights": ["珠绣", "立体剪裁"]},
    {"name": "流光·拖尾礼服", "scene": "红毯", "fabric": "欧根纱", "craft_highlights": ["钉珠", "法式刺绣"]},
    {"name": "墨兰·晚宴礼服", "scene": "晚宴", "fabric": "真丝绡", "craft_highlights": ["手工刺绣", "立体剪裁"]},
    {"name": "青鸾·中式晚装", "scene": "晚宴", "fabric": "织锦缎", "craft_highlights": ["盘扣珠绣", "手工刺绣"]},
    {"name": "韶华·典礼长裙", "scene": "典礼", "fabric": "塔夫绸", "craft_highlights": ["立体花卉", "立体剪裁"]},
    {"name": "黛影·仪式礼服", "scene": "典礼", "fabric": "真丝缎", "craft_highlights": ["法式刺绣", "手工珠绣"]},
]

def seed_works():
    db = SessionLocal()
    try:
        inserted = 0
        skipped = 0
        for w in WORKS:
            # 检查是否已存在同名作品
            existing = db.query(Work).filter(Work.name == w["name"]).first()
            if existing:
                skipped += 1
                continue
            work = Work(
                name=w["name"],
                scene=w["scene"],
                fabric=w["fabric"],
                craft_highlights=w["craft_highlights"],
                status="online"
            )
            db.add(work)
            inserted += 1
        db.commit()
        print(f"✅ 新增 {inserted} 条作品，跳过 {skipped} 条已存在")
    except Exception as e:
        db.rollback()
        print(f"❌ 导入失败：{e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_works()