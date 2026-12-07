#!/bin/bash
echo "ERR: 口令已廢｜請用：關 cron 快訊全自動一次（B01）" >&2
echo "CLI: OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/cron_flash_full_auto_off.sh" >&2
exit 2