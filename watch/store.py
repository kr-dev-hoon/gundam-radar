"""상태 비교(변화 감지)와 파일 저장."""
import gzip
import json
import os
import tarfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

KST = timezone(timedelta(hours=9))
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
STATE = DATA / "state.json"

AVAILABLE = "available"
UNAVAILABLE = {"soldout", "ended"}


def now():
    return datetime.now(KST)


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"items": {}, "sites": {}}


def save_state(state):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(tmp, STATE)


def key(it):
    return f"{it['site']}:{it['kind']}:{it['id']}"


def _event(etype, it, ts, **extra):
    e = {"t": ts, "event": etype, "site": it["site"], "kind": it["kind"], "id": it["id"],
         "name": it.get("name"), "price": it.get("price"), "status": it.get("status"),
         "note": it.get("note"), "group": it.get("group"), "url": it.get("url"),
         "image": it.get("image")}
    if it.get("date"):
        e["date"] = it["date"]
    e.update(extra)
    return {k: v for k, v in e.items() if v not in (None, "", [])}


def diff(state, site, items, ts):
    """수집 결과를 이전 상태와 비교해 이벤트 목록을 돌려주고 state를 갱신한다.

    사이트를 처음 수집할 때(기준선)는 이벤트를 만들지 않는다. 그렇지 않으면 첫 실행에서
    수백 건이 한꺼번에 '신상품'으로 쏟아진다.
    """
    db = state["items"]
    baseline = not state["sites"].get(site, {}).get("seeded")
    events = []
    seen = set()
    for it in items:
        k = key(it)
        if k in seen:
            continue
        seen.add(k)
        prev = db.get(k)
        tags = sorted(set(it.get("tags") or []))
        if prev is None:
            if not baseline:
                events.append(_event("notice" if it["kind"] == "notice" else "new", it, ts))
            db[k] = {"site": site, "kind": it["kind"], "name": it.get("name"),
                     "price": it.get("price"), "status": it.get("status"), "note": it.get("note"),
                     "tags": tags, "url": it.get("url"), "image": it.get("image"),
                     "group": it.get("group"), "date": it.get("date"), "first": ts, "last": ts}
            continue

        if it["kind"] == "product":
            ps, ns = prev.get("status"), it.get("status")
            restocked = False
            if ps in UNAVAILABLE and ns == AVAILABLE:
                events.append(_event("restock", it, ts, prev_status=ps))
                restocked = True
            elif ps in (AVAILABLE, "reserve") and ns in UNAVAILABLE:
                events.append(_event("soldout", it, ts, prev_status=ps))
            if not restocked and "재입고" in tags and "재입고" not in (prev.get("tags") or []):
                events.append(_event("restock", it, ts))
            pp, np_ = prev.get("price"), it.get("price")
            if pp and np_ and pp != np_:
                events.append(_event("price_down" if np_ < pp else "price_up", it, ts, prev_price=pp))
            pn, nn = prev.get("note") or "", it.get("note") or ""
            if nn != pn and "입고완료" in nn and "입고완료" not in pn:
                events.append(_event("arrived", it, ts, prev_note=pn))

        prev.update({"name": it.get("name"), "price": it.get("price"), "status": it.get("status"),
                     "note": it.get("note"), "tags": tags, "url": it.get("url"),
                     "image": it.get("image") or prev.get("image"),
                     "group": it.get("group") or prev.get("group"),
                     "date": it.get("date") or prev.get("date"), "last": ts})
    return events, baseline


def append_events(events, when):
    if not events:
        return
    d = DATA / "events" / when.strftime("%Y-%m")
    d.mkdir(parents=True, exist_ok=True)
    with open(d / f"{when:%Y-%m-%d}.jsonl", "a", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def load_events(days, when):
    out = []
    for i in range(days, -1, -1):
        day = when - timedelta(days=i)
        p = DATA / "events" / day.strftime("%Y-%m") / f"{day:%Y-%m-%d}.jsonl"
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    out.append(json.loads(line))
    return out


def write_snapshot(state, when):
    """하루 1개 스냅샷(그날 마지막 실행 기준으로 덮어씀, gzip)."""
    d = DATA / "snapshots" / when.strftime("%Y-%m")
    d.mkdir(parents=True, exist_ok=True)
    with gzip.open(d / f"{when:%Y-%m-%d}.json.gz", "wt", encoding="utf-8") as f:
        json.dump({"t": when.isoformat(timespec="minutes"), "items": state["items"]},
                  f, ensure_ascii=False, separators=(",", ":"))


def prune_snapshots(keep_days, when):
    """keep_days보다 오래된 스냅샷은 월 단위 tar.gz로 묶고 원본은 지운다."""
    cutoff = (when - timedelta(days=keep_days)).strftime("%Y-%m-%d")
    snap = DATA / "snapshots"
    if not snap.exists():
        return
    old = sorted(p for p in snap.glob("*/*.json.gz") if p.name[:10] < cutoff)
    by_month = {}
    for p in old:
        by_month.setdefault(p.parent.name, []).append(p)
    arch = DATA / "archive"
    for month, files in by_month.items():
        arch.mkdir(parents=True, exist_ok=True)
        target = arch / f"snapshots-{month}.tar.gz"
        existing = []
        if target.exists():  # 이미 있으면 기존 내용 + 새 파일로 다시 묶는다
            with tarfile.open(target, "r:gz") as t:
                existing = [(m, t.extractfile(m).read()) for m in t.getmembers() if m.isfile()]
        import io
        with tarfile.open(target, "w:gz") as t:
            names = set()
            for m, data in existing:
                names.add(m.name)
                t.addfile(m, io.BytesIO(data))
            for p in files:
                if p.name not in names:
                    t.add(p, arcname=p.name)
        for p in files:
            p.unlink()
        try:
            files[0].parent.rmdir()
        except OSError:
            pass
