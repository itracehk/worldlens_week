#!/usr/bin/env python3
"""禁無頭＋入庫表格齊全硬閘（2026-11-19）。

產品單正本：docs/PRODUCT_SHEET.md
入庫全表驗＝備資源／enqueue 做一次，蓋 goods/week/<slug>/.intake_pass。
下游工人優先認章（頭檔仍在即可），禁每步重掃 INDEX／全庫。
FORCE_INTAKE_RECHECK=1 → 強制全表重驗。
ALLOW_NO_PORTRAIT=1 → 緊急放行。
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

PKG = Path(__file__).resolve().parent
OPS = PKG.parents[1]
OUT = PKG.parents[2]
import sys
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OPS / "system"))
sys.path.insert(0, str(OPS))
INTAKE_PASS_NAME = ".intake_pass"
from resources_scan import RES_LIB_RE  # noqa: E402
PORTRAIT_LABEL_RE = re.compile(r"貼簽：`([^`]+)`")
PORTRAIT_ALIAS_RE = re.compile(r"^\s*-\s*\*\*別名：\*\*\s*(.+)", re.M)


def _portrait_library_root() -> Path:
    return OUT / "resources"


def resolve_library_portrait(slug: str) -> Path | None:
    """肖像庫 `resources/RES-NNNN/source.jpg`（`library_slug` 對照）。"""
    from resources_scan import resolve_portrait_slug  # noqa: WPS433

    return resolve_portrait_slug(slug)


def read_run_library_slug(run: Path) -> str | None:
    slug_file = run / "assets" / "portrait_library_slug.txt"
    if not slug_file.is_file():
        return None
    line = slug_file.read_text(encoding="utf-8").splitlines()
    if not line:
        return None
    slug = line[0].strip()
    if not slug or "/" in slug or ".." in slug:
        return None
    return slug


def portrait_label_from_library(lib_slug: str) -> str | None:
    """肖像庫 META 別名 → `名 · 公司`（例 奧特曼 · OpenAI）。"""
    slug = (lib_slug or "").strip()
    if not slug or "/" in slug or ".." in slug:
        return None
    from resources_scan import lib_id_for_slug, find_lib_dir  # noqa: WPS433

    lib_id = lib_id_for_slug(slug) or slug
    folder = find_lib_dir(lib_id) if RES_LIB_RE.match(lib_id) else _portrait_library_root() / slug
    meta = folder / "META.md"
    if not meta.is_file():
        return None
    text = meta.read_text(encoding="utf-8", errors="replace")
    from resource_meta_parse import meta_alias  # noqa: WPS433

    alias = meta_alias(text)
    if not alias:
        m = PORTRAIT_ALIAS_RE.search(text)
        alias = m.group(1).strip() if m else ""
    if not alias:
        return None
    parts = [p.strip() for p in re.split(r"[｜|]", alias) if p.strip()]
    if len(parts) >= 3:
        return f"{parts[0]} · {parts[2]}"
    if len(parts) == 2:
        return f"{parts[0]} · {parts[1]}"
    return parts[0] if parts else None


def read_portrait_label_from_run(run: Path) -> str | None:
    """run/README.md 貼簽＝圓框下銘牌。"""
    readme = run / "README.md"
    if not readme.is_file():
        return None
    text = readme.read_text(encoding="utf-8", errors="replace")
    m = PORTRAIT_LABEL_RE.search(text)
    return m.group(1).strip() if m else None


def ensure_readme_portrait_label(run: Path, label: str) -> None:
    """庫別名推導的貼簽補進 README（僅尚無貼簽行）。"""
    readme = run / "README.md"
    if not readme.is_file():
        return
    text = readme.read_text(encoding="utf-8", errors="replace")
    if PORTRAIT_LABEL_RE.search(text):
        return
    line = f"- 貼簽：`{label.strip()}`\n"
    if text.endswith("\n"):
        readme.write_text(text + line, encoding="utf-8")
    else:
        readme.write_text(text + "\n" + line, encoding="utf-8")


def resolve_portrait_label(run: Path) -> str | None:
    """README 貼簽 → 庫 META 別名；缺則回寫 README。"""
    lab = read_portrait_label_from_run(run)
    if lab:
        return lab
    lib = read_run_library_slug(run)
    if lib:
        lab = portrait_label_from_library(lib)
        if lab:
            ensure_readme_portrait_label(run, lab)
            return lab
    readme = run / "README.md"
    if readme.is_file():
        for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("# "):
                name = line[2:].strip()
                if name:
                    return name
    return None


def resolve_portraits(run: Path, explicit: Path | None = None) -> list[Path]:
    """優先 portrait_a/b；否則 portrait*.*；再否則庫 slug 回填。"""
    if explicit is not None and explicit.is_file():
        return [explicit]
    assets = run / "assets"
    if not assets.is_dir():
        return []
    a = assets / "portrait_a.jpg"
    b = assets / "portrait_b.jpg"
    if a.is_file() and b.is_file():
        return [a, b]
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        aa, bb = assets / f"portrait_a{ext}", assets / f"portrait_b{ext}"
        if aa.is_file() and bb.is_file():
            return [aa, bb]
    for name in ("portrait.jpg", "portrait.jpeg", "portrait.png", "portrait.webp"):
        p = assets / name
        if p.is_file():
            return [p]
    cands = sorted(
        p
        for p in assets.glob("portrait*.*")
        if p.is_file()
        and "_src" not in p.stem.lower()
        and not p.stem.lower().startswith("portrait_src")
    )
    if cands:
        return cands[:2]
    slug = read_run_library_slug(run)
    if slug:
        lib = resolve_library_portrait(slug)
        if lib is not None:
            return [lib]
    return []


def intake_gaps(slug: str) -> list[str]:
    """回傳未齊項目；空＝表格齊全。"""
    from resources_scan import find_lib_dir, find_primary_in_dir, lib_id_for_slug  # noqa: WPS433

    gaps: list[str] = []
    lib_id = lib_id_for_slug(slug)
    folder = find_lib_dir(lib_id) if lib_id else None
    if folder is None:
        return [f"缺庫 RES（library_slug={slug}）"]
    if resolve_library_portrait(slug) is None:
        gaps.append("缺 source.*／portrait.*（_likeness 不算）")
    meta = folder / "META.md"
    if not meta.is_file():
        gaps.append("缺 META.md")
    if not (folder / "ATTRIBUTION.txt").is_file():
        gaps.append("缺 ATTRIBUTION.txt")
    blob = ""
    if meta.is_file():
        blob += meta.read_text(encoding="utf-8", errors="replace")
    from resource_meta_parse import meta_acquisition_is_made  # noqa: WPS433

    made = meta_acquisition_is_made(blob)
    if made and not (folder / "PROMPT.txt").is_file():
        gaps.append("製作檔缺 PROMPT.txt")
    return gaps


def check_intake_for_run(run: Path) -> tuple[str | None, list[str]]:
    """(slug|None, gaps)。無 slug → gaps 含掛庫說明。"""
    slug = read_run_library_slug(run)
    if not slug:
        return None, [
            "缺 assets/portrait_library_slug.txt（入庫未掛 run）"
        ]
    return slug, intake_gaps(slug)


def has_usable_portrait(run: Path, explicit: Path | None = None) -> bool:
    return bool(resolve_portraits(run, explicit))


def has_complete_intake(run: Path) -> bool:
    _slug, gaps = check_intake_for_run(run)
    return not gaps


def intake_pass_path(run: Path) -> Path:
    return run / INTAKE_PASS_NAME


def read_intake_pass(run: Path) -> dict[str, str] | None:
    p = intake_pass_path(run)
    if not p.is_file():
        return None
    out: dict[str, str] = {}
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out or None


def write_intake_pass(run: Path, *, slug: str, portrait: Path) -> Path:
    """廢（2026-11-30）｜隊列／薄章已撤；真相＝部件檔＋catalog。"""
    _ = run, slug, portrait
    return intake_pass_path(run)


def intake_pass_ok(run: Path, explicit: Path | None = None) -> list[Path] | None:
    """廢（2026-11-30）｜.intake_pass 已撤。"""
    _ = run, explicit
    return None


def force_intake_recheck() -> bool:
    return os.environ.get("FORCE_INTAKE_RECHECK", "").strip() in ("1", "true", "yes")


def pending_ready(run: Path, explicit: Path | None = None) -> bool:
    """待產：有可用頭＋入庫表格齊全（全表）。enqueue 用。"""
    if not has_usable_portrait(run, explicit):
        return False
    return has_complete_intake(run)


def allow_no_portrait_env() -> bool:
    return os.environ.get("ALLOW_NO_PORTRAIT", "").strip() in ("1", "true", "yes")


def require_portrait(run: Path, *, explicit: Path | None = None, context: str = "") -> list[Path]:
    """無頭或入庫表格不齊 → SystemExit。全表驗 portrait／庫表。"""
    ctx = f"（{context}）" if context else ""

    ports = resolve_portraits(run, explicit)
    slug, gaps = check_intake_for_run(run)

    if ports and not gaps:
        return ports

    if allow_no_portrait_env():
        print(
            "WARN portrait_gate: ALLOW_NO_PORTRAIT=1 — 放行無頭／表格不齊（僅緊急）",
            flush=True,
        )
        return ports

    if not ports:
        raise SystemExit(
            "檢查失敗［禁無頭］：找不到可用圓框頭像"
            f"{ctx}。須庫內 portrait.* 並掛 "
            "assets/portrait_library_slug.txt；_likeness 不算。"
            "先「備資源」入庫再掛隊（見 docs/PRODUCT_SHEET.md）。"
        )

    detail = "；".join(gaps) if gaps else "入庫表格不齊"
    who = slug or "?"
    raise SystemExit(
        f"檢查失敗［入庫表格］：slug={who}{ctx} — {detail}。"
        "補齊後重新 intake_enqueue（產品單 docs/PRODUCT_SHEET.md）。"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="禁無頭＋入庫表格硬閘")
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument(
        "--check",
        action="store_true",
        help="全表檢查：齊全 exit 0（並蓋 .intake_pass）；否則 exit 2",
    )
    ap.add_argument(
        "--stamp-only",
        action="store_true",
        help="只認既有 .intake_pass（不掃 INDEX）；有效 exit 0",
    )
    args = ap.parse_args()
    run = args.run
    if not run.is_dir():
        raise SystemExit(f"run 不存在: {run}")
    if args.stamp_only:
        fast = intake_pass_ok(run)
        if fast:
            print(f"OK intake_pass: file={fast[0]}")
            sys.exit(0)
        print("NO_INTAKE_PASS")
        sys.exit(2)
    if args.check:
        if pending_ready(run):
            ports = resolve_portraits(run)
            slug = read_run_library_slug(run)
            write_intake_pass(run, slug=slug or "?", portrait=ports[0])
            print(f"OK portrait+intake: slug={slug} file={ports[0]} stamped")
            sys.exit(0)
        slug, gaps = check_intake_for_run(run)
        if not has_usable_portrait(run):
            print("NO_PORTRAIT")
        else:
            print("INCOMPLETE_INTAKE:" + ";".join(gaps))
        sys.exit(2)
    ports = require_portrait(run, context=str(run))
    print(f"OK portrait: {ports[0]}")


if __name__ == "__main__":
    main()
