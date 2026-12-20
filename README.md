# 건프라 입고 레이더

여러 쇼핑몰의 건프라 신상품 · 재입고 · 입고완료 · 가격인하 · 입고공지를 30분마다 모아서
한 페이지(GitHub Pages)로 보여주고 텔레그램으로 알려준다. 서버 없음, 의존성 없음(Python 표준 라이브러리만).

| 사이트 | 보는 것 | 감지 |
|---|---|---|
| 반다이남코코리아몰 | HG/RG/MG/PG/RE/EG/METAL BUILD 목록 + 프리미엄반다이 | 신상품, 품절→재입고, 예약, 가격 |
| 하비팩토리 | PG/MG/RG/HG/HGUC 신상품순 + 입고공지 게시판 | 신상품, 재입고(품절 해제), 가격, 입고공지 |
| 건담붐 | 건담 카테고리 3페이지 + 공지 | 신상품, `[n월입고완료]` 전환, 품절/재입고, 가격, 공지 |
| 1004건담 | 재입고·신상품·예약 탭 + 공지 | 신상품, 재입고 배지, 입고완료, 가격, 입고안내 |
| 네이버 반다이 스토어 | 쇼핑 검색 API (키 필요) | 신상품, 가격 |

## 구조

```
watch/
  __main__.py        실행 진입점: 수집 → 비교 → 저장 → 알림 → 대시보드 데이터 생성
  store.py           변화 감지, events/snapshots 저장, 오래된 스냅샷 압축
  notify.py          텔레그램
  collectors/*.py    사이트별 수집기 (모두 같은 형식 반환)
config.json          사이트별 설정, 알림 키워드
data/
  state.json         현재 상태(비교 기준)
  events/YYYY-MM/YYYY-MM-DD.jsonl   변화 기록 (한 줄 = 한 이벤트, 영구 보관)
  snapshots/YYYY-MM/YYYY-MM-DD.json.gz  하루 1개 전체 스냅샷 (90일 보관)
  archive/snapshots-YYYY-MM.tar.gz  90일 지난 스냅샷 묶음
docs/                GitHub Pages (index.html + data/feed.json)
```

- **첫 수집은 기준선**만 저장하고 이벤트를 만들지 않는다. 두 번째 실행부터 변화가 쌓인다.
- 어떤 사이트가 0건을 돌려주면 "실패"로 기록되고, 대시보드 *사이트 상태* 탭에 보인다(구조 변경·차단 신호).

## 로컬에서 실행

```bash
python3 -m watch --no-notify          # 전체 수집
python3 -m watch --only gundam1004    # 특정 사이트만
python3 -m http.server -d docs 8000   # http://localhost:8000 에서 대시보드 보기
```

## GitHub에 올려서 자동 실행

1. 새 저장소를 만들고 이 폴더를 push한다. (무료 GitHub Pages는 **공개 저장소** 기준. 데이터는 공개 상품 정보뿐이고 키는 Secrets에 들어감)
2. **Settings → Pages**: Source = *Deploy from a branch*, Branch = `main` / 폴더 `/docs`.
3. **Settings → Secrets and variables → Actions**에 필요한 것만 추가:
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` — 텔레그램 알림
   - `NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET` — 네이버 쇼핑 API
4. **Actions** 탭에서 `gunpla-watch` → *Run workflow*로 한 번 실행해 본다. 이후 30분마다 자동.

### 텔레그램 봇 만들기
1. 텔레그램에서 `@BotFather` → `/newbot` → 토큰 받기 (`TELEGRAM_BOT_TOKEN`)
2. 만든 봇에게 아무 메시지나 보낸 뒤 `https://api.telegram.org/bot<토큰>/getUpdates` 를 열어 `chat.id` 확인 (`TELEGRAM_CHAT_ID`)

### 네이버 API 키
[developers.naver.com](https://developers.naver.com/apps/#/register) → 애플리케이션 등록 → 사용 API: **검색** → Client ID/Secret.
무료, 하루 25,000회. 키가 없으면 이 수집기만 건너뛴다.

## 알림 조절 (`config.json` → `notify`)

- `events`: 알림 받을 종류 (`new`, `restock`, `arrived`, `notice`, `price_down`, `price_up`, `soldout`)
- `keywords`: 비우면 전부, 넣으면 상품명에 포함된 것만 (예: `["뉴 건담", "유니콘", "PG"]`)
- `exclude_keywords`: 제외할 단어

대시보드는 알림 설정과 상관없이 모든 변화를 보여주고, 화면에서 이벤트·등급·사이트 필터를 고를 수 있다(브라우저에 기억됨).

## 로컬 백업

```bash
scripts/backup.sh                     # 지금 한 번: git pull 후 ~/GunplaWatchBackup 으로 누적 복사
scripts/install_backup_launchd.sh     # 매일 09:00 자동 백업 등록 (macOS)
```

백업은 `--delete` 없이 누적 복사라 저장소에서 오래된 파일이 정리돼도 백업 쪽에는 남는다.
패턴 분석은 백업 폴더의 `data/events/**/*.jsonl` 을 pandas 등으로 읽으면 된다.

## 사이트 추가하기

`watch/collectors/새사이트.py`에 `collect(cfg) -> list[dict]`를 만들고
`watch/collectors/__init__.py`의 `COLLECTORS`와 `config.json`의 `sites`에 등록한다.
항목 형식: `site, kind("product"|"notice"), id, name, price, status, note, tags, url, image, group, date`
(status: `available` / `soldout` / `reserve` / `ended`)

## 주의

- 각 쇼핑몰 화면 구조가 바뀌면 해당 수집기만 고치면 된다(2026-12 기준으로 작성).
- 요청 간격 1.5초, 30분 주기로 사이트에 부담을 주지 않게 했다. 더 자주 돌리지 않는 것을 권장.
- 국내 쇼핑몰이 GitHub Actions(해외 IP)를 막는 경우, 그 사이트만 `config.json`에서 끄고 맥에서 `python3 -m watch --only 사이트` 를 cron/launchd로 돌린 뒤 push하면 된다.
