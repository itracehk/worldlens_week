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
    lines: list[str] = []
    slug = read_run_library_slug(run)
    if not slug:
        lines.append("SKIP portrait（無 portrait_library_slug.txt）")
        return lines
    lib = resolve_library_portrait(slug)
    if lib is None:
        lines.append(f"MISS portrait slug={slug}")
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
    for rid, meta in list(resources.items()):
        if not isinstance(meta, dict):
            continue
        kind = str(meta.get("kind") or "")
        if kind == "openart_plate":
            continue
        lib_id = str(meta.get("lib_id") or "").strip()
        ref = str(meta.get("local_ref") or "").strip()
        ext = _ext_for_rid(meta, rid)
        ep_copy = ep_dir / f"{rid}{ext}"
        src: Path | None = None
        if ep_copy.is_file() and not (refresh_from_lib and pull_library and lib_id):
            src = ep_copy
        elif ref and not ref.startswith("http") and not _ref_points_outside_goods(ref):
            for c in (run / ref, OUT / ref):
                if c.is_file():
                    src = c
                    break
        if pull_library and lib_id and (src is None or refresh_from_lib):
            lib_src = resolve_lib_source(lib_id)
            if lib_src is None:
                lines.append(f"MISS lib_id={lib_id} rid={rid}")
                continue
            ext = ext_for_path(lib_src)
            ep_copy = ep_dir / f"{rid}{ext}"
            _copy_with_archive(lib_src, ep_copy)
            src = ep_copy
            from flash_shot_pieces import out_rel  # noqa: WPS433

            lines.append(f"OK {rid} copied ← {out_rel(lib_src)}")
        elif src is None:
            if ref and _ref_points_outside_goods(ref):
                lines.append(f"MISS {rid}（local_ref 仍指 resources/；跑 sync 或手動放入 {ep_dir.name}/）")
            else:
                lines.append(f"MISS {rid}（無集內檔）")
            continue
        elif pull_library and src != ep_copy and src.is_file():
            _copy_with_archive(src, ep_copy)
            src = ep_copy
        if not ep_copy.is_file():
            lines.append(f"MISS {rid}（無集內檔可校驗）")
            continue
        from compose_resource_id import (  # noqa: WPS433
            file_content_md5,
            is_content_lib_id,
            is_legacy_lib_id,
        )

        content_md5 = file_content_md5(ep_copy)
        lid = str(meta.get("lib_id") or "").strip().lower()
        if is_content_lib_id(lid):
            if lid != content_md5:
                lines.append(
                    f"FAIL {rid} lib_id={lid} ≠ 檔案 md5={content_md5}（錯檔／掛庫不符）"
                )
        else:
            if is_legacy_lib_id(lid):
                lines.append(f"WARN {rid} 舊 lib_id={lid} → 改為 md5 {content_md5}")
            meta["lib_id"] = content_md5
            lib_id = content_md5
            changed = True
        local_ref = _goods_local_ref(run, f"assets/storyboard_refs/{ep_copy.name}")
        if meta.get("local_ref") != local_ref:
            meta["local_ref"] = local_ref
            changed = True
        meta.pop("global_ref", None)
        lib_meta = find_lib_meta(lib_id) if lib_id else None
        if lib_meta is None and lib_id:
            folder = find_lib_dir(lib_id)
            if folder is not None:
                cand = folder / "META.md"
                if cand.is_file():
                    lib_meta = cand
        _write_episode_meta(
            run,
            ep_dir,
            rid,
            ep_copy.name,
            lib_id=lib_id,
            lib_meta=lib_meta,
        )
        index.append(
            {
                "rid": rid,
                "lib_id": lib_id or "",
                "local_ref": local_ref,
                "copied_from": lib_id or "",
            }
        )
        if src == ep_copy:
            lines.append(f"OK {rid} local {local_ref}")
    idx_path = ep_dir / "INDEX.json"
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return lines, doc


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
    if any(line.startswith("MISS") for line in all_lines):
        return 1
    return 0


sync_compose_refs = materialize_compose_refs  # 相容舊 import

if __name__ == "__main__":
    raise SystemExit(main())