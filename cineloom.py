"""CineLoom · 影织 V5.0 — 半程序化 2.5D 多画幅电影动画引擎统一命令行入口。

示例：
  # 1) 零密钥一键渲染：一鱼三吃（同时输出 16:9 横屏 + 9:16 竖屏 + 3:4 封面，自动多核并行提速）
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both

  # 2) 一句话让 AI 导演自动生成新剧本 + 专属 SVG 剪影并直接渲染成片（需 .env 中配置 LLM_API_KEY）
  python cineloom.py --generate "爱因斯坦 1905 奇迹年：专利局三等小职员写下相对论" --aspect both

  # 3) 零 API Key 导出完整导演 Prompt（直接发给任意网页版 AI 生成剧本和 SVG）
  python cineloom.py --dump-prompt "梵高在圣雷米疗养院画下《星空》"

  # 4) 导入外部配音 + 强制对齐 + 4 路并行压制
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --audio my_voice.mp3 --align auto --workers 4
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.engine.generator import build_director_prompt, generate_project_with_llm
from src.engine.pipeline import run_cineloom_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CineLoom · 影织 V5.0 — 半程序化 2.5D 多画幅电影动画引擎（1080p 30fps）"
    )
    parser.add_argument(
        "--script",
        type=str,
        default="presets/sushi_dingfengbo_hybrid.json",
        help="剧本 JSON 路径（支持全新半程序化 composition 与经典 V4 剧本）",
    )
    parser.add_argument(
        "--generate",
        type=str,
        default="",
        help="AI 导演一键生成主题（需在 .env 配置 LLM_API_KEY，自动产出剧本 + 专属 SVG 剪影）",
    )
    parser.add_argument("--style-note", type=str, default="", help="配合 --generate / --dump-prompt 的额外风格说明")
    parser.add_argument("--generate-only", action="store_true", help="配合 --generate：仅生成剧本与 SVG 剪影，暂不渲染视频")
    parser.add_argument("--dump-prompt", type=str, default="", help="零密钥导出某主题的完整 V5 导演 Prompt 并退出")
    parser.add_argument(
        "--aspect",
        type=str,
        default="16:9",
        choices=["16:9", "9:16", "both"],
        help="输出画幅：16:9（横屏）/ 9:16（竖屏手机安全区）/ both（同时导出横屏+竖屏+3:4封面，一鱼三吃）",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="并行渲染无头浏览器进程数（0=自动按 CPU 核数 1~4 路并行；填 1 关闭并行）",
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
        help="时间轴对齐模式（默认 auto：原生词边界 → Whisper 强制对齐 → NumPy VAD 气口吸附）",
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

    if args.dump_prompt:
        sys_p, usr_p = build_director_prompt(args.dump_prompt, args.style_note)
        print("========== SYSTEM PROMPT ==========\n")
        print(sys_p)
        print("\n========== USER PROMPT ==========\n")
        print(usr_p)
        return

    if args.generate:
        print(f"[CineLoom AI 导演] 正在生成 V5 剧本与专属 SVG 剪影：{args.generate} …")
        gen = generate_project_with_llm(topic=args.generate, style_note=args.style_note)
        project = gen["project"]
        print(f"  ✦ 剧本已保存: {gen['preset_path']}（模型: {gen['model_used']}）")
        if gen["saved_svgs"]:
            print(f"  ✦ 新增专属 SVG 剪影: {', '.join(gen['saved_svgs'])}")
        if args.generate_only:
            return
    else:
        sp = Path(args.script)
        if not sp.exists():
            print(f"找不到剧本文件: {sp}", file=sys.stderr)
            sys.exit(1)
        project = json.loads(sp.read_text(encoding="utf-8"))

    custom_audio = Path(args.audio) if args.audio else None
    if custom_audio and not custom_audio.exists():
        print(f"找不到外置配音文件: {custom_audio}", file=sys.stderr)
        sys.exit(1)

    print(f"[CineLoom V5.0] 加载剧本：{project.get('title')}（{len(project.get('scenes', []))} 幕 · 画幅 {args.aspect}）")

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
        aspect=args.aspect,
        workers=args.workers,
        output_name=args.out_name,
        render_video=not args.cover_only,
        render_cover=True,
        progress_cb=_cb,
    )

    print("\n================ CineLoom V5.0 成品清单 ================")
    print(f"输出目录   : {res['output_dir']}")
    print(f"总时长     : {res['duration_sec']}s | 渲染耗时: {res['render_sec']}s ({res['workers_used']} 路并行)")
    print(f"配音引擎   : {res['provider_used']} ({res['voice_note']})")
    print(f"时间对齐   : {res['align_method']} ({res['align_detail']})")
    if res.get("video_16x9_path"):
        print(f"16:9 横屏  : {res['video_16x9_path']}")
    if res.get("video_9x16_path"):
        print(f"9:16 竖屏  : {res['video_9x16_path']}")
    if res.get("cover_path"):
        print(f"3:4 封面   : {res['cover_path']}")
    print("========================================================")


if __name__ == "__main__":
    main()
