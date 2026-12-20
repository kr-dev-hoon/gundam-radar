"""반다이남코코리아몰 (bnkrmall.co.kr).

브랜드 목록 화면은 상품을 brand_goods_ajax.do(POST)로 불러온다. 같은 요청을 그대로 보낸다.
soldout=''(품절 포함), endGoods=''(예약종료 포함)로 받아야 품절→재입고 전환을 감지할 수 있다.
프리미엄 반다이 상품은 목록 페이지(GET) HTML에 바로 들어 있다.
"""
import math
import re
import urllib.parse

from ..http import fetch, price, squash, text

BASE = "https://www.bnkrmall.co.kr"
PER_PAGE = 40


def _abs_img(u):
    u = (u or "").split("?")[0]
    return "https:" + u if u.startswith("//") else u


def _status(card):
    dim = re.search(r'class="[^"]*dim-text[^"]*">([^<]*)<', card)
    dim = dim.group(1).strip() if dim else ""
    label = re.search(r'<p class="[^"]*label[^"]*">([^<]*)</p>', card)
    label = label.group(1).strip() if label else ""
    if "품절" in dim:
        return "soldout", [x for x in (dim, label) if x]
    if "종료" in dim:
        return "ended", [x for x in (dim, label) if x]
    if dim and "예정" in dim:
        return "reserve", [dim]
    if "예약" in label:
        return "reserve", [label]
    return "available", [x for x in (dim, label) if x]


def _parse_ajax(html, group):
    h = squash(html)
    out = []
    for card in re.split(r"<li data-childno", h)[1:]:
        m = re.search(r'detail\.do\?gno=(\d+)', card)
        if not m:
            continue
        gno = m.group(1)
        name = text((re.search(r"<h5[^>]*>(.*?)</h5>", card) or [None, ""])[1])
        p = re.search(r'class="num[^"]*">([^<]*)<', card)
        img = re.search(r"background-image:url\('([^']+)'", card)
        st, tags = _status(card)
        out.append({"site": "bnkrmall", "kind": "product", "id": gno, "name": name,
                    "price": price(p.group(1)) if p else None, "status": st, "tags": tags,
                    "url": f"{BASE}/goods/detail.do?gno={gno}",
                    "image": _abs_img(img.group(1)) if img else None, "group": group})
    total = re.search(r'id="gCnt" value="(\d+)"', h)
    return out, int(total.group(1)) if total else len(out)


def _parse_premium(html, group):
    h = squash(html)
    out = []
    for gno, cls, body in re.findall(r'<a href="\.\./goods/detail\.do\?gno=(\d+)" class="(item[^"]*)"(.*?)</a>', h):
        name = text((re.search(r'<p class="name">(.*?)</p>', body) or [None, ""])[1])
        p = re.search(r'class="num">([^<]*)<', body)
        img = re.search(r"background-image:url\('([^']+)'", body)
        info = text((re.search(r'<p class="text">(.*?)</p>', body) or [None, ""])[1])
        st = "soldout" if ("soldOut" in cls or "품절" in info) else ("ended" if "종료" in info else "available")
        dl = re.search(r'roboto">([\d.]+)</span>\s*까지', body)
        out.append({"site": "bnkrmall", "kind": "product", "id": gno, "name": name,
                    "price": price(p.group(1)) if p else None, "status": st,
                    "tags": ["프리미엄반다이"] + ([info] if info else []),
                    "note": f"{dl.group(1)}까지" if dl else None,
                    "url": f"{BASE}/goods/detail.do?gno={gno}",
                    "image": _abs_img(img.group(1)) if img else None, "group": f"{group} P-반다이"})
    return out


def collect(cfg):
    items = []
    for b in cfg.get("brands", []):
        q = {"brandIdx": b["idx"], "brandName": b["name"], "soldout": "", "endGoods": ""}
        page_html = fetch(f"{BASE}/goods/brand_goods.do?" + urllib.parse.urlencode(q))
        items += _parse_premium(page_html, b["name"])
        page, pages = 1, 1
        while page <= pages and page <= cfg.get("max_pages_per_brand", 10):
            form = {"cate": "", "pview": "", "psort": "", "brandIdx": b["idx"], "brandName": b["name"],
                    "seriesIdx": "", "seriesName": "", "reserved": "", "searchType": "allTotal",
                    "pageNum": str(page), "sale": "", "soldout": "", "drawCnt": "0",
                    "realdrawCnt": "0", "endGoods": "", "soon": "", "sword": ""}
            html = fetch(f"{BASE}/goods/brand_goods_ajax.do", data=form,
                         headers={"X-Requested-With": "XMLHttpRequest",
                                  "Referer": f"{BASE}/goods/brand_goods.do"})
            got, total = _parse_ajax(html, b["name"])
            items += got
            pages = math.ceil(total / PER_PAGE) if total else 1
            if not got:
                break
            page += 1
    return items
