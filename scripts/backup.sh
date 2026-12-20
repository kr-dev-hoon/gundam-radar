#!/bin/bash
# 로컬 백업: GitHub에서 최신 데이터를 받아 백업 폴더로 복사한다.
# 사용: scripts/backup.sh [백업폴더]   (기본: ~/GunplaWatchBackup)
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:-$HOME/GunplaWatchBackup}"

cd "$REPO_DIR"
git pull --ff-only --quiet

mkdir -p "$DEST"
# events(변화 기록), snapshots/archive(재고 스냅샷)는 지워지지 않게 누적 복사만 한다(--delete 없음).
rsync -a "$REPO_DIR/data/" "$DEST/data/"

echo "$(date '+%Y-%m-%d %H:%M') 백업 완료 → $DEST ($(du -sh "$DEST" | cut -f1))"
