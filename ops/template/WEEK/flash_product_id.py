"""產品ID 正本（手動 chat ＝ 自動無頭）。

- **產品ID**＝`WEEK_CATALOG.items` 鍵＝`goods/week/<id>` 末段
- 口令：`快訊*｜產品ID <id>`
- 殼：環境變數 `WEEK_RUN_SLUG`（未設則 `flash_run_slug_allocate`）
"""
from __future__ import annotations

ENV_VAR = "WEEK_RUN_SLUG"
CHAT_LABEL = "產品ID"
RUN_REL_TEMPLATE = "goods/week/{slug}"


def chat_token(slug: str) -> str:
    return f"{CHAT_LABEL} {slug.strip()}"


def chat_cmd(cmd: str, slug: str) -> str:
    """例：快訊寫文稿｜產品ID 2026-11-28_celeb-…"""
    return f"{cmd.strip()}｜{chat_token(slug)}"


def out_root_prefix() -> str:
    return 'OUT_ROOT="$(pwd -L)"'


def cli_allocate() -> str:
    return "python3 ops/template/WEEK/flash_run_slug_allocate.py"


def chat_open_product() -> str:
    return "快訊開產品"


def cli_open_product() -> str:
    return f"{out_root_prefix()} python3 ops/template/WEEK/flash_open_product.py"


def cli_k01_for_slug(slug: str) -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} WEEK_RUN_SLUG={s} '
        "FORCE_AUTO_TOPIC=1 /bin/bash ops/template/WEEK/cron/flash_auto_topic.sh"
    )


def cli_k01_auto() -> str:
    return (
        f"{out_root_prefix()} FORCE_AUTO_TOPIC=1 "
        "/bin/bash ops/template/WEEK/cron/flash_auto_topic.sh"
    )


def cli_k01_auto_with_slug() -> str:
    return (
        f"{out_root_prefix()} WEEK_RUN_SLUG=$({cli_allocate()}) "
        "FORCE_AUTO_TOPIC=1 /bin/bash ops/template/WEEK/cron/flash_auto_topic.sh"
    )


def cli_k02_lock(slug: str) -> str:
    s = slug.strip()
    return (
        "python3 ops/template/WEEK/ai_stage_emit.py --stage topic --lock "
        f'--slug {s} --note "鎖題"'
    )


def cli_k03(slug: str) -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} WEEK_RUN_SLUG={s} '
        "/bin/bash ops/template/WEEK/cron/flash_auto_narration_once.sh"
    )


def cli_k04_pass(slug: str) -> str:
    s = slug.strip()
    return (
        f"python3 ops/template/WEEK/flash_narration_pass.py --slug {s} "
        '--note "文稿過"'
    )


def run_rel(slug: str) -> str:
    s = slug.strip()
    return RUN_REL_TEMPLATE.format(slug=s)


def cli_k05_public(slug: str) -> str:
    return f"python3 ops/template/WEEK/flash_prepare_public.py --run {run_rel(slug)}"


def cli_resources_sync_goods(slug: str, *, refresh: bool = False) -> str:
    """本集畫面元素：自 resources/ 抄入 goods（分鏡 RES＋頭像）。"""
    extra = " --refresh-from-library" if refresh else ""
    return (
        f"{out_root_prefix()} python3 ops/template/WEEK/resources_sync_goods.py "
        f"--run {run_rel(slug)}{extra}"
    )


def cli_k06_custom(slug: str) -> str:
    return f"python3 ops/template/WEEK/flash_prepare_custom.py --run {run_rel(slug)}"


def cli_portrait_intake(slug: str, library_slug: str = "<lib>") -> str:
    """OpenArt 新人頭後入庫（需 --history-id）。"""
    lib = library_slug.strip() or "<lib>"
    return (
        f"python3 ops/template/WEEK/portrait_intake.py --slug {lib} "
        f"--run {run_rel(slug)} --history-id <openart_id> --credits <n>"
    )


def cli_m01_audio(slug: str) -> str:
    rel = run_rel(slug)
    return f'{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh {rel} --audio-only'


def cli_m00_produce(slug: str) -> str:
    rel = run_rel(slug)
    return f'{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh {rel}'


def cli_m10_video(slug: str) -> str:
    rel = run_rel(slug)
    return f'{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh {rel} --video-only'


def cli_week_capcut(slug: str, *flags: str) -> str:
    """匯報 P05｜week_capcut_worker（逐鏡／合併／試剪）。"""
    rel = run_rel(slug)
    tail = " ".join(f for f in flags if f)
    base = (
        f"{out_root_prefix()} python3 ops/template/WEEK/week_capcut_worker.py "
        f"--run {rel}"
    )
    return f"{base} {tail}".rstrip() if tail else base


