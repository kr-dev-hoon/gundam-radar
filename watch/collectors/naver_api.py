"""네이버 쇼핑 검색 API (공식) — 반다이 네이버 브랜드스토어 신상품용.

brand.naver.com은 robots.txt로 일반 봇을 막고 있어서 직접 수집하지 않고 공식 API를 쓴다.
환경변수 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 필요 (developers.naver.com, '검색' API).
키가 없으면 이 수집기는 건너뛴다(오류 아님). API는 재고 정보를 주지 않으므로 신상품·가격만 감지한다.
"""
import json
import os
import urllib.parse

from ..http import fetch, text


class Skip(Exception):
    pass


def collect(cfg):
    cid, sec = os.environ.get("NAVER_CLIENT_ID"), os.environ.get("NAVER_CLIENT_SECRET")
    if not (cid and sec):
        raise Skip("NAVER_CLIENT_ID / NAVER_CLIENT_SECRET 미설정 — 건너뜀")
    mall = cfg.get("mall_name", "반다이남코코리아몰")
    items = []
    for q in cfg.get("queries", []):
        url = "https://openapi.naver.com/v1/search/shop.json?" + urllib.parse.urlencode(
            {"query": q, "display": 100, "sort": "date"})
        data = json.loads(fetch(url, headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": sec}))
        for it in data.get("items", []):
            if mall not in (it.get("mallName") or ""):
                continue
            items.append({"site": "naver", "kind": "product", "id": str(it["productId"]),
                          "name": text(it.get("title")), "price": int(it["lprice"]) if it.get("lprice") else None,
                          "status": "available", "url": it.get("link"), "image": it.get("image"),
                          "group": q})
    return items
