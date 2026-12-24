#!/usr/bin/env python3
"""產品通知媒體（硬｜2026-11-20）：名人信＝大頭；片子通知＝封面。

解析路徑優先 run/assets，再肖像庫；封面＝deliver/thumb.jpg（其次 cover_preview）。
郵件用 CID 內嵌（每封／每 slug 唯一，防 iOS Mail 跨信錯圖）；缺檔不擋寄信（HTML 註明缺圖）。

人眼一屏（硬｜2026-11-20）：
  - 要點文字先；圖只當輔助
  - 封面＝整張縮圖（禁裁半截大標）；寬約 220→一屏可讀
  - 大頭＝預裁圓 PNG（禁靠 CSS round；Mail 會頭歪／溢出）
"""
from __future__ import annotations

import mimetypes
import re
from email.message import EmailMessage
from pathlib import Path

from _paths import SYSTEM, OPS, OUT  # noqa: E402

# 遺留常數：禁再當跨信共用 CID（iOS Mail 會快取錯圖）。請用 mail_cid()。
CID_PORTRAIT = "wl-portrait"
CID_COVER = "wl-cover"

_CID_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def mail_cid(kind: str, key: str) -> str:
    """每封／每 slug 唯一 Content-ID（硬｜防 iPhone Mail 跨信錯圖）。

    Apple Mail（尤 iOS／iCloud）常以固定 cid 當快取鍵；多封共用
    ``wl-cover``／``wl-portrait`` → 標題對、圖卻是上一封。
    """
    k = _CID_SAFE.sub("-", (kind or "img").strip()).strip("-") or "img"
    s = _CID_SAFE.sub("-", (key or "x").strip()).strip("-")[:72] or "x"
    return f"wl-{k}-{s}"

# 郵件內嵌（完整封面＋小圓頭；一屏）
MAIL_PORTRAIT_PX = 96
MAIL_COVER_MAX_W = 220
# 熱播清單多圖：更窄，一屏可排多張
MAIL_COVER_HOT_W = 120


def resolve_run_portrait(slug: str) -> Path | None:
    """名人大頭：run/assets/portrait* → 庫 portrait.*。"""
    from portrait_gate import resolve_portraits  # noqa: WPS433
    from product_run_paths import run_dir  # noqa: WPS433

    run = run_dir(slug)
    ports = resolve_portraits(run) if run.is_dir() else []
    return ports[0] if ports else None


def resolve_run_cover(slug: str) -> Path | None:
    """片子封面原檔：deliver/thumb.jpg → cover_preview*。"""
    from product_run_paths import run_dir  # noqa: WPS433

    deliver = run_dir(slug) / "deliver"
    if not deliver.is_dir():
        return None
    for name in ("thumb.jpg", "thumb.jpeg", "thumb.png", "thumb.webp"):
        p = deliver / name
        if p.is_file():
            return p
    for pat in ("cover_preview_topic.png", "cover_preview*.png", "cover_preview*.jpg"):
        cands = sorted(deliver.glob(pat))
        if cands:
            return cands[0]
    return None


def _deliver_out(src: Path, *, slug: str, name: str) -> Path:
    deliver = src.parent if src.parent.name == "deliver" else None
    if deliver is not None:
        return deliver / name
    from product_run_paths import run_dir  # noqa: WPS433

    run_del = run_dir(slug) / "deliver" if slug else OUT / "goods" / "flash" / "_mail" / "deliver"
    run_del.mkdir(parents=True, exist_ok=True)
    return run_del / name


def mail_cover_card(
    src: Path, *, slug: str = "", max_w: int = MAIL_COVER_MAX_W, out_name: str = ""
) -> Path | None:
    """整張豎片縮寬塞信（大標齊全；禁裁半截）。→ mail_notify_cover*.jpg"""
    if not src.is_file():
        return None
    try:
        from PIL import Image
    except ImportError:
        return src

    mw = max(48, int(max_w or MAIL_COVER_MAX_W))
    name = out_name or (
        "mail_notify_cover.jpg"
        if mw >= MAIL_COVER_MAX_W
        else f"mail_notify_cover_{mw}.jpg"
    )
    out = _deliver_out(src, slug=slug, name=name)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGB")
        if im.width > mw:
            nh = max(1, int(im.height * mw / im.width))
            im = im.resize((mw, nh), Image.Resampling.LANCZOS)
        im.save(out, "JPEG", quality=85, optimize=True)
        return out
    except Exception:
        return src


