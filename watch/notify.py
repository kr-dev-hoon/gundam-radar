"""텔레그램 알림. TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID 환경변수가 없으면 건너뛴다."""
import html
import json
import os
import urllib.request

LABEL = {"new": "🆕 신상품", "restock": "🔁 재입고", "arrived": "📦 입고완료",
         "notice": "📢 공지", "price_down": "💸 가격인하", "price_up": "가격인상",
         "soldout": "품절"}


def wanted(e, cfg):
    n = cfg.get("notify", {})
    if e["event"] not in n.get("events", []):
        return False
    name = (e.get("name") or "").lower()
    if any(x.lower() in name for x in n.get("exclude_keywords", [])):
        return False
    kws = n.get("keywords") or []
    return not kws or any(x.lower() in name for x in kws)


def _line(e, labels):
    p = f" · {e['price']:,}원" if e.get("price") else ""
    if e["event"] == "price_down" and e.get("prev_price"):
        p = f" · {e['prev_price']:,} → {e['price']:,}원"
    site = labels.get(e["site"], e["site"])
    name = html.escape(e.get("name") or "")
    link = f'<a href="{html.escape(e["url"])}">{name}</a>' if e.get("url") else name
    return f"{LABEL.get(e['event'], e['event'])} [{html.escape(site)}] {link}{p}"


def send(events, cfg, labels):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    picked = [e for e in events if wanted(e, cfg)]
    if not picked:
        return 0
    if not (token and chat):
        print(f"[notify] 텔레그램 미설정 — 알림 대상 {len(picked)}건 (전송 생략)")
        return 0
    lines = [_line(e, labels) for e in picked]
    chunks, cur = [], ""
    for ln in lines:  # 텔레그램 메시지 4096자 제한
        if len(cur) + len(ln) + 1 > 3800:
            chunks.append(cur)
            cur = ""
        cur += ln + "\n"
    if cur:
        chunks.append(cur)
    for c in chunks:
        body = json.dumps({"chat_id": chat, "text": c, "parse_mode": "HTML",
                           "disable_web_page_preview": True}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=20).read()
        except Exception as ex:  # noqa: BLE001
            print(f"[notify] 전송 실패: {ex}")
    return len(picked)
