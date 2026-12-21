"""CineLoom · 影织 — 半程序化电影动画引擎统一命令行入口。

示例：
  # 1) 零密钥一键渲染第 02 期半程序化混合示例（苏轼《定风波》）
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json

  # 2) 向下兼容渲染第 01 期经典全程序化示例（泰戈尔）
  python cineloom.py --script presets/v4_tagore_living.json --out-name tagore_ep01

  # 3) 导入外部配音 + 强制对齐（auto 会自动选择 Whisper API / faster-whisper / NumPy VAD）
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --audio my_voice.mp3 --align auto

  # 4) 仅渲染 3:4 电影封面（秒出图调试构图）
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --cover-only
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.engine.pipeline import run_cineloom_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CineLoom · 影织 — 半程序化 2D 剪影光影电影动画引擎（1080p 30fps）"
    )
    parser.add_argument(
        "--script",
        type=str,
        default="presets/sushi_dingfengbo_hybrid.json",
        help="剧本 JSON 路径（支持全新半程序化 composition 与经典 V4 剧本）",
    )
    parser.add_argument(
        "--tts",
        type=str,
        default="auto",
        choices=["auto", "seed_audio", "doubao", "edge"],
        help="配音引擎：auto（有密钥用 Seed-Audio/豆包，无密钥自动降级免费 Edge-TTS）/ seed_audio / doubao / edge",
    )
    parser.add_argument(
        "--speaker",
        type=str,
        default="susu_female",
        help="Seed-Audio 风格预设（susu_female / docu_male / poetic_female）或豆包音色 ID",
    )
    parser.add_argument("--resource-id", type=str, default="", help="豆包资源 ID（默认读取 .env 中的 seed-tts-2.0）")
    parser.add_argument("--voice", type=str, default="zh-CN-XiaoxiaoNeural", help="Edge-TTS 语音主播")
    parser.add_argument("--rate", type=str, default="+14%", help="Edge-TTS / 豆包语速（建议 +10%% ~ +18%%）")
    parser.add_argument("--audio", type=str, default="", help="外置配音 .mp3/.wav 路径（跳过 TTS，直接强制对轨）")
    parser.add_argument(
        "--align",
        type=str,
        default="auto",
        choices=["auto", "native", "whisper_api", "whisper_local", "vad", "proportional"],
        help="字幕/分幕时间轴对齐模式（默认 auto：原生词边界 → Whisper 强制对齐 → NumPy VAD 气口吸附）",
    )
    parser.add_argument(
        "--bgm-file",
        type=str,
        default="",
        help="自定义 BGM 路径、soundscape（内置情绪音景，默认）或 none（纯人声版）",
    )
    parser.add_argument("--bgm-start", type=float, default=0.0, help="自定义 BGM 截取起点（秒）")
    parser.add_argument("--bgm-volume", type=float, default=0.22, help="BGM 音量（自定义歌曲推荐 0.15~0.22，内置音景 0.28~0.34）")
    parser.add_argument("--fps", type=int, default=30, help="输出帧率（30 电影流畅 / 24 胶片极速）")
    parser.add_argument("--out-name", type=str, default="", help="输出子目录名")
    parser.add_argument("--cover-only", action="store_true", help="仅导出 3:4 电影封面，跳过视频渲染")
    return parser


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)

    sp = Path(args.script)
    if not sp.exists():
        print(f"找不到剧本文件: {sp}", file=sys.stderr)
        sys.exit(1)

    project = json.loads(sp.read_text(encoding="utf-8"))
    custom_audio = Path(args.audio) if args.audio else None
    if custom_audio and not custom_audio.exists():
        print(f"找不到外置配音文件: {custom_audio}", file=sys.stderr)
        sys.exit(1)

    print(f"[CineLoom] 加载剧本：{project.get('title')}（{len(project.get('scenes', []))} 幕）")

    def _cb(pct: int, msg: str):
        print(f"  [{pct:3d}%] {msg}", flush=True)

    res = run_cineloom_pipeline(
        project=project,
        voice=args.voice,
        rate=args.rate,
        tts_provider=args.tts,
        doubao_speaker=args.speaker,
        doubao_resource_id=args.resource_id,
        custom_audio=custom_audio,
        align_mode=args.align,
        custom_bgm=args.bgm_file,
        bgm_start_sec=args.bgm_start,
        bgm_volume=args.bgm_volume,
        fps=args.fps,
        output_name=args.out_name,
        render_video=not args.cover_only,
        render_cover=True,
        progress_cb=_cb,
    )

    print("\n================ CineLoom 成品清单 ================")
    print(f"输出目录  : {res['output_dir']}")
    print(f"总时长    : {res['duration_sec']}s | 场景幕数: {res['scene_count']} 幕")
    print(f"配音引擎  : {res['provider_used']} ({res['voice_note']})")
    print(f"时间对齐  : {res['align_method']} ({res['align_detail']})")
    if res["video_path"]:
        print(f"16:9 成片 : {res['video_path']}")
    if res["cover_path"]:
        print(f"3:4 封面  : {res['cover_path']}")
    print("===================================================")


if __name__ == "__main__":
    main()
