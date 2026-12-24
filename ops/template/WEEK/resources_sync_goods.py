#!/usr/bin/env python3
"""自掃 `resources/` → **複製進 goods**（一次性）；之後 compose **只指集內** `assets/`。

goods 產品資源須獨立完備；`local_ref` 禁止指向 `resources/`（工人 `--materialize-only` 可僅校驗集內檔）。

  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/resources_sync_goods.py \\
    --run goods/week/<slug>
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/resources_sync_goods.py \\
    --run goods/week/<slug> --compose-only
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))

from goods_write_archive import archive_dir_for  # noqa: E402
from portrait_gate import read_run_library_slug, resolve_library_portrait  # noqa: E402
from resources_scan import (  # noqa: E402
    clear_slug_index_cache,
    ext_for_path,
    find_lib_dir,
    find_lib_meta,
    resolve_lib_source,
)

COMPOSE_NAME = "storyboard_compose.v1.json"
RES_PREFIX = "resources/"


def _goods_local_ref(run: Path, rel_under_run: str) -> str:
    """compose 用集內相對路徑（例 assets/storyboard_refs/RES-01.jpg）。"""
    rel_under_run = rel_under_run.lstrip("/")
    return rel_under_run


def _ref_points_outside_goods(ref: str) -> bool:
    ref = (ref or "").strip()
    return ref.startswith(RES_PREFIX) or "/resources/" in ref


def _ext_for_rid(meta: dict[str, Any], rid: str) -> str:
    ref = str(meta.get("local_ref") or "").strip()
    if ref and not ref.startswith("http"):
        suf = Path(ref).suffix
        if suf:
            return suf
    uri = str(meta.get("uri") or "")
    for ext in (".svg", ".png", ".jpg", ".jpeg", ".webp"):
        if uri.lower().split("?", 1)[0].endswith(ext):
            return ext
    return ".jpg"


def _run_path(arg: Path) -> Path:
    run = arg
    if not run.is_absolute():
        run = OUT / run
    return run.resolve()


def _copy_with_archive(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file():
        ad = archive_dir_for(dest)
        ad.mkdir(parents=True, exist_ok=True)
        dest.rename(ad / dest.name)
    shutil.copy2(src, dest)


def _write_episode_meta(
    run: Path,
    ep_dir: Path,
    rid: str,
    primary_name: str,
    *,
    lib_id: str = "",
    lib_meta: Path | None = None,
) -> None:
    meta_dest = ep_dir / f"{rid}.META.md"
    if lib_meta is not None and lib_meta.is_file():
        body = lib_meta.read_text(encoding="utf-8")
        body = body.replace(f"｜{lib_id}", f"｜{rid}", 1) if lib_id else body
        body += (
            f"\n\n---\n**集內：** `resource_id` 以 compose `{rid}` 為準；"
            f" `primary_file`＝`{primary_name}`；"
            f" `lib_id`＝`{lib_id or '—'}`\n"
        )
        meta_dest.write_text(body, encoding="utf-8")
        return
    if meta_dest.is_file():
        return
    stub = (OUT / "resources" / "META.template.md").read_text(encoding="utf-8")
    stub = stub.replace("<resource_id>", rid, 1)
    stub += f"\n**primary_file（集內）：** `{primary_name}`\n"
    meta_dest.write_text(stub, encoding="utf-8")


def sync_portrait(run: Path) -> list[str]:
    """匯報長片：肖像非必。預設 SKIP；僅 --portrait-only 或已有 slug 才嘗試抄庫。"""
    lines: list[str] = []
    slug = read_run_library_slug(run)
    if not slug:
        lines.append("SKIP portrait（匯報不要求｜無 library_slug）")
        return lines
    lib = resolve_library_portrait(slug)
    if lib is None:
        lines.append(f"WARN portrait 缺庫 slug={slug}（不擋產線｜主角不限 top10）")
        return lines
    dest = run / "assets" / "portrait.jpg"
    _copy_with_archive(lib, dest)
    from resources_scan import find_lib_dir, find_lib_meta, lib_id_for_slug  # noqa: WPS433

    lib_id = lib_id_for_slug(slug or "")
    slug_meta = (
        find_lib_meta(lib_id) if lib_id else None
    ) or lib.parent / "META.md"
    pmeta = run / "assets" / "portrait.META.md"
    if slug_meta.is_file():
        body = slug_meta.read_text(encoding="utf-8")
        body = re.sub(
            r"^# 資源說明｜.+$",
            "# 資源說明｜portrait",
            body,
            count=1,
            flags=re.M,
        )
        body = re.sub(
            r"(^\|\s*\*\*resource_id\*\*\s*\|[^|]*\|)\s*[^|]*\|",
            r"\1 `portrait` |",
            body,
            count=1,
            flags=re.M,
        )
        if "**primary_file**" in body:
            body = re.sub(
                r"(^\|\s*\*\*primary_file\*\*\s*\|[^|]*\|)\s*[^|]*\|",
                r"\1 `portrait.jpg` |",
                body,
                count=1,
                flags=re.M,
            )
        pmeta.write_text(body, encoding="utf-8")
        lines.append("OK portrait.META.md（集內 resource_id=portrait）")
    from flash_shot_pieces import out_rel  # noqa: WPS433

    lines.append(f"OK portrait ← {out_rel(lib)}")
    return lines


def materialize_compose_refs(
    run: Path,
    *,
    pull_library: bool = True,
    refresh_from_lib: bool = False,
) -> tuple[list[str], dict[str, Any] | None]:
    lines: list[str] = []
    compose_p = run / "deliver" / COMPOSE_NAME
    if not compose_p.is_file():
        lines.append("SKIP compose（無 storyboard_compose.v1.json）")
        return lines, None
    doc = json.loads(compose_p.read_text(encoding="utf-8"))
    resources = doc.get("resources")
    if not isinstance(resources, dict):
        lines.append("SKIP compose resources 非物件")
        return lines, None
    ep_dir = run / "assets" / "storyboard_refs"
    ep_dir.mkdir(parents=True, exist_ok=True)
    index: list[dict[str, str]] = []
    changed = False
    # plate-only（2026-12-09）：OpenArt 無法合 URI → 剝 RES，禁 MISS 卡门
    dropped = [
        rid
        for rid, meta in list(resources.items())
        if not (
            isinstance(meta, dict)
            and (
                str(meta.get("kind") or "") == "openart_plate"
                or re.match(r"^SHOT-\d+-PLATE$", str(rid), re.I)
            )
        )
    ]
    for rid in dropped:
        resources.pop(rid, None)
        changed = True
        lines.append(f"WARN drop {rid}（compose 禁 RES／URI 疊圖｜不擋產線）")
    for rid, meta in list(resources.items()):
        if not isinstance(meta, dict):
            continue
        kind = str(meta.get("kind") or "")
        if kind == "openart_plate" or re.match(r"^SHOT-\d+-PLATE$", str(rid), re.I):
            continue
        lines.append(f"SKIP {rid}（非 plate｜已略）")
    if changed:
        doc["resources"] = resources
        for sh in doc.get("shots") or []:
            if not isinstance(sh, dict):
                continue
            layers = sh.get("layers")
            if not isinstance(layers, list):
                continue
            sh["layers"] = [
                L
                for L in layers
                if isinstance(L, dict)
                and re.match(r"^SHOT-\d+-PLATE$", str(L.get("rid") or ""), re.I)
            ]
    idx_path = ep_dir / "INDEX.json"
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not lines:
        lines.append("OK compose plate-only（無 RES 可同步）")
    return lines, (doc if changed else None)


def main() -> int:
    ap = argparse.ArgumentParser(description="掃 resources/ → 複製到 goods 集")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--compose-only", action="store_true")
    ap.add_argument("--portrait-only", action="store_true")
    ap.add_argument(
        "--materialize-only",
        action="store_true",
        help="不從 resources/ 拉檔；只校驗集內並改 local_ref 為相對路徑",
    )
    ap.add_argument(
        "--refresh-from-library",
        action="store_true",
        help="compose 已有集內檔仍自 resources/ 依 lib_id 重抄（手動改庫後測試用）",
    )
    args = ap.parse_args()
    clear_slug_index_cache()
    run = _run_path(args.run)
    if not run.is_dir():
        print(f"MISS run {run}", file=sys.stderr)
        return 2

    all_lines: list[str] = []
    doc_changed: dict[str, Any] | None = None
    if not args.compose_only:
        all_lines.extend(sync_portrait(run))
    if not args.portrait_only:
        cref_lines, doc_changed = materialize_compose_refs(
            run,
            pull_library=not args.materialize_only,
            refresh_from_lib=args.refresh_from_library,
        )
        all_lines.extend(cref_lines)

    if doc_changed is not None:
        compose_p = run / "deliver" / COMPOSE_NAME
        from goods_write_archive import write_text  # noqa: WPS433

        write_text(
            compose_p,
            json.dumps(doc_changed, ensure_ascii=False, indent=2) + "\n",
            note="resources_sync_goods",
        )
        from flash_shot_pieces import out_rel  # noqa: WPS433

        all_lines.append(f"OK updated {out_rel(compose_p)}")

    for line in all_lines:
        print(line, flush=True)
    # 僅真 FAIL 退場；MISS／WARN／SKIP（肖像／舊 RES）不挡產線
    if any(line.startswith("FAIL") for line in all_lines):
        return 1
    return 0


sync_compose_refs = materialize_compose_refs  # 相容舊 import

if __name__ == "__main__":
    raise SystemExit(main())