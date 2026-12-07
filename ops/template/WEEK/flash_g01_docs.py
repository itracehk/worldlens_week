#!/usr/bin/env python3
"""G01 文稿旁路（week｜硬｜2026-12-07）。

上載成功後，把**可公開**文稿推到獨立 git 遠端；同步YT>goods 本機無文稿時再拉回。
失敗、逾時、沒遠端、沒倉庫＝只印 [G01] skip，呼叫端照走。不是 preflight，不是 exit 1。

公開假定：遠端就算 public 也只含已在片上的文字。
收：audio/narration_*.txt（去掉 # 內部行）、audio/script_clean.txt、deliver/yt_title_desc.txt、
    public.txt（video_id／title／watch／slug）。
不收：WEEK_CATALOG、README、research、yt_upload_result 全文、
    studio 編輯網址、channel_id、secrets、mp3、mp4、任何憑證樣式。
privacy 不是 public 的集不推。
遠端目錄：`week/<video_id>/`（與 flash 共用 worldlens-docs，分資料夾）。
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

CODE = "G01"
GIT_TIMEOUT_SEC = 20
_PRODUCT_DIR = "week"
_SECRET = re.compile(
    r"(ops/secrets|client_secret|refresh_token|api_key|token\.json|"
    r"BEGIN (?:OPENSSH|RSA|PRIVATE)|AKIA[0-9A-Z]{16}|xox[baprs]-|"
    r"password\s*=|smtp_pass|cursor_api_key|Authorization:\s*Bearer)",
    re.I,
)
_REMOTE_OK = re.compile(
    r"^(?:git@github(?:\.com|\.worldlens-[A-Za-z0-9-]+):[\w.-]+/[\w.-]+(?:\.git)?|"
    r"https://github\.com/[\w.-]+/[\w.-]+(?:\.git)?)$"
)


def _out_root() -> Path:
    env = (os.environ.get("OUT_ROOT") or "").strip()
    if env:
        return Path(env)
    # ops/template/WEEK/this.py → OUT
    return Path(__file__).resolve().parents[3]


def _remote_file(out: Path) -> Path:
    return out / "ops" / "template" / "WEEK" / "G01_REMOTE.txt"


def _mirror(out: Path) -> Path:
    return out / "exports" / "g01_public"


def read_remote(out: Path | None = None) -> str:
    """空字串＝未設定。含帳密或非 GitHub 網址＝當作未設定。"""
    root = out or _out_root()
    path = _remote_file(root)
    if not path.is_file():
        return ""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "@" in s and s.startswith("https://") and s.split("@", 1)[0].count(":") >= 1:
            print(f"[{CODE}] skip｜遠端含帳密，拒絕", flush=True)
            return ""
        if _REMOTE_OK.match(s):
            return s
        print(f"[{CODE}] skip｜遠端格式不收", flush=True)
        return ""
    return ""


def _receipt_kv(run: Path) -> dict[str, str]:
    """讀上傳收據（正本 upload/；相容 deliver／根）。"""
    try:
        from preflight_upload import read_upload_result_kv  # noqa: WPS433

        kv = read_upload_result_kv(run)
        if isinstance(kv, dict) and kv:
            return {str(k): str(v) for k, v in kv.items()}
    except Exception:  # noqa: BLE001 — 旁路；退回手讀
        pass
    out: dict[str, str] = {}
    candidates = [
        run / "upload" / "yt_upload_result.txt",
        run / "deliver" / "yt_upload_result.txt",
        run / "yt_upload_result.txt",
    ]
    upload = run / "upload"
    if upload.is_dir():
        candidates.extend(sorted(upload.glob("yt_upload_result.*.txt")))
    for path in candidates:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
        if out.get("video_id"):
            return out
    return out


def _public_title(run: Path, receipt: dict[str, str]) -> str:
    desc = run / "deliver" / "yt_title_desc.txt"
    if desc.is_file():
        lines = desc.read_text(encoding="utf-8", errors="replace").splitlines()
        for i, line in enumerate(lines):
            if "標題" in line and i + 1 < len(lines):
                title = lines[i + 1].strip()
                if title:
                    return title
    return (receipt.get("title") or "").strip()


def _strip_internal(text: str) -> str:
    kept: list[str] = []
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        kept.append(line)
    body = "\n".join(kept).strip()
    return (body + "\n") if body else ""


def _unsafe(text: str) -> bool:
    return bool(_SECRET.search(text))


def _narration_sources(run: Path) -> list[Path]:
    audio = run / "audio"
    if not audio.is_dir():
        return []
    preferred = audio / "narration_v2_hormone.txt"
    files = []
    if preferred.is_file():
        files.append(preferred)
    files.extend(
        p
        for p in sorted(audio.glob("narration_*.txt"))
        if p not in files and "evergreen" not in p.parts
    )
    clean = audio / "script_clean.txt"
    if clean.is_file():
        files.append(clean)
    return files


def build_public_bundle(
    run: Path, *, video_id: str = "", quiet: bool = False
) -> dict[str, str] | None:
    """可公開檔名→內文。不合格或非 public＝None（呼叫端當跳過）。"""

    def _skip(msg: str) -> None:
        if not quiet:
            print(f"[{CODE}] skip｜{msg}", flush=True)

    receipt = _receipt_kv(run)
    vid = (video_id or receipt.get("video_id") or "").strip()
    if not re.fullmatch(r"[0-9A-Za-z_-]{6,20}", vid):
        _skip("無合格 video_id")
        return None
    privacy = (receipt.get("privacy") or "").strip().lower()
    if privacy != "public":
        _skip(f"privacy={privacy or '空'} 不推")
        return None
    title = _public_title(run, receipt)
    watch = f"https://youtu.be/{vid}"
    files: dict[str, str] = {}
    wrote_narration = False
    for src in _narration_sources(run):
        raw = src.read_text(encoding="utf-8", errors="replace")
        body = raw if src.name == "script_clean.txt" else _strip_internal(raw)
        if not body.strip():
            continue
        if _unsafe(body):
            _skip(f"文稿含憑證樣式 {src.name}")
            return None
        if src.name == "script_clean.txt":
            files["script_clean.txt"] = body if body.endswith("\n") else body + "\n"
        elif not wrote_narration:
            files["narration.txt"] = body
            wrote_narration = True
    desc = run / "deliver" / "yt_title_desc.txt"
    if desc.is_file():
        text = desc.read_text(encoding="utf-8", errors="replace")
        if _unsafe(text):
            _skip("標題說明含憑證樣式")
            return None
        files["yt_title_desc.txt"] = text if text.endswith("\n") else text + "\n"
    if "narration.txt" not in files and "script_clean.txt" not in files:
        _skip("無文稿")
        return None
    slug = run.name
    files["public.txt"] = (
        f"video_id={vid}\n"
        f"title={title}\n"
        f"watch={watch}\n"
        f"slug={slug}\n"
    )
    return files


def _git(
    mirror: Path, args: list[str], *, timeout: int = GIT_TIMEOUT_SEC
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(mirror), *args],
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def _git_push(mirror: Path) -> subprocess.CompletedProcess[str]:
    # 首批文稿可能略久；仍硬上限，逾時＝skip 不擋工序
    return _git(mirror, ["push", "-u", "origin", "HEAD:main"], timeout=120)


def _ensure_mirror(out: Path, remote: str, *, require_fetch: bool = False) -> Path | None:
    """拉／推前準備鏡像。require_fetch＝下傳時必須抓到遠端，否則回 None。"""
    mirror = _mirror(out)
    try:
        mirror.mkdir(parents=True, exist_ok=True)
        if not (mirror / ".git").is_dir():
            init = _git(mirror, ["init", "-b", "main"])
            if init.returncode != 0:
                print(f"[{CODE}] skip｜git init {init.stderr.strip()[:180]}", flush=True)
                return None
            _git(mirror, ["remote", "add", "origin", remote])
        else:
            _git(mirror, ["remote", "set-url", "origin", remote])
        fetched = _git(mirror, ["fetch", "--depth", "1", "origin", "main"])
        if fetched.returncode == 0:
            _git(mirror, ["checkout", "-B", "main", "FETCH_HEAD"])
            return mirror
        err = (fetched.stderr or fetched.stdout or "").strip().replace("\n", " ")[:220]
        print(f"[{CODE}] skip｜git fetch 失敗｜{err or 'no stderr'}", flush=True)
        if require_fetch:
            return None
        # 推送：本地鏡像仍可先寫，稍後 push 再失敗
        return mirror
    except subprocess.TimeoutExpired:
        print(f"[{CODE}] skip｜git 逾時", flush=True)
        return None
    except OSError as exc:
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)
        return None


def _commit_push(mirror: Path) -> None:
    _git(mirror, ["add", "--", _PRODUCT_DIR, "index.tsv"])
    diff = _git(mirror, ["diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        print(f"[{CODE}] 無新文稿", flush=True)
        return
    commit = _git(
        mirror,
        [
            "-c",
            "user.name=itracehk",
            "-c",
            "user.email=itracehk@users.noreply.github.com",
            "commit",
            "-m",
            "G01 public narration (week)",
        ],
    )
    if commit.returncode != 0:
        print(f"[{CODE}] skip｜commit {commit.stderr.strip()[:180]}", flush=True)
        return
    push = _git_push(mirror)
    if push.returncode != 0:
        err = (push.stderr or push.stdout or "").strip().replace("\n", " ")[:180]
        print(f"[{CODE}] skip｜push {err}", flush=True)
        return
    print(f"[{CODE}] push ok", flush=True)


def _write_index(mirror: Path, video_id: str, slug: str, title: str) -> None:
    path = mirror / "index.tsv"
    rows: list[str] = []
    if path.is_file():
        rows = [
            ln
            for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
            if ln.strip() and not ln.startswith(video_id + "\t")
        ]
    safe_title = title.replace("\t", " ").replace("\n", " ")
    rows.append(f"{video_id}\t{slug}\t{safe_title}")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def _vid_title_from_bundle(bundle: dict[str, str]) -> tuple[str, str]:
    vid = ""
    title = ""
    for line in bundle.get("public.txt", "").splitlines():
        if line.startswith("video_id="):
            vid = line.split("=", 1)[1].strip()
        elif line.startswith("title="):
            title = line.split("=", 1)[1].strip()
    return vid, title


def _write_bundle(mirror: Path, run: Path, bundle: dict[str, str]) -> str:
    vid, title = _vid_title_from_bundle(bundle)
    if not vid:
        return ""
    dest = mirror / _PRODUCT_DIR / vid
    dest.mkdir(parents=True, exist_ok=True)
    for name, text in bundle.items():
        (dest / name).write_text(text, encoding="utf-8")
    _write_index(mirror, vid, run.name, title)
    return vid


def push_after_upload(run: Path, *, video_id: str = "") -> None:
    """上載收尾。任何失敗都不丟出。"""
    try:
        out = _out_root()
        remote = read_remote(out)
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端", flush=True)
            return
        bundle = build_public_bundle(run, video_id=video_id)
        if not bundle:
            return
        mirror = _ensure_mirror(out, remote)
        if mirror is None:
            return
        if not _write_bundle(mirror, run, bundle):
            return
        _commit_push(mirror)
    except Exception as exc:  # noqa: BLE001 — 旁路不得擋上載
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def push_all_public(*, goods: Path | None = None) -> None:
    """依上傳索引一次寫入可公開文稿後推遠端。失敗只 skip。"""
    try:
        out = _out_root()
        remote = read_remote(out)
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端", flush=True)
            return
        index_path = Path(__file__).resolve().parent / "WEEK_UPLOAD_ID_INDEX.txt"
        goods_root = goods or (out / "goods" / "week")
        if not index_path.is_file():
            print(f"[{CODE}] skip｜無上傳索引", flush=True)
            return
        mirror = _ensure_mirror(out, remote)
        if mirror is None:
            return
        written = 0
        skipped = 0
        seen: set[str] = set()
        for line in index_path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split("\t")
            if len(parts) < 2:
                continue
            vid, slug = parts[0].strip(), parts[1].strip()
            if not vid or vid in seen:
                continue
            seen.add(vid)
            run = goods_root / slug
            if not run.is_dir():
                skipped += 1
                continue
            bundle = build_public_bundle(run, video_id=vid, quiet=True)
            if not bundle:
                skipped += 1
                continue
            if _write_bundle(mirror, run, bundle):
                written += 1
            else:
                skipped += 1
        print(f"[{CODE}] batch written={written} skipped={skipped}", flush=True)
        if written:
            readme = mirror / "README.md"
            if not readme.is_file():
                readme.write_text(
                    "# worldlens-docs\n\n"
                    "Public narration archives only "
                    "(narration / title-desc / video_id). No secrets, no media.\n"
                    "Layout: flash/<video_id>/ · week/<video_id>/\n",
                    encoding="utf-8",
                )
                _git(mirror, ["add", "--", "README.md"])
            _commit_push(mirror)
        else:
            print(f"[{CODE}] 無可推文稿", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def _has_local_narration(run: Path) -> bool:
    audio = run / "audio"
    if not audio.is_dir():
        return False
    for path in audio.glob("narration*.txt"):
        try:
            if path.stat().st_size > 120:
                return True
        except OSError:
            continue
    return False


def _apply_pull_from_mirror(
    mirror: Path,
    run: Path,
    *,
    video_id: str,
    force: bool = False,
    quiet: bool = False,
) -> bool:
    """從已 fetch 的鏡像寫入一集。True＝有寫入。不呼叫 git。"""
    vid = (video_id or "").strip()
    if not re.fullmatch(r"[0-9A-Za-z_-]{6,20}", vid):
        return False
    if not force and _has_local_narration(run):
        return False
    src = mirror / _PRODUCT_DIR / vid
    narration = src / "narration.txt"
    if not narration.is_file():
        if not quiet:
            print(
                f"[{CODE}] 遠端無文稿 {vid}（無 {_PRODUCT_DIR}/{vid}/narration.txt）",
                flush=True,
            )
        return False
    body = narration.read_text(encoding="utf-8", errors="replace")
    if _unsafe(body) or len(body.strip()) < 40:
        if not quiet:
            print(f"[{CODE}] skip｜遠端文稿不合格 {vid}", flush=True)
        return False
    audio = run / "audio"
    audio.mkdir(parents=True, exist_ok=True)
    target = audio / "narration_v2_hormone.txt"
    if not force and target.is_file() and target.stat().st_size > 120:
        return False
    before = ""
    if target.is_file():
        try:
            before = target.read_text(encoding="utf-8", errors="replace")
        except OSError:
            before = ""
    new_body = body if body.endswith("\n") else body + "\n"
    wrote = False
    if before != new_body:
        target.write_text(new_body, encoding="utf-8")
        wrote = True
    clean = src / "script_clean.txt"
    if clean.is_file():
        text = clean.read_text(encoding="utf-8", errors="replace")
        if not _unsafe(text):
            dest = audio / "script_clean.txt"
            new_clean = text if text.endswith("\n") else text + "\n"
            old_clean = ""
            if dest.is_file():
                try:
                    old_clean = dest.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    old_clean = ""
            if force or not dest.is_file() or old_clean != new_clean:
                if old_clean != new_clean:
                    dest.write_text(new_clean, encoding="utf-8")
                    wrote = True
    desc = src / "yt_title_desc.txt"
    if desc.is_file():
        text = desc.read_text(encoding="utf-8", errors="replace")
        if not _unsafe(text):
            dest = run / "deliver" / "yt_title_desc.txt"
            new_desc = text if text.endswith("\n") else text + "\n"
            old = ""
            if dest.is_file():
                try:
                    old = dest.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    old = ""
            if force or not dest.is_file() or old != new_desc:
                if old != new_desc:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_text(new_desc, encoding="utf-8")
                    wrote = True
    if wrote and not quiet:
        print(f"[{CODE}] pull{'｜force' if force else ''}｜{vid}｜{run.name}", flush=True)
    return wrote


def pull_docs(run: Path, *, video_id: str, force: bool = False) -> None:
    """預設本機無文稿才補。`--force`＝手動下傳／GitHub 手改後覆寫。失敗不丟出。"""
    try:
        vid = (video_id or "").strip()
        if not re.fullmatch(r"[0-9A-Za-z_-]{6,20}", vid):
            return
        if not force and _has_local_narration(run):
            return
        out = _out_root()
        remote = read_remote(out)
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端", flush=True)
            return
        mirror = _ensure_mirror(out, remote, require_fetch=True)
        if mirror is None:
            return
        _apply_pull_from_mirror(mirror, run, video_id=vid, force=force, quiet=False)
    except Exception as exc:  # noqa: BLE001 — 旁路不得擋同步
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def pull_all_public(*, goods: Path | None = None, force: bool = False) -> None:
    """依上傳索引從遠端拉文稿。**整批只 git fetch 一次**。"""
    try:
        out = _out_root()
        remote = read_remote(out)
        if not remote:
            print(f"[{CODE}] skip｜未設定遠端", flush=True)
            return
        index_path = Path(__file__).resolve().parent / "WEEK_UPLOAD_ID_INDEX.txt"
        goods_root = goods or (out / "goods" / "week")
        if not index_path.is_file():
            print(f"[{CODE}] skip｜無上傳索引", flush=True)
            return
        print(f"[{CODE}] pull-all｜fetch 一次…", flush=True)
        mirror = _ensure_mirror(out, remote, require_fetch=True)
        if mirror is None:
            return
        pulled = 0
        skipped = 0
        seen: set[str] = set()
        for line in index_path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split("\t")
            if len(parts) < 2:
                continue
            vid, slug = parts[0].strip(), parts[1].strip()
            if not vid or vid in seen:
                continue
            seen.add(vid)
            run = goods_root / slug
            if not run.is_dir():
                skipped += 1
                continue
            if _apply_pull_from_mirror(
                mirror, run, video_id=vid, force=force, quiet=True
            ):
                pulled += 1
            else:
                skipped += 1
        print(
            f"[{CODE}] pull-all pulled={pulled} skipped={skipped} "
            f"force={int(force)} vids={len(seen)}",
            flush=True,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"[{CODE}] skip｜{type(exc).__name__}: {exc}", flush=True)


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="G01 文稿旁路 week（失敗不擋工序）")
    ap.add_argument("--run", type=Path, help="goods/week/<slug>")
    ap.add_argument("--video-id", default="")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--push-all", action="store_true", help="依上傳索引批次推可公開文稿")
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--pull-all", action="store_true", help="依上傳索引從 GitHub 拉文稿")
    ap.add_argument(
        "--force",
        action="store_true",
        help="下傳時覆寫本機文稿（GitHub 手改後用）",
    )
    ap.add_argument("--show", action="store_true", help="只列出可公開檔名，不寫、不推")
    args = ap.parse_args()
    if args.push_all:
        push_all_public()
        return 0
    if args.pull_all:
        pull_all_public(force=args.force)
        return 0
    if args.show:
        if not args.run:
            print(f"[{CODE}] 要 --run", flush=True)
            return 0
        bundle = build_public_bundle(args.run, video_id=args.video_id)
        if not bundle:
            return 0
        print(f"[{CODE}] public files: {', '.join(sorted(bundle))}", flush=True)
        blob = "\n".join(bundle.values())
        print(
            f"[{CODE}] secret_hit={int(_unsafe(blob))} "
            f"studio_url={int('studio.youtube.com' in blob)}",
            flush=True,
        )
        return 0
    if args.push and args.run:
        push_after_upload(args.run, video_id=args.video_id)
        return 0
    if args.pull and args.run:
        pull_docs(
            args.run,
            video_id=args.video_id or _receipt_kv(args.run).get("video_id", ""),
            force=args.force,
        )
        return 0
    print(
        f"[{CODE}] 旁路待命｜--show|--push|--push-all|--pull|--pull-all [--force]",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
