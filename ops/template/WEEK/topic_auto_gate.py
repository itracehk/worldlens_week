#!/usr/bin/env python3
"""快訊 auto 鎖題硬閘（SDK 之後、emit／入隊之前）。

門檻自檢正本＝`WEEK_CATALOG.items[slug].lifecycle.topic_payload.gate_check`
（**廢** `ops/TOPIC_CANDIDATES.md`）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(OUT / "ops" / "system"))

from flash_manifest import get_item  # noqa: E402
from topic_vs_public import validate_vs_public_text  # noqa: E402

GATES = ("①", "②", "③", "④", "⑥")
_ALLOW_PATH = PKG / "TOP10_PERSON_ALLOW.json"
_DEPRIOR_PATH = PKG / "TOPIC_PERSON_DEPRIORITIZE.json"
_ALLOW_SLUGS: frozenset[str] | None = None
_DEPRIOR_SLUGS: frozenset[str] | None = None


def _top10_allow_slugs() -> frozenset[str]:
    global _ALLOW_SLUGS  # noqa: PLW0603
    if _ALLOW_SLUGS is not None:
        return _ALLOW_SLUGS
    if not _ALLOW_PATH.is_file():
        _ALLOW_SLUGS = frozenset()
        return _ALLOW_SLUGS
    data = json.loads(_ALLOW_PATH.read_text(encoding="utf-8"))
    slugs = data.get("library_slugs") if isinstance(data, dict) else []
    _ALLOW_SLUGS = frozenset(str(s).strip() for s in slugs if str(s).strip())
    return _ALLOW_SLUGS


def _deprioritize_slugs() -> frozenset[str]:
    global _DEPRIOR_SLUGS  # noqa: PLW0603
    if _DEPRIOR_SLUGS is not None:
        return _DEPRIOR_SLUGS
    if not _DEPRIOR_PATH.is_file():
        _DEPRIOR_SLUGS = frozenset()
        return _DEPRIOR_SLUGS
    data = json.loads(_DEPRIOR_PATH.read_text(encoding="utf-8"))
    slugs = data.get("library_slugs") if isinstance(data, dict) else []
    _DEPRIOR_SLUGS = frozenset(str(s).strip() for s in slugs if str(s).strip())
    return _DEPRIOR_SLUGS


def _topic_lock_overrides_deprioritize(item: dict, lib: str) -> bool:
    """人手 LOCK／FORCE 覆蓋疲勞名單（catalog 備註或 env）。"""
    import os

    force = (os.environ.get("FORCE_PERSON") or "").strip().lower()
    if force and (lib in force or "jensen" in force or "黃仁勳" in force):
        return True
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    blob = " ".join(
        str(pl.get(k) or "")
        for k in ("k01_note", "note", "lock_reason", "vs_public")
    )
    if re.search(r"LOCK", blob, re.I) and (
        lib in blob.lower() or "jensen" in blob.lower() or "黃仁勳" in blob
    ):
        return True
    return False


def check_person_deprioritize(item: dict) -> tuple[bool, str]:
    port = item.get("portrait") if isinstance(item.get("portrait"), dict) else {}
    lib = str(port.get("library_slug") or "").strip()
    dep = _deprioritize_slugs()
    if not lib or lib not in dep:
        return True, "非疲勞名單"
    if _topic_lock_overrides_deprioritize(item, lib):
        return True, f"疲勞名單但人手覆蓋｜{lib}"
    return (
        False,
        f"library_slug={lib}｜審美疲勞｜禁 auto｜要再做須 LOCK 或 FORCE_PERSON（見 TOPIC_PERSON_DEPRIORITIZE.json）",
    )


def check_top10_allow(item: dict) -> tuple[bool, str]:
    """廢 top10＋廢必掛肖像（2026-12-09）；匯報長片主角不限名單。"""
    return True, "廢 top10｜肖像非必｜library_slug 可空"
FORBIDDEN_RE = (
    re.compile(r"①\s*[–\-—]\s*④"),
    re.compile(r"①.{0,4}④.{0,6}過"),
    re.compile(r"全過"),
)

# 弱題③⑤｜投機／吸血鬼主鉤（PROMPT 2026-11-29）
_SPEC_PRIMARY_RE = re.compile(
    r"(散戶.{0,8}(炒|押|籌|賭)"
    r"|股價.{0,6}(震|跌|挫|狂|門)"
    r"|拋售.{0,6}節拍"
    r"|炒作.{0,12}節拍"
    r"|套現.{0,6}節拍"
    r"|純套利|籌碼搬運|搬籌碼"
    r"|吸血|吸血鬼|帶盤神|投機神)",
)
_TIER1_ESCAPE_RE = re.compile(
    r"(去留|任免|董事|監管|調查|出口門|8-K|逆轉|訴訟|禁令|身價.{0,4}(賭|席|門)"
    r"|繼承|信託|家族|宮鬥|豪門|五子|辭職|復職|接班|延任)",
)
_COMPUTE_KW: tuple[str, ...] | None = None


def _compute_axis_keywords() -> tuple[str, ...]:
    global _COMPUTE_KW  # noqa: PLW0603
    if _COMPUTE_KW is not None:
        return _COMPUTE_KW
    if not _DEPRIOR_PATH.is_file():
        _COMPUTE_KW = ()
        return _COMPUTE_KW
    data = json.loads(_DEPRIOR_PATH.read_text(encoding="utf-8"))
    axes = data.get("topic_axes_not_daily") if isinstance(data, dict) else {}
    kws = axes.get("keywords") if isinstance(axes, dict) else []
    _COMPUTE_KW = tuple(str(k).strip() for k in kws if str(k).strip())
    return _COMPUTE_KW


def _gate_segment(text: str) -> str | None:
    if not text.strip():
        return None
    m = re.search(r"門檻自檢", text)
    if not m:
        return text if "①" in text and "⑥" in text else None
    return text[m.start() :].split("\n", 1)[0]


def check_gate_text(seg: str) -> tuple[bool, str]:
    if not seg or not seg.strip():
        return False, "缺門檻自檢｜①～④⑥ 各過/不過（寫入 catalog.lifecycle）"
    for rx in FORBIDDEN_RE:
        if rx.search(seg):
            return False, "禁縮寫（①–④過／全過）"
    parts = [p.strip() for p in re.split(r"[|｜]", seg) if p.strip()]
    for gate in GATES:
        hit = [p for p in parts if p.startswith(gate)]
        if not hit:
            return False, f"缺{gate}過/不過"
        cell = hit[0]
        if "不過" in cell:
            return False, f"{gate}不過｜視為冷門禁 auto"
        if "過" not in cell and "降權" not in cell:
            return False, f"{gate}未標過"
    return True, "門檻自檢格式 OK（語意仍靠 PROMPT／Agent）"


def _topic_hook_blob(pl: dict) -> str:
    hooks = pl.get("hooks")
    hook_txt = ""
    if isinstance(hooks, list):
        hook_txt = " ".join(str(h) for h in hooks)
    parts = [
        str(pl.get("studio_title") or ""),
        str(pl.get("knife_summary") or ""),
        str(pl.get("topic_brief") or ""),
        str(pl.get("risks") or ""),
        str(pl.get("vs_public") or ""),
        hook_txt,
    ]
    yt = pl.get("youtube_title")
    if yt:
        parts.append(str(yt))
    return " ".join(p for p in parts if p.strip())


def check_compute_not_daily_primary(pl: dict) -> tuple[bool, str]:
    blob = _topic_hook_blob(pl)
    if not blob.strip():
        return True, "無題面可校算力軸"
    kws = _compute_axis_keywords()
    if not kws:
        return True, "未配置算力非每日軸"
    if not any(k in blob for k in kws):
        return True, "未命中算力非每日關鍵字"
    if _TIER1_ESCAPE_RE.search(blob):
        return True, "含算力字眼但有治理／豪門收束逃生"
    return False, "AI算力非每日必報｜禁當主刀｜見 TOPIC_PERSON_DEPRIORITIZE topic_axes_not_daily"


def check_studio_title_info(pl: dict) -> tuple[bool, str]:
    """匯報【標題】禁空標；長信息標題放行。"""
    try:
        from title_layout import studio_title_weak_reason  # noqa: WPS433
    except Exception:
        return True, "title_layout 略過"
    st = str(pl.get("studio_title") or "").strip()
    if not st:
        return False, "缺 studio_title｜須信息密一行（誰+本階收束）"
    why = studio_title_weak_reason(st)
    if why:
        return False, f"標題信息不足｜{why}｜見 發佈prompt（信息越多越好）"
    return True, "標題信息 OK"


def check_speculative_primary_hook(pl: dict) -> tuple[bool, str]:
    blob = _topic_hook_blob(pl)
    if not blob.strip():
        return True, "無題面可校投機主鉤"
    if not _SPEC_PRIMARY_RE.search(blob):
        return True, "投機主鉤未命中"
    if _TIER1_ESCAPE_RE.search(blob):
        return True, "投機字眼但含一級刀逃生"
    return False, "投機／吸血鬼主鉤禁｜見 PROMPT 弱題③⑤"


def check_item(slug: str) -> tuple[bool, str]:
    item = get_item(slug)
    ok0, detail0 = check_top10_allow(item)
    if not ok0:
        return False, detail0
    okd, detaild = check_person_deprioritize(item)
    if not okd:
        return False, detaild
    lc = item.get("lifecycle") if isinstance(item.get("lifecycle"), dict) else {}
    pl = lc.get("topic_payload") if isinstance(lc.get("topic_payload"), dict) else {}
    raw = str(pl.get("gate_check") or "").strip()
    seg = _gate_segment(raw) or raw
    ok, detail = check_gate_text(seg or "")
    if not ok and not raw:
        return False, "catalog 缺 lifecycle.topic_payload.gate_check"
    if ok:
        ok1a, detail1a = check_studio_title_info(pl)
        if not ok1a:
            return False, detail1a
        ok1b, detail1b = check_compute_not_daily_primary(pl)
        if not ok1b:
            return False, detail1b
        ok2, detail2 = check_speculative_primary_hook(pl)
        if not ok2:
            return False, detail2
        vs = str(pl.get("vs_public") or "").strip()
        if vs:
            ok3, detail3 = validate_vs_public_text(vs)
            if not ok3:
                return False, detail3
        risks = str(pl.get("risks") or "").strip()
        if risks and "vs public" in risks.lower():
            ok4, detail4 = validate_vs_public_text(risks)
            if not ok4:
                return False, detail4
    return ok, detail


def _emit_topic_rule_miss(slug: str, note: str) -> None:
    try:
        from catalog_report_emit import emit  # noqa: WPS433
        from host_registry import host_identity  # noqa: WPS433

        ident = host_identity()
        host = str(ident.get("nickname") or ident.get("hostname") or "MBP")
        emit(host=host, action="topic_rule_miss", slug=slug, note=note[:480], refresh=False)
    except Exception as e:  # noqa: BLE001
        print(f"WARN topic_rule_miss emit: {type(e).__name__}: {e}", flush=True)


def _register_blocked(run: Path, reason: str) -> None:
    try:
        from intake_enqueue import _register_blocked as reg  # noqa: WPS433

        reg(run, f"topic_auto_gate: {reason}"[:500])
    except Exception as e:  # noqa: BLE001
        print(f"WARN register_blocked: {type(e).__name__}: {e}", flush=True)


def check_run(run: Path, slug: str) -> tuple[bool, str]:
    run = run.resolve()
    if not run.is_dir():
        return False, f"run 目錄不存在：{run}"
    return check_item(slug)


def main() -> int:
    ap = argparse.ArgumentParser(description="auto 門檻自檢（catalog.lifecycle）")
    ap.add_argument("--run", type=Path, help="goods/week/<slug> 目錄")
    ap.add_argument("--slug", default="", help="slug（預設＝目錄名）")
    ap.add_argument("--gate-text", default="", help="只校 gate 字串（測試）")
    ap.add_argument("--no-block", action="store_true", help="不寫 blocked")
    args = ap.parse_args()
    if args.gate_text:
        ok, detail = check_gate_text(args.gate_text)
        print(("OK" if ok else "FAIL") + f" topic_auto_gate: {detail}")
        return 0 if ok else 4
    if not args.run and not args.slug:
        ap.error("需要 --slug 或 --run")
    slug = (args.slug or "").strip()
    if args.run:
        run = args.run if args.run.is_absolute() else (OUT / args.run)
        slug = slug or run.name
    else:
        run = OUT / "goods" / "flash" / slug
    ok, detail = check_run(run, slug)
    if ok:
        print(f"OK topic_auto_gate: {slug}｜{detail}")
        return 0
    note = f"選題理念錯｜auto硬閘｜{detail}｜對照 PROMPT 豪門軸＋階段閘＋①–④⑥"
    print(f"FAIL topic_auto_gate: {slug}｜{detail}", flush=True)
    _emit_topic_rule_miss(slug, note)
    if not args.no_block and run.is_dir():
        _register_blocked(run, detail)
    return 4


if __name__ == "__main__":
    raise SystemExit(main())