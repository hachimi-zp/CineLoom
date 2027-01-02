"""CineLoom P2-3 批量队列与系列母版引擎（Batch Queue & Series Kit）。

支持自媒体连载/矩阵号高频批产：
- **Series Kit（系列母版）**：统一锁死英文/中文栏目标、底部角标水印、竖排印章字、全局字幕排版、默认转场、后处理电影颗粒/景深、配音音色与自动期号编号（第 01 期、第 02 期…）；
- **Batch Queue（批量队列）**：支持一次提交多个剧本 JSON（或整个目录），单期失败自动记录不中断其余剧集，完成后写出 `batch_manifest.json` 汇总报告。
"""

from __future__ import annotations

import copy
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

from ..config import OUTPUT_DIR
from .pipeline import run_cineloom_pipeline


def apply_series_kit(project: Dict[str, Any], kit: Dict[str, Any] | None, episode_num: int = 1) -> Dict[str, Any]:
    """将 Series Kit 系列母版统一参数无副作用地注入单期剧本副本。"""
    proj = copy.deepcopy(project)
    if not kit or not isinstance(kit, dict):
        return proj

    if kit.get("brand_en"):
        proj["brand_en"] = str(kit["brand_en"]).strip()
    if kit.get("brand_zh"):
        proj["brand_zh"] = str(kit["brand_zh"]).strip()

    hud = dict(proj.get("hud") or {})
    if kit.get("watermark"):
        hud["watermark"] = str(kit["watermark"]).strip()
    if kit.get("seal_text"):
        hud["seal_text"] = str(kit["seal_text"]).strip()[:1]
    if "show_brackets" in kit:
        hud["show_brackets"] = bool(kit["show_brackets"])
    if "show_frame" in kit:
        hud["show_frame"] = bool(kit["show_frame"])
    if hud:
        proj["hud"] = hud

    if kit.get("subtitle_style"):
        proj["subtitle_style"] = str(kit["subtitle_style"]).strip()
    if kit.get("default_transition"):
        proj["default_transition"] = str(kit["default_transition"]).strip()
    if isinstance(kit.get("post_fx"), dict):
        merged_pfx = dict(proj.get("post_fx") or {}) if isinstance(proj.get("post_fx"), dict) else {}
        merged_pfx.update(kit["post_fx"])
        proj["post_fx"] = merged_pfx

    # 自动编号期号（覆盖封面眉标与尾幕落版系列号）
    ep_fmt = str(kit.get("episode_prefix", "第 {:02d} 期")).strip()
    try:
        ep_tag = ep_fmt.format(episode_num)
    except Exception:
        ep_tag = f"第 {episode_num:02d} 期"

    brand_zh = str(proj.get("brand_zh", "")).strip()
    if isinstance(proj.get("cover"), dict):
        cov = proj["cover"]
        if kit.get("auto_episode_tag", True):
            old_eye = str(cov.get("eyebrow", "")).strip()
            if re.search(r"第\s*\d+\s*期|NO\.\s*\d+", old_eye, flags=re.I):
                cov["eyebrow"] = re.sub(r"第\s*\d+\s*期|NO\.\s*\d+", ep_tag, old_eye, count=1, flags=re.I)
            elif brand_zh:
                cov["eyebrow"] = f"{brand_zh} · {ep_tag}" + (f" · {old_eye}" if old_eye else "")

    scenes = proj.get("scenes") or []
    if scenes and isinstance(scenes[-1], dict):
        last_params = scenes[-1].setdefault("params", {})
        if isinstance(last_params.get("outro"), dict) and kit.get("auto_episode_tag", True):
            outro = last_params["outro"]
            if kit.get("brand_en"):
                outro["eye"] = f"{kit['brand_en']} · NO. {episode_num:02d}"
            elif outro.get("eye"):
                outro["eye"] = re.sub(r"NO\.\s*\d+", f"NO. {episode_num:02d}", str(outro["eye"]), flags=re.I)

    proj["_series_episode"] = episode_num
    return proj


def load_batch_script_paths(inputs: Sequence[str | Path]) -> List[Path]:
    """展开传入的剧本路径与目录列表（自动忽略 series_kit 文件）。"""
    paths: List[Path] = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            for f in sorted(p.glob("*.json")):
                if "series_kit" not in f.name.lower():
                    paths.append(f)
        elif p.exists() and p.is_file():
            paths.append(p)
    return paths


