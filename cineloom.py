"""CineLoom · 影织 V5.1 — 双形态电影动画引擎 CLI（人类创作工具 + Agent Skill 渲染后端）。

示例：
  # 1) 盘点当前可用的剪影资产、Foley 音效、天光与运镜枚举（Agent / 人类通用）
  python cineloom.py --list-assets --json

  # 2) 静态校验剧本结构、时长、缺失剪影与关键词踩点命中情况
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --validate --json

  # 3) 几秒极速拍出全片各幕关键帧 + 3:4 封面，供多模态看图自检构图
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --snapshot --aspect both --json

  # 4) 一鱼三吃正式压制（16:9 横屏 + 9:16 竖屏 + 3:4 封面，多进程并行）
  python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both

  # 5) 一句话让 AI 导演生成新剧本 + 专属 SVG 剪影
  python cineloom.py --generate "爱因斯坦 1905 奇迹年" --aspect both
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from src.audio.soundscape import list_available_bgms, list_available_sfx
from src.config import CAMERA_PRESETS_META, CLASSIC_SCENE_IDS, MOOD_OPTIONS, OUTPUT_DIR, SKY_PRESETS_META
from src.engine.generator import build_director_prompt, generate_project_with_llm
from src.engine.pipeline import run_cineloom_pipeline
from src.engine.stage_builder import list_available_silhouettes
from src.engine.validator import validate_project
from src.renderer.snapshot import render_project_snapshots


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="CineLoom · 影织 V5.1 — 半程序化 2.5D 多画幅电影动画引擎（独立工具 + Agent Skill 双形态）"
    )
    parser.add_argument(
        "--script",
        type=str,
        default="presets/sushi_dingfengbo_hybrid.json",
        help="剧本 JSON 路径（支持全新半程序化 composition 与经典 V4 剧本）",
    )
    # Agent Skill & 自动化工作流原语
    parser.add_argument("--list-assets", action="store_true", help="列出全部可用剪影 SVG/PNG、Foley 音效、BGM 与天光/运镜预设")
    parser.add_argument("--validate", action="store_true", help="静态校验剧本结构、字数时长、缺失剪影路径与关键词踩点命中")
    parser.add_argument("--snapshot", action="store_true", help="秒级拍出全片各幕关键帧与 3:4 封面（供看图自检构图，不压视频）")
    parser.add_argument("--json", action="store_true", help="以结构化 JSON 格式输出结果（便于 Agent 解析）")

    # AI 生成与提示词导出
    parser.add_argument("--generate", type=str, default="", help="AI 导演一键生成主题（需 .env 中配置 LLM_API_KEY）")
    parser.add_argument("--style-note", type=str, default="", help="配合 --generate / --dump-prompt 的额外风格说明")
    parser.add_argument("--generate-only", action="store_true", help="配合 --generate：仅生成剧本与 SVG 剪影，暂不渲染视频")
    parser.add_argument("--dump-prompt", type=str, default="", help="零密钥导出某主题的完整 V5 导演 Prompt 并退出")

    # 渲染参数
    parser.add_argument(
        "--aspect",
        type=str,
        default="16:9",
        choices=["16:9", "9:16", "both"],
        help="输出画幅：16:9（横屏）/ 9:16（竖屏手机安全区）/ both（横屏+竖屏+3:4封面，一鱼三吃）",
    )
    parser.add_argument("--workers", type=int, default=0, help="并行渲染路数（0=自动按核数与帧数决定，1=单路）")
    parser.add_argument(
        "--tts",
        type=str,
        default="auto",
        choices=["auto", "seed_audio", "doubao", "edge"],
        help="配音引擎：auto（有密钥用 Seed-Audio/豆包，无密钥自动降级免费 Edge-TTS）/ seed_audio / doubao / edge",
    )
    parser.add_argument("--speaker", type=str, default="susu_female", help="Seed-Audio 风格或豆包音色 ID")
    parser.add_argument("--resource-id", type=str, default="", help="豆包资源 ID（默认 seed-tts-2.0）")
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
    parser.add_argument("--bgm-file", type=str, default="", help="自定义 BGM 路径、soundscape（默认）或 none（纯人声）")
    parser.add_argument("--bgm-start", type=float, default=0.0, help="自定义 BGM 截取起点（秒）")
    parser.add_argument("--bgm-volume", type=float, default=0.22, help="BGM 音量")
    parser.add_argument("--fps", type=int, default=30, help="输出帧率（30 / 24）")
    parser.add_argument("--out-name", type=str, default="", help="输出子目录名")
    parser.add_argument("--cover-only", action="store_true", help="仅导出 3:4 电影封面，跳过视频渲染")
    return parser


def _handle_list_assets(as_json: bool) -> None:
    payload = {
        "silhouettes": list_available_silhouettes(),
        "sfx": list_available_sfx(),
        "bgms": list_available_bgms(),
        "sky_presets": [x["id"] for x in SKY_PRESETS_META],
        "camera_presets": [x["id"] for x in CAMERA_PRESETS_META],
        "moods": [x["id"] for x in MOOD_OPTIONS],
        "classic_scenes": CLASSIC_SCENE_IDS,
        "particles": ["rain", "snow", "petals", "bamboo_leaves", "embers", "dust", "birds", "smoke"],
        "cue_actions": ["lightning_flash", "rain_surge", "star_burst", "camera_shake", "glow_pulse"],
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print("✦ 内置/自定义剪影资产 (assets/silhouettes/):")
    for it in payload["silhouettes"]:
        print(f"  - {it['id']}")
    print(f"✦ 天光预设: {', '.join(payload['sky_presets'])}")
    print(f"✦ 2.5D 运镜: {', '.join(payload['camera_presets'])}")
    print(f"✦ 粒子系统: {', '.join(payload['particles'])}")
    print(f"✦ 踩点脉冲: {', '.join(payload['cue_actions'])}")


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_assets:
        _handle_list_assets(args.json)
        return

    if args.dump_prompt:
        sys_p, usr_p = build_director_prompt(args.dump_prompt, args.style_note)
        if args.json:
            print(json.dumps({"system_prompt": sys_p, "user_prompt": usr_p}, ensure_ascii=False, indent=2))
        else:
            print("========== SYSTEM PROMPT ==========\n")
            print(sys_p)
            print("\n========== USER PROMPT ==========\n")
            print(usr_p)
        return

    if args.generate:
        if not args.json:
            print(f"[CineLoom AI 导演] 正在生成 V5 剧本与专属 SVG 剪影：{args.generate} …")
        gen = generate_project_with_llm(topic=args.generate, style_note=args.style_note)
        project = gen["project"]
        if args.generate_only:
            if args.json:
                print(json.dumps(gen, ensure_ascii=False, indent=2))
            else:
                print(f"  ✦ 剧本已保存: {gen['preset_path']}（模型: {gen['model_used']}）")
                if gen["saved_svgs"]:
                    print(f"  ✦ 新增专属 SVG 剪影: {', '.join(gen['saved_svgs'])}")
            return
    else:
        sp = Path(args.script)
        if not sp.exists():
            print(f"找不到剧本文件: {sp}", file=sys.stderr)
            sys.exit(1)
        project = json.loads(sp.read_text(encoding="utf-8"))

    # 模式 1：静态校验
    if args.validate:
        report = validate_project(project)
        if args.json:
            print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        else:
            status = "PASS" if report.ok else "FAIL"
            print(f"[CineLoom 校验: {status}] {report.scene_count} 幕 · {report.char_count} 字 · 预计 {report.est_duration_sec:.1f}s")
            for e in report.errors:
                print(f"  [ERROR] {e}")
            for w in report.warnings:
                print(f"  [WARN]  {w}")
        sys.exit(0 if report.ok else 2)

    # 模式 2：秒级分幕关键帧自检快拍
    if args.snapshot:
        snap_dir = OUTPUT_DIR / (args.out_name or "_snapshots")
        snap = render_project_snapshots(project, aspect=args.aspect, out_dir=snap_dir, include_cover=True)
        if args.json:
            print(json.dumps(snap, ensure_ascii=False, indent=2))
        else:
            print(f"[CineLoom 快拍完成] 目录: {snap['snapshot_dir']}（预计全片 {snap['est_duration_sec']}s）")
            if snap["cover_path"]:
                print(f"  3:4 封面: {snap['cover_path']}")
            for asp, rows in snap["frames"].items():
                print(f"  画幅 {asp}:")
                for r in rows:
                    print(f"    - 第 {r['scene_index'] + 1:02d} 幕 ({r['chapter']}) @ {r['time_sec']}s -> {r['path']}")
        return

    custom_audio = Path(args.audio) if args.audio else None
    if custom_audio and not custom_audio.exists():
        print(f"找不到外置配音文件: {custom_audio}", file=sys.stderr)
        sys.exit(1)

    if not args.json:
        print(f"[CineLoom V5.1] 加载剧本：{project.get('title')}（{len(project.get('scenes', []))} 幕 · 画幅 {args.aspect}）")

    def _cb(pct: int, msg: str):
        if not args.json:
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

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    print("\n================ CineLoom V5.1 成品清单 ================")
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
