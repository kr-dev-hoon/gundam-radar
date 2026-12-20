"""작은 HTTP 헬퍼 (표준 라이브러리만 사용)."""
import re
import time
import urllib.parse
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")

_delay = 1.5
_last = 0.0


def set_delay(sec: float):
    global _delay
    _delay = sec


def fetch(url, data=None, headers=None, encoding=None, retries=2, timeout=25):
    """GET(또는 data가 있으면 POST) 후 문자열 반환. 사이트 간 요청 간격을 지킨다."""
    global _last
    h = {"User-Agent": UA, "Accept-Language": "ko-KR,ko;q=0.9"}
    if headers:
        h.update(headers)
    body = urllib.parse.urlencode(data).encode() if isinstance(data, (dict, list)) else data
    err = None
    for attempt in range(retries + 1):
        wait = _delay - (time.time() - _last)
        if wait > 0:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, data=body, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                enc = encoding or r.headers.get_content_charset() or "utf-8"
            _last = time.time()
            return raw.decode(enc, errors="replace")
        except Exception as e:  # noqa: BLE001
            _last = time.time()
            err = e
            time.sleep(2 * (attempt + 1))
    raise err


def squash(html: str) -> str:
    """script/style/주석 제거 후 공백 정리."""
    html = re.sub(r"<(script|style|svg)[^>]*>.*?</\1>", "", html, flags=re.S | re.I)
    html = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    return re.sub(r"\s+", " ", html)


def text(fragment: str) -> str:
    import html as _h
    return _h.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).strip().replace("  ", " ")


def price(s: str):
    m = re.search(r"(\d[\d,]*)", s or "")
    return int(m.group(1).replace(",", "")) if m else None
