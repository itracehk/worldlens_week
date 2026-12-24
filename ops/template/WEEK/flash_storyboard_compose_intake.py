#!/usr/bin/env python3
"""P05｜分鏡合成機械軸：校驗、Commons 入庫、回寫 local_ref。

正本 schema：`prompts/分鏡合成機械軸.md`

  python3 ops/template/WEEK/flash_storyboard_compose_intake.py --slug <id> --validate
  python3 ops/template/WEEK/flash_storyboard_compose_intake.py --slug <id> --intake
  python3 ops/template/WEEK/flash_storyboard_compose_intake.py --slug <id> --bootstrap-from-memo
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
SCHEMA = "worldlens.storyboard_compose/v1"
COMPOSE_NAME = "storyboard_compose.v1.json"
MEMO_NAME = "storyboard_memo_v14.md"
FENCE_RE = re.compile(
    r"```storyboard-compose\s*\n(\{[\s\S]*?\})\s*\n```",
    re.M,
)
SHOT_HEAD = re.compile(
    r"^##\s*分鏡\s*(\d+)\s*｜(.+?)\s*[（(](\d{1,2}):(\d{2})\s*[–\-—]\s*(\d{1,2}):(\d{2})",
    re.M,
)
RES_LINE = re.compile(
    r"^\s*-\s*`(RES-\d+)`[^`]*：`(https?://[^`]+)`",
    re.M,
)
TIME_INLINE = re.compile(r"`(\d{2}):(\d{2})`")


def _mmss(mm: str, ss: str) -> str:
    return f"{int(mm):02d}:{int(ss):02d}.000"


def _slug_dir(slug: str) -> Path:
    return OUT / "goods" / "week" / slug


def _compose_path(slug: str) -> Path:
    return _slug_dir(slug) / "deliver" / COMPOSE_NAME


def _global_ref_dir(key: str) -> Path:
    """新資源夾＝`resources/RES-NNNN`（lib_id）或 `resources/<reuse_key>`（下載兜底）。"""
    key = (key or "").strip()
    from resources_scan import normalize_lib_id  # noqa: WPS433

    lib = normalize_lib_id(key)
    if lib:
        return OUT / "resources" / lib
    return OUT / "resources" / key


def _episode_ref_dir(slug: str) -> Path:
    return _slug_dir(slug) / "assets" / "storyboard_refs"


def _load_json_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def extract_compose_from_memo(memo: Path) -> dict[str, Any] | None:
    text = memo.read_text(encoding="utf-8", errors="replace")
    m = FENCE_RE.search(text)
    if not m:
        return None
    return json.loads(m.group(1))


def bootstrap_from_memo(slug: str) -> dict[str, Any]:
    run = _slug_dir(slug)
    memo = run / "deliver" / MEMO_NAME
    if not memo.is_file():
        from flash_shot_pieces import out_rel  # noqa: WPS433

        raise ValueError(f"MISS {out_rel(memo)}")
    text = memo.read_text(encoding="utf-8", errors="replace")
    resources: dict[str, Any] = {}
    for m in RES_LINE.finditer(text):
        rid, uri = m.group(1), m.group(2).strip()
        resources[rid] = {
            "reuse_key": _reuse_key_from_uri(uri),
            "kind": "commons",
            "uri": uri,
            "title": rid,
        }
    shots: list[dict[str, Any]] = []
    for m in SHOT_HEAD.finditer(text):
        num = int(m.group(1))
        name = m.group(2).strip()
        t0 = _mmss(m.group(3), m.group(4))
        t1 = _mmss(m.group(5), m.group(6))
        plate = f"SHOT-{num:02d}-PLATE"
        resources[plate] = {
            "reuse_key": f"openart-{slug}-shot-{num:02d}",
            "kind": "openart_plate",
            "uri": f"deliver/storyboard_frames/shot_{num:02d}.jpg",
            "title": f"鏡{num} AI 主盤",
        }
        layers: list[dict[str, Any]] = [
            {
                "rid": plate,
                "z": 10,
                "in": {"at": t0, "effect": "fade", "dur_sec": 0.3},
                "out": {"at": t1, "effect": "cut", "dur_sec": 0},
            }
        ]
        # 粗抽：本分鏡段落內的 RES 與 inline 時間
        start, end = m.start(), m.end()
        nxt = SHOT_HEAD.search(text, m.end())
        chunk = text[end : nxt.start() if nxt else len(text)]
        layer2_at = ""
        m2 = re.search(r"圖層\s*2[^`\n]*`(\d{2}):(\d{2})`", chunk)
        if m2:
            layer2_at = _mmss(m2.group(1), m2.group(2))
        for rm in re.finditer(r"`(RES-\d+)`", chunk):
            rid = rm.group(1)
            if rid not in resources:
                continue
            tm = TIME_INLINE.search(chunk[max(0, rm.start() - 120) : rm.start() + 80])
            if layer2_at and rid in chunk[: chunk.find("##", 1) or len(chunk)]:
                at = layer2_at
            elif tm:
                at = _mmss(tm.group(1), tm.group(2))
            else:
                at = t0
            layers.append(
                {
                    "rid": rid,
                    "z": 20,
                    "anchor": "top-right",
                    "in": {"at": at, "effect": "fade", "dur_sec": 0.5},
                    "out": {"at": t1, "effect": "fade", "dur_sec": 0.3},
                }
            )
        shots.append({"id": num, "name": name, "t0": t0, "t1": t1, "layers": layers})
    return {
        "schema": SCHEMA,
        "slug": slug,
        "bootstrap_note": "from_memo_heuristic｜人眼補 effect／anchor",
        "canvas": {"w": 1920, "h": 1080, "bg": "#F6F3EC", "fps": 25},
        "resources": resources,
        "shots": shots,
    }


def _reuse_key_from_uri(uri: str) -> str:
    tail = uri.rstrip("/").split("/")[-1]
    tail = re.sub(r"\.[a-zA-Z0-9]{1,5}$", "", tail)
    tail = re.sub(r"[^a-zA-Z0-9]+", "-", tail).strip("-").lower()[:48]
    if not tail:
        tail = hashlib.sha256(uri.encode()).hexdigest()[:12]
    return tail


def _is_plate_rid(rid: str) -> bool:
    return bool(re.match(r"^SHOT-\d+-PLATE$", (rid or "").strip(), re.I))


def normalize_compose_plate_only(doc: dict[str, Any], *, slug: str) -> list[str]:
    """廢 RES／URI 疊層：只留 SHOT-*-PLATE；slug 自動對齊（禁自造卡門）。"""
    notes: list[str] = []
    if doc.get("slug") != slug:
        doc["slug"] = slug
        notes.append(f"WARN slug 已對齊 → {slug}")
    resources = doc.get("resources")
    if not isinstance(resources, dict):
        resources = {}
        doc["resources"] = resources
    dropped_res = [rid for rid in list(resources) if not _is_plate_rid(str(rid))]
    for rid in dropped_res:
        resources.pop(rid, None)
    if dropped_res:
        notes.append("WARN stripped RES/non-plate resources: " + ",".join(dropped_res))
    for sh in doc.get("shots") or []:
        if not isinstance(sh, dict):
            continue
        layers = sh.get("layers")
        if not isinstance(layers, list):
            continue
        kept = [
            L
            for L in layers
            if isinstance(L, dict) and _is_plate_rid(str(L.get("rid") or ""))
        ]
        if len(kept) != len(layers):
            notes.append(f"WARN shot {sh.get('id')} stripped non-plate layers")
        sh["layers"] = kept
    return notes


def validate_compose(doc: dict[str, Any], *, slug: str) -> list[str]:
    """plate-only：禁因 RES／portrait／slug 字串卡门；只驗 SHOT 盤。"""
    normalize_compose_plate_only(doc, slug=slug)
    errs: list[str] = []
    if doc.get("schema") != SCHEMA:
        errs.append(f"schema≠{SCHEMA}")
    resources = doc.get("resources")
    if not isinstance(resources, dict) or not resources:
        errs.append("resources 空（須 ≥1 SHOT-*-PLATE）")
    elif not any(_is_plate_rid(str(rid)) for rid in resources):
        errs.append("resources 無 SHOT-*-PLATE")
    shots = doc.get("shots")
    if not isinstance(shots, list) or not shots:
        errs.append("shots 空或非陣列")
    else:
        for sh in shots:
            if not isinstance(sh, dict):
                errs.append("shot 非物件")
                continue
            layers = [L for L in (sh.get("layers") or []) if isinstance(L, dict)]
            if not layers:
                errs.append(f"shot {sh.get('id')} 缺 SHOT-*-PLATE layer")
                continue
            for lay in layers:
                rid = str(lay.get("rid") or "").strip()
                if rid and isinstance(resources, dict) and rid not in resources:
                    resources[rid] = {
                        "kind": "openart_plate",
                        "title": rid,
                        "uri": "",
                    }
                if lay.get("x") is None or lay.get("y") is None:
                    errs.append(f"shot {sh.get('id')} {rid} 缺 x,y（OpenArt 盤硬）")
                for key in ("in", "out"):
                    block = lay.get(key)
                    if isinstance(block, dict) and "at" not in block:
                        errs.append(f"layer {rid} 缺 {key}.at")
    return errs


def _download(uri: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        req = urllib.request.Request(uri, headers={"User-Agent": "worldlens-week/1.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310
            dest.write_bytes(resp.read())
        return
    except (urllib.error.URLError, OSError):
        pass
    cp = subprocess.run(
        ["curl", "-fsSL", "-o", str(dest), uri],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    if cp.returncode != 0 or not dest.is_file() or dest.stat().st_size < 32:
        err = (cp.stderr or cp.stdout or "curl failed").strip()
        raise OSError(err)


def _ext_from_uri(uri: str) -> str:
    path = uri.split("?", 1)[0]
    for ext in (".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif"):
        if path.lower().endswith(ext):
            return ext
    return ".bin"


def intake_resources(slug: str, doc: dict[str, Any]) -> dict[str, Any]:
    from resources_sync_goods import sync_compose_refs  # noqa: WPS433

    run = _slug_dir(slug)
    lines, doc_out = sync_compose_refs(run)
    for line in lines:
        print(line, flush=True)
    if doc_out is not None and not any(l.startswith("SKIP compose") for l in lines):
        return doc_out

    resources = doc.setdefault("resources", {})
    ep_dir = _episode_ref_dir(slug)
    ep_dir.mkdir(parents=True, exist_ok=True)
    index: list[dict[str, str]] = []
    from resources_scan import find_lib_dir, find_source_in_dir  # noqa: WPS433

    for rid, meta in list(resources.items()):
        if not isinstance(meta, dict):
            continue
        kind = str(meta.get("kind") or "")
        uri = str(meta.get("uri") or "").strip()
        lib_id = str(meta.get("lib_id") or "").strip()
        reuse = str(meta.get("reuse_key") or _reuse_key_from_uri(uri or rid)).strip()
        if kind == "openart_plate":
            local = uri if uri.startswith("deliver/") else f"deliver/storyboard_frames/shot_{rid}.jpg"
            meta["local_ref"] = local
            meta["reuse_key"] = reuse
            continue
        gfile: Path | None = None
        if lib_id:
            folder = find_lib_dir(lib_id)
            if folder is not None:
                gfile = find_source_in_dir(folder)
        if gfile is None and uri.startswith("http"):
            gdir = _global_ref_dir(lib_id if lib_id else reuse)
            ext = _ext_from_uri(uri)
            gfile = gdir / f"source{ext}"
            if not gfile.is_file():
                try:
                    _download(uri, gfile)
                    meta_path = gdir / "META.md"
                    meta_path.write_text(
                        "\n".join(
                            [
                                f"# {lib_id or rid}｜{reuse}",
                                f"- lib_id: {lib_id or '—'}",
                                f"- uri: {uri}",
                                f"- first_slug: {slug}",
                                f"- license_note: {meta.get('license_note') or 'Commons｜人眼補署名'}",
                            ]
                        )
                        + "\n",
                        encoding="utf-8",
                    )
                    from flash_shot_pieces import out_rel  # noqa: WPS433

                    print(f"OK library {out_rel(gfile)}", flush=True)
                except (urllib.error.URLError, OSError) as exc:
                    print(f"FAIL download {rid}: {exc}", file=sys.stderr)
                    continue
        if gfile is None or not gfile.is_file():
            print(f"MISS source rid={rid} lib_id={lib_id or '—'}", file=sys.stderr)
            continue
        ext = gfile.suffix or _ext_from_uri(uri)
        ep_copy = ep_dir / f"{rid}{ext}"
        if not ep_copy.is_file():
            ep_copy.write_bytes(gfile.read_bytes())
        from compose_resource_id import file_content_md5  # noqa: WPS433

        meta["lib_id"] = file_content_md5(ep_copy)
        local_ref = f"assets/storyboard_refs/{ep_copy.name}"
        meta["local_ref"] = local_ref
        meta.pop("global_ref", None)
        meta["reuse_key"] = reuse
        index.append(
            {
                "rid": rid,
                "lib_id": lib_id,
                "local_ref": local_ref,
            }
        )
    idx_path = ep_dir / "INDEX.json"
    idx_path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def main() -> int:
    ap = argparse.ArgumentParser(description="分鏡合成機械軸 intake")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--intake", action="store_true")
    ap.add_argument("--bootstrap-from-memo", action="store_true")
    ap.add_argument("--write", action="store_true", help="bootstrap 時寫入 deliver/")
    args = ap.parse_args()
    slug = args.slug.strip()
    compose_p = _compose_path(slug)
    memo_p = _slug_dir(slug) / "deliver" / MEMO_NAME

    doc: dict[str, Any] | None = None
    if compose_p.is_file():
        doc = _load_json_file(compose_p)
    elif memo_p.is_file():
        doc = extract_compose_from_memo(memo_p)
    if doc is None and args.bootstrap_from_memo:
        doc = bootstrap_from_memo(slug)
        if args.write or args.intake:
            compose_p.parent.mkdir(parents=True, exist_ok=True)
            from goods_write_archive import write_text  # noqa: WPS433

            write_text(
                compose_p,
                json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                note="bootstrap_from_memo",
            )
            from flash_shot_pieces import out_rel  # noqa: WPS433

            print(f"OK wrote {out_rel(compose_p)}", flush=True)
    if doc is None:
        print("MISS storyboard_compose（無 JSON 檔且 memo 無 fenced）", file=sys.stderr)
        return 2

    notes = normalize_compose_plate_only(doc, slug=slug)
    for n in notes:
        print(n, flush=True)
    errs = validate_compose(doc, slug=slug)
    if errs:
        for e in errs:
            print(f"FAIL {e}", file=sys.stderr)
        return 1
    print("OK validate（plate-only）", flush=True)
    if not (args.intake or args.write):
        return 0

    # plate-only：禁再拉 RES／URI → 直接寫剝淨後 JSON
    from goods_write_archive import write_text  # noqa: WPS433
    from flash_shot_pieces import out_rel  # noqa: WPS433

    write_text(
        compose_p,
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
        note="compose_intake_plate_only",
    )
    print(f"OK wrote {out_rel(compose_p)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())