def run_batch_queue(
    script_paths: Sequence[Path],
    series_kit: Optional[Dict[str, Any]] = None,
    aspect: str = "",
    workers: int = 0,
    tts_provider: str = "",
    voice: str = "",
    rate: str = "",
    doubao_speaker: str = "",
    align_mode: str = "auto",
    custom_bgm: str = "",
    bgm_volume: Optional[float] = None,
    fps: Optional[int] = None,
    use_cache: bool = True,
    render_video: bool = True,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    shutter_angle: float | None = None,
    shutter_samples: int | None = None,
    micro_sfx: bool = True,
    profile: str = "master",
    cut: str = "full",
    reference_audio_path: Path | None = None,
    backend: str = "chromium",
    render_mode: str = "balanced",
) -> Dict[str, Any]:
    """顺序执行多期剧本队列（单期内仍享多路并行 + 增量缓存），返回批量汇总报告。"""
    t0 = time.monotonic()
    kit = series_kit or {}
    start_ep = max(1, int(kit.get("start_episode", 1) or 1))
    eff_aspect = aspect or str(kit.get("aspect", "both"))
    eff_tts = tts_provider or str(kit.get("tts_provider", "auto"))
    eff_voice = voice or str(kit.get("voice", "zh-CN-XiaoxiaoNeural"))
    eff_rate = rate or str(kit.get("rate", "+14%"))
    eff_speaker = doubao_speaker or str(kit.get("speaker", "susu_female"))
    eff_bgm = custom_bgm if custom_bgm != "" else str(kit.get("bgm_file", ""))
    eff_vol = float(bgm_volume if bgm_volume is not None else kit.get("bgm_volume", 0.22))
    eff_fps = int(fps if fps is not None else kit.get("fps", 30))
    eff_workers = workers if workers > 0 else int(kit.get("workers", 0) or 0)

    total = len(script_paths)
    results: List[Dict[str, Any]] = []
    succeeded = 0
    failed = 0

    for idx, sp in enumerate(script_paths):
        ep_num = start_ep + idx
        base_pct = int(idx * 100 / max(1, total))
        span_pct = max(1, int(100 / max(1, total)))

        def _ep_cb(pct: int, msg: str, _b=base_pct, _s=span_pct, _i=idx + 1, _n=total):
            if progress_cb:
                progress_cb(min(99, _b + int(_s * pct / 100)), f"[{_i}/{_n} EP{ep_num:02d}] {msg}")

        try:
            raw_proj = json.loads(sp.read_text(encoding="utf-8"))
            from .growth import select_cut
            proj = select_cut(apply_series_kit(raw_proj, kit, episode_num=ep_num), cut)
            res = run_cineloom_pipeline(
                project=proj,
                voice=eff_voice,
                rate=eff_rate,
                tts_provider=eff_tts,
                doubao_speaker=eff_speaker,
                reference_audio_path=reference_audio_path,
                align_mode=align_mode,
                custom_bgm=eff_bgm,
                bgm_volume=eff_vol,
                micro_sfx=micro_sfx,
                profile=profile, fps=eff_fps, shutter_angle=shutter_angle, shutter_samples=shutter_samples,
                aspect=eff_aspect,
                workers=eff_workers, backend=backend, render_mode=render_mode,
                render_video=render_video,
                render_cover=True,
                use_cache=use_cache,
                export_pack=True,
                progress_cb=_ep_cb,
            )
            succeeded += 1
            results.append({"episode": ep_num, "script": str(sp), "status": "ok", "result": res})
        except Exception as exc:
            failed += 1
            results.append({"episode": ep_num, "script": str(sp), "status": "error", "error": str(exc)})

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    batch_report = {
        "batch_id": f"batch_{stamp}",
        "total": total,
        "succeeded": succeeded,
        "failed": failed,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "series_kit": kit,
        "items": results,
    }
    report_path = OUTPUT_DIR / f"batch_{stamp}_manifest.json"
    report_path.write_text(json.dumps(batch_report, ensure_ascii=False, indent=2), encoding="utf-8")
    batch_report["manifest_path"] = str(report_path.resolve())
    if progress_cb:
        progress_cb(100, f"批量队列完成：成功 {succeeded}/{total}，失败 {failed}，耗时 {batch_report['elapsed_sec']}s")
    return batch_report