def cli_week_shot_audio(slug: str, *flags: str) -> str:
    """匯報 M01｜week_shot_audio_worker（分鏡口播／合併）。"""
    rel = run_rel(slug)
    tail = " ".join(f for f in flags if f)
    base = (
        f"{out_root_prefix()} python3 ops/template/WEEK/week_shot_audio_worker.py "
        f"--run {rel}"
    )
    return f"{base} {tail}".rstrip() if tail else base


def cli_part_archive(slug: str, part: str, note: str = "redo") -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/flash_part_archive.py '
        f'--slug {s} --part {part.strip()} --note "{note}"'
    )


def cli_produce_pass(slug: str, stage: str, note: str = "human_pass") -> str:
    """（廢）相容舊鏈；指向 part_archive。"""
    part = {"res_custom": "portrait", "audio": "audio", "video": "video"}.get(
        stage.strip(), "audio"
    )
    return cli_part_archive(slug, part, note=note or "redo")


def cli_k07_publish_pass(slug: str) -> str:
    s = slug.strip()
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/flash_publish_pass.py '
        f'--slug {s} --note "成片過"'
    )


def m02_default_channel_key(
    slug: str,
    item: dict | None = None,
    *,
    product_code: str = "快訊",
) -> str:
    """⑦快訊發佈預設＝upload_config.targets[0]（非庫殘欄、非 legacy A）。"""
    try:
        import sys
        from pathlib import Path

        ops = Path(__file__).resolve().parents[2] / "system"
        if str(ops) not in sys.path:
            sys.path.insert(0, str(ops))
        from channel_registry import upload_config_targets  # noqa: WPS433

        pcode = "flash" if product_code == "快訊" else "week"
        keys = upload_config_targets(pcode)
        if keys:
            return str(keys[0]).strip()
    except Exception:
        pass
    return publish_channel_key(slug, item, fallback="dahang_kuaixun")


def publish_channel_key(
    slug: str,
    item: dict | None = None,
    *,
    fallback: str = "<channel_key>",
) -> str:
    """單集發佈頻道鍵（庫欄位 → channel_registry 解析）。"""
    if item and isinstance(item, dict):
        for field in ("publish_channel_id", "channel_key"):
            v = str(item.get(field) or "").strip()
            if v:
                return v
    s = slug.strip()
    if not s or "<" in s:
        return fallback
    try:
        import sys
        from pathlib import Path

        ops = Path(__file__).resolve().parents[2] / "system"
        if str(ops) not in sys.path:
            sys.path.insert(0, str(ops))
        from channel_registry import resolve_for_flash_run  # noqa: WPS433

        rec = resolve_for_flash_run(s)
        key = str(rec.get("id") or "").strip()
        return key or fallback
    except Exception:
        return fallback


def publish_channel_preview(channel_ref: str) -> dict[str, str]:
    """CLI --channel 參數 → 登錄庫對帳（O25 確認框）。"""
    ref = (channel_ref or "").strip()
    if not ref:
        return {"ref": "", "error": "empty_channel_ref"}
    try:
        import sys
        from pathlib import Path

        ops = Path(__file__).resolve().parents[2] / "system"
        if str(ops) not in sys.path:
            sys.path.insert(0, str(ops))
        from channel_registry import (  # noqa: WPS433
            channel_ref_to_key,
            format_publish_banner,
            get_channel,
        )

        key = channel_ref_to_key(ref)
        rec = get_channel(key)
        handle = (
            str(rec.get("studio_handle_legacy") or "").strip()
            or str(rec.get("handle") or "").strip()
        )
        banner_rec = {**rec, "resolved_from": "cli_override"}
        return {
            "ref": ref,
            "channel_key": key,
            "slot": str(rec.get("slot") or ""),
            "label": str(rec.get("label") or ""),
            "handle": handle,
            "youtube_channel_id": str(rec.get("youtube_channel_id") or ""),
            "gmail": str(rec.get("gmail") or ""),
            "secrets_uri": str(rec.get("secrets_uri") or ""),
            "banner": format_publish_banner(banner_rec),
        }
    except Exception as ex:
        return {"ref": ref, "error": f"{type(ex).__name__}: {ex}"}


def cli_m02_publish(slug: str, channel_key: str | None = None) -> str:
    """M02 單集上載（禁無參數 queue_worker 全隊列）。"""
    s = slug.strip()
    rel = run_rel(s)
    ck = (channel_key or "").strip() or m02_default_channel_key(s)
    return (
        f"{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh "
        f"{rel} --upload-only --channel {ck}"
    )


def cli_m02_publish_multi(slug: str, channel_refs: str) -> str:
    """M02 多頻道（逗號分隔鍵／A／B，例 dahang_kuaixun,xiaomishu）。"""
    s = slug.strip()
    rel = run_rel(s)
    refs = ",".join(x.strip() for x in (channel_refs or "").split(",") if x.strip())
    if not refs:
        raise ValueError("channel_refs empty")
    return (
        f"{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh "
        f"{rel} --upload-only --channel {refs}"
    )


