"""건담붐 (gundamboom.com, EUC-KR).

상품 카드: <dl title="상품명 [11월입고완료] [바코드]"> ... 아이콘 alt(신상품/품절 등), 장바구니 버튼.
장바구니 버튼이 없거나 품절 아이콘이 있으면 품절로 본다.
"""
import re

from ..http import fetch, price, squash, text
from .common import note_of, status_from_note

BASE = "https://www.gundamboom.com"


def _products(html, group):
    h = squash(html)
    out = []
    for title, body in re.findall(r'<dl class="[^"]*" title="([^"]*)">(.*?)</dl>', h):
        m = re.search(r"product_no=(\d+)", body)
        if not m:
            continue
        pno = m.group(1)
        name = text(title)
        name = re.sub(r"\s*\[\d{8,14}\]\s*$", "", name)  # 끝의 바코드 제거
        icons = re.findall(r'<dd class="icon">(.*?)</dd>', body)
        tags = re.findall(r'alt="([^"]+)"', icons[0]) if icons else []
        p = re.search(r'<p class="right"><span>([^<]*)</span>', body)
        img = re.search(r'<dt>.*?<img src="([^"]+)"', body)
        has_cart = "frmCart(" in body
        note = note_of(name)
        if "품절" in " ".join(tags) or not has_cart:
            st = "soldout"
        else:
            st = status_from_note(note)
        out.append({"site": "gundamboom", "kind": "product", "id": pno, "name": name,
                    "price": price(p.group(1)) if p else None, "status": st, "note": note,
                    "tags": [t for t in tags if t not in ("새창", "쿠폰")],
                    "url": f"{BASE}/product/detail.html?product_no={pno}",
                    "image": img.group(1) if img else None, "group": group})
    return out


def _notices():
    h = squash(fetch(f"{BASE}/cscenter/notice.php", encoding="cp949"))
    out = []
    for row in re.findall(r"<tr [^>]*>(.*?)</tr>", h):
        m = re.search(r"uid=(\d+)[^>]*>(.*?)</a>", row)
        if not m:
            continue
        d = re.search(r"(\d{4}-\d{2}-\d{2})", row)
        out.append({"site": "gundamboom", "kind": "notice", "id": m.group(1), "name": text(m.group(2)),
                    "url": f"{BASE}/cscenter/notice.php?uid={m.group(1)}",
                    "date": d.group(1) if d else None, "group": "공지"})
    return out


def collect(cfg):
    items = []
    for c in cfg.get("categories", []):
        for page in range(1, cfg.get("pages", 1) + 1):
            html = fetch(f"{BASE}/product/list.html?cate_no={c['cate_no']}&page={page}", encoding="cp949")
            got = _products(html, c["name"])
            items += got
            if not got:
                break
    items += _notices()
    return items
