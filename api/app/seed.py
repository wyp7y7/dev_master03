"""首次启动初始化数据：顶级部门、初始管理员、站点设置、页面内容占位"""
import json
from .config import settings
from .database import SessionLocal
from .models import ContentBlock, Department, RoleEnum, Series, SiteSetting, User, Work
from .security import hash_password

DEFAULT_SETTINGS: dict[str, str] = {
    "brand_name": "云栖高定",
    "slogan": "传承我国匠心的女装高定礼服工坊",
    "address": "广州市黄浦区某某路 88 号",
    "phone": "021-12345678",
    "email": "atelier@tp-couture.com",
    "wechat": "TP_Couture",
    "xiaohongshu": "",
    "weibo": "",
    "instagram": "tp_couture",
    "copyright": "© 2026 云栖高定",
    "icp": "沪ICP备00000000号",
}

DEFAULT_CONTENT: dict[str, list[dict]] = {
    "home": [
        {"section_key": "hero", "title": "一人一版", "content": "织就东方气韵", "sort_order": 0},
        {"section_key": "craft", "title": "匠心工艺", "content": "以手工刺绣与珠绣、全球甄选奢品面料，为婚礼、红毯、晚宴与典礼，定制独属于你的礼服。", "sort_order": 1},
        {"section_key": "social", "title": "社交媒体墙", "content": "在小红书/微信关注云栖高定，看见工坊日常、工艺细节与高定时刻。", "sort_order": 2},
        {"section_key": "featured", "title": "精选作品", "content": "每一件皆为一人一版的孤品，以下为各场景中的代表之作。", "sort_order": 3},
        {"section_key": "journey_guide", "title": "从咨询到交付的定制旅程", "content": "四步之间，是与你共度的匠心时光。每一次相见，都为更接近那个独属于你的自己。", "sort_order": 4},
    ],
    "story": [
        {"section_key": "intro", "title": "品牌缘起", "content": "云栖高定始于一间安静的工坊。我们相信，一件礼服不只是衣裳，而是身体、心境与东方气韵的合奏。以传承我国匠人之心，将手工刺绣、珠绣与立体剪裁，融入现代高定礼服的设计语言。", "sort_order": 0},
        {"section_key": "heritage", "title": "一人一版，全定制工艺", "content": "从初次咨询起，我们为每一位客人独立制版。版师以毫米计量身形，匠人以千针万线刺绣珠绣，不妥协于任何一道工序。", "sort_order": 1},
        {"section_key": "materials_global", "title": "全球甄选奢品面料", "content": json.dumps([
            {"title": "真丝·缎与绡", "content": "温润垂坠，承托身体最柔的弧度。"},
            {"title": "蕾丝·法式Corded", "content": "立体勾边，于光影间藏匿细腻叙事。"},
            {"title": "塔夫绸·结构感", "content": "挺括塑形，撑起红毯与典礼的气场。"},
            {"title": "欧根纱·轻盈层叠", "content": "通透如雾，营造云水般的东方留白。"},
        ], ensure_ascii=False), "sort_order": 2},
        {"section_key": "aesthetics", "title": "东方审美 · 留白与气韵", "content": "我们以克制为美，以留白养心。少一分喧嚣，多一分气韵——这正是云栖高定希望为你留住的，东方奢华之静气。", "sort_order": 4},
        {"section_key": "hero", "title": "品牌故事 · 匠心", "content": "传承我国匠心的女装高定礼服工坊，将手工刺绣、珠绣与立体剪裁融入现代高定礼服的设计语言。", "images": ["/static/uploads/m_65669c5fb9454323b916892d00622a50.jpg"], "sort_order": 5},
    ],
    "works": [
        {"section_key": "hero", "title": "礼服作品", "content": "专注女款高定礼服，按场景分类：婚礼/红毯/晚宴/典礼，不设男款。", "images": ["/static/uploads/m_d3bfef7397464793b3e700a317f9bbed.jpg"], "sort_order": 0},
    ],
    "journey": [
        {"section_key": "step1", "title": "咨询", "content": "了解需求与场合，确立设计方向。", "sort_order": 0},
        {"section_key": "step2", "title": "量体", "content": "一人一版，精准采集体型数据。", "sort_order": 1},
        {"section_key": "step3", "title": "试穿", "content": "半成品试穿，微调版型与细节。", "sort_order": 2},
        {"section_key": "step4", "title": "交付", "content": "臻享交付，专属礼服成型。", "sort_order": 3},
        {"section_key": "hero", "title": "定制旅程", "content": "四步之间，是与你共度的匠心时光。每一次相见，都为更接近那个独属于你的自己。", "images": ["/static/uploads/m_b90f732186ca4e2b8d08081f600efac6.jpg"], "sort_order": 4},
    ],
    "contact": [
        {"section_key": "info", "title": "联系我们", "content": "欢迎预约到访工坊。\n营业时间：周二至周日 10:00-19:00（周一闭馆）",
         "images": ["/static/uploads/m_58a989492bc94485a57a7a4f9f17bdfc.jpg",
                    "/static/uploads/m_28462ba4f11a4c12a5923aa04d9f7c33.jpg",
                    "/static/uploads/m_71aa3afa3d8f4024be31d8410ce174fa.jpg"], "sort_order": 0},
        {"section_key": "hero", "title": "联系我们", "content": "高定服务依赖线下体验。欢迎预约到访工坊，与我们聊聊你的礼服。", "images": ["/static/uploads/m_65669c5fb9454323b916892d00622a50.jpg"], "sort_order": 1},
    ],
}

