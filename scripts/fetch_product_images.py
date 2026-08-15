"""商品主图补全：从虎窝淘镜像站按标题抓取真实主图 URL → products.image_url（幂等）

背景：订单 CSV 里的「商品主图链接」（img.alicdn.com/imgextra/i<id>_<hash>.jpg）是失效的
简化格式，淘宝 CDN 现统一返回 404 + 1x1 占位 GIF，导致商品卡片显示白点。淘宝/天猫详情页
与搜索均有登录墙与反爬（windvane/fourier 风控、URL 双编码），无法直连取图。

方案：第三方镜像站 tao.hooos.com（虎窝淘）无需登录，用商品标题搜索 → 标题精确匹配卡片
→ 详情页含真实 alicdn 主图直链（img.alicdn.com/bao/uploaded/...，可免登录下载）。

⚠️ 局限：镜像站页面不含原始淘宝商品 ID，匹配依赖标题一致性；标题完全一致时可信度高，
但跑完请人工抽查一次。

用法：.venv/Scripts/python -m scripts.fetch_product_images [--dry-run]
"""

import asyncio
import argparse
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ProductORM

# 虎窝淘镜像站
HOOOS_BASE = "https://tao.hooos.com"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/151.0 Safari/537.36",
    "Referer": f"{HOOOS_BASE}/",
}

# 完整标题在虎窝淘可能搜不到（关键词过长），为特定商品提供短关键词回退
SHORT_KW = {
    "829752288160": ["小熊迷你洗衣机"],
    "953780186914": ["小熊 电动压水器"],
}

_SSL_CTX = ssl.create_default_context()
_SSL_CTX.check_hostname = False
_SSL_CTX.verify_mode = ssl.CERT_NONE


def http_get(url: str, timeout: int = 20) -> tuple[int, bytes]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return -1, str(e)[:150].encode()


def search_cards(html: str) -> list[dict]:
    """从虎窝淘搜索页提取商品卡片（href / 标题 / 主图）"""
    cards = []
    for h, inner in re.findall(r'<a[^>]+href="(/goods_[^"]+\.html)"[^>]*>(.*?)</a>', html, flags=re.S):
        txt = re.sub(r"<[^>]+>", " ", inner)
        txt = re.sub(r"\s+", " ", txt).strip()
        img = re.search(r'<img[^>]+src="([^"]+)"', inner)
        cards.append({
            "href": HOOOS_BASE + h,
            "img": (img.group(1).rstrip("_") if img else None),
            "txt": txt,
        })
    return cards


def match_card(cards: list[dict], title: str, fuzzy_key: str | None = None) -> dict | None:
    """标题精确匹配优先；无精确时按 fuzzy_key 子串兜底"""
    base = re.sub(r"^【[^】]*】", "", title)
    exact = fuzzy = None
    for c in cards:
        if base and base[:16] in c["txt"] and not exact:
            exact = c
        if fuzzy_key and fuzzy_key in c["txt"] and not fuzzy:
            fuzzy = c
    return exact or fuzzy


def detail_main_img(html: str) -> str | None:
    """详情页提取第一张主图直链（img.alicdn.com/bao/uploaded/... 或 /iN/... 含 O1CN）"""
    imgs = re.findall(r'https?://[^"\'\s<>]+alicdn[^"\'\s<>]*', html)
    for u in imgs:
        if "O1CN" in u and ("uploaded" in u or re.search(r"/i[1-9]/", u)):
            return u.rstrip("_")
    return None


async def fetch_for_product(session, pid: str, title: str) -> dict:
    """为单个商品抓取主图 URL，返回 {ok, url, note}"""
    base_title = re.sub(r"^【[^】]*】", "", title).strip()
    terms = [t for t in [base_title, *SHORT_KW.get(pid, [])] if t]
    for term in terms:
        st, body = http_get(f"{HOOOS_BASE}/search?w=" + urllib.parse.quote(term))
        if st != 200:
            continue
        cards = search_cards(body.decode("utf-8", "ignore"))
        card = match_card(cards, base_title, None if term == base_title else term)
        if not card:
            continue
        # 进详情页拿主图直链（优先），失败用卡片图
        img = card.get("img")
        if card.get("href"):
            st2, body2 = http_get(card["href"])
            if st2 == 200:
                img = detail_main_img(body2.decode("utf-8", "ignore")) or img
        if img:
            return {"ok": True, "url": img, "note": f"matched: {card['txt'][:40]}"}
    return {"ok": False, "url": None, "note": "no match"}


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="只打印匹配结果，不写库")
    parser.add_argument("--pid", type=str, help="只处理指定商品 ID")
    args = parser.parse_args()

    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(ProductORM)
        if args.pid:
            stmt = stmt.where(ProductORM.product_id == args.pid)
        products = (await session.execute(stmt.order_by(ProductORM.id))).scalars().all()
        print(f"[fetch_product_images] 待处理商品 {len(products)} 个"
              f"{'（dry-run 不写库）' if args.dry_run else ''}")

        updated = []
        for p in products:
            if not p.product_title:
                print(f"  {p.product_id}: 无标题，跳过")
                continue
            res = await fetch_for_product(session, p.product_id, p.product_title)
            if res["ok"]:
                if not args.dry_run:
                    p.image_url = res["url"]
                updated.append(p.product_id)
                print(f"  OK  {p.product_id}: {res['url']}")
                print(f"      ({res['note']})")
            else:
                print(f"  ERR {p.product_id}: {res['note']}")
        if not args.dry_run:
            await session.commit()
        print(f"[fetch_product_images] 更新 {len(updated)}/{len(products)} 个商品主图")
    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
