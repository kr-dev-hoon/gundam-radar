"""하비팩토리 (hobbyfactory.kr, 메이크샵).

- 등급별 목록(신상품순 sort=order)으로 신상품과 가격 변동을 잡는다.
- 재입고 정보는 '입고공지' 게시판(sunwootnd2_board8)이 가장 정확하다.
목록에는 품절 표시가 텍스트로 나오지 않아 상품 status는 available/unknown만 쓴다.
"""
import re

from ..http import fetch, price, squash, text
from .common import note_of, status_from_note

BASE = "https://www.hobbyfactory.kr"


def _products(html, group):
    h = squash(html)
    out = []
    for block in re.findall(r'<ul class="item">(.*?)</ul>', h):
        m = re.search(r'branduid=(\d+)', block)
        if not m:
            continue
        uid = m.group(1)
        links = re.findall(r'<a href="[^"]*branduid=\d+[^"]*">(.*?)</a>', block)
        name = next((text(x) for x in links if text(x)), "")
        p = re.search(r'<li class="prd-price">(.*?)</li>', block)
        img = re.search(r'<img class="MS_prod_img_l" src="([^"]+)"', block)
        soldout = "품절" in block or "soldout" in block.lower()
        note = note_of(name)
        out.append({"site": "hobbyfactory", "kind": "product", "id": uid, "name": name,
                    "price": price(text(p.group(1))) if p else None,
                    "status": "soldout" if soldout else status_from_note(note),
                    "note": note, "url": f"{BASE}/shop/shopdetail.html?branduid={uid}",
                    "image": (BASE + img.group(1).split("?")[0]) if img and img.group(1).startswith("/") else (img.group(1) if img else None),
                    "group": group})
    return out


def _notices(board):
    h = squash(fetch(f"{BASE}/board/board.html?code={board}"))
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", h):
        m = re.search(r'<a href="(board\.html\?code=[^"]*num1=(\d+)[^"]*)">(.*?)</a>', row)
        if not m:
            continue
        d = re.search(r"(\d{4}/\d{2}/\d{2})", row)
        out.append({"site": "hobbyfactory", "kind": "notice", "id": m.group(2),
                    "name": text(m.group(3)), "url": f"{BASE}/board/{m.group(1).replace('&amp;', '&')}",
                    "date": d.group(1).replace("/", "-") if d else None, "group": "입고공지"})
    return out


def collect(cfg):
    items = []
    for c in cfg.get("categories", []):
        for page in range(1, cfg.get("pages", 1) + 1):
            url = (f"{BASE}/shop/shopbrand.html?type=N&xcode={c['xcode']}&mcode={c['mcode']}"
                   f"&sort=order&page={page}")
            items += _products(fetch(url), c["name"])
    if cfg.get("notice_board"):
        items += _notices(cfg["notice_board"])
    return items
