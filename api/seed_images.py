#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
seed_images.py — 从 Unsplash / Pexels 下载礼服图片并写入数据库。

功能：
  1. 下载 6 张礼服图片（婚礼 / 红毯 / 晚宴 / 典礼 各 ≥1 张）到 api/static/uploads/
  2. 为 work 表补充 images 字段（优先按 scene 匹配；若 work 为空则创建示例作品）
  3. 为 content_block 的 home/hero 与 story/intro 区块补充 images 字段
  4. Unsplash 不可用时自动降级到 Pexels；两者都不可用时提示手动补充并生成清单

图片来源优先级（自动选择，全部免费可商用）：
  ① 环境变量 UNSPLASH_ACCESS_KEY 存在 → Unsplash 官方 API（按关键词搜索真实礼服图，最精准）
  ② 环境变量 PEXELS_API_KEY   存在 → Pexels 官方 API
  ③ 以上未配置或失败 → Unsplash 直链（/photos/<id>/download?force=true 重定向到官方 CDN，无需 key）
  ④ 仍失败（如完全无外网）→ LoremFlickr 按关键词返回 Flickr CC 图（请上线前核实授权并替换）
  若全部失败 → 生成 seed_images_manifest.txt 并提示你手动补充

所有图片均按 w=1200&h=1600&fit=crop 请求，确保分辨率 ≥ 1200×1600，风格偏暖调/柔和。

运行：
  cd tp-couture/api
  python seed_images.py
  # 或（项目虚拟环境）：
  .\\.venv\\Scripts\\python.exe seed_images.py

可选（拿到更精准的图）：
  UNIX:  UNSPLASH_ACCESS_KEY=xxxx PEXELS_API_KEY=yyyy python seed_images.py
  WIN :  set UNSPLASH_ACCESS_KEY=xxxx && set PEXELS_API_KEY=yyyy && python seed_images.py