def mail_portrait_badge(src: Path, *, slug: str = "") -> Path | None:
    """預裁正圓 PNG（頭略縮小＋上偏）；Mail 勿靠 CSS border-radius。"""
    if not src.is_file():
        return None
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return src

    # 放 run/assets 旁或 deliver
    run_assets = None
    if src.parent.name == "assets":
        run_assets = src.parent
    out = (
        (run_assets / "mail_portrait_badge.png")
        if run_assets is not None
        else _deliver_out(src, slug=slug, name="mail_portrait_badge.png")
    )
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        src_im = Image.open(src).convert("RGBA")
        side = min(src_im.width, src_im.height)
        # 上偏：頭／眼在圓心略上，避免「頭歪／下巴貼邊」
        left = (src_im.width - side) // 2
        top = max(0, (src_im.height - side) // 2 - int(side * 0.06))
        if top + side > src_im.height:
            top = src_im.height - side
        crop = src_im.crop((left, top, left + side, top + side))
        px = MAIL_PORTRAIT_PX
        # 頭略小：縮到 78% 再置中，圓內留邊
        face = int(px * 0.78)
        face_im = crop.resize((face, face), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        off = (px - face) // 2
        canvas.paste(face_im, (off, off), face_im)
        mask = Image.new("L", (px, px), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, px - 1, px - 1), fill=255)
        canvas.putalpha(mask)
        # 細白環
        ring = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse(
            (1, 1, px - 2, px - 2), outline=(255, 255, 255, 220), width=2
        )
        canvas = Image.alpha_composite(canvas, ring)
        canvas.save(out, "PNG")
        return out
    except Exception:
        return src


def img_html(
    cid: str,
    *,
    alt: str,
    width: int,
    height: int | None = None,
    round_px: int = 0,
) -> str:
    """固定寬高＋table 置中（Apple Mail 不易頭歪／溢出）。"""
    h = height or width
    br = f"border-radius:{round_px}px;" if round_px else ""
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        'style="margin:12px 0 4px;border-collapse:collapse"><tr>'
        f'<td align="center" style="text-align:center">'
        f'<img src="cid:{cid}" alt="{alt}" width="{width}" height="{h}" '
        f'style="display:block;border:0;width:{width}px;height:{h}px;{br}'
        f'margin:0 auto"/>'
        f"</td></tr></table>"
    )


def missing_img_html(label: str) -> str:
    return (
        f'<p style="margin:0 0 14px;padding:10px 12px;background:#fff7ed;'
        f'border-left:3px solid #c2410c;border-radius:6px;color:#9a3412;'
        f'font-size:13px">缺{label}（本機無檔，請補後重寄）</p>'
    )


