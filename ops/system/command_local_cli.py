#!/usr/bin/env python3
"""口令 → 本機 CLI（免開 Cursor chat｜正本供 command_menu_print 掛載）。

佔位符：
  <slug>＝集鍵（僅 --slug 旗標）
  goods/week/<slug>｜goods/week/<slug>＝成品目錄（正本 ops/product_run_paths.py）
  runs/ 僅管理庫；舊 runs/<slug> 工人仍相容解析
OUT 根＝先 cd 項目 link path（pwd -L）。
〔chat〕＝無單段工人，須 chat 或 SDK 全流程。
"""
from __future__ import annotations

import sys
from pathlib import Path

_TEMPLATE = Path(__file__).resolve().parents[1] / "template"
_WEEK_PKG = _TEMPLATE / "WEEK"
sys.path.insert(0, str(_WEEK_PKG))
from flash_product_id import (  # noqa: E402
    cli_k02_lock,
    cli_k04_pass,
    cli_m02_publish,
    local_cli_topic,
    local_cli_write_chain,
    local_cli_write_script,
)
from video_ui_labels import normalize_cmd  # noqa: E402

CHAT_ONLY = "〔無單段工人｜須 Cursor chat 或下方 SDK 全流程〕"
RUN_FLASH = "goods/week/<slug>"

# 鍵＝OPS_CATALOG 項 cmd（不含 pick_presets 的｜尾綴；正本＝影片*）
LOCAL_CLI_BY_CMD: dict[str, str] = {
    "影片選題": local_cli_topic(),
    "影片選題過": cli_k02_lock("<slug>"),
    "影片寫文稿": local_cli_write_script(),
    "影片文稿過": cli_k04_pass("<slug>"),
    "影片備公開資源": (
        f"python3 ops/template/WEEK/flash_prepare_public.py --run {RUN_FLASH}"
    ),
    "讀資源帳": "python3 ops/system/resource_minister.py status --last 30",
    "資源大臣": "python3 ops/system/resource_minister.py status --last 30",
    "影片備自製資源": (
        f"python3 ops/template/WEEK/portrait_intake.py --slug <lib> --run {RUN_FLASH} "
        "--history-id … --credits 30\n"
        f"python3 ops/template/WEEK/flash_prepare_custom.py --run {RUN_FLASH}"
    ),
    "匯報外AI選題": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_manual_ai_bundle.py '
        "--slug <slug> --step K01 --write"
    ),
    "匯報外AI寫稿": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_manual_ai_bundle.py '
        "--slug <slug> --step K03 --write"
    ),
    "匯報分鏡": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_storyboard_cmd.py '
        "--slug <slug> --bundle --write"
    ),
    "影片寫作": local_cli_write_chain(),
    "影片製片": ('OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/flash_auto_produce_once.sh'),
    "影片錄音": (
        'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/queue_worker.sh --once --audio-only'
    ),
    "影片錄像": (
        'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/queue_worker.sh --once --video-only'
    ),
    "影片發佈": cli_m02_publish("<slug>"),
    "影片上載": cli_m02_publish("<slug>"),
    "影片上封面": (
        f"python3 ops/template/WEEK/flash_youtube_upload.py --run {RUN_FLASH} --thumb-only"
    ),
    "影片封面人眼pass": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_thumb_human_pass.py '
        f"--slug {RUN_FLASH}"
    ),
    "影片標題和封面-批量對齊": (
        'OUT_ROOT="$(pwd -L)" /bin/bash ops/template/WEEK/studio_refresh_day.sh '
        "<YYYY-MM-DD>..<YYYY-MM-DD>\n"
        "# 單日：<YYYY-MM-DD>；試跑：尾加 --dry-run"
    ),
    "G01推文稿": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --push'
    ),
    "G01拉文稿": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --pull'
    ),
    "G01上載文稿": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --push'
    ),
    "G01下傳文稿": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --pull'
    ),
    "文稿推GitHub": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --push'
    ),
    "文稿拉GitHub": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g01_goods_text.py --pull'
    ),
    "G02推工作區": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --push'
    ),
    "G02查版控": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --status'
    ),
    "工作區推GitHub": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --push'
    ),
    "工作區版控狀態": (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_g02_workspace.py --status'
    ),
}

