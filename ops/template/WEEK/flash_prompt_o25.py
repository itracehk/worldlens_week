"""O25 工序門牌分檔：讀寫、備份、CLI 預覽（硬｜8766）。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

FLASH_PKG = Path(__file__).resolve().parent
OUT = FLASH_PKG.parent.parent.parent
TZ = ZoneInfo("Asia/Taipei")
_SNAP_DIR = OUT / "runs" / "o25_prompt_edit"

# O25 部件欄 → 主分檔 id（PROMPT_MANIFEST.parts[].id）
STEP_PROMPT_PRIMARY: dict[str, str] = {
    "topic": "topic",
    "narration": "narration",
    "produce": "layout",
    "portrait": "portrait",
    "record_audio": "audio",
    "record_video": "layout",
    "publish_ready": "publish_pass",
    "publish": "publish",
    "thumb": "cover",
    "ops": "ops",
}

STEP_PROMPT_EXTRA: dict[str, list[str]] = {
    "topic": ["whitelist", "topic_pass"],
    "narration": ["banned", "narration_pass"],
    "produce": ["storyboard", "layout", "portrait", "res_public", "tts", "lyrics"],
    "portrait": ["storyboard", "layout", "res_public", "portrait"],
    "record_audio": ["tts"],
    "record_video": ["lyrics"],
    "publish_ready": [],
    "publish": [],
    "thumb": [],
    "ops": [],
}


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    sys.path.insert(0, str(FLASH_PKG))
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


def _manifest() -> dict[str, Any]:
    sys.path.insert(0, str(FLASH_PKG))
    from flash_prompt_io import load_manifest  # noqa: WPS433

    return load_manifest()


def _part_row(part_id: str) -> dict[str, Any] | None:
    for p in _manifest().get("parts") or []:
        if str(p.get("id") or "") == part_id:
            return p
    return None


def part_ids_valid() -> set[str]:
    return {str(p.get("id") or "") for p in _manifest().get("parts") or [] if p.get("id")}


def step_prompt_index() -> list[dict[str, Any]]:
    """供 O25 表頭嵌入：每工序主分檔＋附檔。"""
    rows: list[dict[str, Any]] = []
    for step, part_id in STEP_PROMPT_PRIMARY.items():
        row = _part_row(part_id) or {}
        extras = []
        for eid in STEP_PROMPT_EXTRA.get(step) or []:
            er = _part_row(eid)
            if er:
                extras.append(
                    {
                        "id": eid,
                        "label": er.get("label") or eid,
                        "file": er.get("file"),
                        "command": er.get("command") or "",
                    }
                )
        rows.append(
            {
                "step": step,
                "part_id": part_id,
                "label": row.get("label") or part_id,
                "file": row.get("file"),
                "command": row.get("command") or "",
                "lifecycle": row.get("lifecycle") or "",
                "extras": extras,
            }
        )
    return rows


def _part_path(part_id: str) -> Path:
    row = _part_row(part_id)
    if not row:
        raise KeyError(part_id)
    rel = str(row.get("file") or "").strip()
    if not rel:
        raise KeyError(part_id)
    return FLASH_PKG / rel


def read_part(part_id: str) -> dict[str, Any]:
    if part_id not in part_ids_valid():
        raise KeyError(part_id)
    path = _part_path(part_id)
    body = path.read_text(encoding="utf-8") if path.is_file() else ""
    row = _part_row(part_id) or {}
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return {
        "product": "week",
        "part_id": part_id,
        "label": row.get("label") or part_id,
        "file_rel": _rel(path),
        "body": body,
        "sha256": digest,
        "deprecated": bool(row.get("deprecated")),
    }


def _file_snapshot(path: Path, part_id: str) -> str:
    stamp = datetime.now(TZ).strftime("%Y-%m-%d_%H%M%S")
    _SNAP_DIR.mkdir(parents=True, exist_ok=True)
    snap = _SNAP_DIR / f"{stamp}_{part_id}.md.bak"
    if path.is_file():
        snap.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    else:
        snap.write_text("", encoding="utf-8")
    return _rel(snap)


def write_part(part_id: str, body: str, *, note: str = "") -> dict[str, Any]:
    if part_id not in part_ids_valid():
        raise KeyError(part_id)
    path = _part_path(part_id)
    snap_rel = _file_snapshot(path, part_id)
    sys.path.insert(0, str(OUT / "ops" / "system"))
    from entity_backup import backup_one  # noqa: WPS433

    n = note or f"O25 prompt編輯｜{part_id}"
    bkp = backup_one("product", "week", "匯報", note=n, force=False) or {}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    new_digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    _refresh_lifecycle()
    return {
        "ok": True,
        "product": "week",
        "part_id": part_id,
        "file_rel": _rel(path),
        "sha256": new_digest,
        "file_snapshot_rel": snap_rel,
        "entity_backup_id": bkp.get("backup_id"),
        "entity_backup_rel": bkp.get("backup_rel"),
    }


def _refresh_lifecycle() -> None:
    script = FLASH_PKG / "flash_lifecycle_refresh.py"
    if not script.is_file():
        return
    subprocess.run(
        [sys.executable, str(script)],
        cwd=str(OUT),
        capture_output=True,
        text=True,
        timeout=180,
    )


def _run_cli_preview(cli: str, *, timeout: int = 120) -> tuple[int, str]:
    wrapped = f'cd "{OUT}" && {cli}'
    try:
        proc = subprocess.run(
            ["/bin/bash", "-lc", wrapped],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        out = (proc.stdout or "") + (proc.stderr or "")
        return proc.returncode, out
    except subprocess.TimeoutExpired:
        return -1, "（逾時）"


def preview_part(part_id: str) -> dict[str, Any]:
    if part_id not in part_ids_valid():
        raise KeyError(part_id)
    sys.path.insert(0, str(FLASH_PKG))
    from flash_prompt_io import read_stage  # noqa: WPS433

    blocks: list[dict[str, Any]] = []
    stage_cli = (
        'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/flash_prompt_io.py '
        f"--stage {part_id}"
    )
    rc, out = _run_cli_preview(stage_cli)
    blocks.append(
        {
            "label": f"flash_prompt_io --stage {part_id}",
            "cli": stage_cli,
            "exit_code": rc,
            "text": out.strip() or read_stage(part_id, strip_header=False),
        }
    )
    if part_id == "topic":
        sys.path.insert(0, str(FLASH_PKG / "cron"))
        from flash_auto_topic_agent import k01_prompt_promt_body  # noqa: WPS433

        blocks.append(
            {
                "label": "K01｜compose_plain_for_agents（無頭實讀）",
                "cli": "（內建 Python｜mbp_auto_topic_agent.k01_prompt_promt_body）",
                "exit_code": 0,
                "text": k01_prompt_promt_body(),
            }
        )
    elif part_id == "narration":
        sys.path.insert(0, str(FLASH_PKG / "cron"))
        from flash_auto_topic_agent import build_narration_prompt  # noqa: WPS433

        sample = build_narration_prompt(
            run_slug="SAMPLE_SLUG",
            run_rel="goods/week/SAMPLE_SLUG",
        )
        blocks.append(
            {
                "label": "K03｜build_narration_prompt（範例 slug）",
                "cli": "（內建 Python｜flash_auto_topic_agent.build_narration_prompt）",
                "exit_code": 0,
                "text": sample,
            }
        )
    return {"product": "week", "part_id": part_id, "blocks": blocks}


def prompt_index_json() -> str:
    return json.dumps(step_prompt_index(), ensure_ascii=False, separators=(",", ":"))