def sample_image_bg_hex(path: Path, *, fallback: str = "#f5f5f5") -> str:
    """採樣大頭四角中位色（備用）。"""
    if path is None or not path.is_file():
        return fallback
    try:
        from PIL import Image

        im = Image.open(path).convert("RGB")
        w, h = im.size
        pts = [
            im.getpixel((2, 2)),
            im.getpixel((w - 3, 2)),
            im.getpixel((2, h - 3)),
            im.getpixel((w - 3, h - 3)),
            im.getpixel((w // 8, h // 8)),
            im.getpixel((w - w // 8, h // 8)),
        ]
        rs = sorted(p[0] for p in pts)
        gs = sorted(p[1] for p in pts)
        bs = sorted(p[2] for p in pts)
        mid = len(pts) // 2
        return f"#{rs[mid]:02x}{gs[mid]:02x}{bs[mid]:02x}"
    except Exception:
        return fallback


def mail_portrait_face_square(
    src: Path, *, slug: str = "", px: int = 112
) -> Path | None:
    """熱播用：中心方裁臉部，去掉庫圖圓框／外圈灰底，避免「方框裡套圓頭」。"""
    if not src.is_file():
        return None
    try:
        from PIL import Image
    except ImportError:
        return src
    size = max(64, int(px or 112))
    out = _deliver_out(src, slug=slug, name=f"mail_portrait_face_{size}.jpg")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert("RGB")
        w, h = im.size
        side = min(w, h)
        # 收緊切掉黑環＋外圈灰（庫圖＝圓頭＋描邊）
        crop = int(side * 0.48)
        left = (w - crop) // 2
        # 臉上偏：略往上
        top = max(0, (h - crop) // 2 - int(crop * 0.06))
        if top + crop > h:
            top = h - crop
        face = im.crop((left, top, left + crop, top + crop))
        face = face.resize((size, size), Image.Resampling.LANCZOS)
        face.save(out, "JPEG", quality=90, optimize=True)
        return out
    except Exception:
        return src


def portrait_block(
    slug: str,
    *,
    cid: str | None = None,
    px: int = MAIL_PORTRAIT_PX,
    inline: bool = False,
    circle: bool = True,
) -> tuple[str, Path | None, str]:
    """大頭 CID。回傳 (html, path, cid)；cid 預設＝mail_cid('portrait', slug)。

    circle=True（產品信預設）＝預裁圓 badge。
    circle=False（熱播清單）＝原圖／僅縮寬，白底頁面自然看方圖，**禁**外加圓圈。
    """
    use_cid = (cid or "").strip() or mail_cid("portrait", slug)
    raw = resolve_run_portrait(slug)
    if raw is None:
        return missing_img_html("大頭照"), None, use_cid
    size = max(48, int(px or MAIL_PORTRAIT_PX))
    if circle:
        path = mail_portrait_badge(raw, slug=slug) or raw
        # 預裁已是圓；禁 CSS 再 round
        if inline:
            html = (
                f'<img src="cid:{use_cid}" alt="大頭" width="{size}" height="{size}" '
                f'style="display:block;border:0;width:{size}px;height:{size}px"/>'
            )
            return html, path, use_cid
        return (
            img_html(
                use_cid,
                alt="名人大頭",
                width=size,
                height=size,
            ),
            path,
            use_cid,
        )

    # 熱播清單：臉部方圖（禁圓框套方底）
    path = mail_portrait_face_square(raw, slug=slug, px=size) or raw
    try:
        from PIL import Image

        w, h = Image.open(path).size
    except Exception:
        w, h = size, size
    if inline:
        html = (
            f'<img src="cid:{use_cid}" alt="大頭" width="{w}" height="{h}" '
            f'style="display:block;border:0;width:{w}px;height:{h}px;'
            f'border-radius:0"/>'
        )
        return html, path, use_cid
    return (
        img_html(use_cid, alt="名人大頭", width=w, height=h, round_px=0),
        path,
        use_cid,
    )


def cover_block(
    slug: str,
    *,
    cid: str | None = None,
    max_w: int = MAIL_COVER_MAX_W,
) -> tuple[str, Path | None, str]:
    """封面 CID。回傳 (html, path, cid)；cid 預設＝mail_cid('cover', slug)。"""
    use_cid = (cid or "").strip() or mail_cid("cover", slug)
    raw = resolve_run_cover(slug)
    if raw is None:
        return missing_img_html("封面"), None, use_cid
    path = mail_cover_card(raw, slug=slug, max_w=max_w) or raw
    try:
        from PIL import Image

        w, h = Image.open(path).size
    except Exception:
        w = max_w
        h = int(max_w * 16 / 9)
    return (
        img_html(use_cid, alt="片子封面", width=w, height=h, round_px=8),
        path,
        use_cid,
    )


def _image_subtype(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    if mime and mime.startswith("image/"):
        return mime.split("/", 1)[1]
    ext = path.suffix.lower().lstrip(".")
    return {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}.get(ext, "jpeg")


def attach_related_image(msg: EmailMessage, path: Path, cid: str) -> None:
    """把圖掛到 HTML 的 multipart/related（CID）。

    硬：多圖時必須掛在已有的 multipart/related 上；
    若每次對 text/html 再 add_related，後圖會蓋掉前圖（只剩第一張）。
    須已 add_alternative(html)。
    """
    if not path.is_file():
        return
    related = None
    html_part = None
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype == "multipart/related":
            related = part
        elif ctype == "text/html":
            html_part = part
    target = related if related is not None else html_part
    if target is None:
        return
    # 部分客戶要 <cid>；EmailMessage 會正規化
    cid_val = cid if cid.startswith("<") else cid
    target.add_related(
        path.read_bytes(),
        maintype="image",
        subtype=_image_subtype(path),
        cid=cid_val,
        filename=path.name,
    )
