"""사이트별 수집기.

각 수집기는 collect(site_cfg) -> list[dict] 를 제공하고, 항목은 아래 형식을 따른다.
  site, kind("product"|"notice"), id, name, price, status, note, tags, url, image, group, date
status: available(구매가능) / soldout(품절) / reserve(예약) / ended(판매·예약종료) / unknown
새 사이트를 추가하려면 파일을 하나 만들고 아래 COLLECTORS에 등록한다.
"""
from . import bnkrmall, gundam1004, gundamboom, hobbyfactory, naver_api

COLLECTORS = {
    "bnkrmall": bnkrmall.collect,
    "hobbyfactory": hobbyfactory.collect,
    "gundamboom": gundamboom.collect,
    "gundam1004": gundam1004.collect,
    "naver": naver_api.collect,
}
