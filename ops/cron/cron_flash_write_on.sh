#!/bin/bash
echo "ERR: 舊口令已廢｜請用：開 Cron製作" >&2
echo "CLI: OUT_ROOT=\"\$(pwd -L)\" /bin/bash ops/cron/cron_flash_produce_on.sh" >&2
exit 2