# 默认系列（灵感集）数据：用于前台「按系列筛选作品」与后台作品管理。
# 字段与《云栖高定_数据库设计文档》series 表对应：name/slug/scene/description/sort_order/status。
# 以 slug 作为幂等键：ensure_initial_data 每次启动都会执行，已存在的 slug 不重复插入。
DEFAULT_SERIES: list[dict] = [
    {
        "name": "婚礼礼服",
        "slug": "wedding",
        "scene": "婚礼",
        "description": "为人生重要时刻定制的主婚纱与婚裙，一人一版、全手工刺绣与珠绣。",
        "sort_order": 0,
    },
    {
        "name": "红毯礼服",
        "slug": "red-carpet",
        "scene": "红毯",
        "description": "为颁奖、品牌活动与公开亮相打造的吸睛礼服，廓形与材质皆显气场。",
        "sort_order": 1,
    },
    {
        "name": "晚宴礼服",
        "slug": "banquet",
        "scene": "晚宴",
        "description": "为私人晚宴与高端社交场合定制的优雅礼服，细节之处见匠心。",
        "sort_order": 2,
    },
    {
        "name": "典礼礼服",
        "slug": "ceremony",
        "scene": "典礼",
        "description": "为毕业典礼、授勋与正式仪式定制的庄重礼服，东方气韵与现代剪裁并重。",
        "sort_order": 3,
    },
]


def ensure_initial_data() -> None:
    db = SessionLocal()
    try:
        # 若 departments 表为空，自动创建顶级部门「总公司」
        root = db.query(Department).filter_by(parent_id=0).order_by(Department.id).first()
        if not root:
            root = Department(name="总公司", parent_id=0, leader="", phone="", email="", sort_order=0, status=True)
            db.add(root)
            db.flush()

        # 若 users 表为空，自动创建初始管理员（admin / 来自 .env 的 ADMIN_PASSWORD），关联顶级部门
        if db.query(User).count() == 0:
            db.add(
                User(
                    username=settings.ADMIN_USERNAME,
                    password_hash=hash_password(settings.ADMIN_PASSWORD[:72]),
                    role=RoleEnum.ADMIN,
                    is_active=True,
                    department_id=root.id,
                )
            )

        # —— 初始化默认系列（灵感集）——
        # 与《数据库设计文档》series 表对应：婚礼/红毯/晚宴/典礼 四类。
        # 以 slug 做幂等判断，已存在则跳过，保证每次启动重复执行安全。
        for s in DEFAULT_SERIES:
            if not db.query(Series).filter_by(slug=s["slug"]).first():
                db.add(Series(
                    name=s["name"],
                    slug=s["slug"],
                    scene=s["scene"],
                    description=s["description"],
                    sort_order=s["sort_order"],
                    status="online",
                ))

        for k, v in DEFAULT_SETTINGS.items():
            if not db.query(SiteSetting).filter_by(key=k).first():
                db.add(SiteSetting(key=k, value=v))

        for page_key, blocks in DEFAULT_CONTENT.items():
            for b in blocks:
                if not db.query(ContentBlock).filter_by(page_key=page_key, section_key=b["section_key"]).first():
                    db.add(ContentBlock(page_key=page_key, **b))

        # —— 回填存量作品的系列归属 ——
        # 现有演示数据中的 12 件作品 series_id 为 NULL（未关联系列），
        # 此处按其 scene 字段匹配到对应系列并回填，使前台「按系列筛选」可见。
        # 仅处理满足条件（series_id 为空 且 scene 能匹配到系列）的作品，其余保持不变。
        series_by_scene = {s.scene: s for s in db.query(Series).all()}  # autoflush 已让新插系列获得 id
        for w in db.query(Work).filter(Work.series_id.is_(None)).all():
            target = series_by_scene.get(w.scene)
            if target:
                w.series_id = target.id  # 将作品关联到同场景的系列
        db.commit()
    finally:
        db.close()


# 允许通过 `python -m app.seed` 手动执行初始化（例如修复缺失的演示数据）。
if __name__ == "__main__":
    ensure_initial_data()
    print("初始化数据已确保存在（幂等执行完成）。")
