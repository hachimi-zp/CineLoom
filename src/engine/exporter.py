"""CineLoom P1-1 一键发布包导出器（.srt 外挂字幕 + 抖音/小红书/B站多平台文案与章节时间码）。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Sequence

from ..audio.aligner import strip_markers
from .timeline import TimedScene, TimedSubtitle


def format_srt_timestamp(sec: float) -> str:
    ms_total = max(0, int(round(sec * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def format_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def export_srt_subtitles(subtitles: Sequence[TimedSubtitle], out_path: Path) -> Path:
    """将对齐后的时间轴字幕导出为标准 UTF-8 .srt 文件（自动清理【】高亮符号）。"""
    blocks: List[str] = []
    for idx, sb in enumerate(subtitles, start=1):
        clean = strip_markers(sb.raw_text).strip()
        if not clean:
            continue
        st = format_srt_timestamp(sb.start_sec)
        ed = format_srt_timestamp(max(sb.start_sec + 0.15, sb.end_sec))
        blocks.append(f"{idx}\n{st} --> {ed}\n{clean}\n")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def _extract_keywords(project: Dict[str, Any], subtitles: Sequence[TimedSubtitle]) -> List[str]:
    kws: List[str] = []
    for sb in subtitles:
        for m in re.findall(r"【([^】]+)】", sb.raw_text):
            tok = m.strip()
            if 1 <= len(tok) <= 10 and tok not in kws:
                kws.append(tok)
    brand_zh = str(project.get("brand_zh", "")).strip()
    if brand_zh and brand_zh not in kws:
        kws.insert(0, brand_zh)
    return kws[:10]


def build_publish_copy(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
    subtitles: Sequence[TimedSubtitle],
    total_dur: float,
) -> Dict[str, Any]:
    """根据剧本与时间轴自动组织抖音/视频号、小红书、B站发布文案与章节时间码。"""
    title = str(project.get("title", "CineLoom 作品")).strip()
    ep_meta = str(project.get("ep_meta", "")).strip()
    cover = project.get("cover") or {}
    cover_title = str(cover.get("title", title)).replace("\n", " ").strip()
    cover_sub = str(cover.get("sub", ep_meta)).strip()

    quotes = [strip_markers(sb.raw_text).strip() for sb in subtitles if sb.is_quote]
    hook_line = strip_markers(subtitles[0].raw_text).strip() if subtitles else cover_title
    quote_excerpt = "".join(quotes[:2]) if quotes else (strip_markers(subtitles[-1].raw_text).strip() if subtitles else "")

    keywords = _extract_keywords(project, subtitles)
    base_tags = list(dict.fromkeys(keywords + ["电影感动画", "历史人物", "深度故事"]))[:8]
    hashtag_str = " ".join(f"#{t.replace(' ', '')}" for t in base_tags)

    chapters = [
        {"time": format_mmss(sc.start_sec), "chapter": sc.chapter or f"第 {sc.index + 1} 幕"}
        for sc in timed_scenes
    ]
    chapter_lines = "\n".join(f"{c['time']} {c['chapter']}" for c in chapters)

    douyin_caption = f"{cover_title}\n{quote_excerpt}\n{hashtag_str}".strip()
    xhs_title = cover_title[:20] if len(cover_title) > 20 else cover_title
    xhs_body = (
        f"{hook_line}\n\n"
        f"{cover_sub}\n\n"
        f"「{quote_excerpt}」\n\n"
        f"{hashtag_str}"
    ).strip()
    bili_desc = (
        f"{title}\n"
        f"{ep_meta}\n\n"
        f"—— 章节导航 ——\n{chapter_lines}\n\n"
        f"金句摘录：{quote_excerpt}\n"
        f"标签：{', '.join(base_tags)}"
    ).strip()

    return {
        "title": title,
        "duration_sec": round(total_dur, 2),
        "cover_title": cover_title,
        "quote_excerpt": quote_excerpt,
        "hashtags": base_tags,
        "chapters": chapters,
        "platforms": {
            "douyin_channels": {
                "name": "抖音 / 微信视频号",
                "caption": douyin_caption,
            },
            "xiaohongshu": {
                "name": "小红书（配 3:4 封面 + 9:16 竖屏）",
                "title": xhs_title,
                "body": xhs_body,
            },
            "bilibili": {
                "name": "B站（配 16:9 横屏 + 章节空降）",
                "title": title,
                "description": bili_desc,
                "tags": base_tags,
            },
        },
    }


def export_publish_pack(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
    subtitles: Sequence[TimedSubtitle],
    total_dur: float,
    run_dir: Path,
    slug: str,
) -> Dict[str, Any]:
    """一键在输出目录写入 .srt 字幕、publish_copy.md 与 publish_copy.json。"""
    srt_path = export_srt_subtitles(subtitles, run_dir / f"{slug}.srt")
    copy_data = build_publish_copy(project, timed_scenes, subtitles, total_dur)

    json_path = run_dir / "publish_copy.json"
    json_path.write_text(json.dumps(copy_data, ensure_ascii=False, indent=2), encoding="utf-8")

    p_dy = copy_data["platforms"]["douyin_channels"]
    p_xhs = copy_data["platforms"]["xiaohongshu"]
    p_bili = copy_data["platforms"]["bilibili"]
    md_text = (
        f"# {copy_data['title']} — 多平台发布包\n\n"
        f"- **成片时长**：{copy_data['duration_sec']}s\n"
        f"- **外挂字幕**：`{srt_path.name}`\n\n"
        f"## 1. {p_dy['name']}\n\n```\n{p_dy['caption']}\n```\n\n"
        f"## 2. {p_xhs['name']}\n\n"
        f"**标题**：{p_xhs['title']}\n\n```\n{p_xhs['body']}\n```\n\n"
        f"## 3. {p_bili['name']}\n\n"
        f"**标题**：{p_bili['title']}\n\n```\n{p_bili['description']}\n```\n"
    )
    md_path = run_dir / "publish_copy.md"
    md_path.write_text(md_text, encoding="utf-8")

    return {
        "srt_path": str(srt_path.resolve()),
        "publish_copy_md_path": str(md_path.resolve()),
        "publish_copy_json_path": str(json_path.resolve()),
        "publish_copy": copy_data,
    }
