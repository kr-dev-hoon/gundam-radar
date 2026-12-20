"""1004건담 (1004gundam.co.kr, 2026년 12월 개편된 사이트 기준).

/products?tab=restock(재입고) · new(신상품) · reserve(예약) 목록과 /notice 공지를 본다.
카드: <div class="goods-card"> ... <a class="name"> ... <p class="price"> ... <span class="bd bd-in">재입고</span>
"""
import re

from ..http import fetch, price, squash, text
from .common import note_of, status_from_note

BASE = "https://www.1004gundam.co.kr"
TAB_LABEL = {"restock": "재입고", "new": "신상품", "reserve": "예약", "best": "인기"}


def _products(html, tab):
    h = squash(html)
    out = []
    for card in re.split(r'<div class="goods-card', h)[1:]:
        m = re.search(r'<a class="name" href="/goods/(\d+)">(.*?)</a>', card)
        if not m:
            continue
        gid, name = m.group(1), text(m.group(2))
        p = re.search(r'<p class="price">(.*?)</p>', card)
        prices = re.findall(r"(\d[\d,]*)\s*원", text(p.group(1))) if p else []
        badges = [text(b) for b in re.findall(r'<span class="bd [^"]*">(.*?)</span>', card)]
        img = re.search(r'<img src="([^"]+)"', card)
        note = note_of(name)
        soldout = any("품절" in b and "임박" not in b for b in badges) or 'class="soldout' in card
        if soldout:
            st = "soldout"
        elif name.startswith("[예약]") or tab == "reserve":
            st = "reserve"
        else:
            st = status_from_note(note)
        out.append({"site": "gundam1004", "kind": "product", "id": gid, "name": name,
                    "price": price(prices[-1]) if prices else None, "status": st, "note": note,
                    "tags": [b for b in badges if b not in ("무료배송", "MD추천")],
                    "url": f"{BASE}/goods/{gid}", "image": img.group(1) if img else None,
                    "group": TAB_LABEL.get(tab, tab)})
    return out


def _notices():
    h = squash(fetch(f"{BASE}/notice?gubun=1"))
    out = []
    # <li id="n1796273674"><details><summary><span class="tag">[입고안내]</span><span class="sj">제목</span><span class="dt">2026.12.03</span>
    for nid, summ in re.findall(r'<li id="n(\d+)"><details> <summary>(.*?)</summary>', h):
        tag = re.search(r'<span class="tag">(.*?)</span>', summ)
        sj = re.search(r'<span class="sj">(.*?)</span>', summ)
        dt = re.search(r'<span class="dt">(.*?)</span>', summ)
        tag = text(tag.group(1)).strip("[]") if tag else "공지"
        out.append({"site": "gundam1004", "kind": "notice", "id": nid,
                    "name": f"[{tag}] {text(sj.group(1))}" if sj else tag,
                    "url": f"{BASE}/notice/{nid}",
                    "date": text(dt.group(1)).replace(".", "-") if dt else None, "group": tag})
    return out


def collect(cfg):
    items = []
    for tab in cfg.get("tabs", ["restock", "new"]):
        for page in range(1, cfg.get("pages", 1) + 1):
            got = _products(fetch(f"{BASE}/products?tab={tab}&page={page}"), tab)
            items += got
            if not got:
                break
    items += _notices()
    return items
