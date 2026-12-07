# W01（FULL_PIPELINE+OpenArt MCP）硬閘｜source 後呼叫 flash_w01_gate_or_exit
flash_w01_gate_or_exit() {
  local root="${OUT_ROOT:-}"
  if [[ -z "$root" ]]; then
    echo "FAIL: OUT_ROOT 未設" >&2
    exit 2
  fi
  local off="${root}/ops/cron/FLASH_W01_FULL_PIPELINE.off"
  if [[ -f "$off" ]]; then
    echo "STOP: W01（選題+寫稿+OpenArt MCP）已關｜流程重整｜堵品質漏洞"
    sed -n '1,12p' "$off" 2>/dev/null || true
    echo "分段：① ops/template/WEEK/cron/flash_auto_topic.sh ② 快訊選題過 ③ flash_auto_narration_once.sh"
    echo "製圖：人工 OpenArt → portrait_intake → 快訊備自製資源"
    echo "解禁：刪 ${off}"
    exit 4
  fi
}