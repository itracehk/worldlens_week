#!/usr/bin/env python3
"""匯報 P05｜CapCut 人手流程 → 本機 ffmpeg 工人（剪映式五段）。

正本：`ops/template/WEEK/notes/使用 CapCut（剪映國際版）製片的核心流程.md`

用法：
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run goods/week/<slug> --plan
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run goods/week/<slug> --preview-sec 3
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run goods/week/<slug> --render-shots
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run goods/week/<slug> --render-shot 3
  OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run goods/week/<slug> --merge-shots
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parent
OUT = PKG.parents[2]
CAPCUT_NOTE = PKG / "notes" / "使用 CapCut（剪映國際版）製片的核心流程.md"


def _rel(p: Path) -> str:
    """邏輯 OUT 相對（goods symlink 實樹 → goods/week/…）。"""
    from flash_shot_pieces import out_rel  # noqa: WPS433

    return out_rel(p)


CAPCUT_LAYOUT_ZH = (
    "【版面｜硬】一比一方圖資訊插畫（非賀卡、非簡報 mockup、非播放器）："
    "生圖透明底（工人再填 #F6F3EC）；主視覺置中約七成二，各鏡內容區同比例；"
    "字級加大（標題超大、要點約六至七成、錨點大標）；"
    "**禁**金線／描邊外框／立體卡紙邊；#C5A059 僅小 icon 填色。"
)
CAPCUT_OPENART_FORBID_ZH = (
    "【OpenArt 禁畫｜硬】頂欄頻道名／系列標題字塊、底部深色條或空歌詞帶、"
    "進度格／七日曆、金色外框／描邊矩形、播放器 mockup、疊化轉場、"
    "任何後製工序標籤文字、可讀長文段落。"
)


def capcut_storyboard_prompt_sections(*, shot_label: str) -> list[str]:
    """OpenArt 靜幀硬規（禁把 CapCut 工序術語畫進圖）。"""
    return [
        f"【靜幀｜{shot_label}】",
        "只畫本段圖表／數字／幾何元素；頂欄、底欄歌詞、進度格＝成片 ffmpeg／ASS，禁畫進本圖。",
        "禁預留底部深色條或空白歌詞帶；禁把任何工序標籤寫進畫面。",
        "【色】底 #F6F3EC；字若極少用 #1B2432；accent #C5A059 僅小圖示填色（非框線）。",
        CAPCUT_LAYOUT_ZH,
        CAPCUT_OPENART_FORBID_ZH,
    ]


def capcut_steps() -> list[dict[str, str]]:
    """CapCut 五步 ↔ 本機對應（剪輯在 week_memo_video / 本工人）。"""
    return [
        {
            "capcut": "1 建立專案與比例（16:9）",
            "ffmpeg": "flash_video_spec WEEK_FRAME 1920×1080；輸出 yt_upload.mp4",
            "env": "（固定橫板）",
        },
        {
            "capcut": "2 粗剪（OpenArt 靜幀素材＋時軸節奏）",
            "ffmpeg": "shot_XX.jpg（OpenArt）→ build_shot_segments；Ken Burns＝ffmpeg",
            "env": "flash_storyboard_openart --batch N｜WEEK_MEMO_KEN_BURNS",
        },
        {
            "capcut": "3 轉場／疊層／調色",
            "ffmpeg": "xfade=fade（疊化）；frame_fit=safe|letterbox|cover 統一底色",
            "env": "WEEK_MEMO_CROSSFADE=0.5｜WEEK_MEMO_FIT=safe",
        },
        {
            "capcut": "4 字幕與配音",
            "ffmpeg": "逐鏡 shot_pieces/audio.mp3 + 本鏡 ASS → movie.mp4",
            "env": "week_shot_audio_worker --render-shots｜禁整軌 ep_auto mp3 當主路",
        },
        {
            "capcut": "5 匯出 1080p",
            "ffmpeg": "libx264 crf20 aac 192k +faststart",
            "env": "WEEK_MEMO_FPS=25|30",
        },
    ]


def capcut_plan(run: Path) -> dict:
    run = run.resolve()
    deliver = run / "deliver"
    frames = deliver / "storyboard_frames"
    shots = sorted(frames.glob("shot_*.jpg")) if frames.is_dir() else []
    return {
        "worker": "week_capcut_worker.py",
        "capcut_note": _rel(CAPCUT_NOTE) if CAPCUT_NOTE.is_file() else "",
        "run": _rel(run),
        "inputs": {
            "storyboard_memo": _rel(deliver / "storyboard_memo_v14.md"),
            "storyboard_frames": _rel(frames),
            "frame_count": len(shots),
            "audio": "deliver/shot_pieces/shot_NN/audio.mp3（逐鏡；併片不用整軌 mp3）",
            "narration": "shot_pieces/shot_NN/narration.txt＋全集 audio/narration_*.txt（寫稿）",
        },
        "outputs": {
            "full": "deliver/yt_upload.mp4",
            "preview_canonical": "deliver/storyboard_compose_preview_<N>s.mp4（--compose-overlays）",
            "preview_legacy": "deliver/storyboard_capcut_preview.mp4（xfade 旁路）",
            "manifest": "deliver/capcut_compose.json",
        },
        "steps": capcut_steps(),
        "cli": {
            "plan": f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run {_rel(run)} --plan',
            "preview_compose_34s": (
                f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py '
                f'--run {_rel(run)} --preview-sec 34 --compose-overlays'
            ),
            "preview_3s": f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run {_rel(run)} --preview-sec 3',
            "render": f'OUT_ROOT="$(pwd -L)" python3 ops/template/WEEK/week_capcut_worker.py --run {_rel(run)} --render',
        },
    }


def _apply_env(args: argparse.Namespace) -> None:
    if args.crossfade is not None:
        os.environ["WEEK_MEMO_CROSSFADE"] = str(args.crossfade)
    if args.fit:
        os.environ["WEEK_MEMO_FIT"] = args.fit
    if args.ken_burns:
        os.environ["WEEK_MEMO_KEN_BURNS"] = "1"
    if args.fps:
        os.environ["WEEK_MEMO_FPS"] = str(args.fps)


def _write_manifest(run: Path, body: dict) -> Path:
    path = run / "deliver" / "capcut_compose.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> int:
    ap = argparse.ArgumentParser(
        description="匯報 CapCut 式剪輯工人（ffmpeg）",
    )
    ap.add_argument("--run", type=Path, required=True, help="goods/week/<slug>")
    ap.add_argument("--plan", action="store_true", help="印五步對照與本集素材")
    ap.add_argument(
        "--preview-sec",
        type=float,
        default=0,
        help="試剪秒數（CapCut 粗剪試看；預設首鏡+截斷口播）",
    )
    ap.add_argument(
        "--render-shots",
        action="store_true",
        help="逐鏡 compose → deliver/storyboard_shots/（審核後再 --merge-shots）",
    )
    ap.add_argument(
        "--render-shot",
        type=int,
        metavar="N",
        default=0,
        help="單鏡 → deliver/storyboard_shots/shot_NN.mp4",
    )
    ap.add_argument(
        "--render-shot-keywords",
        type=int,
        metavar="N",
        default=0,
        help="單鏡 M11 → deliver/phase1_keywords_shots/keywords_shot_NN.mp4",
    )
    ap.add_argument(
        "--render-shots-keywords",
        action="store_true",
        help="全鏡 keywords 旁路（各鏡須有 keywords[] 或 plate_layout）",
    )
    ap.add_argument(
        "--merge-shots",
        action="store_true",
        help="審核後合併 storyboard_shots → deliver/yt_upload.mp4",
    )
    ap.add_argument(
        "--merge-keywords-shots",
        action="store_true",
        help="M11 併片 → deliver/phase1_keywords_shots/keywords_full_shots.mp4",
    )
    ap.add_argument(
        "--render",
        action="store_true",
        help="compose 路線＝同 --render-shots（不自動 merge）；無 compose ＝ week_memo 全片",
    )
    ap.add_argument(
        "--render-full",
        action="store_true",
        help="跳過審核：render-shots + merge 一次做完",
    )
    ap.add_argument("--output", type=Path, default=None)
    ap.add_argument("--all-shots-preview", action="store_true", help="試剪含時軸內多鏡（非僅首鏡）")
    ap.add_argument(
        "--compose-overlays",
        action="store_true",
        help="審片正本：storyboard_compose_preview_<N>s.mp4（背景板＋盤＋RES）",
    )
    ap.add_argument("--crossfade", type=float, default=None)
    ap.add_argument("--fit", choices=("safe", "cover", "letterbox"), default=None)
    ap.add_argument("--ken-burns", action="store_true", help="靜圖 Ken Burns 1.0→1.15")
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--json", action="store_true", help="--plan 時輸出 JSON")
    args = ap.parse_args()

    run = args.run
    if not run.is_absolute():
        run = OUT / run
    run = run.resolve()
    if not run.is_dir():
        print(f"MISS run {run}", file=sys.stderr)
        return 2

    if args.plan:
        plan = capcut_plan(run)
        if args.json:
            print(json.dumps(plan, ensure_ascii=False, indent=2))
        else:
            print(f"CapCut 正本：{plan['capcut_note']}\n")
            for row in plan["steps"]:
                print(f"  {row['capcut']}")
                print(f"    → {row['ffmpeg']}")
                print(f"    env {row['env']}\n")
            print(f"本集：{plan['run']}｜分鏡圖 {plan['inputs']['frame_count']} 張")
            print(f"試剪：{plan['cli']['preview_3s']}")
            print(f"匯出：{plan['cli']['render']}")
        return 0

    if (
        not args.render
        and not args.render_shots
        and         not args.render_shot
        and not args.render_shot_keywords
        and not args.render_shots_keywords
        and not args.merge_shots
        and not args.merge_keywords_shots
        and not args.render_full
        and args.preview_sec <= 0
    ):
        ap.error(
            "需要 --plan、--preview-sec、--render-shots、--render-shot N、"
            "--render-shot-keywords N、--render-shots-keywords、"
            "--merge-shots、--merge-keywords-shots 或 --render-full"
        )

    sys.path.insert(0, str(PKG))
    _apply_env(args)

    if args.merge_keywords_shots:
        from week_compose_keywords_render import merge_keywords_shots  # noqa: WPS433

        out = merge_keywords_shots(run, out_mp4=args.output)
        manifest = {
            **capcut_plan(run),
            "last_action": "merge_keywords_shots",
            "render_mode": "week_keywords_merge",
            "output_mp4": _rel(out),
        }
        _write_manifest(run, manifest)
        print(f"wrote {_rel(out)}")
        return 0

    if args.preview_sec > 0:
        if args.compose_overlays:
            from make_yt_video import (  # noqa: WPS433
                build_cues,
                find_mp3_optional,
                find_narration,
                find_segs_dir,
                parse_chunks,
                pick_ass_font,
            )
            from week_storyboard_compose_render import _per_shot_narration_mp3  # noqa: WPS433
            from week_memo_video import (  # noqa: WPS433
                write_ass_week,
                _clip_cues,
            )
            from flash_video_spec import WEEK_FRAME_H, WEEK_FRAME_W  # noqa: WPS433
            from week_storyboard_compose_render import render_shot_with_compose  # noqa: WPS433

            deliver = run / "deliver"
            ass_path = deliver / "lyrics_capcut_preview.ass"
            mp3 = find_mp3_optional(run) or _per_shot_narration_mp3(run, 1)
            narr = find_narration(run)
            if mp3 and narr:
                cues = _clip_cues(
                    build_cues(parse_chunks(narr), find_segs_dir(run)),
                    args.preview_sec,
                )
                write_ass_week(
                    cues,
                    ass_path,
                    pick_ass_font(),
                    WEEK_FRAME_W,
                    WEEK_FRAME_H,
                )
            out = args.output or (
                deliver / f"storyboard_compose_preview_{int(args.preview_sec)}s.mp4"
            )
            render_shot_with_compose(
                run,
                shot_id=1,
                duration=args.preview_sec,
                out_mp4=out,
                ass_path=ass_path if ass_path.is_file() else None,
                mp3=mp3,
            )
        else:
            from week_memo_video import render_week_memo_preview  # noqa: WPS433

            out = render_week_memo_preview(
                run,
                preview_sec=args.preview_sec,
                out_mp4=args.output,
                first_shot_only=not args.all_shots_preview,
            )
        _write_manifest(
            run,
            {
                **capcut_plan(run),
                "last_action": "preview",
                "preview_sec": args.preview_sec,
                "preview_mp4": _rel(out),
            },
        )
        print(f"wrote {_rel(out)}")
        return 0

    from week_memo_video import (  # noqa: WPS433
        _crossfade_sec,
        _export_fps,
        _frame_fit,
        _ken_burns_enabled,
        render_week_memo,
    )

    if args.render_shot_keywords > 0 or args.render_shots_keywords:
        from week_compose_keywords_render import render_compose_shot_keywords  # noqa: WPS433

        if args.render_shots_keywords:
            from flash_shot_pieces import list_piece_shot_ids  # noqa: WPS433

            last: Path | None = None
            for sid in list_piece_shot_ids(run):
                try:
                    last = render_compose_shot_keywords(run, sid)
                except SystemExit as e:
                    print(str(e), file=sys.stderr)
            out = last or run
            mode = "week_compose_keywords_shots"
            last = "render_shots_keywords"
        else:
            out = render_compose_shot_keywords(run, args.render_shot_keywords)
            mode = f"week_compose_keywords_shot_{args.render_shot_keywords:02d}"
            last = "render_shot_keywords"
        manifest = {
            **capcut_plan(run),
            "last_action": last,
            "render_mode": mode,
            "output_mp4": _rel(out) if out else "",
        }
        _write_manifest(run, manifest)
        print(f"wrote {_rel(out)}")
        return 0

    compose_json = run / "deliver" / "storyboard_compose.v1.json"
    if compose_json.is_file():
        from week_storyboard_compose_render import (  # noqa: WPS433
            merge_compose_shots,
            render_compose_all_shots,
            render_compose_shot,
            render_week_compose_full,
        )

        if args.render_full:
            out = render_week_compose_full(run, out_mp4=args.output)
            mode = "week_compose_full"
            last = "render_full"
        elif args.merge_shots:
            out = merge_compose_shots(run, out_mp4=args.output)
            mode = "week_compose_merge"
            last = "merge_shots"
        elif args.render_shot > 0:
            out = render_compose_shot(run, args.render_shot)
            mode = f"week_compose_shot_{args.render_shot:02d}"
            last = "render_shot"
        elif args.render_shots or args.render:
            render_compose_all_shots(run)
            out = run / "deliver" / "storyboard_shots" / "compose_shots_manifest.json"
            mode = "week_compose_shots"
            last = "render_shots"
        else:
            out = render_week_memo(run, out_mp4=args.output)
            mode = "week_memo_v14"
            last = "render"
    else:
        if args.merge_shots or args.render_shots or args.render_shot:
            print("MISS storyboard_compose.v1.json", file=sys.stderr)
            return 2
        out = render_week_memo(run, out_mp4=args.output)
        mode = "week_memo_v14"
        last = "render"
    manifest = {
        **capcut_plan(run),
        "last_action": last,
        "render_mode": mode,
        "crossfade_sec": _crossfade_sec(),
        "frame_fit": _frame_fit(),
        "ken_burns": _ken_burns_enabled(),
        "fps": _export_fps(),
        "output_mp4": _rel(out) if out else "",
    }
    _write_manifest(run, manifest)
    print(f"wrote {_rel(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())