_CRON_PRODUCE_ON = (
    "# 製作：ops/host/<host_id>/HOST_JOBS.conf [job.flash_full_auto]\n"
    'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_produce_on.sh'
)
_CRON_PRODUCE_OFF = (
    'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_produce_off.sh'
)
_CRON_PUBLISH_ON = (
    "# 發佈：ops/cron/WEEK_PUBLISH_SCHEDULE.conf\n"
    'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_publish_on.sh'
)
_CRON_PUBLISH_OFF = (
    'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_flash_publish_off.sh'
)
LOCAL_CLI_BY_CMD.update(
    {
        "開 Cron製作": _CRON_PRODUCE_ON,
        "關 Cron製作": _CRON_PRODUCE_OFF,
        "開 Cron發佈": _CRON_PUBLISH_ON,
        "關 Cron發佈": _CRON_PUBLISH_OFF,
        "讀 Cron 設定": (
            "# 製作：FLASH_WRITE_SCHEDULE + 本機 HOST_JOBS [flash_full_auto]\n"
            'OUT_ROOT="$(pwd -L)" python3 ops/cron/flash_write_schedule.py --print\n'
            "# 發佈：WEEK_PUBLISH_SCHEDULE.conf\n"
            'OUT_ROOT="$(pwd -L)" python3 ops/cron/flash_publish_schedule.py --print\n'
            "# 驗證兩機 crontab：\n"
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_crontab_audit.sh\n'
            "# 索引：ops/cron/CRON_SCHEDULE_INDEX.md"
        ),
        "遠端 cron": (
            "python3 ops/system/host_registry.py --list\n"
            "python3 ops/system/host_cron_remote.py --host-id <uuid> -- "
            "/bin/bash ops/cron/cron_flash_produce_on.sh"
        ),
    }
)

# 跨產品 ops
LOCAL_CLI_BY_CMD.update(
    {
        "菜單": "python3 ops/system/command_menu_print.py --html --open",
        "OPS": "python3 ops/system/ops_console_print.py --open",
        "ops": "python3 ops/system/ops_console_print.py --open",
        "刷新OPS": "python3 ops/system/ops_console_print.py --open",
        "讀本地報表": "cat reports/PROJECT_RESOURCES.md",
        "同步線上數據": "python3 ops/system/catalog_steward.py",
        "市場成效同步": "python3 ops/system/market_yt_performance.py",
        "市場洞察同步": "python3 ops/system/market_yt_insights.py",
        "產品管理": "# 已撤｜見 ops/PRODUCT_STATUS.off｜改：week Maker",
        "影片列表": "python3 ops/template/WEEK/flash_lifecycle_print.py --open",
        "影片製作主頁": "python3 ops/template/WEEK/flash_lifecycle_print.py --open",
        "week maker": "python3 ops/template/WEEK/flash_lifecycle_print.py --open",
        "week Maker": "python3 ops/template/WEEK/flash_lifecycle_print.py --open",
        "Week Maker": "python3 ops/template/WEEK/flash_lifecycle_print.py --open",
        "角色列表": "python3 ops/system/role_list_print.py",
        "通知一覽": "python3 ops/system/notify_list_print.py",
        "列通知": "python3 ops/system/notify_steward.py --list",
        "列待寄": "python3 ops/system/notify_steward.py --list",
        "管家出信": (
            "python3 ops/system/notify_steward.py --send --event-id <event_id>"
        ),
        "產線管理": "# 畫面併 O25｜仍跑：python3 ops/system/pipeline_status_print.py",
        "開 cron 產線管理": "# 已撤 O16（2026-11-29）｜改 O25 #lc-pipeline 或 pipeline_status_print",
        "關 cron 產線管理": "# 已撤 O17（2026-11-29）｜或 關停全部背景 cron",
        "關停全部背景 cron": (
            'OUT_ROOT="$(pwd -L)" /bin/bash ops/cron/cron_stop_all.sh'
        ),
        "待辦事項": "python3 ops/system/rd_list_print.py",
        "R&D": "python3 ops/system/rd_list_print.py",
        "系統拓撲": "python3 ops/system/system_list_print.py",
        "掃死連結": "python3 ops/system/path_link_audit.py",
        "死連結": "python3 ops/system/path_link_audit.py",
        "備份產品門牌": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py backup --scope 產品'
        ),
        "備份物正本": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py backup --scope 全部'
        ),
        "還原產品門牌": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py list --entity product:week\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py restore --entity product:week --id <backup_id>\n'
            "# 或：product_prompt_backup.py restore --product flash --latest"
        ),
        "還原全系統": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py batch list\n'
            'OUT_ROOT="$(pwd -L)" python3 ops/system/entity_backup.py restore --scope 全部 '
            "--batch <batch_id> --dry-run\n"
            "# 真還原尾加 --confirm-secrets（含金鑰）"
        ),
        "頻道對帳": "python3 ops/system/channel_registry.py --check",
        "依賴環境": "python3 ops/system/channel_registry.py --check",
        "頻道OAuth對帳": "python3 ops/system/youtube_channel_oauth.py --audit",
        "OAuth對帳": "python3 ops/system/youtube_channel_oauth.py --audit",
        "頻道OAuth重授權A": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/youtube_channel_oauth.py '
            "--auth --channel A"
        ),
        "頻道OAuth重授權B": (
            'OUT_ROOT="$(pwd -L)" python3 ops/system/youtube_channel_oauth.py '
            "--auth --channel B"
        ),
        "本機主機對帳": "python3 ops/system/host_env.py --parallel",
        "本機並行": "python3 ops/system/host_env.py --parallel",
        "環境切換A": "python3 ops/system/host_env.py --parallel",
        "環境切換B": "python3 ops/system/host_env.py --parallel",
        "MINI cron環境B": "python3 ops/system/host_env.py --parallel",
    }
)

