"""실행: python -m watch [--only 사이트,...] [--no-notify]"""
import argparse
import json
import time
import traceback

from . import http, notify, store
from .collectors import COLLECTORS


def build_feed(state, cfg, when, run_info):
    labels = {k: v.get("label", k) for k, v in cfg["sites"].items()}
    events = store.load_events(cfg.get("feed_days", 14), when)
    events.sort(key=lambda e: e["t"], reverse=True)
    notices = [dict(v, id=k.split(":", 2)[2]) for k, v in state["items"].items() if v["kind"] == "notice"]
    notices.sort(key=lambda n: (n.get("date") or n.get("first") or ""), reverse=True)
    feed = {
        "generated_at": when.isoformat(timespec="minutes"),
        "labels": labels,
        "sites": state["sites"],
        "last_run": run_info,
        "events": events,
        "notices": notices[:150],
        "counts": {s: sum(1 for v in state["items"].values() if v["site"] == s and v["kind"] == "product")
                   for s in labels},
    }
    out = store.ROOT / "docs" / "data"
    out.mkdir(parents=True, exist_ok=True)
    (out / "feed.json").write_text(json.dumps(feed, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="쉼표로 구분한 사이트만 실행 (예: bnkrmall,gundam1004)")
    ap.add_argument("--no-notify", action="store_true")
    args = ap.parse_args()

    cfg = json.loads((store.ROOT / "config.json").read_text(encoding="utf-8"))
    http.set_delay(cfg.get("request_delay_sec", 1.5))
    labels = {k: v.get("label", k) for k, v in cfg["sites"].items()}
    only = set(args.only.split(",")) if args.only else None

    state = store.load_state()
    when = store.now()
    ts = when.isoformat(timespec="minutes")
    all_events, run_info = [], {"t": ts, "sites": {}}

    for name, fn in COLLECTORS.items():
        scfg = cfg["sites"].get(name, {})
        if not scfg.get("enabled", True) or (only and name not in only):
            continue
        t0 = time.time()
        try:
            items = fn(scfg)
            if not items:
                raise RuntimeError("수집 결과 0건 — 사이트 구조 변경 또는 차단 가능성")
            events, baseline = store.diff(state, name, items, ts)
            state["sites"][name] = {"ok": True, "seeded": True, "t": ts, "n": len(items),
                                    "sec": round(time.time() - t0, 1), "baseline": baseline}
            all_events += events
            msg = "기준선 저장" if baseline else f"이벤트 {len(events)}건"
            print(f"[{name}] {len(items)}건 수집, {msg} ({time.time() - t0:.0f}s)")
        except Exception as ex:  # noqa: BLE001
            prev = state["sites"].get(name, {})
            if type(ex).__name__ == "Skip":  # 설정 안 된 수집기(예: 네이버 API 키 없음)
                state["sites"][name] = {**prev, "ok": None, "t": ts, "error": str(ex)}
                run_info["sites"][name] = state["sites"][name]
                print(f"[{name}] 건너뜀: {ex}")
                continue
            state["sites"][name] = {**prev, "ok": False, "t": ts, "error": str(ex)[:300]}
            print(f"[{name}] 실패: {ex}")
            traceback.print_exc()
        run_info["sites"][name] = state["sites"][name]

    store.append_events(all_events, when)
    store.save_state(state)
    store.write_snapshot(state, when)
    store.prune_snapshots(cfg.get("snapshot_keep_days", 90), when)
    build_feed(state, cfg, when, run_info)
    if not args.no_notify:
        n = notify.send(all_events, cfg, labels)
        if n:
            print(f"[notify] {n}건 알림")
    print(f"완료: 이벤트 {len(all_events)}건")


if __name__ == "__main__":
    main()
