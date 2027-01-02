"""CineLoom local creator studio prefill. Public release always stays manual."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.publish.driver import dispatch, write_report
from src.publish.spec import LIMITS, MODES, build_plan, platform_list


def build_parser():
    parser = argparse.ArgumentParser(description="四平台本机预填，最终发布由创作者手动完成", allow_abbrev=False)
    parser.add_argument("source", nargs="?", help="输出目录或 MP4")
    parser.add_argument("--mode", choices=MODES, default="draft")
    parser.add_argument("--platforms", default=",".join(LIMITS))
    parser.add_argument("--schedule", metavar="YYYY-MM-DD HH:MM")
    parser.add_argument("--bili-zone")
    parser.add_argument("--login-only", action="store_true", help="仅打开后台，扫码后关闭窗口")
    parser.add_argument("--auto-cover", action="store_true", help="缺少 3:4 封面时从横屏成片生成")
    parser.add_argument("--prefer-web", action="store_true")
    for name in ("video", "copy", "cover-16x9", "cover-3x4"):
        parser.add_argument("--" + name, type=Path)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        platforms = platform_list(args.platforms)
        if args.login_only:
            plan = {"mode": args.mode, "login_only": True, "platforms": {p: {} for p in platforms}}
        else:
            plan = build_plan(args.source, mode=args.mode, platforms=platforms, schedule=args.schedule,
                              bili_zone=args.bili_zone, auto_cover=args.auto_cover, prefer_web=args.prefer_web,
                              video=args.video, copy=args.copy, cover_16x9=args.cover_16x9, cover_3x4=args.cover_3x4)
        report = asyncio.run(dispatch(plan))
    except (ValueError, OSError, RuntimeError) as exc:
        report = write_report({"mode": args.mode, "error": str(exc)})
        parser.error(f"{exc} （报告 {report['report_path']}）")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(any(p["status"] in ("error", "incomplete", "wrong_origin", "login_required") and not
                   (args.login_only and p["status"] == "login_required") for p in report["platforms"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
