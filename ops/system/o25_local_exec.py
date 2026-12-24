#!/usr/bin/env python3
"""O25 選配｜本機白名單 CLI（預設 127.0.0.1；--lan 區網）。

  python3 ops/system/o25_local_exec.py
  python3 ops/system/o25_local_exec.py --lan
  python3 ops/system/o25_local_exec.py --stop
  python3 ops/system/o25_local_exec.py --stop-all   # reports-http + o25-exec

POST `/v1/o25_http/stop`：`{"confirm":true}` → 停 reports-http，再停本 o25-exec
POST `/v1/run`：`{"slug":"…","confirm":true,"cli":"python3 ops/…"}`
（cli 須與 O25 kit 同源且過白名單）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from _paths import OUT  # noqa: E402

def default_o25_port() -> int:
    """未設 env 時依 OUT 分埠，避免 flash／week／deploy 互搶。

    - worldlens_flash → 8766
    - worldlens_week（MBP 主庫）→ 9037
    - deploy／Mini（weekMaker.config 覆寫）→ 9237
    - 其他 → 8766
    覆寫：`WORLDLENS_O25_EXEC_PORT=<port>`
    """
    raw = (os.environ.get("WORLDLENS_O25_EXEC_PORT") or "").strip()
    if raw.isdigit():
        return int(raw)
    name = (OUT.name or "").casefold()
    if "week" in name:
        return 9037
    return 8766


DEFAULT_PORT = default_o25_port()
DEFAULT_BIND = os.environ.get("WORLDLENS_O25_EXEC_BIND", "127.0.0.1").strip()
_PID_FILE = OUT / "runs" / "o25_local_exec.pid"
_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}_[\w.-]+$")
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_ALLOWED_FLASH_PY = frozenset(
    {
        "flash_open_product.py",
        "flash_narration_pass.py",
        "flash_produce_pass.py",
        "flash_publish_pass.py",
        "flash_prepare_public.py",
        "flash_prepare_custom.py",
        "flash_youtube_upload.py",
        "ai_stage_emit.py",
        "flash_manual_ai_bundle.py",
        "flash_storyboard_openart.py",
        "flash_storyboard_split.py",
        "flash_shot_pieces.py",
        "flash_story_panorama.py",
        "week_plate_layout.py",
        "cron/flash_plates_run.py",
        "cron/flash_local_plates.py",
        "cron/flash_vertex_plates.py",
        "flash_thumb_human_pass.py",
        "portrait_intake.py",
        "week_storyboard_cmd.py",
        "week_shot_audio_worker.py",
        "week_capcut_worker.py",
        "week_compose_keywords_render.py",
        "week_gsearch_public_prompt.py",
        "week_video_remake.py",
        "studio_reupload_prepare.py",
        "flash_part_archive.py",
        "flash_external_ai_import.py",
        "flash_product_discard.py",
        "flash_yt_records_to_goods.py",
        "flash_goods_to_catalog_sync.py",
        "flash_g01_goods_text.py",
    }
)
_SYNC_YT_SLUG = "_sync_yt_"
_SYNC_GOODS_SLUG = "_sync_goods_db_"
_G01_PUSH_SENTINEL = "_g01_push_docs_"
_G01_PULL_SENTINEL = "_g01_pull_docs_"
_G01_GOODS_TEXT_PY = "ops/template/WEEK/flash_g01_goods_text.py"
_G02_PUSH_SENTINEL = "_g02_push_workspace_"
_G02_STATUS_SENTINEL = "_g02_status_"
_G02_WORKSPACE_PY = "ops/template/WEEK/flash_g02_workspace.py"
_SHELL_FORBIDDEN = re.compile(r"[;\n|&`]")
_OUT_ROOT_PREFIX = 'OUT_ROOT="$(pwd -L)"'
_K01_CLI_LEGACY = (
    f"{_OUT_ROOT_PREFIX} FORCE_AUTO_TOPIC=1 /bin/bash ops/cron/mbp_auto_topic.sh"
)
_K01_MULTI_CLI_LEGACY = (
    f"{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG=$(python3 ops/template/WEEK/flash_run_slug_allocate.py) "
    "FORCE_AUTO_TOPIC=1 /bin/bash ops/cron/mbp_auto_topic.sh"
)
_L01_CLI = (
    f"{_OUT_ROOT_PREFIX} FORCE_AUTO_TOPIC=1 "
    "/bin/bash ops/cron/mbp_auto_week_topic.sh"
)
_L01_MULTI_CLI = (
    f"{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG=$(python3 ops/template/WEEK/week_run_slug_allocate.py) "
    "FORCE_AUTO_TOPIC=1 /bin/bash ops/cron/mbp_auto_week_topic.sh"
)
_NARR_SHELL = "ops/cron/mbp_auto_narration_once.sh"
_NARR_SHELL_WEEK = "ops/template/WEEK/cron/flash_auto_narration_once.sh"
_PANORAMA_SHELL_WEEK = "ops/template/WEEK/cron/flash_auto_panorama_once.sh"
_FULL_SHELL_WEEK = "ops/template/WEEK/cron/flash_auto_full_once.sh"
_WEEK_NARR_SHELL = "ops/cron/mbp_auto_week_narration_once.sh"
_WRITE_AI_RUN = "ops/template/WEEK/cron/flash_write_ai_run.py"
_O25_EXEC_VERSION = "0.25"
_VERTEX_PLATES = "ops/template/WEEK/cron/flash_vertex_plates.py"
_PLATES_RUN = "ops/template/WEEK/cron/flash_plates_run.py"
_K01_SLUG_SENTINEL = "_k01_"
_K00_OPEN_PRODUCT_SENTINEL = "_open_product_"
_L01_SLUG_SENTINEL = "_l01_"
_JOBS_DIR = OUT / "runs" / "o25_exec_jobs"
_JOBS_LOCK = threading.Lock()
_JOBS: dict[str, dict[str, Any]] = {}
_JOB_LOG_MAX = 120_000


def _job_log_skip_line(line: str) -> bool:
    """略過 ffmpeg 進度列，避免塞滿 O25 job log 並觸發截斷死鎖。"""
    s = line.lstrip()
    if not s:
        return False
    if s.startswith("frame="):
        return True
    if s.startswith("size=") and "time=" in s:
        return True
    if s.startswith("fps=") or s.startswith("bitrate="):
        return True
    return False


def _job_log_force_line(line: str) -> bool:
    low = line.lower()
    keys = (
        "wrote keywords",
        "ffmpeg fail",
        "=== m11",
        "miss ",
        "[log truncated",
        "m11 failed",
        "archive ←",
        "error",
        "traceback",
        "job error",
    )
    return any(k in low for k in keys)
_WEEK_PKG = OUT / "ops" / "template" / "WEEK"
_FLASH_PKG = _WEEK_PKG  # 相容舊名；實體僅 WEEK 包
_REFRESH_SCRIPT = _WEEK_PKG / "flash_lifecycle_refresh.py"
_WEEK_REFRESH_SCRIPT = _WEEK_PKG / "flash_lifecycle_refresh.py"


def _k01_cli_variants() -> tuple[frozenset[str], frozenset[str]]:
    """口令表 K01／O25 方式 B、B2（正本 flash_product_id）＋舊 mbp stub 相容。

    含 write_ai 分派形（Cursor／Vertex 切換後 CLI 字串會變｜白名單兩路都收）。
    """
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_product_id import (  # noqa: WPS433
        cli_k01_auto,
        cli_k01_auto_with_slug,
    )

    write_ai_topic = (
        f"{_OUT_ROOT_PREFIX} python3 {_WRITE_AI_RUN} --stage topic --emit"
    )
    write_ai_topic_slug = (
        f"{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG=$(python3 ops/template/WEEK/flash_run_slug_allocate.py) "
        f"python3 {_WRITE_AI_RUN} --stage topic --slug \"$WEEK_RUN_SLUG\" --emit"
    )
    single = frozenset(
        {
            " ".join(cli_k01_auto().strip().split()),
            " ".join(_K01_CLI_LEGACY.strip().split()),
            " ".join(write_ai_topic.strip().split()),
        }
    )
    multi = frozenset(
        {
            " ".join(cli_k01_auto_with_slug().strip().split()),
            " ".join(_K01_MULTI_CLI_LEGACY.strip().split()),
            " ".join(write_ai_topic_slug.strip().split()),
        }
    )
    return single, multi


_K01_CLI_SINGLE, _K01_CLI_MULTI = _k01_cli_variants()


def _k00_cli_variants() -> frozenset[str]:
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_product_id import cli_open_product  # noqa: WPS433

    return frozenset({" ".join(cli_open_product().strip().split())})


_K00_CLI = _k00_cli_variants()


def _normalize_prompt_product(raw: str) -> str:
    p = (raw or "week").strip().lower()
    if p in ("flash", "快訊", "week", "匯報"):
        return "week"
    return "week"


def _load_prompt_mod(product: str):
    product = _normalize_prompt_product(product)
    sys.path.insert(0, str(_WEEK_PKG))
    import flash_prompt_o25 as mod  # noqa: WPS433

    return mod, product


def _lifecycle_refresh_scripts(cli: str) -> list[Path]:
    """依 CLI 分軌刷新產品列表（week Maker／LIFECYCLE）。"""
    n = _norm_cli(cli)
    scripts: list[Path] = []
    week_markers = (
        _is_l01_cli(n),
        _is_l01_multi_cli(n),
        "mbp_auto_week" in n,
        "template/WEEK/" in n and "flash_" not in n.lower(),
    )
    flash_markers = (
        _is_k01_cli(n),
        _is_k01_multi_cli(n),
        _is_open_product_cli(n),
        "flash_open_product.py" in n,
        "mbp_auto_topic.sh" in n,
        "flash_auto_topic.sh" in n,
        "flash_write_ai_run.py" in n,
        "flash_vertex_topic.py" in n,
        "flash_vertex_narration.py" in n,
        "flash_vertex_storyboard.py" in n,
        "flash_vertex_panorama.py" in n,
        "flash_story_panorama.py" in n,
        "flash_vertex_plates.py" in n,
        "flash_local_plates.py" in n,
        "flash_plates_run.py" in n,
        "week_plate_layout.py" in n,
        "template/WEEK/" in n,
    )
    if any(week_markers) and not any(flash_markers):
        if _WEEK_REFRESH_SCRIPT.is_file():
            scripts.append(_WEEK_REFRESH_SCRIPT)
    if any(flash_markers) and not any(week_markers):
        if _REFRESH_SCRIPT.is_file():
            scripts.append(_REFRESH_SCRIPT)
    if not scripts:
        if _WEEK_REFRESH_SCRIPT.is_file():
            scripts.append(_WEEK_REFRESH_SCRIPT)
        if _REFRESH_SCRIPT.is_file():
            scripts.append(_REFRESH_SCRIPT)
    out: list[Path] = []
    for p in scripts:
        if p not in out:
            out.append(p)
    return out


def _refresh_o25_after_success(
    cli: str = "", *, blocking: bool = False
) -> None:
    """CLI 成功後重寫 O25 data.json（供 POST／job 回應附 snapshot｜禁前端 timer 拉）。"""

    def _run() -> None:
        for script in _lifecycle_refresh_scripts(cli):
            try:
                r = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=str(OUT),
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if r.returncode != 0:
                    tail = (r.stderr or r.stdout or "").strip()[-400:]
                    print(
                        f"[o25] refresh {script.name} rc={r.returncode} {tail}",
                        file=sys.stderr,
                        flush=True,
                    )
            except (OSError, subprocess.TimeoutExpired) as exc:
                print(
                    f"[o25] refresh {script.name} fail: {exc}",
                    file=sys.stderr,
                    flush=True,
                )

    if blocking:
        _run()
    else:
        threading.Thread(target=_run, daemon=True).start()


def _lifecycle_data_path() -> Path:
    return _WEEK_PKG / "reports" / "LIFECYCLE.data.json"


def _load_lifecycle_snapshot() -> dict[str, Any] | None:
    path = _lifecycle_data_path()
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    return raw if isinstance(raw, dict) else None


def _ui_patch_from_cli(cli: str, slug: str) -> dict[str, Any] | None:
    """本鏡 UI 就地更新提示（口播／錄像／製圖）｜前端用 POST 欄位，不拉 JSON。"""
    cli = cli or ""
    slug = (slug or "").strip()
    if not slug or slug.startswith("_"):
        return None
    shot = 0
    m = re.search(r"--render-shot\s+(\d+)", cli)
    if m:
        shot = int(m.group(1))
    kind = ""
    # 全鏡 --render-shots（無單鏡 id）→ *_all｜Maker 逐鏡補 video／audio
    if "week_compose_keywords_render" in cli and "--all-shots" in cli:
        return {"slug": slug, "shot_id": 0, "kind": "keywords_all"}
    if "week_capcut_worker" in cli and "--render-shots" in cli and shot < 1:
        return {"slug": slug, "shot_id": 0, "kind": "video_all"}
    if "week_shot_audio_worker" in cli and "--render-shots" in cli and shot < 1:
        return {"slug": slug, "shot_id": 0, "kind": "audio_all"}
    if "week_compose_keywords_render" in cli:
        m_kw = re.search(r"--shot\s+(\d+)", cli)
        if m_kw:
            shot = int(m_kw.group(1))
            kind = "keywords"
    if not kind and "week_capcut_worker" in cli and "--render-shots-keywords" in cli:
        return {"slug": slug, "shot_id": 0, "kind": "keywords_all"}
    if not kind and "week_capcut_worker" in cli and shot > 0:
        kind = "video"
    elif "week_shot_audio_worker" in cli and shot > 0:
        kind = "audio"
    elif "flash_storyboard_openart" in cli:
        m2 = re.search(r"shot_pieces/shot_(\d+)/", cli) or re.search(
            r"batch_(\d+)\.md", cli
        )
        if m2:
            shot = int(m2.group(1))
            kind = "plate"
    elif "week_gsearch_public_prompt" in cli:
        m_gs = re.search(r"--shot\s+(\d+)", cli)
        if m_gs:
            shot = int(m_gs.group(1))
            kind = "gsearch"
            run = OUT / "goods" / "week" / slug
            if run.is_dir():
                try:
                    sys.path.insert(0, str(_WEEK_PKG))
                    from week_gsearch_public_prompt import (  # noqa: WPS433
                        resolve_google_search_ai_prompt_file,
                    )

                    disk = resolve_google_search_ai_prompt_file(run, shot)
                    rel = str(disk.get("rel") or "").strip()
                    if rel and disk.get("has_file"):
                        return {
                            "slug": slug,
                            "shot_id": shot,
                            "kind": kind,
                            "rel": rel,
                        }
                except Exception:
                    pass
    elif (
        "flash_plates_run" in cli
        or "flash_vertex_plates" in cli
        or "flash_local_plates" in cli
        or "week_plate_layout" in cli
    ):
        m2 = (
            re.search(r"--render-shot\s+(\d+)", cli)
            or re.search(r"--shot\s+(\d+)", cli)
            or re.search(r"shot_pieces/shot_(\d+)/", cli)
        )
        if m2:
            shot = int(m2.group(1))
        kind = "plate"
        # 全鏡 --render-shots／無 shot id → plate_all
        if shot < 1 or "--render-shots" in cli:
            return {"slug": slug, "shot_id": 0, "kind": "plate_all"}
    if not kind or shot < 1:
        return None
    return {"slug": slug, "shot_id": shot, "kind": kind}


def _post_ui_fields(cli: str = "", slug: str = "") -> dict[str, Any]:
    """刷新後附在 POST／job 完成回應：snapshot＋ui_patch。"""
    out: dict[str, Any] = {}
    snap = _load_lifecycle_snapshot()
    if snap:
        out["snapshot"] = snap
    patch = _ui_patch_from_cli(cli, slug)
    if patch:
        out["ui_patch"] = patch
    return out


def _attach_post_ui(
    payload: dict[str, Any], *, cli: str = "", slug: str = "", refresh: bool = True
) -> dict[str, Any]:
    if not payload.get("ok"):
        return payload
    if refresh:
        _refresh_o25_after_success(cli, blocking=True)
    payload.update(_post_ui_fields(cli, slug or str(payload.get("slug") or "")))
    return payload


def _validate_bind(host: str) -> str:
    host = host.strip()
    try:
        socket.inet_aton(host)
    except OSError as exc:
        raise ValueError(f"無效 bind: {host!r}") from exc
    return host


def _port_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True
    except OSError:
        return False


def _read_pid() -> int | None:
    if not _PID_FILE.is_file():
        return None
    try:
        return int(_PID_FILE.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def stop_o25_exec() -> bool:
    pid = _read_pid()
    if pid and _pid_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(30):
            if not _pid_alive(pid):
                break
            time.sleep(0.1)
    if _PID_FILE.is_file():
        try:
            _PID_FILE.unlink()
        except OSError:
            pass
    return not _port_open("127.0.0.1", DEFAULT_PORT)


def _norm_cli(cli: str) -> str:
    return " ".join(cli.strip().split())


def _is_k01_cli(cli: str) -> bool:
    return _norm_cli(cli) in _K01_CLI_SINGLE


def _is_k01_multi_cli(cli: str) -> bool:
    return _norm_cli(cli) in _K01_CLI_MULTI


def _is_open_product_cli(cli: str) -> bool:
    n = _norm_cli(cli)
    if n in _K00_CLI:
        return True
    return (
        n.startswith(_OUT_ROOT_PREFIX + " ")
        and "python3 ops/template/WEEK/flash_open_product.py" in n
    )


def _is_k01_for_slug_cli(cli: str, slug: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    sid = slug.strip()
    return (
        f"WEEK_RUN_SLUG={sid}" in n
        and "flash_auto_topic.sh" in n
        and "FORCE_AUTO_TOPIC=1" in n
    )


def _is_l01_cli(cli: str) -> bool:
    return _norm_cli(cli) == _L01_CLI


def _is_l01_multi_cli(cli: str) -> bool:
    return _norm_cli(cli) == _norm_cli(_L01_MULTI_CLI)


def _is_run_episode_cli(cli: str, slug: str, *, flag: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    rel = f"goods/week/{slug.strip()}"
    return (
        n.startswith(_OUT_ROOT_PREFIX + " ")
        and rel in n
        and "/bin/bash ops/template/WEEK/run_episode.sh" in n
        and flag in n
    )


def _is_run_episode_full_cli(cli: str, slug: str) -> bool:
    """M00｜run_episode 無 --audio-only／--video-only／--upload*。"""
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    rel = f"goods/week/{slug.strip()}"
    if not (
        n.startswith(_OUT_ROOT_PREFIX + " ")
        and rel in n
        and "/bin/bash ops/template/WEEK/run_episode.sh" in n
    ):
        return False
    for bad in (
        "--audio-only",
        "--video-only",
        "--upload-only",
        "--upload",
        "--upload ",
    ):
        if bad in n:
            return False
    return True


def _is_narr_write_cli(cli: str, slug: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    sid = slug.strip()
    n = _norm_cli(cli)
    wants = (
        f'{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG={sid} /bin/bash {_NARR_SHELL}',
        f'{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG={sid} /bin/bash {_NARR_SHELL_WEEK}',
    )
    return n in {_norm_cli(w) for w in wants}


def _is_panorama_once_cli(cli: str, slug: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    sid = slug.strip()
    n = _norm_cli(cli)
    want = f'{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG={sid} FLASH_STAGE=panorama /bin/bash {_PANORAMA_SHELL_WEEK}'
    return n == _norm_cli(want)


def _is_write_ai_run_cli(cli: str, slug: str) -> bool:
    """write_ai 分派｜選題／寫稿（Cursor／Vertex）。"""
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    sid = slug.strip()
    if _WRITE_AI_RUN not in n:
        return False
    if f"--slug {sid}" not in n and f"--slug={sid}" not in n:
        return False
    if (
        "--stage topic" not in n
        and "--stage narration" not in n
        and "--stage storyboard" not in n
        and "--stage panorama" not in n
    ):
        return False
    if not (
        n.startswith(_OUT_ROOT_PREFIX + " ")
        or n.startswith("python3 " + _WRITE_AI_RUN)
        or n.startswith(f"{_OUT_ROOT_PREFIX} python3 {_WRITE_AI_RUN}")
    ):
        if "python3 " + _WRITE_AI_RUN not in n and f"python3 {_WRITE_AI_RUN}" not in n:
            return False
    if _SHELL_FORBIDDEN.search(n.replace(_OUT_ROOT_PREFIX, "")):
        return False
    return True


def _is_vertex_plates_cli(cli: str, slug: str) -> bool:
    """L38｜flash_plates_run（config 分派）或直呼 flash_vertex_plates。"""
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    sid = slug.strip()
    hit = (
        _PLATES_RUN in n
        or "flash_plates_run.py" in n
        or _VERTEX_PLATES in n
        or "flash_vertex_plates.py" in n
        or "flash_local_plates.py" in n
    )
    if not hit:
        return False
    if f"--slug {sid}" not in n and f"--slug={sid}" not in n:
        return False
    if _SHELL_FORBIDDEN.search(n.replace(_OUT_ROOT_PREFIX, "")):
        return False
    return True


def _is_plate_render_cli(cli: str, slug: str) -> bool:
    """已有 layout → week_plate_layout 重渲。"""
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    sid = slug.strip()
    if "week_plate_layout.py" not in n:
        return False
    if f"goods/week/{sid}/" not in n:
        return False
    if _SHELL_FORBIDDEN.search(n.replace(_OUT_ROOT_PREFIX, "")):
        return False
    return True


def _is_full_once_cli(cli: str, slug: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    n = _norm_cli(cli)
    sid = slug.strip()
    return (
        f"WEEK_RUN_SLUG={sid}" in n
        and _FULL_SHELL_WEEK in n
        and "FORCE_AUTO_TOPIC=1" in n
        and "FULL_PIPELINE=1" in n
    )


def _is_prepare_cli(cli: str, slug: str, script: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    rel = f"goods/week/{slug.strip()}"
    n = _norm_cli(cli)
    py = f"python3 ops/template/WEEK/{script} --run {rel}"
    if n == py:
        return True
    return n == _norm_cli(f"{_OUT_ROOT_PREFIX} {py}")


def _is_youtube_cli(cli: str, slug: str) -> bool:
    if not _SLUG_RE.match(slug.strip()):
        return False
    rel = f"goods/week/{slug.strip()}"
    n = _norm_cli(cli)
    if rel not in n:
        return False
    if "python3 ops/template/WEEK/flash_youtube_upload.py" not in n:
        return False
    return n.startswith(_OUT_ROOT_PREFIX + " ") or n.startswith(
        "python3 ops/template/WEEK/flash_youtube_upload.py"
    )


def _is_manual_ai_bundle_cli(cli: str, slug: str) -> bool:
    n = _norm_cli(cli)
    s = slug.strip()
    for step in ("K01", "K03", "P05", "K06"):
        if not _SLUG_RE.match(s):
            continue
        want = (
            f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            f"--slug {s} --step {step} --write"
        )
        if n == _norm_cli(want):
            return True
    for sid in (_K00_OPEN_PRODUCT_SENTINEL, "_k00_", "_new_"):
        want = (
            f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            f"--slug {sid} --step FULL --write"
        )
        if n == _norm_cli(want):
            return True
    if _SLUG_RE.match(s):
        want = (
            f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_manual_ai_bundle.py "
            f"--slug {s} --step FULL --write"
        )
        if n == _norm_cli(want):
            return True
    want_sb = (
        f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/week_storyboard_cmd.py "
        f"--slug {s} --bundle --write"
    )
    if n == _norm_cli(want_sb):
        return True
    return False


def _is_week_narr_write_cli(cli: str, slug: str) -> bool:
    n = _norm_cli(cli)
    want = (
        f'{_OUT_ROOT_PREFIX} WEEK_RUN_SLUG={slug.strip()} '
        f"/bin/bash {_WEEK_NARR_SHELL}"
    )
    return n == want and _SLUG_RE.match(slug.strip())


def _is_g01_push_cli(cli: str) -> bool:
    """G01a｜goods_text 文稿倉→GitHub（旁路｜非閘門）。"""
    n = _norm_cli(cli)
    want = f"{_OUT_ROOT_PREFIX} python3 {_G01_GOODS_TEXT_PY} --push"
    return n == _norm_cli(want)


def _is_g01_pull_cli(cli: str) -> bool:
    """G01b｜GitHub goods_text→本機 goods。"""
    n = _norm_cli(cli)
    want = f"{_OUT_ROOT_PREFIX} python3 {_G01_GOODS_TEXT_PY} --pull"
    return n == _norm_cli(want)


def _is_g02_push_cli(cli: str) -> bool:
    """G02a｜工作區→itracehk/worldlens_week。"""
    n = _norm_cli(cli)
    want = f"{_OUT_ROOT_PREFIX} python3 {_G02_WORKSPACE_PY} --push"
    return n == _norm_cli(want)


def _is_g02_status_cli(cli: str) -> bool:
    """G02b｜工作區版控狀態。"""
    n = _norm_cli(cli)
    want = f"{_OUT_ROOT_PREFIX} python3 {_G02_WORKSPACE_PY} --status"
    return n == _norm_cli(want)


def _cli_allowed(cli: str, slug: str) -> bool:
    if not cli or not isinstance(cli, str):
        return False
    cli = _norm_cli(cli)
    if _is_g01_push_cli(cli):
        return True
    if _is_g01_pull_cli(cli):
        return True
    if _is_g02_push_cli(cli):
        return True
    if _is_g02_status_cli(cli):
        return True
    if "flash_goods_to_catalog_sync.py" in cli:
        return True
    if "flash_yt_records_to_goods.py" in cli and "--human" in cli:
        return True
    if _is_k01_cli(cli) or _is_k01_multi_cli(cli):
        return True
    if _is_open_product_cli(cli):
        return True
    if _is_l01_cli(cli) or _is_l01_multi_cli(cli):
        return True
    if _SLUG_RE.match(slug) and _is_k01_for_slug_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_write_ai_run_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_vertex_plates_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_plate_render_cli(cli, slug):
        return True
    if _is_manual_ai_bundle_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_narr_write_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_panorama_once_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_full_once_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_prepare_cli(cli, slug, "flash_prepare_public.py"):
        return True
    if _SLUG_RE.match(slug) and _is_prepare_cli(cli, slug, "flash_prepare_custom.py"):
        return True
    if _SLUG_RE.match(slug) and _is_youtube_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_week_narr_write_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_run_episode_cli(cli, slug, flag="--audio-only"):
        return True
    if _SLUG_RE.match(slug) and _is_run_episode_cli(cli, slug, flag="--video-only"):
        return True
    if _SLUG_RE.match(slug) and _is_run_episode_full_cli(cli, slug):
        return True
    if _SLUG_RE.match(slug) and _is_run_episode_cli(cli, slug, flag="--upload-only"):
        return True
    if not cli.startswith(_OUT_ROOT_PREFIX) and _SHELL_FORBIDDEN.search(cli):
        return False
    if not _SLUG_RE.match(slug) or slug not in cli:
        return False
    if cli.startswith("python3 ops/template/WEEK/"):
        rest = cli[len("python3 ops/template/WEEK/") :]
        script = rest.split()[0]
        if script not in _ALLOWED_FLASH_PY:
            return False
        if script == "ai_stage_emit.py" and "--lock" not in cli:
            return False
        return True
    if cli.startswith(_OUT_ROOT_PREFIX + " "):
        tail = cli[len(_OUT_ROOT_PREFIX) + 1 :].strip()
        if tail.startswith("python3 ops/template/WEEK/"):
            rest = tail[len("python3 ops/template/WEEK/") :]
            script = rest.split()[0] if rest.strip() else ""
            if script in _ALLOWED_FLASH_PY:
                if script == "ai_stage_emit.py" and "--lock" not in cli:
                    return False
                return True
        if tail.startswith("/bin/bash ops/template/WEEK/batch.sh"):
            return True
    return False


def _is_streaming(cli: str) -> bool:
    n = _norm_cli(cli)
    if (
        _is_k01_cli(n)
        or _is_k01_multi_cli(n)
        or _is_l01_cli(n)
        or _is_l01_multi_cli(n)
        or         _NARR_SHELL in n
        or _NARR_SHELL_WEEK in n
        or _WEEK_NARR_SHELL in n
    ):
        return True
    if _FULL_SHELL_WEEK in n and "FULL_PIPELINE=1" in n:
        return True
    if "flash_auto_topic.sh" in n and "FORCE_AUTO_TOPIC=1" in n:
        return True
    if _is_g01_push_cli(n) or _is_g01_pull_cli(n):
        return True
    if _is_g02_push_cli(n) or _is_g02_status_cli(n):
        return True
    if "run_episode.sh" not in n:
        return False
    return True


def _pipeline_log_path(cli: str) -> Path | None:
    from cron_logs import cron_log_path  # noqa: WPS433

    n = _norm_cli(cli)
    if _WEEK_NARR_SHELL in n:
        return cron_log_path("worldlens_auto_week_narration.log")
    if _NARR_SHELL in n or _NARR_SHELL_WEEK in n:
        return cron_log_path("worldlens_auto_narration.log")
    if _FULL_SHELL_WEEK in n:
        return cron_log_path("worldlens_auto_full.log")
    if "run_episode.sh" in n:
        return cron_log_path("worldlens_run_episode.log")
    if "mbp_auto_week_topic" in n or _is_l01_cli(n) or _is_l01_multi_cli(n):
        return cron_log_path("worldlens_auto_week_topic.log")
    if (
        "mbp_auto_topic" in n
        or "flash_auto_topic.sh" in n
        or _is_k01_cli(n)
        or _is_k01_multi_cli(n)
    ):
        return cron_log_path("worldlens_auto_topic.log")
    return None


_WORKFILE_READ_PREFIXES = (
    "goods/week/",
    "ops/template/WEEK/",
    "ops/system/docs/",
    "ops/assets/portraits/",
    "docs/",
    "runs/HANDOFF.md",
    ".cursor/rules/",
)
_WORKFILE_WRITE_PREFIXES = (
    "goods/week/",
    "ops/template/WEEK/prompts/",
)


def _normalize_workfile_rel(raw: str) -> str | None:
    rel = (raw or "").strip().replace("\\", "/").lstrip("/")
    parts = [p for p in rel.split("/") if p and p != "."]
    if any(p == ".." for p in parts):
        return None
    return "/".join(parts) if parts else None


def _path_under_root(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _workfile_path(rel: str, *, write: bool) -> Path | None:
    """邏輯 rel → 實檔。goods/ 可為 symlink（實樹在 OUT 外）仍准讀寫。"""
    norm = _normalize_workfile_rel(rel)
    if not norm:
        return None
    prefs = _WORKFILE_WRITE_PREFIXES if write else _WORKFILE_READ_PREFIXES
    if not any(norm.startswith(p) for p in prefs):
        return None
    path = (OUT / norm).resolve()
    out_r = OUT.resolve()
    if _path_under_root(path, out_r):
        return path
    # goods/ symlink → 實樹跳出 OUT；仍須落在 (OUT/goods) 實根內
    if norm.startswith("goods/"):
        goods_root = (OUT / "goods").resolve()
        if _path_under_root(path, goods_root):
            return path
    return None


def _read_workfile(rel: str) -> dict[str, Any]:
    path = _workfile_path(rel, write=False)
    if path is None:
        return {"ok": False, "error": "path_not_allowed"}
    if not path.is_file():
        return {"ok": False, "error": "missing", "rel": rel}
    try:
        body = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "rel": rel, "body": body}


def _reveal_workfile(rel: str) -> dict[str, Any]:
    path = _workfile_path(rel, write=False)
    if path is None:
        return {"ok": False, "error": "path_not_allowed"}
    if not path.exists():
        return {"ok": False, "error": "missing", "rel": rel}
    if sys.platform != "darwin":
        return {"ok": False, "error": "finder_reveal_mac_only", "rel": rel}
    try:
        if path.is_dir():
            subprocess.run(["open", str(path)], check=False, timeout=30)
        else:
            subprocess.run(["open", "-R", str(path)], check=False, timeout=30)
    except OSError as exc:
        return {"ok": False, "error": str(exc), "rel": rel}
    return {"ok": True, "rel": rel, "kind": "dir" if path.is_dir() else "file"}


def _save_workfile(rel: str, body: str) -> dict[str, Any]:
    path = _workfile_path(rel, write=True)
    if path is None:
        return {"ok": False, "error": "path_not_allowed"}
    # compose／*.json：存檔前必可 parse；成功則 pretty 寫回（減少手改殘渣）
    if path.suffix.lower() == ".json":
        # 常見手誤：w/h 寫成 880% → 先剝 % 再驗
        body_try = re.sub(
            r'("(?:w|h|x|y|z)"\s*:\s*)(\d+(?:\.\d+)?)\s*%',
            r"\1\2",
            body,
        )
        try:
            parsed = json.loads(body_try)
        except json.JSONDecodeError as exc:
            hint = ""
            if "%" in body:
                hint = "｜勿寫 %｜w/h/x/y 須純數字（例 880）"
            return {
                "ok": False,
                "error": "invalid_json",
                "reason": f"{exc.msg} (line {exc.lineno} col {exc.colno}){hint}",
                "rel": rel,
            }
        body = json.dumps(parsed, ensure_ascii=False, indent=2) + "\n"
    norm = _normalize_workfile_rel(rel) or ""
    try:
        if norm.startswith("goods/week/"):
            sys.path.insert(0, str(OUT / "ops" / "template" / "WEEK"))
            from goods_write_archive import write_text as goods_write_text  # noqa: WPS433

            goods_write_text(path, body, note="o25 workfile hand save")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file():
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
                bak = path.with_suffix(path.suffix + f".bak.{stamp}")
                shutil.copy2(path, bak)
            path.write_text(body, encoding="utf-8")
    except OSError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "rel": rel, "bytes": len(body.encode("utf-8"))}


def _read_log_tail(path: Path, *, limit: int = 32_000) -> str:
    if not path.is_file():
        return ""
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    if len(raw) <= limit:
        return raw
    return "…（截斷）\n" + raw[-limit:]


def _job_get(job_id: str) -> dict[str, Any] | None:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return None
        return dict(job)


def _sync_yt_cli(sync_date: str | None, max_videos: int) -> str:
    # O25 按鈕＋confirm＝人手；必帶 --human（禁 cron／無頭省略）
    # 預設全量已知紀錄；sync_date 有值才加日過濾
    day = (sync_date or "").strip()
    parts = [
        f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_yt_records_to_goods.py",
        f"--max-videos {max_videos}",
        "--human",
    ]
    if day and day.lower() not in {"all", "*", "全部"}:
        parts.insert(1, f"--sync-date {day}")
    return " ".join(parts)


def _sync_goods_cli() -> str:
    return f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_goods_to_catalog_sync.py"


def _product_discard_cli(slug: str, note: str) -> str:
    return (
        f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_product_discard.py "
        f"--slug {shlex.quote(slug)} --confirm --note {shlex.quote(note[:480])}"
    )


def _studio_reupload_cli(slug: str, video_id: str, reason: str) -> str:
    base = (
        f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/studio_reupload_prepare.py "
        f"--slug {shlex.quote(slug)}"
    )
    vid = (video_id or "").strip()
    if vid:
        base += f" --video-id {shlex.quote(vid)}"
    note = (reason or "O25 Studio刪片登記").strip()[:240]
    base += f" --reason {shlex.quote(note)}"
    return base


def _sync_discard_cli(slug: str) -> str:
    return (
        f"{_OUT_ROOT_PREFIX} python3 ops/template/WEEK/flash_product_discard.py "
        f"--slug {shlex.quote(slug)} --sync-from-goods"
    )


def _json_job_start(
    job_id: str,
    *,
    slug: str,
    cli: str,
    log_head: str = "",
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "ok": True,
        "async": True,
        "job_id": job_id,
        "slug": slug,
        "cli": cli,
        "status": "running",
        "log": log_head or f"# 已啟動 job {job_id}\n",
    }
    if extra:
        payload.update(extra)
    return payload


def _cancel_job(job_id: str) -> dict[str, Any]:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if not job:
            return {"ok": False, "error": "job_not_found"}
        st = str(job.get("status") or "")
        if st != "running":
            return {
                "ok": False,
                "error": "not_running",
                "status": st or "unknown",
            }
        job["cancel_requested"] = True
        pid = job.get("pid")
    if isinstance(pid, int) and pid > 0:
        try:
            os.killpg(pid, signal.SIGTERM)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                os.kill(pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError, OSError):
                pass
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
        if job and job.get("status") == "running":
            job["status"] = "cancelled"
            job["ok"] = False
            job["exit_code"] = -15
            job["finished_at"] = datetime.now(timezone.utc).isoformat()
    return {"ok": True, "job_id": job_id, "status": "cancelled"}


def _job_payload(job_id: str) -> dict[str, Any] | None:
    job = _job_get(job_id)
    if not job:
        return None
    log_path = _JOBS_DIR / f"{job_id}.log"
    log = _read_log_tail(log_path)
    cli = str(job.get("cli") or "")
    plog = _pipeline_log_path(cli)
    if plog is not None:
        mirror = _read_log_tail(plog, limit=48_000)
        if mirror:
            sep = "\n\n── ~/Library/Logs（產線即時）──\n"
            if log.strip():
                log = log.rstrip() + sep + mirror
            else:
                log = "（主輸出在產線 log；下列為 tail）\n" + sep + mirror
    status = job.get("status") or "running"
    rc = job.get("exit_code")
    ok = job.get("ok")
    terminal = status in ("done", "cancelled")
    out: dict[str, Any] = {
        "ok": ok if terminal else None,
        "async": True,
        "job_id": job_id,
        "status": status,
        "slug": job.get("slug"),
        "cli": job.get("cli"),
        "log": log,
        "exit_code": rc,
    }
    if terminal:
        out["stdout"] = log[-4000:] if log else ""
        if job.get("snapshot"):
            out["snapshot"] = job["snapshot"]
        if job.get("ui_patch"):
            out["ui_patch"] = job["ui_patch"]
    return out


def _start_job(cli: str, slug: str) -> str:
    cli = _norm_cli(cli)
    job_id = (
        datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        + "_"
        + uuid.uuid4().hex[:8]
    )
    _JOBS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = _JOBS_DIR / f"{job_id}.log"
    meta: dict[str, Any] = {
        "id": job_id,
        "slug": slug,
        "cli": cli,
        "status": "running",
        "exit_code": None,
        "ok": None,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    with _JOBS_LOCK:
        _JOBS[job_id] = meta

    def _worker() -> None:
        o25_env = ""
        if "run_episode.sh" in cli:
            o25_env = "export WORLDLENS_O25_EXEC=1 OUT_ROOT=\"$(pwd -L)\" && "
        shell_cmd = f'cd "{OUT}" && export PYTHONUNBUFFERED=1 && {o25_env}{cli}'
        rc = -1
        try:
            plog = _pipeline_log_path(cli)
            with open(log_path, "w", encoding="utf-8") as logf:
                logf.write(f"# O25 job {job_id}\n# cli: {cli}\n")
                if plog is not None:
                    logf.write(f"# 產線 log: {plog}\n")
                logf.write("\n")
                logf.flush()
                popen_args: list[str] = ["/bin/bash", "-lc", shell_cmd]
                if shutil.which("stdbuf"):
                    popen_args = ["stdbuf", "-oL", "-eL", *popen_args]
                proc = subprocess.Popen(
                    popen_args,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    start_new_session=True,
                )
                with _JOBS_LOCK:
                    meta["pid"] = proc.pid
                assert proc.stdout is not None
                size = 0
                truncated = False
                for line in proc.stdout:
                    with _JOBS_LOCK:
                        if meta.get("cancel_requested"):
                            try:
                                os.killpg(proc.pid, signal.SIGTERM)
                            except (ProcessLookupError, PermissionError, OSError):
                                proc.terminate()
                            break
                    if _job_log_skip_line(line):
                        continue
                    if truncated:
                        if _job_log_force_line(line):
                            logf.write(line)
                            logf.flush()
                        continue
                    logf.write(line)
                    logf.flush()
                    size += len(line)
                    if size > _JOB_LOG_MAX:
                        logf.write(
                            "\n[log truncated — ffmpeg 進度略；任務仍執行；重要行仍會寫入]\n"
                        )
                        logf.flush()
                        truncated = True
                rc = proc.wait(timeout=3600)
        except Exception as exc:
            try:
                with open(log_path, "a", encoding="utf-8") as logf:
                    logf.write(f"\n[job error] {exc}\n")
            except OSError:
                pass
            rc = -1
        # 先標 done＋ui_patch（禁等 LIFECYCLE 刷新｜否則製圖完仍卡「執行中」）
        cancelled = bool(meta.get("cancel_requested"))
        with _JOBS_LOCK:
            if cancelled or meta.get("status") == "cancelled":
                meta["status"] = "cancelled"
                meta["ok"] = False
                if meta.get("exit_code") is None:
                    meta["exit_code"] = rc if rc != 0 else -15
            else:
                meta["status"] = "done"
                meta["exit_code"] = rc
                meta["ok"] = rc == 0
                if rc == 0:
                    patch = _ui_patch_from_cli(cli, slug)
                    if patch:
                        meta["ui_patch"] = patch
            meta["finished_at"] = datetime.now(timezone.utc).isoformat()

        if rc == 0 and not cancelled:

            def _bg_refresh() -> None:
                try:
                    with open(log_path, "a", encoding="utf-8") as logf:
                        logf.write("\n[o25] 背景刷新 LIFECYCLE…\n")
                        logf.flush()
                except OSError:
                    pass
                _refresh_o25_after_success(cli, blocking=True)
                post_ui = _post_ui_fields(cli, slug)
                with _JOBS_LOCK:
                    if post_ui.get("snapshot"):
                        meta["snapshot"] = post_ui["snapshot"]
                    if post_ui.get("ui_patch"):
                        meta["ui_patch"] = post_ui["ui_patch"]
                try:
                    with open(log_path, "a", encoding="utf-8") as logf:
                        logf.write("[o25] LIFECYCLE 已刷新\n")
                        logf.flush()
                except OSError:
                    pass

            threading.Thread(target=_bg_refresh, daemon=True).start()

    threading.Thread(target=_worker, daemon=True).start()
    return job_id


def _run_cli_line(cli: str) -> tuple[int, str, str]:
    cli = _norm_cli(cli)
    timeout = (
        3600
        if (
            _is_k01_cli(cli)
            or _is_k01_multi_cli(cli)
            or _is_l01_cli(cli)
            or _is_l01_multi_cli(cli)
            or _NARR_SHELL in cli
            or _WEEK_NARR_SHELL in cli
            or _WRITE_AI_RUN in cli
            or "flash_vertex_topic.py" in cli
            or "flash_vertex_narration.py" in cli
            or "flash_vertex_storyboard.py" in cli
            or "flash_vertex_plates.py" in cli
            or "flash_plates_run.py" in cli
        )
        else 180
    )
    wrapped = f'cd "{OUT}" && {cli}'
    proc = subprocess.run(
        ["/bin/bash", "-lc", wrapped],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    merged = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, proc.stdout or "", merged.strip()


def _external_ai_import_from_staging(
    slug: str, staging: Path, *, note: str = "O25 外 AI 匯入"
) -> dict[str, Any]:
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_external_ai_import import import_allowed, import_cli, run_import  # noqa: WPS433

    ok, reason = import_allowed(slug)
    if not ok:
        return {"ok": False, "error": "import_blocked", "reason": reason}
    sources = _collect_import_sources(staging)
    if not sources:
        return {"ok": False, "error": "no_files", "reason": "out_source 尚無可匯入檔"}
    try:
        out = run_import(
            slug,
            sources,
            note=note,
            staging_dir=staging,
            sync_system=True,
        )
        out["cli"] = import_cli(slug, staging)
        return out
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def _import_from_out_source(slug: str, *, note: str = "O25 out_source 匯入") -> dict[str, Any]:
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_external_ai_import import ensure_out_source  # noqa: WPS433

    staging = ensure_out_source(slug)
    return _external_ai_import_from_staging(slug, staging, note=note)


def _import_week_full_path(
    slug: str, md_path: Path, *, note: str = "O25 WEEK_FULL 導入"
) -> dict[str, Any]:
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_external_ai_import import run_week_full_import  # noqa: WPS433

    try:
        return run_week_full_import(
            slug, md_path, note=note, sync_system=True, do_assemble=True
        )
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}


def _out_source_status(slug: str) -> dict[str, Any]:
    if not _SLUG_RE.match(slug):
        return {"ok": False, "error": "bad_slug"}
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_external_ai_import import (  # noqa: WPS433
        ensure_out_source,
        import_allowed,
        list_out_source_pending,
    )

    ok, reason = import_allowed(slug)
    d = ensure_out_source(slug)
    rel = d.relative_to(OUT).as_posix()
    return {
        "ok": True,
        "slug": slug,
        "import_allowed": ok,
        "import_block_reason": reason,
        "out_source_rel": rel,
        "pending": list_out_source_pending(slug),
    }


def _goods_run_dir(slug: str) -> Path:
    return (OUT / "goods" / "week" / slug.strip()).resolve()


def _panorama_google_prompt(slug: str) -> dict[str, Any]:
    if not _SLUG_RE.match(slug):
        return {"ok": False, "error": "bad_slug"}
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_shot_pieces import out_rel  # noqa: WPS433
    from story_panorama import (  # noqa: WPS433
        build_google_panorama_export,
        list_outsource_prompt_files,
        write_google_panorama_export,
    )

    run = _goods_run_dir(slug)
    if not run.is_dir():
        return {"ok": False, "error": "no_goods", "slug": slug}
    text, narr_rel = build_google_panorama_export(run)
    export_p = write_google_panorama_export(run)
    prompt_files = [
        {"rel": out_rel(p), "name": p.name}
        for p in list_outsource_prompt_files(run)
        if p.is_file()
    ]
    return {
        "ok": True,
        "slug": slug,
        "text": text,
        "narration_rel": narr_rel,
        "export_rel": out_rel(export_p) if export_p.is_file() else "",
        "prompt_files": prompt_files,
    }


def _panorama_google_upload(slug: str, fname: str, raw: bytes) -> dict[str, Any]:
    if not _SLUG_RE.match(slug):
        return {"ok": False, "error": "bad_slug"}
    if not raw or len(raw) < 64:
        return {"ok": False, "error": "empty_upload"}
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_shot_pieces import out_rel  # noqa: WPS433
    from story_panorama import save_google_panorama_upload  # noqa: WPS433

    run = _goods_run_dir(slug)
    if not run.is_dir():
        return {"ok": False, "error": "no_goods", "slug": slug}
    try:
        dest = save_google_panorama_upload(run, raw, filename=fname)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    _refresh_o25_after_success(blocking=True)
    return {
        "ok": True,
        "slug": slug,
        "saved_rel": out_rel(dest),
        "saved_name": dest.name,
    }


def _storyboard_batches_live(slug: str) -> dict[str, Any]:
    """即時列 batches/ 內 .md（給 O25 JS；不必重跑 flash_lifecycle_print）。"""
    if not _SLUG_RE.match(slug):
        return {"ok": False, "error": "bad_slug", "batches": []}
    run = OUT / "goods" / "week" / slug
    batches_dir = run / "deliver" / "storyboard_openart_batches"
    if not run.is_dir():
        return {
            "ok": False,
            "error": "no_goods",
            "slug": slug,
            "batches_dir": f"goods/week/{slug}/deliver/storyboard_openart_batches/",
            "batches": [],
            "count": 0,
        }
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_storyboard_openart import list_batch_rows_from_disk  # noqa: WPS433

    rows = list_batch_rows_from_disk(run, slug)
    return {
        "ok": True,
        "slug": slug,
        "live": True,
        "batches_dir": f"goods/week/{slug}/deliver/storyboard_openart_batches/",
        "batches_dir_exists": batches_dir.is_dir(),
        "batches": rows,
        "count": len(rows),
    }


def _collect_import_sources(staging: Path) -> dict[str, Path]:
    sys.path.insert(0, str(_WEEK_PKG))
    from flash_external_ai_import import IMPORT_FILES  # noqa: WPS433

    found: dict[str, Path] = {}
    if not staging.is_dir():
        return found
    for base, dest in IMPORT_FILES.items():
        direct = staging / base
        if direct.is_file():
            found[dest] = direct
            continue
        for p in staging.rglob(base):
            if p.is_file():
                found[dest] = p
                break
    return found


def _parse_multipart(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    """簡易 multipart 解析（欄位＋上傳檔）｜禁 cgi（Py3.13+ 已移除）。"""
    ctype = handler.headers.get("Content-Type", "")
    if "multipart/form-data" not in ctype:
        return {"error": "multipart_required"}
    bnd_m = re.search(r"boundary=(.+?)(?:\s*;|\s*$)", ctype, flags=re.I)
    if not bnd_m:
        return {"error": "multipart_no_boundary"}
    boundary = bnd_m.group(1).strip().strip('"')
    try:
        n = int(handler.headers.get("Content-Length", "0"))
    except ValueError:
        n = 0
    body = handler.rfile.read(n) if n > 0 else b""
    delim = ("--" + boundary).encode("ascii", errors="replace")
    fields: dict[str, str] = {}
    uploads: list[tuple[str, bytes]] = []
    for chunk in body.split(delim):
        chunk = chunk.strip(b"\r\n")
        if not chunk or chunk == b"--":
            continue
        if chunk.endswith(b"--"):
            chunk = chunk[:-2].rstrip(b"\r\n")
        head_b, sep, rest = chunk.partition(b"\r\n\r\n")
        if not sep:
            continue
        payload = rest.rstrip(b"\r\n")
        headers = head_b.decode("utf-8", errors="replace")
        name_m = re.search(r'name="([^"]+)"', headers, flags=re.I)
        if not name_m:
            continue
        name = name_m.group(1)
        fname_m = re.search(r'filename="([^"]*)"', headers, flags=re.I)
        if fname_m is not None:
            fname = Path(fname_m.group(1) or "").name or name
            uploads.append((fname, payload))
        else:
            fields[name] = payload.decode("utf-8", errors="replace")
    return {"fields": fields, "uploads": uploads}


def _payload_result(
    slug: str, rc: int, stdout: str, merged: str
) -> dict[str, Any]:
    ok = rc == 0
    return {
        "ok": ok,
        "exit_code": rc,
        "stdout": stdout.strip(),
        "log": merged[:4000],
        "slug": slug,
    }


class _ExecHandler(BaseHTTPRequestHandler):
    server_version = "O25LocalExec/0.2"

    def log_message(self, fmt: str, *args: object) -> None:
        if os.environ.get("WORLDLENS_O25_EXEC_LOG") == "1":
            super().log_message(fmt, *args)

    def _cors(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any] | None:
        try:
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n) if n > 0 else b"{}"
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else None
        except (json.JSONDecodeError, ValueError):
            return None

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        job_m = re.match(r"^/v1/job/([a-zA-Z0-9_\-]+)$", self.path.rstrip("/"))
        if job_m:
            payload = _job_payload(job_m.group(1))
            if payload is None:
                self._json(404, {"ok": False, "error": "job_not_found"})
                return
            code = 200 if payload.get("status") == "done" else 202
            self._json(code, payload)
            return
        if self.path.rstrip("/").startswith("/v1/workfile"):
            from urllib.parse import parse_qs

            qs = parse_qs(urlparse(self.path).query)
            rel = (qs.get("rel") or [""])[0].strip()
            if not rel:
                self._json(400, {"ok": False, "error": "rel_required"})
                return
            payload = _read_workfile(rel)
            code = 200 if payload.get("ok") else 404
            self._json(code, payload)
            return
        prompt_m = re.match(r"^/v1/prompt$", self.path.rstrip("/").split("?")[0])
        if prompt_m:
            from urllib.parse import parse_qs

            qs = parse_qs(urlparse(self.path).query)
            part_id = (qs.get("part_id") or [""])[0].strip()
            product = (qs.get("product") or ["week"])[0]
            if not part_id:
                self._json(400, {"ok": False, "error": "part_id_required"})
                return
            try:
                mod, prod = _load_prompt_mod(product)
                self._json(200, {"ok": True, "product": prod, **mod.read_part(part_id)})
            except KeyError:
                self._json(404, {"ok": False, "error": "unknown_part"})
            except OSError as exc:
                self._json(500, {"ok": False, "error": str(exc)})
            return
        if self.path.rstrip("/").startswith("/v1/out_source"):
            from urllib.parse import parse_qs

            qs = parse_qs(urlparse(self.path).query)
            slug = (qs.get("slug") or [""])[0].strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            self._json(200, _out_source_status(slug))
            return
        if self.path.rstrip("/").startswith("/v1/storyboard_batches"):
            from urllib.parse import parse_qs

            qs = parse_qs(urlparse(self.path).query)
            slug = (qs.get("slug") or [""])[0].strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug", "batches": []})
                return
            self._json(200, _storyboard_batches_live(slug))
            return
        if self.path.rstrip("/").startswith("/v1/panorama_google_prompt"):
            from urllib.parse import parse_qs

            qs = parse_qs(urlparse(self.path).query)
            slug = (qs.get("slug") or [""])[0].strip()
            payload = _panorama_google_prompt(slug)
            code = 200 if payload.get("ok") else 400
            self._json(code, payload)
            return
        if self.path.rstrip("/") == "/v1/write_ai_config":
            sys.path.insert(0, str(_WEEK_PKG))
            try:
                from write_ai_config import public_write_ai_state  # noqa: WPS433

                self._json(200, {"ok": True, **public_write_ai_state()})
            except Exception as exc:  # noqa: BLE001
                self._json(
                    500,
                    {"ok": False, "error": f"write_ai_get:{type(exc).__name__}:{exc}"},
                )
            return
        if self.path.rstrip("/") == "/v1/health":
            self._json(
                200,
                {
                    "ok": True,
                    "actions": [
                        "run",
                        "job",
                        "k01",
                        "k00_open_product",
                        "narr_write",
                        "prompt_read",
                        "prompt_save",
                        "prompt_preview",
                        "workfile_read",
                        "workfile_save",
                        "workfile_reveal",
                        "storyboard_batches",
                        "write_ai_config",
                    ],
                    "version": _O25_EXEC_VERSION,
                    "features": {
                        "o25_http_stop": True,
                        "run_episode_upload_only": True,
                        "prompt_editor": True,
                        "prompt_editor_week": True,
                        "workfile_reveal": True,
                        "job_cancel": True,
                        "sync_yt_to_goods_async": True,
                        "run_always_async": True,
                        "admin_jobs_async": True,
                        "external_ai_import": True,
                        "product_discard": True,
                        "video_remake": True,
                        "studio_reupload_prepare": True,
                        "sync_discard_from_goods": True,
                        "sync_goods_to_db": True,
                        "sync_yt_to_goods": True,
                        "storyboard_batches_live": True,
                        "write_ai_config": True,
                    },
                    "scripts": sorted(_ALLOWED_FLASH_PY),
                    "bash": [
                        "ops/cron/mbp_auto_topic.sh",
                        _NARR_SHELL,
                        _WRITE_AI_RUN,
                        "ops/template/WEEK/run_episode.sh",
                    ],
                    "out": str(OUT.name),
                },
            )
            return
        self._json(404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path.rstrip("/")
        if path == "/v1/o25_http/stop":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            from reports_local_http import stop_reports_http  # noqa: WPS433

            rep_ok = stop_reports_http()

            def _stop_self() -> None:
                time.sleep(0.25)
                pid = os.getpid()
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass

            threading.Thread(target=_stop_self, daemon=True).start()
            self._json(
                200,
                {"ok": True, "reports_http": rep_ok, "o25_exec": "stopping"},
            )
            return
        if path == "/v1/write_ai_config":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            provider = str(data.get("provider") or "").strip()
            stage = str(data.get("stage") or "").strip() or None
            note = str(data.get("note") or "maker_switch")[:200]
            sys.path.insert(0, str(_WEEK_PKG))
            try:
                from write_ai_config import save_write_ai_provider  # noqa: WPS433

                state = save_write_ai_provider(provider, stage=stage, note=note)
                self._json(200, {"ok": True, **state})
            except ValueError as exc:
                self._json(400, {"ok": False, "error": str(exc)})
            except Exception as exc:  # noqa: BLE001
                self._json(
                    500,
                    {"ok": False, "error": f"write_ai_set:{type(exc).__name__}:{exc}"},
                )
            return
        job_cancel_m = re.match(r"^/v1/job/([a-zA-Z0-9_\-]+)/cancel$", path)
        if job_cancel_m:
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            payload = _cancel_job(job_cancel_m.group(1))
            code = 200 if payload.get("ok") else 404
            self._json(code, payload)
            return
        if path == "/v1/external_ai_import":
            ctype = self.headers.get("Content-Type", "")
            if "application/json" in ctype:
                data = self._read_json() or {}
                if data.get("confirm") is not True:
                    self._json(400, {"ok": False, "error": "confirm_required"})
                    return
                if data.get("acknowledge_overwrite") is not True:
                    self._json(400, {"ok": False, "error": "acknowledge_overwrite_required"})
                    return
                slug = str(data.get("slug") or "").strip()
                if not _SLUG_RE.match(slug):
                    self._json(400, {"ok": False, "error": "bad_slug"})
                    return
                src = str(data.get("source") or "").strip()
                note = str(data.get("note") or "O25 out_source 匯入")[:280]
                if src == "week_full":
                    path_s = str(data.get("path") or "").strip()
                    if not path_s:
                        self._json(400, {"ok": False, "error": "path_required"})
                        return
                    wf = Path(path_s).expanduser()
                    if not wf.is_file():
                        self._json(400, {"ok": False, "error": "week_full_missing", "path": path_s})
                        return
                    payload = _attach_post_ui(
                        _import_week_full_path(slug, wf, note=note),
                        cli="",
                        slug=slug,
                    )
                    code = 200 if payload.get("ok") else 400
                    self._json(code, payload)
                    return
                if src != "out_source":
                    self._json(400, {"ok": False, "error": "source_out_source_required"})
                    return
                payload = _attach_post_ui(
                    _import_from_out_source(slug, note=note), cli="", slug=slug
                )
                code = 200 if payload.get("ok") else 400
                self._json(code, payload)
                return
            mp = _parse_multipart(self)
            if mp.get("error"):
                self._json(400, {"ok": False, "error": mp["error"]})
                return
            fields = mp.get("fields") or {}
            if fields.get("confirm") not in ("true", "True", "1", True):
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            if fields.get("acknowledge_overwrite") not in ("true", "True", "1", True):
                self._json(400, {"ok": False, "error": "acknowledge_overwrite_required"})
                return
            slug = str(fields.get("slug") or "").strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            uploads = mp.get("uploads") or []
            note = str(fields.get("note") or "O25 外 AI 匯入")[:280]
            week_full_hits = [
                (fname, raw)
                for fname, raw in uploads
                if Path(fname).name.startswith("WEEK_FULL_")
                and Path(fname).suffix.lower() == ".md"
                and raw
            ]
            if week_full_hits:
                if len(week_full_hits) != 1 or len(uploads) != 1:
                    self._json(
                        400,
                        {
                            "ok": False,
                            "error": "week_full_single_file",
                            "hint": "WEEK_FULL 導入僅接受單一 WEEK_FULL_*.md",
                        },
                    )
                    return
                staging = _JOBS_DIR / f"week_full_{uuid.uuid4().hex[:12]}"
                staging.mkdir(parents=True, exist_ok=True)
                wf_name = Path(week_full_hits[0][0]).name
                wf_path = staging / wf_name
                wf_path.write_bytes(week_full_hits[0][1])
                payload = _attach_post_ui(
                    _import_week_full_path(slug, wf_path, note=note),
                    cli="",
                    slug=slug,
                )
                shutil.rmtree(staging, ignore_errors=True)
                code = 200 if payload.get("ok") else 400
                self._json(code, payload)
                return
            if not uploads:
                payload = _attach_post_ui(
                    _import_from_out_source(
                        slug, note=note.replace("外 AI", "out_source")
                    ),
                    cli="",
                    slug=slug,
                )
                code = 200 if payload.get("ok") else 400
                self._json(code, payload)
                return
            staging = _JOBS_DIR / f"import_{uuid.uuid4().hex[:12]}"
            staging.mkdir(parents=True, exist_ok=True)
            allowed_names = {
                "CURRENT.md",
                "narration_v2_hormone.txt",
                "storyboard_memo_v14.md",
                "week_yt_title_desc.txt",
            }
            saved = 0
            for fname, raw in uploads:
                base = Path(fname).name
                if base not in allowed_names or not raw:
                    continue
                (staging / base).write_bytes(raw)
                saved += 1
            if saved == 0:
                shutil.rmtree(staging, ignore_errors=True)
                self._json(400, {"ok": False, "error": "no_allowed_files"})
                return
            payload = _attach_post_ui(
                _external_ai_import_from_staging(slug, staging, note=note),
                cli="",
                slug=slug,
            )
            shutil.rmtree(staging, ignore_errors=True)
            code = 200 if payload.get("ok") else 400
            self._json(code, payload)
            return
        if path == "/v1/panorama_google_upload":
            mp = _parse_multipart(self)
            if mp.get("error"):
                self._json(400, {"ok": False, "error": mp["error"]})
                return
            fields = mp.get("fields") or {}
            if fields.get("confirm") not in ("true", "True", "1", True):
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            slug = str(fields.get("slug") or "").strip()
            uploads = mp.get("uploads") or []
            if not uploads:
                self._json(400, {"ok": False, "error": "file_required"})
                return
            fname, raw = uploads[0]
            payload = _attach_post_ui(
                _panorama_google_upload(slug, fname, raw),
                cli="",
                slug=slug,
            )
            code = 200 if payload.get("ok") else 400
            self._json(code, payload)
            return
        if path == "/v1/product_discard":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            slug = str(data.get("slug") or "").strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            note = str(data.get("note") or "O25 廢棄")[:480]
            cli = _product_discard_cli(slug, note)
            job_id = _start_job(cli, slug)
            self._json(
                202,
                _json_job_start(job_id, slug=slug, cli=cli, extra={"action": "product_discard"}),
            )
            return
        if path == "/v1/studio_reupload_prepare":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            slug = str(data.get("slug") or "").strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            video_id = str(data.get("video_id") or "").strip()
            reason = str(data.get("reason") or "O25 Studio刪片登記").strip()
            cli = _studio_reupload_cli(slug, video_id, reason)
            job_id = _start_job(cli, slug)
            self._json(
                202,
                _json_job_start(
                    job_id,
                    slug=slug,
                    cli=cli,
                    extra={"action": "studio_reupload_prepare"},
                ),
            )
            return
        if path == "/v1/video_remake":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            slug = str(data.get("slug") or "").strip()
            mode = str(data.get("mode") or "").strip().lower()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            if mode not in ("on", "off"):
                self._json(400, {"ok": False, "error": "bad_mode"})
                return
            run = OUT / "goods" / "week" / slug
            if not run.is_dir():
                self._json(400, {"ok": False, "error": "miss_run"})
                return
            note = str(data.get("note") or ("O25 重製" if mode == "on" else "O25 鎖"))[:480]
            sys.path.insert(0, str(OUT / "ops" / "template" / "WEEK"))
            from week_video_remake import (  # noqa: WPS433
                is_remake_mode,
                set_remake_off,
                set_remake_on,
            )

            flag_p = set_remake_on(run, note=note) if mode == "on" else set_remake_off(run, note=note)
            rel = f"goods/week/{slug}/deliver/{flag_p.name}"
            self._json(
                200,
                {
                    "ok": True,
                    "slug": slug,
                    "mode": mode,
                    "remake_mode": is_remake_mode(run),
                    "flag_rel": rel,
                },
            )
            return
        if path == "/v1/sync_goods_to_db":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            cli = _sync_goods_cli()
            job_id = _start_job(cli, _SYNC_GOODS_SLUG)
            self._json(
                202,
                _json_job_start(
                    job_id,
                    slug=_SYNC_GOODS_SLUG,
                    cli=cli,
                    log_head=f"# 已啟動 goods→DB job {job_id}\n",
                    extra={"action": "sync_goods_to_db"},
                ),
            )
            return
        if path == "/v1/sync_yt_to_goods":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            sync_date = str(data.get("sync_date") or "").strip()
            # 空／all＝全部已知紀錄；有值須 YYYY-MM-DD
            if sync_date and sync_date.lower() not in {"all", "*", "全部"}:
                if not _DAY_RE.match(sync_date):
                    self._json(400, {"ok": False, "error": "bad_sync_date"})
                    return
            else:
                sync_date = ""
            max_videos = data.get("max_videos")
            try:
                mv = int(max_videos) if max_videos is not None else 0
            except (TypeError, ValueError):
                self._json(400, {"ok": False, "error": "bad_sync_limits"})
                return
            mv = max(0, min(mv, 2000))
            cli = _sync_yt_cli(sync_date or None, mv)
            job_id = _start_job(cli, _SYNC_YT_SLUG)
            self._json(
                202,
                _json_job_start(
                    job_id,
                    slug=_SYNC_YT_SLUG,
                    cli=cli,
                    log_head=f"# 已啟動 YT 同步 job {job_id}\n",
                    extra={
                        "sync_date": sync_date or "ALL",
                        "max_videos": mv,
                        "action": "sync_yt_to_goods",
                    },
                ),
            )
            return
        if path == "/v1/sync_discard_from_goods":
            data = self._read_json() or {}
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            slug = str(data.get("slug") or "").strip()
            if not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            cli = _sync_discard_cli(slug)
            job_id = _start_job(cli, slug)
            self._json(
                202,
                _json_job_start(
                    job_id,
                    slug=slug,
                    cli=cli,
                    extra={"action": "sync_discard_from_goods"},
                ),
            )
            return
        data = self._read_json()
        if data is None:
            self._json(400, {"ok": False, "error": "bad_json"})
            return
        if path == "/v1/workfile/save":
            rel = str(data.get("rel") or "").strip()
            if not rel:
                self._json(400, {"ok": False, "error": "rel_required"})
                return
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            body = str(data.get("body") if data.get("body") is not None else "")
            slug = ""
            m = re.match(r"goods/week/([^/]+)/", _normalize_workfile_rel(rel) or "")
            if m:
                slug = m.group(1)
            self._json(200, _attach_post_ui(_save_workfile(rel, body), cli="", slug=slug))
            return
        if path == "/v1/reveal":
            rel = str(data.get("rel") or "").strip()
            if not rel:
                self._json(400, {"ok": False, "error": "rel_required"})
                return
            if data.get("confirm") is not True:
                self._json(400, {"ok": False, "error": "confirm_required"})
                return
            payload = _reveal_workfile(rel)
            code = 200 if payload.get("ok") else 404
            self._json(code, payload)
            return
        if path in ("/v1/prompt/save", "/v1/prompt/preview"):
            part_id = str(data.get("part_id") or "").strip()
            if not part_id:
                self._json(400, {"ok": False, "error": "part_id_required"})
                return
            product = str(data.get("product") or "week")
            try:
                mod, prod = _load_prompt_mod(product)
                if path == "/v1/prompt/preview":
                    self._json(200, {"ok": True, **mod.preview_part(part_id)})
                    return
                if data.get("confirm") is not True:
                    self._json(400, {"ok": False, "error": "confirm_required"})
                    return
                body = str(data.get("body") if data.get("body") is not None else "")
                note = str(data.get("note") or f"{prod} prompt儲存")
                self._json(
                    200,
                    _attach_post_ui(
                        mod.write_part(part_id, body, note=note), cli="", slug=""
                    ),
                )
            except KeyError:
                self._json(404, {"ok": False, "error": "unknown_part"})
            except OSError as exc:
                self._json(500, {"ok": False, "error": str(exc)})
            return
        if data.get("confirm") is not True:
            self._json(400, {"ok": False, "error": "confirm_required"})
            return
        slug = str(data.get("slug") or "").strip()
        if path == "/v1/topic_discard":
            self._json(410, {"ok": False, "error": "topic_discard_retired"})
            return
        if path == "/v1/run":
            cli = str(data.get("cli") or "").strip()
            if _is_k01_cli(cli) or _is_k01_multi_cli(cli):
                slug = slug or _K01_SLUG_SENTINEL
            elif _is_open_product_cli(cli):
                slug = slug or _K00_OPEN_PRODUCT_SENTINEL
            elif "flash_manual_ai_bundle.py" in cli and "--step FULL" in cli:
                slug = slug or _K00_OPEN_PRODUCT_SENTINEL
            elif _is_l01_cli(cli) or _is_l01_multi_cli(cli):
                slug = slug or _L01_SLUG_SENTINEL
            elif _is_g01_push_cli(cli):
                slug = slug or _G01_PUSH_SENTINEL
            elif _is_g01_pull_cli(cli):
                slug = slug or _G01_PULL_SENTINEL
            elif _is_g02_push_cli(cli):
                slug = slug or _G02_PUSH_SENTINEL
            elif _is_g02_status_cli(cli):
                slug = slug or _G02_STATUS_SENTINEL
            elif _is_k01_for_slug_cli(cli, slug):
                pass
            elif slug in (
                _K00_OPEN_PRODUCT_SENTINEL,
                _K01_SLUG_SENTINEL,
                _L01_SLUG_SENTINEL,
                _G01_PUSH_SENTINEL,
                _G01_PULL_SENTINEL,
                _G02_PUSH_SENTINEL,
                _G02_STATUS_SENTINEL,
            ):
                pass
            elif not _SLUG_RE.match(slug):
                self._json(400, {"ok": False, "error": "bad_slug"})
                return
            if not _cli_allowed(cli, slug):
                self._json(
                    400,
                    {
                        "ok": False,
                        "error": "cli_not_allowed",
                        "cli": _norm_cli(cli),
                        "slug": slug,
                        "sidecar_version": "0.16",
                    },
                )
                return
        else:
            self._json(404, {"ok": False, "error": "not_found"})
            return

        if path == "/v1/run":
            job_id = _start_job(cli, slug)
            self._json(
                202,
                _json_job_start(
                    job_id,
                    slug=slug,
                    cli=_norm_cli(cli),
                    extra={"action": "run"},
                ),
            )
            return
        self._json(404, {"ok": False, "error": "not_found"})


def run_foreground(*, port: int = DEFAULT_PORT, bind_host: str = DEFAULT_BIND) -> int:
    bind_host = _validate_bind(bind_host)
    httpd = ThreadingHTTPServer((bind_host, port), _ExecHandler)
    _PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    _PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    print(f"o25-exec {bind_host}:{port} pid={os.getpid()}", flush=True)
    if bind_host != "127.0.0.1":
        print(
            "⚠ o25-exec 區網可 POST 白名單 CLI；僅可信網段｜用完 --stop",
            flush=True,
        )
    try:
        httpd.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
        if _PID_FILE.is_file():
            try:
                _PID_FILE.unlink()
            except OSError:
                pass
    return 0


def spawn_if_needed(*, port: int = DEFAULT_PORT, bind_host: str = DEFAULT_BIND) -> str:
    bind_host = _validate_bind(bind_host)
    base = f"http://127.0.0.1:{port}"
    if _port_open("127.0.0.1", port):
        # 僅當 health.out 是本 OUT 才沿用；否則換埠／先 --stop（與 flash 並行時 week=9037）
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5) as sock:
                sock.sendall(
                    (
                        f"GET /v1/health HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n"
                        "Connection: close\r\n\r\n"
                    ).encode()
                )
                raw = b""
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    raw += chunk
                    if len(raw) > 32_000:
                        break
            body = raw.split(b"\r\n\r\n", 1)[1]
            data = json.loads(body.decode("utf-8", errors="replace"))
            health_out = str((data or {}).get("out") or "")
        except Exception:  # noqa: BLE001
            health_out = ""
        if health_out == OUT.name:
            if bind_host != "127.0.0.1":
                print(
                    f"[o25-exec] 埠 {port} 已在用；要區網請先 "
                    "python3 ops/system/o25_local_exec.py --stop 再 --lan",
                    file=sys.stderr,
                    flush=True,
                )
            return base
        raise RuntimeError(
            f"o25-exec 埠 {port} 被其他 out={health_out!r} 佔用｜"
            f"本 OUT={OUT.name} 預設埠={DEFAULT_PORT}｜請換埠或對佔用方 --stop"
        )
    script = Path(__file__).resolve()
    env = os.environ.copy()
    env["WORLDLENS_O25_EXEC_PORT"] = str(port)
    env["WORLDLENS_O25_EXEC_BIND"] = bind_host
    subprocess.Popen(
        [
            sys.executable,
            str(script),
            "--foreground",
            "--bind",
            bind_host,
            "--port",
            str(port),
        ],
        cwd=str(OUT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    for _ in range(80):
        if _port_open("127.0.0.1", port):
            return base
        time.sleep(0.1)
    raise RuntimeError(f"o25-exec {bind_host}:{port} 未起來")


def exec_base_url(*, port: int = DEFAULT_PORT) -> str:
    return f"http://127.0.0.1:{port}"


def main() -> int:
    ap = argparse.ArgumentParser(description="O25 本機白名單執行（過／廢／復活）")
    ap.add_argument("--foreground", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument(
        "--stop-all",
        action="store_true",
        help="停 reports-http + o25-exec（全部 O25 本機 HTTP）",
    )
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument(
        "--bind",
        default=DEFAULT_BIND,
        metavar="HOST",
        help="監聽位址（預設 127.0.0.1；搭配 --open --lan 用 0.0.0.0）",
    )
    ap.add_argument("--lan", action="store_true", help="等同 --bind 0.0.0.0")
    args = ap.parse_args()
    bind_host = "0.0.0.0" if args.lan else args.bind
    try:
        bind_host = _validate_bind(bind_host)
    except ValueError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 2
    if args.stop_all:
        from o25_http_shutdown import stop_all_o25_http  # noqa: WPS433

        result = stop_all_o25_http()
        print(
            "OK all O25 http stopped "
            f"reports={result.get('reports_http')} o25_exec={result.get('o25_exec')}",
            flush=True,
        )
        return 0
    if args.stop:
        stop_o25_exec()
        print("OK o25-exec stopped", flush=True)
        return 0
    if args.foreground:
        return run_foreground(port=args.port, bind_host=bind_host)
    spawn_if_needed(port=args.port, bind_host=bind_host)
    print(exec_base_url(port=args.port), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())