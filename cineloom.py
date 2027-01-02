"""CineLoom · 影织 — 双形态半程序化 2.5D 电影动画引擎 CLI（独立工具 + Agent Skill 渲染后端）。

示例：
  # 1) 盘点可用剪影、Foley 音效、天光、运镜、转场与字幕样式枚举
  python cineloom.py --list-assets --json

  # 2) 静态校验剧本 + SVG 体检
  python cineloom.py --script presets/einstein_1905_miracle.json --validate --json
  python cineloom.py --audit-svg --json

  # 3) 秒级关键帧快拍（供人类与多模态 Agent 看图自检构图）
  python cineloom.py --script presets/einstein_1905_miracle.json --snapshot --aspect both --json

  # 4) 正式并行压制 + 增量单幕缓存 + 自动输出发布包（.srt + 多平台文案）
  python cineloom.py --script presets/einstein_1905_miracle.json --aspect both
  python cineloom.py --script presets/einstein_1905_miracle.json --only-scenes 3,4

  # 5) 普通图片/AI 图一键去底剪影化入库
  python cineloom.py --silhouettize my_photo.jpg --out-asset hero_custom --cutout-mode silhouette

  # 6) 批量队列 + Series Kit 系列母版连载批产
  python cineloom.py --batch presets/einstein_1905_miracle.json presets/vangogh_starry_night.json --series-kit docs/series_kit.example.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from src.audio.beat_sync import detect_audio_beats
from src.audio.soundscape import list_available_bgms, list_available_sfx
from src.audio.tts import patch_voice_segment
from src.config import (
    APP_VERSION, RENDER_PROFILES,
    CAMERA_PRESETS_META,
    CHARACTERS_DIR,
    CLASSIC_SCENE_IDS,
    MOOD_OPTIONS,
    OUTPUT_DIR,
    SILHOUETTES_DIR,
    SKY_PRESETS_META,
    SUBTITLE_STYLE_OPTIONS,
    TRANSITION_OPTIONS,
)
from src.engine.batch import apply_series_kit, load_batch_script_paths, run_batch_queue
from src.engine.character_svg import build_character_stylize_prompt, convert_image_to_character_svg
from src.engine.vtracer_rig import (
    has_vtracer,
    import_character_pack_pose,
    list_character_packs,
    rig_image_with_vtracer,
    rig_layers_folder_with_vtracer,
    rig_turnaround_sheet_to_pack,
)
from src.engine.generator import (
    GENERATOR_MODES,
    V11_OPENER_STYLES,
    build_director_prompt,
    generate_project_with_llm,
)
from src.engine.image_cutout import convert_image_to_asset
from src.engine.pipeline import run_cineloom_pipeline
from src.engine.stage_builder import list_available_characters, list_available_editorial_assets, list_available_silhouettes
from src.engine.svg_audit import audit_silhouettes_dir
from src.engine.validator import validate_project
from src.renderer.scene_cache import clear_scene_cache
from src.renderer.snapshot import render_project_snapshots


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=f"CineLoom · 影织 {APP_VERSION} — 半程序化 2.5D 多画幅电影动画引擎（Web 导演台 + Agent Skill 双形态）"
    )
    parser.add_argument(
        "--script",
        type=str,
        default="presets/sushi_dingfengbo_hybrid.json",
        help="剧本 JSON 路径（支持 V6 轨迹关键帧/后处理/转场与经典 V4 剧本）",
    )
    # Agent Skill & 自动化工作流原语
    parser.add_argument("--list-assets", action="store_true", help="列出全部可用剪影、Foley、BGM、天光/运镜/转场/字幕样式")
    parser.add_argument("--validate", action="store_true", help="静态校验剧本结构、字数时长、SVG 合法性与关键词踩点命中")
    parser.add_argument("--audit-svg", action="store_true", help="对 assets/silhouettes/ 下全部 SVG 执行安全、viewBox 与分层骨骼体检")
    parser.add_argument("--fix-svg", action="store_true", help="配合 --audit-svg：自动规范化修复有告警/缺 viewBox 的 SVG")
    parser.add_argument("--version", action="version", version=f"CineLoom {APP_VERSION}")
    parser.add_argument("--profile", choices=RENDER_PROFILES, default="master",
                        help="视频导出 master 原帧率 1080p，draft 540p/24，preview 720p/30")
    parser.add_argument("--comic", nargs=argparse.REMAINDER, help="独立命令，后接 故事.json 剧本.json [--voice-dir 目录] [--page-dir 目录]")
    parser.add_argument("--debug-motion", action="store_true", help="快拍叠加当前速度曲线和快门状态")
    parser.add_argument("--review", action="store_true", help="按落稳、读卡和拆解自动快拍，并导出审片报告 review.json")
    parser.add_argument("--growth-check", action="store_true", help="检查选题和前三句口播，输出可读 JSON")
    parser.add_argument("--cut", choices=["full","short"], default="full", help="完整或精简剪辑，搭配 --aspect 选择画幅")
    parser.add_argument("--snapshot", action="store_true", help="秒级拍出全片各幕关键帧与 3:4 封面（供看图自检构图，不压视频）")
    parser.add_argument("--json", action="store_true", help="以结构化 JSON 格式输出结果（便于 Agent 解析）")

    # P2-2 图片一键剪影化入库 & V7.0 无眼三色扁平角色转分层 SVG
    parser.add_argument("--silhouettize", type=str, default="", help="将本地 JPG/PNG/WebP 图片一键去底剪影化入库")
    parser.add_argument("--cutout-mode", type=str, default="silhouette", choices=["silhouette", "cutout"], help="剪影化模式：silhouette（纯黑剪影）| cutout（保色抠图）")
    parser.add_argument("--out-asset", type=str, default="", help="配合 --silhouettize / --import-character：输出资产名称")
    parser.add_argument("--import-character", type=str, default="", help="V7.0：将无眼三色扁平图或二次元原图转为可动分层矢量 SVG 角色并入库")
    parser.add_argument("--char-colors", type=int, default=3, help="配合 --import-character：色块量化数量（默认 3，范围 2~6）")
    parser.add_argument("--posterize-anime", action="store_true", help="配合 --import-character：输入为全彩二次元原图时自动去眼压扁为三色版画风")
    parser.add_argument("--bust-crop", action="store_true", help="配合 --import-character：全身立绘自动截取上半身胸像构图")
    parser.add_argument("--char-palette", type=str, default="", help="配合 --posterize-anime：指定三色板 #ink,#cream,#hair（如 #1E1A36,#F4EFE6,#6972EB）")
    parser.add_argument("--character-prompt", type=str, default="", help="输出「无眼三色扁平角色」标准重绘提示词（搭配图生图工具锁定发型与服装）")
    # V7.1 分层骨骼自动绑定（高清 HD 分层 WebP-SVG + 扁平纯矢量 VTracer）+ 三视图角色包
    parser.add_argument("--rig-vtracer", type=str, default="", help="V7.1：将二创图（或透明 PNG 分层目录）先发丝级抠图拆层补边再绑骨为可动 SVG")
    parser.add_argument("--rig-sheet", type=str, default="", help="V7.1：将社区三视图 PNG 自动切分为正面/侧面/背面并批量绑骨为多视角角色包")
    parser.add_argument("--rig-mode", type=str, default="hd", choices=["hd", "flat", "cel", "raw"], help="绑骨模式：hd（默认，全彩立绘原画清晰度无损分层）| flat（3~5色无眼扁平纯矢量 VTracer）| cel（全彩赛璐璐纯矢量）| raw（原图高细节纯矢量）")
    parser.add_argument("--rig-colors", type=int, default=16, help="配合 flat/cel/raw 纯矢量模式：量化最大颜色数（flat 推荐 3~4，cel 推荐 14~20）")
    parser.add_argument("--split-head", action="store_true", help="配合 --rig-vtracer / --rig-sheet：自动检测颈部并拆出可微倾点头 head 骨骼层")
    parser.add_argument("--pack-char", type=str, default="", help="配合 --rig-vtracer / --rig-sheet：导入为 Multi-Pose 角色包 assets/character_packs/<char>/<pose>.svg")
    parser.add_argument("--pack-pose", type=str, default="stand", help="配合 --pack-char：该图对应的姿态名（如 stand / front / side / back）")

    # P2-3 批量队列与系列母版
    parser.add_argument("--batch", nargs="+", default=None, help="批量渲染多个剧本 JSON 或目录（支持配合 --series-kit）")
    parser.add_argument("--series-kit", type=str, default="", help="系列母版 JSON 路径（统一栏目标/水印/字幕/期号，见 docs/series_kit.example.json）")

    # AI 生成与提示词导出
    parser.add_argument("--generate", type=str, default="", help="AI 导演一键生成主题（需 .env 中配置 LLM_API_KEY）")
    parser.add_argument("--generate-mode", type=str, default="v11_atlas", choices=list(GENERATOR_MODES), help="生剧本风格：v11_atlas（默认 · 3D 空间图谱）| v5_silhouette（经典剪影）")
    parser.add_argument("--opener-style", type=str, default="hook_slam", choices=list(V11_OPENER_STYLES), help="V11 开场：hook_slam | kinetic_trilogy | versus_clash | timeline_pulse | question_flip")
    parser.add_argument("--style-note", type=str, default="", help="配合 --generate / --dump-prompt 的额外风格说明")
    parser.add_argument("--generate-only", action="store_true", help="配合 --generate：仅生成剧本，暂不渲染视频")
    parser.add_argument("--dump-prompt", type=str, default="", help="零密钥导出某主题的完整导演 Prompt 并退出")

    # 局部重配单句补丁（自动克隆原音轨前 10 秒音色并无缝拼接）
    parser.add_argument("--patch-audio", type=str, default="", help="待补录的原始配音文件 .wav/.mp3")
    parser.add_argument("--patch-start", type=float, default=0.0, help="配合 --patch-audio：待替换片段起点秒数")
    parser.add_argument("--patch-end", type=float, default=0.0, help="配合 --patch-audio：待替换片段终点秒数")
    parser.add_argument("--patch-text", type=str, default="", help="配合 --patch-audio：替换为的新口播文本（自动应用读音词典）")
    parser.add_argument("--patch-out", type=str, default="", help="配合 --patch-audio：补录后输出路径（默认同目录 *_patched.wav）")

    # P0-4 增量缓存 & P0-3 混音 & P1-1 发布包控制
    parser.add_argument("--no-cache", action="store_true", help="关闭单幕增量内容哈希缓存（强制全片重新渲染）")
    parser.add_argument("--only-scenes", type=str, default="", help="仅重渲指定分幕并复用其余幕缓存（1-based，如 3 或 2-4）")
    parser.add_argument("--clear-cache", action="store_true", help="清空本地磁盘分幕缓存后退出")
    parser.add_argument("--no-micro-sfx", action="store_true", help="关闭转场、白板和显式微音效")
    parser.add_argument("--no-duck", action="store_true", help="关闭 BGM 人声侧链自动闪避")
    parser.add_argument("--no-loudnorm", action="store_true", help="关闭 -14 LUFS 平台响度标准化")
    parser.add_argument("--no-export-pack", action="store_true", help="跳过导出 .srt 字幕与多平台发布文案包")
    parser.add_argument("--web-copy", action="store_true", help="同步转码一份 <45MB 高画质网页上传版（*_web.mp4）")
    parser.add_argument("--web-copy-mb", type=float, default=45.0, help="配合 --web-copy：网页上传版体积上限（MiB，默认 45）")

    # 渲染参数
    parser.add_argument(
        "--aspect",
        type=str,
        default="16:9",
        choices=["16:9", "9:16", "both"],
        help="输出画幅：16:9（横屏）/ 9:16（竖屏手机安全区）/ both（横屏+竖屏+3:4封面，一鱼三吃）",
    )
    parser.add_argument("--no-gpu", action="store_true", help="关闭 Chromium GPU 加速，覆盖 CINELOOM_GPU=auto/0/1")
    parser.add_argument("--scene", help="仅快拍指定幕，编号从 1 开始，例如 3 或 3,5")
    parser.add_argument("--target-dur", type=float, default=35.0, help="推荐 BGM 窗口目标时长（秒）")
    parser.add_argument("--workers", type=int, default=0, help="并行渲染路数（0=自动按内存、CPU 负载与帧数决定，1=单路）")
    parser.add_argument(
        "--tts",
        type=str,
        default="auto",
        choices=["auto", "seed_audio", "doubao", "edge"],
        help="配音引擎：auto / seed_audio / doubao / edge",
    )
    parser.add_argument("--speaker", type=str, default="susu_female", help="Seed-Audio 风格或豆包音色 ID")
    parser.add_argument("--resource-id", type=str, default="", help="豆包资源 ID（默认 seed-tts-2.0）")
    parser.add_argument("--voice-ref", type=Path, help="Seed-Audio 自有参考音色文件")
    parser.add_argument("--voice", type=str, default="zh-CN-XiaoxiaoNeural", help="Edge-TTS 语音主播")
    parser.add_argument("--rate", type=str, default="+14%", help="Edge-TTS / 豆包语速（建议 +10%% ~ +18%%）")
    parser.add_argument("--audio", type=str, default="", help="外置配音 .mp3/.wav 路径（跳过 TTS，直接强制对轨）")
    parser.add_argument(
        "--align",
        type=str,
        default="auto",
        choices=["auto", "native", "whisper_api", "whisper_local", "stable_ts", "vad", "proportional"],
        help="时间轴对齐模式（默认 auto：原生词边界 → Whisper 强制对齐 → NumPy VAD 气口吸附）",
    )
    parser.add_argument("--bgm-file", type=str, default="", help="自定义 BGM 路径、soundscape（默认）、beat_sync（V8.0 高燃电音卡拍）或 none（纯人声）")
    parser.add_argument("--detect-beats", type=str, default="", help="V8.0：检测本地 MP3/WAV 音频的 BPM 与鼓点拍点时间戳后退出")
    parser.add_argument("--bgm-start", type=float, default=0.0, help="自定义 BGM 截取起点（秒）")
    parser.add_argument("--bgm-volume", type=float, default=0.22, help="BGM 音量")
    parser.add_argument("--fps", type=int, choices=(24, 30, 60), default=30, help="输出帧率")
    parser.add_argument("--render-mode", choices=("balanced", "fast", "background"), default="balanced",
                        help="均衡、极速或游戏后台（单路低优先级软件绘图，保留硬件编码）")
    parser.add_argument("--backend", choices=("chromium", "gpu"), default="chromium",
                        help="视频后端，gpu 仅加速已验证的空间图谱，其他场景自动回退 Chromium")
    parser.add_argument("--shutter-angle", type=float, help="快门角度 0–360（默认 0，动量切镜自动 180，显式 0 禁用）")
    parser.add_argument("--shutter-samples", type=int, choices=range(3, 9), help="快门采样数（默认 5）")
    parser.add_argument("--out-name", type=str, default="", help="输出子目录名")
    parser.add_argument("--cover-only", action="store_true", help="仅导出 3:4 电影封面，跳过视频渲染")
    parser.add_argument("--anticrop-cover", action="store_true", help="从横屏成片生成 3:4 防裁字封面")
    parser.add_argument("--make-anticrop-cover", type=Path, metavar="MP4", help="为已有横屏视频生成封面、手机对照图与质检 JSON")
    return parser


def _handle_list_assets(as_json: bool) -> None:
    payload = {
        "silhouettes": list_available_silhouettes(),
        "characters": list_available_characters(),
        "character_packs": list_character_packs(),
        "editorial_assets": list_available_editorial_assets(),
        "vtracer_available": has_vtracer(),
        "sfx": list_available_sfx(ensure_builtin=False),
        "bgms": list_available_bgms(),
        "sky_presets": [x["id"] for x in SKY_PRESETS_META],
        "camera_presets": [x["id"] for x in CAMERA_PRESETS_META],
        "transitions": [x["id"] for x in TRANSITION_OPTIONS],
        "subtitle_styles": [x["id"] for x in SUBTITLE_STYLE_OPTIONS],
        "moods": [x["id"] for x in MOOD_OPTIONS],
        "classic_scenes": CLASSIC_SCENE_IDS,
        "particles": ["rain", "snow", "petals", "bamboo_leaves", "embers", "dust", "birds", "smoke"],
        "cue_actions": ["lightning_flash", "rain_surge", "star_burst", "camera_shake", "glow_pulse"],
        "svg_rig_roles": [
            "cloak", "flag", "sail", "foliage", "flame", "exhaust", "wheel", "wing", "pendulum", "accent", "scarf",
            "hair_flow", "hair_back", "ribbon", "accessory", "prop", "head",
        ],
        "cinema_fx": ["sunburst_rays", "volumetric_beams", "diagonal_split", "formula_write", "editorial_quote", "flash_card"],
        "story_primitives": ["fractal_tree", "quill_manuscript", "wave_zeros", "portrait_parade", "background_image"],
        "vector_actors": ["claude", "gpt", "gemini", "deepseek", "scholar"],
        "actor_poses": ["stand_lantern", "hold_book", "climb_pick", "hero_apple", "present", "write_desk", "podium_speech", "bust_portrait"],
        "infographic_overlays": ["big_stat", "callout", "scroll_card"],
        "callout_emphasis": ["underline", "circle", "strike", "box"],
        "crowd_layouts": ["scatter", "grid", "ring", "split"],
        "compare_styles": ["bars", "stacks", "bowls"],
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return
    print(f"✦ 剪影资产 ({len(payload['silhouettes'])} 个, assets/silhouettes/):")
    for it in payload["silhouettes"]:
        print(f"  - {it['id']}")
    print("✦ 角色包 character_packs:")
    for pack in payload["character_packs"]:
        print(f"  - {pack['character']}: {', '.join(pack['assets'])}")
    if payload["characters"]:
        print(f"✦ V7.0 扁平角色骨骼 ({len(payload['characters'])} 个, assets/characters/):")
        for it in payload["characters"]:
            print(f"  - {it['id']}")
    print(f"✦ 内置/自定义 Foley ({len(payload['sfx'])} 个): {', '.join(x['filename'] for x in payload['sfx'])}")
    print(f"✦ 天光预设: {', '.join(payload['sky_presets'])}")
    print(f"✦ 2.5D 运镜: {', '.join(payload['camera_presets'])}")
    print(f"✦ 转场特效: {', '.join(payload['transitions'])}")
    print(f"✦ 字幕样式: {', '.join(payload['subtitle_styles'])}")
    print(f"✦ 粒子系统: {', '.join(payload['particles'])}")
    print(f"✦ 踩点脉冲: {', '.join(payload['cue_actions'])}")


def main(argv: list[str] | None = None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.comic is not None:
        from src.engine.comic import main as comic
        return comic(args.comic)
    if args.shutter_angle is not None and not 0 <= args.shutter_angle <= 360:
        parser.error("--shutter-angle 必须在 0 到 360 之间")

    if not args.no_gpu:
        return _run(args, parser)
    previous = os.environ.get("CINELOOM_GPU")
    try:
        os.environ["CINELOOM_GPU"] = "0"
        return _run(args, parser)
    finally:
        if previous is None:
            os.environ.pop("CINELOOM_GPU", None)
        else:
            os.environ["CINELOOM_GPU"] = previous


def _run(args, parser):
    if args.make_anticrop_cover:
        from src.engine.cover_builder import render_anticrop_vertical_cover
        try:
            result = render_anticrop_vertical_cover(args.make_anticrop_cover)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if not result["cover_3x4_audit"]["ok"]:
            raise SystemExit(1)
        return
    motion = dict(fps=args.fps, shutter_angle=args.shutter_angle, shutter_samples=args.shutter_samples)
    if args.review:
        args.snapshot = True
    if args.debug_motion and not args.snapshot:
        parser.error("--debug-motion 仅适用于 --snapshot")
    if args.scene is not None and not args.snapshot:
        parser.error("--scene 仅适用于 --snapshot")
    if args.clear_cache:
        removed = clear_scene_cache()
        if args.json:
            print(json.dumps({"ok": True, "removed_chunks": removed}, ensure_ascii=False))
        else:
            print(f"[CineLoom] 已清理 {removed} 个磁盘分幕缓存文件")
        return

    if args.list_assets:
        _handle_list_assets(args.json)
        return

    if args.detect_beats:
        if not 0 < args.target_dur < float("inf"):
            parser.error("--target-dur 必须是正有限秒数")
        info = detect_audio_beats(Path(args.detect_beats), target_duration_sec=args.target_dur)
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(
                f"[CineLoom {APP_VERSION} 节拍检测] BPM={info['bpm']} · 拍距={info['beat_period']}s · "
                f"总时长={info['duration_sec']}s · 共 {len(info['beat_times'])} 拍"
            )
            print(f"  前 16 拍时间戳: {info['beat_times'][:16]}")
            for w in info["recommended_windows"]:
                print(f"  推荐 bgm_start={w['bgm_start']}s · Drop={w['drop_time']}s · "
                      f"结束={w['end_time']}s · {w['suggested_beats']} 拍")
        return

    if args.audit_svg:
        rep = audit_silhouettes_dir(fix=args.fix_svg)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            status = "PASS" if rep["ok"] else "FAIL"
            print(f"[CineLoom SVG 体检: {status}] 共 {rep['total_svgs']} 个 SVG · 分层骨骼 {rep['rigged_count']} 个 · 失败 {rep['failed_count']} 个")
            if rep["fixed_files"]:
                print(f"  已自动规范化: {', '.join(rep['fixed_files'])}")
            for it in rep["items"]:
                if it["errors"] or it["warnings"]:
                    print(f"  - {it['name']}: errors={it['errors']} warnings={it['warnings']}")
        sys.exit(0 if rep["ok"] else 2)

    if args.rig_sheet:
        in_p = Path(args.rig_sheet)
        char_id = args.pack_char or args.out_asset or in_p.stem
        res = rig_turnaround_sheet_to_pack(
            char_id,
            in_p,
            mode=args.rig_mode,
            max_colors=args.rig_colors,
            split_head=args.split_head,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            summary = ", ".join(
                f"{vn}({v['file_kb']}KB/{v['path_count']}p)" for vn, v in res["views"].items()
            )
            print(f"[CineLoom {APP_VERSION} 三视图角色包完成] {res['character']} → {res['pack_dir']} | {summary}")
        return

    if args.rig_vtracer:
        in_p = Path(args.rig_vtracer)
        if args.pack_char:
            res = import_character_pack_pose(
                args.pack_char,
                args.pack_pose,
                in_p,
                mode=args.rig_mode,
                max_colors=args.rig_colors,
                split_head=args.split_head,
                bust_crop=args.bust_crop,
            )
        elif in_p.is_dir():
            out_p = CHARACTERS_DIR / f"{Path(args.out_asset or in_p.name).stem}.svg"
            res = rig_layers_folder_with_vtracer(in_p, out_p, mode=args.rig_mode, max_colors=args.rig_colors)
        else:
            out_p = (CHARACTERS_DIR / f"{Path(args.out_asset).stem}.svg") if args.out_asset else None
            res = rig_image_with_vtracer(
                in_p,
                out_svg=out_p,
                mode=args.rig_mode,
                max_colors=args.rig_colors,
                split_head=args.split_head,
                bust_crop=args.bust_crop,
                character_name=args.out_asset,
            )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[CineLoom {APP_VERSION} VTracer 绑骨完成] {res.get('pack_asset_id') or res.get('asset_id') or res['path']} "
                f"({res['width']}x{res['height']} · {res['file_kb']} KB · {res['path_count']} paths · layers={res['layer_path_counts']})"
            )
        return

    if args.character_prompt:
        prompt_text = build_character_stylize_prompt(args.character_prompt, extra_traits=args.style_note)
        if args.json:
            print(json.dumps({"character": args.character_prompt, "prompt": prompt_text}, ensure_ascii=False, indent=2))
        else:
            print(prompt_text)
        return

    if args.import_character:
        in_p = Path(args.import_character)
        out_p = (CHARACTERS_DIR / f"{Path(args.out_asset).stem}.svg") if args.out_asset else None
        pal = [x.strip() for x in args.char_palette.split(",") if x.strip()] if args.char_palette else None
        res = convert_image_to_character_svg(
            in_p,
            out_path=out_p,
            num_colors=args.char_colors,
            character_name=args.out_asset,
            posterize_anime=args.posterize_anime,
            bust_crop=args.bust_crop,
            target_palette=pal,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[CineLoom {APP_VERSION} 角色矢量化完成] {res['asset_id']} "
                f"({res['width']}x{res['height']} · {res['file_kb']} KB · {res['path_count']} paths · rig={res['rig_layers']})"
            )
        return

    if args.silhouettize:
        in_p = Path(args.silhouettize)
        out_p = (SILHOUETTES_DIR / f"{Path(args.out_asset).stem}.png") if args.out_asset else None
        res = convert_image_to_asset(in_p, out_path=out_p, mode=args.cutout_mode)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"[CineLoom 剪影化完成] {res['asset_id']} ({res['width']}x{res['height']} · {res['mode']} · {res['method']})")
        return

    if args.patch_audio:
        src_p = Path(args.patch_audio)
        out_p = Path(args.patch_out) if args.patch_out else src_p.with_name(f"{src_p.stem}_patched.wav")
        res = patch_voice_segment(
            base_audio=src_p,
            reference_audio=args.voice_ref,
            start_sec=args.patch_start,
            end_sec=args.patch_end,
            new_text=args.patch_text,
            out_audio=out_p,
            tts_provider=args.tts,
            speaker=args.speaker,
            voice=args.voice,
            rate=args.rate,
            resource_id=args.resource_id,
        )
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(
                f"[CineLoom 局部补录完成] {res['audio_path']} | {res['provider_used']} | "
                f"替换 {res['old_span']} -> {res['new_span']} (Δ={res['delta_sec']:+.2f}s)"
            )
        return

    if args.dump_prompt:
        sys_p, usr_p = build_director_prompt(
            args.dump_prompt,
            args.style_note,
            mode=args.generate_mode,
            opener_style=args.opener_style,
        )
        if args.json:
            print(json.dumps({"mode": args.generate_mode, "system_prompt": sys_p, "user_prompt": usr_p}, ensure_ascii=False, indent=2))
        else:
            print("========== SYSTEM PROMPT ==========\n")
            print(sys_p)
            print("\n========== USER PROMPT ==========\n")
            print(usr_p)
        return

    series_kit = None
    if args.series_kit:
        kp = Path(args.series_kit)
        if not kp.exists():
            print(f"找不到 Series Kit 配置文件: {kp}", file=sys.stderr)
            sys.exit(1)
        series_kit = json.loads(kp.read_text(encoding="utf-8"))

    # 批量队列模式
    if args.batch:
        paths = load_batch_script_paths(args.batch)
        if not paths:
            print("未找到任何可批量渲染的剧本 JSON 文件", file=sys.stderr)
            sys.exit(1)

        def _bcb(pct: int, msg: str):
            if not args.json:
                print(f"  [{pct:3d}%] {msg}", flush=True)

        rep = run_batch_queue(
            profile=args.profile,
            script_paths=paths,
            cut=args.cut, reference_audio_path=args.voice_ref,
            series_kit=series_kit,
            aspect=args.aspect,
            workers=args.workers, backend=args.backend, render_mode=args.render_mode,
            tts_provider=args.tts,
            voice=args.voice,
            rate=args.rate,
            doubao_speaker=args.speaker,
            align_mode=args.align,
            custom_bgm=args.bgm_file,
            bgm_volume=args.bgm_volume,
            micro_sfx=not args.no_micro_sfx,
            **motion,
            use_cache=not args.no_cache,
            render_video=not args.cover_only,
            progress_cb=_bcb,
        )
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=2))
        else:
            print(f"\n[CineLoom 批量完成] 成功 {rep['succeeded']}/{rep['total']} · 耗时 {rep['elapsed_sec']}s · 清单: {rep['manifest_path']}")
        sys.exit(0 if rep["failed"] == 0 else 1)

    if args.generate:
        if not args.json:
            print(f"[CineLoom AI 导演] 正在生成剧本（mode={args.generate_mode}）：{args.generate} …")
        gen = generate_project_with_llm(
            topic=args.generate,
            style_note=args.style_note,
            mode=args.generate_mode,
            opener_style=args.opener_style,
        )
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

    if series_kit:
        project = apply_series_kit(project, series_kit, episode_num=int(series_kit.get("start_episode", 1) or 1))

    from src.engine.growth import select_cut
    try:
        project = select_cut(project, args.cut)
    except ValueError as exc:
        parser.error(str(exc))
    if args.cut == "short" and not args.out_name:
        args.out_name = "_snapshots_short" if args.snapshot else Path(args.script or "generated").stem + "_short"

    if args.growth_check:
        from src.engine.growth import manifest
        from src.engine.timeline import build_preview_timeline
        duration, scenes, subs = build_preview_timeline(project)
        info = manifest(project, scenes, subs, duration)
        print(json.dumps({k: info[k] for k in ("cut", "duration", "check", "question_gaps_over_30s", "atlas_review")},
                         ensure_ascii=False, indent=2))
        return

    # 模式 1：静态校验
    if args.validate:
        report = validate_project({**project, **{k: v for k, v in motion.items() if v is not None}})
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
        try:
            snap = render_project_snapshots(project, aspect=args.aspect, out_dir=snap_dir, scene=args.scene, debug_motion=args.debug_motion, review=args.review, **motion)
        except ValueError as exc:
            parser.error(str(exc))
        if args.json:
            print(json.dumps(snap, ensure_ascii=False, indent=2))
        else:
            print(f"[CineLoom 快拍完成] 目录: {snap['snapshot_dir']}（预计全片 {snap['est_duration_sec']}s）")
            if args.review:
                print(f"  审片报告 {snap['review_path']} · {len(snap['issues'])} 条待确认")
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
        print(f"[CineLoom {APP_VERSION}] 加载剧本：{project.get('title')}（{len(project.get('scenes', []))} 幕 · 画幅 {args.aspect}）")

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
        reference_audio_path=args.voice_ref,
        align_mode=args.align,
        custom_bgm=args.bgm_file,
        bgm_start_sec=args.bgm_start,
        bgm_volume=args.bgm_volume,
        micro_sfx=not args.no_micro_sfx,
        profile=args.profile, **motion,
        aspect=args.aspect,
        workers=args.workers,
        output_name=args.out_name,
        render_video=not args.cover_only,
        render_cover=True,
        use_cache=not args.no_cache,
        only_scenes=args.only_scenes or None,
        duck_bgm=not args.no_duck,
        normalize_loudness=not args.no_loudnorm,
        export_pack=not args.no_export_pack,
        web_copy=args.web_copy,
        web_copy_mb=args.web_copy_mb,
        anticrop_cover=args.anticrop_cover,
        backend=args.backend, render_mode=args.render_mode,
        progress_cb=_cb,
    )

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return

    print(f"\n================ CineLoom {APP_VERSION} 成品清单 ================")
    print(f"输出目录   : {res['output_dir']}")
    if res.get("encoder"):
        print(f"渲染模式   : {res['render_mode']} · {res.get('render_backend')} · {res['encoder']}")
        for info in (res.get("browsers") or {}).values():
            print(f"浏览器绘图 : {info['canvas']} · {info['adapter']}")
    print(f"总时长     : {res['duration_sec']}s | 渲染耗时: {res['render_sec']}s ({res['workers_used']} 路并行)")
    print(f"配音引擎   : {res['provider_used']} ({res['voice_note']})")
    print(f"时间对齐   : {res['align_method']} ({res['align_detail']})")
    if res.get("cache_stats"):
        for asp, st in res["cache_stats"].items():
            print(f"增量缓存[{asp}]: 命中 {st.get('cache_hits', 0)}/{st.get('total_scenes', 0)} 幕 (重渲: {st.get('rendered_scenes', [])})")
    if res.get("video_16x9_path"):
        print(f"16:9 横屏  : {res['video_16x9_path']}")
    if res.get("video_9x16_path"):
        print(f"9:16 竖屏  : {res['video_9x16_path']}")
    if res.get("web_copy_path"):
        print(f"网页轻量版 : {res['web_copy_path']} ({res.get('web_copy_size_mb', 0)} MiB)")
    if res.get("cover_path"):
        print(f"3:4 封面   : {res['cover_path']}")
    if res.get("cover_16x9_path"):
        print(f"16:9 封面  : {res['cover_16x9_path']}")
    if res.get("srt_path"):
        print(f"SRT 字幕   : {res['srt_path']}")
    if res.get("publish_copy_md_path"):
        print(f"发布文案   : {res['publish_copy_md_path']}")
    print("========================================================")


if __name__ == "__main__":
    main()
