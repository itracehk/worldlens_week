#!/usr/bin/env bash
# 舊名 wrapper → ops/run_episode.sh（預設 public｜2026-11-17）
# 測流仍要 private：PRIVACY=private ops/template/WEEK/run_episode.sh goods/week/<slug>
exec "$(cd "$(dirname "$0")" && pwd)/run_episode.sh" "$@"
