#!/bin/bash
# 隊列已廢（2026-11-30）｜製片／發佈只許點名 goods/week/<slug>
_queue_abolished_print() {
  echo "[queue_abolished] $*" >&2
}

queue_abolished_skip() {
  local ctx="${1:-cron}"
  _queue_abolished_print "${ctx}｜SKIP｜無 queue[]／無等待｜發佈＝run_episode --upload-only goods/week/<slug>"
  return 0
}

queue_abolished_die_open() {
  local ctx="${1:-開 Cron發佈}"
  _queue_abolished_print "FAIL: ${ctx} 已廢｜禁無頭批量上載"
  _queue_abolished_print "請：OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/cron_flash_publish_off.sh"
  _queue_abolished_print "單集：OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/template/WEEK/run_episode.sh goods/week/<slug> --upload-only --channel <channel>"
  return 3
}