PRESET_CLI_SUFFIX: dict[str, str] = {}


def base_cmd_name(cmd: str) -> str:
    """「影片寫作｜MINI」→「影片寫作」。"""
    s = (cmd or "").strip()
    if "｜" in s:
        return s.split("｜", 1)[0].strip()
    return s


def resolve_local_cli(
    cmd: str,
    item: dict | None = None,
    *,
    for_html: bool = False,
) -> str:
    """口令全文 → 本機 CLI 說明（LOCAL_CLI_BY_CMD 正本優于 catalog 占位 CHAT_ONLY）。"""
    base = normalize_cmd(base_cmd_name(cmd))
    canonical = LOCAL_CLI_BY_CMD.get(base)
    stored = str((item or {}).get("local_cli") or "").strip()
    if canonical and canonical != CHAT_ONLY:
        text = canonical
        suf = PRESET_CLI_SUFFIX.get(cmd.strip(), "")
        if suf:
            text = text + suf
    elif stored:
        text = stored
    else:
        text = LOCAL_CLI_BY_CMD.get(base, CHAT_ONLY)
        suf = PRESET_CLI_SUFFIX.get(cmd.strip(), "")
        if suf:
            text = text + suf
    if for_html:
        return text
    return text


def attach_local_cli_to_item(item: dict) -> str | None:
    """回傳 canonical local_cli；與 item 內容不同時供 ensure 寫庫。"""
    cmd = str(item.get("cmd") or "").strip()
    if not cmd:
        return None
    return resolve_local_cli(cmd, None)


def ensure_all_local_cli(cmds: dict) -> bool:
    """把 local_cli 寫入各口令項（正本＝本模組）。"""
    changed = False
    sections = ("mbp", "week", "mbp_auto", "mini", "ops")
    for sec in sections:
        for item in cmds.get(sec) or []:
            if not isinstance(item, dict):
                continue
            want = attach_local_cli_to_item(item)
            if want is None:
                continue
            if item.get("local_cli") != want:
                item["local_cli"] = want
                changed = True
    cols = list(cmds.get("columns") or [])
    if "local_cli" not in cols:
        cols.append("local_cli")
        cmds["columns"] = cols
        changed = True
    labels = cmds.setdefault("column_labels", {})
    if labels.get("local_cli") != "本機 CLI（免 chat）":
        labels["local_cli"] = "本機 CLI（免 chat）"
        changed = True
    if cmds.get("schema") == "commands_v9":
        cmds["schema"] = "commands_v10"
        changed = True
    return changed