def cli_m02_publish_config_targets(slug: str) -> str:
    """M02 依 upload_config.targets 逐頻道上載（不帶 --channel）。"""
    s = slug.strip()
    rel = run_rel(s)
    return (
        f"{out_root_prefix()} /bin/bash ops/template/WEEK/run_episode.sh "
        f"{rel} --upload-only"
    )


def cli_k04_pass_chat_only_hint() -> str:
    return "〔閘門口令｜或 CLI K04〕"


def cli_emit_narration(slug: str, note: str = "文稿寫完") -> str:
    s = slug.strip()
    return (
        f"python3 ops/template/WEEK/ai_stage_emit.py --stage narration "
        f'--slug {s} --note "{note}"'
    )


def cli_w01(*, slug: str = "", write_only: bool = True) -> str:
    wo = "1" if write_only else "0"
    tail = (
        f"FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 FLASH_WRITE_ONLY={wo} "
        "/bin/bash ops/template/WEEK/cron/flash_auto_full_once.sh"
    )
    if slug.strip():
        return f"{out_root_prefix()} WEEK_RUN_SLUG={slug.strip()} {tail}"
    return f"{out_root_prefix()} {tail}"


def cli_w01_auto_slug(write_only: bool = True) -> str:
    wo = "1" if write_only else "0"
    return (
        f"{out_root_prefix()} WEEK_RUN_SLUG=$({cli_allocate()}) "
        f"FORCE_AUTO_TOPIC=1 FULL_PIPELINE=1 FLASH_WRITE_ONLY={wo} "
        "/bin/bash ops/template/WEEK/cron/flash_auto_full_once.sh"
    )


def local_cli_write_script() -> str:
    """菜單｜快訊寫文稿：自動配號＋定題兩行合一表述。"""
    return (
        "# 統一：WEEK_RUN_SLUG＝產品ID（未設＝殼自動配）\n"
        f"{cli_k03('<slug>')}\n"
        f"# 或 chat：{chat_cmd('快訊寫文稿', '<slug>')}"
    )


def local_cli_write_chain() -> str:
    return (
        "# 新題（殼自動配產品ID）\n"
        f"{cli_w01()}\n"
        "# 多機先配號\n"
        f"{cli_w01_auto_slug()}\n"
        "# 已定題\n"
        f"{cli_w01(slug='<slug>')}"
    )


def cli_manual_ai_bundle(slug: str, *, step: str = "K01") -> str:
    s = slug.strip()
    st = (step or "K01").strip().upper()
    return (
        f'{out_root_prefix()} python3 ops/template/WEEK/flash_manual_ai_bundle.py '
        f"--slug {s} --step {st} --write"
    )


_DEPLOY_SYNC_SHELL = "ops/system/week_deploy_sync.sh"
_DEPLOY_SYNC_DEST = "../worldlens_week_DEPLOY"


def cli_sync_deploy() -> str:
    """O26｜同步DEPLOY｜主庫→本機發佈目錄＋zip（禁 goods／產品 DB）。"""
    return (
        f"{out_root_prefix()} /bin/bash {_DEPLOY_SYNC_SHELL} {_DEPLOY_SYNC_DEST} --zip"
    )


def cli_g01_push_all() -> str:
    """G01a｜手動上載可公開文稿→GitHub（失敗只 skip）。"""
    return (
        f"{out_root_prefix()} python3 ops/template/WEEK/flash_g01_docs.py --push-all"
    )


def cli_g01_pull_all() -> str:
    """G01b｜手動下傳 GitHub 文稿→goods（--force｜手改遠端後覆寫）。"""
    return (
        f"{out_root_prefix()} python3 ops/template/WEEK/flash_g01_docs.py "
        "--pull-all --force"
    )


def cli_g02_push() -> str:
    """G02a｜工作區推 GitHub（itracehk/worldlens_week｜≠文稿）。"""
    return (
        f"{out_root_prefix()} python3 ops/template/WEEK/flash_g02_workspace.py --push"
    )


def cli_g02_status() -> str:
    """G02b｜工作區版控狀態。"""
    return (
        f"{out_root_prefix()} python3 ops/template/WEEK/flash_g02_workspace.py --status"
    )


def local_cli_topic() -> str:
    """口令表 K01／O25 方式 B 預設：單行可貼終端（禁與多機行併貼，會連跑兩次）。"""
    return cli_k01_auto()


def local_cli_topic_multi() -> str:
    """多機並行：先配號再選題（與方式 B 二選一）。"""
    return cli_k01_auto_with_slug()


def write_note(slug: str) -> str:
    return (
        f"{CHAT_LABEL}＝{slug}｜每次寫稿收尾必「文稿寫完」"
        "（ai_stage_emit narration→event_log＋archive 副本；不寄 PM）。"
        "≠「文稿過」—放行只點【過】／K04。"
        "K03＝flash_auto_narration_once；W01＝flash_auto_full_once。"
    )