"""
from __future__ import annotations

import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_DIR = Path(__file__).resolve().parent
# 让脚本能以 `python seed_images.py`（cwd=api）直接运行，并能 import app.*
sys.path.insert(0, str(API_DIR))

from app.database import SessionLocal, engine, Base  # noqa: E402
from app.models import Work, ContentBlock            # noqa: E402

UPLOAD_DIR = API_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

UNSPLASH_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "").strip()
PEXELS_KEY = os.getenv("PEXELS_API_KEY", "").strip()

IMG_MIN_W, IMG_MIN_H = 1200, 1600
UA = {"User-Agent": "TP-Couture-Seed/1.0 (+https://tp-couture.local)"}

# 6 个抓取样槽：scene 决定分配给哪类作品；candidates 为内置 Unsplash CDN 兜底直链。
# 下面这些 photo id 均来自 Unsplash 官方图库，免费可商用（Unsplash License）。
SLOTS = [
    {"scene": "婚礼", "query": "wedding gown elegant",
     "slugs": ["zGtGfqQqe6U", "S-T0FPEnGZM", "JeEemtLSdjU",
               "Yy1tmz_G3uQ", "BruuboWUC_U", "30UOqDM5QW0", "pWH8t2RyV-c"]},
    {"scene": "红毯", "query": "red carpet gown sparkly",
     "slugs": ["FZzOdzYCY-E", "iHHzjXiQapY", "4L8NjYdiK6Q",
               "hzpAlx3TqyI", "4JlorFFTl8U"]},
    {"scene": "晚宴", "query": "evening gown luxury",
     "slugs": ["IeHLttCrsXE", "jWqBLbcmT34", "9oGzGCZCwMQ",
               "cqgSaFgMSqg", "p54iAMVAu3w", "-NyPn9up_7o", "QN507MdnxRQ", "77iyep3uIjg"]},
    {"scene": "典礼", "query": "ceremony dress white",
     "slugs": ["kzY3mKp91gI", "mGWsO8-yFMI", "bchR_kKwLdQ",
               "UMXRTyxkfRQ", "B_P6nONZk58"]},
    {"scene": "婚礼", "query": "wedding dress bride",
     "slugs": ["30UOqDM5QW0", "pWH8t2RyV-c", "UMXRTyxkfRQ"]},
    {"scene": "晚宴", "query": "elegant gown woman",
     "slugs": ["-NyPn9up_7o", "QN507MdnxRQ", "77iyep3uIjg"]},
]


# --------------------------------------------------------------------------- #
# 网络与校验
# --------------------------------------------------------------------------- #
def _http_get(url: str, headers: dict | None = None, timeout: int = 25, retries: int = 2) -> bytes | None:
    """返回响应字节；失败返回 None（含重试以应对瞬时网络抖动）。"""
    hdr = {**UA, **(headers or {})}
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    return None
                ctype = resp.headers.get("Content-Type", "")
                if "image" not in ctype:
                    return None
                return resp.read()
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
            continue
    return None


def _is_valid_image(data: bytes) -> bool:
    if len(data) < 12:
        return False
    # JPEG: ff d8 ff ; PNG: 89 50 4e 47
    if data[:3] == b"\xff\xd8\xff" or data[:4] == b"\x89PNG":
        return True
    return False


def _meets_resolution(data: bytes) -> bool:
    """若本机装有 Pillow 则校验尺寸；否则信任请求参数（已 crop 到 1200×1600）。"""
    try:
        from PIL import Image  # type: ignore
    except Exception:
        return True  # 无 Pillow：跳过校验（请求已限定尺寸）
    try:
        with Image.open(io.BytesIO(data)) as im:
            w, h = im.size
        return w >= IMG_MIN_W and h >= IMG_MIN_H
    except Exception:
        return False


def _crop(url: str, w: int = IMG_MIN_W, h: int = IMG_MIN_H) -> str:
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}w={w}&h={h}&fit=crop&q=80&fm=jpg"


# 每个图片源都返回 (bytes, src_url) 或 None

def _unsplash_api(query: str):
    if not UNSPLASH_KEY:
        return None
    url = ("https://api.unsplash.com/search/photos?query="
           + urllib.parse.quote(query) + "&per_page=1&orientation=portrait")
    data = _http_get(url, {"Authorization": f"Client-ID {UNSPLASH_KEY}"})
    if not data:
        return None
    try:
        raw = json.loads(data)["results"][0]["urls"]["raw"]
        crop = _crop(raw)
        img = _http_get(crop)
        return (img, crop) if img else None
    except Exception:
        return None


def _pexels_api(query: str):
    if not PEXELS_KEY:
        return None
    url = ("https://api.pexels.com/v1/search?query="
           + urllib.parse.quote(query) + "&per_page=1&orientation=portrait")
    data = _http_get(url, {"Authorization": PEXELS_KEY})
    if not data:
        return None
    try:
        src = json.loads(data)["photos"][0]["src"]["large2x"]
        sep = "&" if "?" in src else "?"
        crop = f"{src}{sep}auto=compress&cs=tinysrgb&w={IMG_MIN_W}&h={IMG_MIN_H}&fit=crop"
        img = _http_get(crop)
        return (img, crop) if img else None
    except Exception:
        return None


def _unsplash_keyless(slugs: list[str]):
    """无需 API key：借 /photos/<slug>/download?force=true 重定向到官方 CDN。"""
    for slug in slugs:
        page = f"https://unsplash.com/photos/{slug}"
        try:
            with urllib.request.urlopen(
                urllib.request.Request(page + "/download?force=true", headers=UA),
                timeout=25,
            ) as r:
                final = r.geturl()  # 重定向到 images.unsplash.com/photo-...
        except Exception:
            continue
        crop = _crop(final)
        img = _http_get(crop)
        if img and _is_valid_image(img):
            return (img, page)
        img = _http_get(final)  # 退而求其次：原图
        if img and _is_valid_image(img):
            return (img, page)
    return None


def _loremflickr(query: str, idx: int):
    """最终兜底（无 key 且 Unsplash 不可达）：按关键词返回 Flickr CC 图。"""
    kw = query.replace(" ", ",")
    url = f"https://loremflickr.com/{IMG_MIN_W}/{IMG_MIN_H}/{kw}?lock={idx}"
    img = _http_get(url)
    return (img, url) if img and _is_valid_image(img) else None


def fetch_slot(slot: dict, idx: int):
    """按 ①Unsplash API ②Pexels API ③Unsplash 直链 ④LoremFlickr 顺序取第一张。"""
    for fn in (_unsplash_api, _pexels_api, _unsplash_keyless, _loremflickr):
        if fn is _loremflickr:
            res = fn(slot["query"], idx)
        elif fn is _unsplash_keyless:
            res = fn(slot["slugs"])
        else:
            res = fn(slot["query"])
        if res:
            return res
    return None


def try_download_and_save(slot: dict, idx: int) -> dict | None:
    res = fetch_slot(slot, idx)
    if not res:
        return None
    data, src = res
    if not _is_valid_image(data) or not _meets_resolution(data):
        return None
    fname = f"seed_work_{idx:02d}.jpg"
    (UPLOAD_DIR / fname).write_bytes(data)
    rel = f"/static/uploads/{fname}"
    print(f"  ✓ 下载成功 [{slot['scene']}] {rel}  ({len(data)//1024} KB)  源:{src[:50]}")
    return {"scene": slot["scene"], "url": rel, "src": src}


# --------------------------------------------------------------------------- #
# 数据库写入
# --------------------------------------------------------------------------- #
def upsert_block(db, page_key, section_key, images, title, content):
    blk = db.query(ContentBlock).filter_by(page_key=page_key, section_key=section_key).first()
    if blk is None:
        blk = ContentBlock(page_key=page_key, section_key=section_key,
                           title=title, content=content, sort_order=0)
        db.add(blk)
        db.flush()
    if not blk.images:
        blk.images = images


def update_database(downloaded: list[dict]) -> None:
    # 确保表存在（幂等，不会删除已有数据）
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # ---------- work 表 ----------
        works = db.query(Work).order_by(Work.id).all()
        used: set[str] = set()

        if works:
            # 优先按 scene 匹配「images 为空」的作品
            for w in works:
                if w.images:
                    continue
                for d in downloaded:
                    if d["scene"] == w.scene and d["url"] not in used:
                        w.images = [d["url"]]
                        used.add(d["url"])
                        break
            # 剩余图片分给其它「images 为空」的作品（不论 scene）
            remaining = [d["url"] for d in downloaded if d["url"] not in used]
            for w in works:
                if w.images or not remaining:
                    continue
                w.images = [remaining.pop(0)]
            db.commit()
            n = sum(1 for w in works if w.images)
            print(f"[work] 已为 {n}/{len(works)} 个作品设置 images 字段")
        else:
            # 无作品 → 创建示例作品（云岫·婚裙 / 金缕·红毯礼服 等）
            demo = [
                ("云岫·婚裙", "婚礼"), ("金缕·红毯礼服", "红毯"),
                ("夜阑·晚宴礼服", "晚宴"), ("锦瑟·典礼礼服", "典礼"),
                ("朝霞·婚纱", "婚礼"), ("流光·晚装", "晚宴"),
            ]
            urls = [d["url"] for d in downloaded]
            for i, (name, scene) in enumerate(demo):
                img = [urls[i]] if i < len(urls) else None
                db.add(Work(name=name, scene=scene, images=img,
                            status="online", sort_order=i))
            db.commit()
            print(f"[work] work 表为空，已创建 {len(demo)} 个示例作品并附图")

        # ---------- content_block 表 ----------
        hero_imgs = [d["url"] for d in downloaded[:2]]          # 前两张做首页轮播
        story_img = [downloaded[3]["url"]] if len(downloaded) > 3 else (
            [downloaded[0]["url"]] if downloaded else [])
        upsert_block(db, "home", "hero", hero_imgs, "一人一版", "织就东方气韵")
        upsert_block(db, "story", "intro", story_img, "品牌缘起", "在此填写品牌理念与缘起叙事……")
        db.commit()
        print(f"[content_block] home/hero 图片数={len(hero_imgs)}；story/intro 图片数={len(story_img)}")
    finally:
        db.close()


def write_manual_manifest(downloaded: list[dict], failed_slots: list[dict]) -> None:
    manifest = API_DIR / "seed_images_manifest.txt"
    lines = [
        "未能自动下载全部图片，请手动补充以下样槽的图片：",
        "",
        "1) 打开 Unsplash（https://unsplash.com）或 Pexels（https://pexels.com）搜索对应关键词；",
        "2) 下载一张 ≥1200×1600、暖色调/柔和的礼服图；",
        "3) 存入 api/static/uploads/ 目录，命名为 seed_work_XX.jpg；",
        "4) 在后台「内容管理」或数据库里把对应 /static/uploads/seed_work_XX.jpg 填到 work.images / content_block.images。",
        "",
        "已完成下载的样槽：",
    ]
    for d in downloaded:
        lines.append(f"  - [{d['scene']}] {d['url']}  (源: {d['src']})")
    lines.append("")
    lines.append("缺失的样槽（请手动补齐）：")
    for s in failed_slots:
        lines.append(f"  - [{s['scene']}] 关键词: {s['query']}")
    manifest.write_text("\n".join(lines), encoding="utf-8")
    print(f"\n⚠️ 已生成手动补充清单：{manifest}")


# --------------------------------------------------------------------------- #
def main() -> None:
    print("=" * 60)
    print("TP高定工坊 · 图片种子脚本")
    print("=" * 60)
    print(f"图片源："
          + ("Unsplash API" if UNSPLASH_KEY else "")
          + (" + Pexels API" if PEXELS_KEY else "")
          + (" + 内置 Unsplash CDN 兜底" if not (UNSPLASH_KEY or PEXELS_KEY) else ""))
    print(f"保存目录：{UPLOAD_DIR}\n")

    downloaded: list[dict] = []
    failed: list[dict] = []
    for i, slot in enumerate(SLOTS, start=1):
        print(f"[{i}/6] 抓取 {slot['scene']} 样槽（{slot['query']}）...")
        res = try_download_and_save(slot, i)
        if res:
            downloaded.append(res)
        else:
            failed.append(slot)
            print(f"  ✗ 该样槽下载失败（已尝试 Unsplash API / Pexels API / Unsplash 直链 / LoremFlickr）")
        time.sleep(0.4)  # 礼貌限速，降低被限流/拦截概率

    print(f"\n共成功下载 {len(downloaded)}/6 张图片。")
    if not downloaded:
        print("全部下载失败：请检查网络，或配置 UNSPLASH_ACCESS_KEY / PEXELS_API_KEY 后重试。")
        write_manual_manifest(downloaded, failed)
        return

    update_database(downloaded)

    if failed:
        write_manual_manifest(downloaded, failed)
        print("部分样槽失败，已尽量把成功图片写入数据库；缺失部分见上方清单。")
    else:
        print("\n✅ 全部完成：6 张图片已下载并写入 work / content_block 表。")


if __name__ == "__main__":
    main()
