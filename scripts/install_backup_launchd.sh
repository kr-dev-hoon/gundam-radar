#!/bin/bash
# 매일 오전 9시에 scripts/backup.sh를 실행하는 launchd 작업을 등록한다.
# 해제: launchctl unload ~/Library/LaunchAgents/com.gunplawatch.backup.plist && rm 그 파일
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:-$HOME/GunplaWatchBackup}"
PLIST="$HOME/Library/LaunchAgents/com.gunplawatch.backup.plist"

mkdir -p "$HOME/Library/LaunchAgents" "$DEST"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.gunplawatch.backup</string>
  <key>ProgramArguments</key>
  <array><string>/bin/bash</string><string>$REPO_DIR/scripts/backup.sh</string><string>$DEST</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>$DEST/backup.log</string>
  <key>StandardErrorPath</key><string>$DEST/backup.log</string>
</dict>
</plist>
EOF
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "등록 완료: 매일 09:00 백업 → $DEST"
