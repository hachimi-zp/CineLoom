"""CineLoom P1-1 一键发布包导出器（.srt 外挂字幕 + 抖音/小红书/B站多平台文案与章节时间码）。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Sequence

import imageio_ffmpeg

from ..audio.aligner import strip_markers
from .timeline import TimedScene, TimedSubtitle
from .validator import BANNED_PHRASES, DEDICATED_STAGES, visible_text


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


def _clean_copy(value):
    parts = []
    for _, text in visible_text(value):
        for phrase in BANNED_PHRASES:
            text = text.replace(phrase, "")
        text = " ".join(text.split()).lstrip(" ，,！!、·：:")
        if text:
            parts.append(text)
    return " · ".join(parts)


def _visual_publish_copy(project, scenes, duration):
    cover = project.get("cover") or {}
    title = _clean_copy(cover.get("title")) or _clean_copy(project.get("title"))
    subtitle = _clean_copy(cover.get("subtitle") or cover.get("sub"))
    cover_title = title
    # Poster typography often splits a single question across two lines.
    if title and subtitle.endswith(("？", "?")) and not title.endswith(("？", "?")):
        full_title = _clean_copy(project.get("title"))
        combined = title + subtitle
        title = full_title if re.sub(r"\W", "", full_title) == re.sub(r"\W", "", combined) else combined
        subtitle = ""
    points, quotes, chapters = [], [], []
    for i, raw in enumerate(project.get("scenes") or []):
        comp = raw.get("composition") or (raw.get("params") or {}).get("composition") or {}
        details = []
        for key in (*DEDICATED_STAGES, "print_stage"):
            stage = comp.get(key)
            if not isinstance(stage, dict):
                continue
            if str(stage.get("layout", "")).endswith("_outro"):
                continue
            heading = _clean_copy(stage.get("title")) + _clean_copy(stage.get("headline"))
            if heading and re.sub(r"\W", "", heading) != re.sub(r"\W", "", title):
                details.append(heading)
            for field in ("caption", "rules", "best_for", "quote", "lines",
                          "shields", "fact", "prompt", "sub"):
                value = stage.get(field)
                if field == "lines" and isinstance(value, list):
                    value = "".join(map(_clean_copy, value))
                for item in value if isinstance(value, list) else [value]:
                    text = _clean_copy(item)
                    if not text:
                        continue
                    if field == "best_for" and _clean_copy(stage.get("name")):
                        text = _clean_copy(stage["name"]) + " · " + text
                    if field in ("quote", "lines"):
                        quotes.append(text)
                    details.append(text)
        chapter = _clean_copy(raw.get("chapter")) or next(iter(details), "")
        if chapter and i < len(scenes):
            chapters.append({"time": format_mmss(scenes[i].start_sec), "chapter": chapter})
        points.extend(details or ([chapter] if chapter else []))

    badge = _clean_copy(cover.get("badge") or cover.get("eyebrow"))
    title = title or subtitle or next(iter(points), "") or badge or "无声短片"
    points = list(dict.fromkeys(p for p in [subtitle, *points] if p and p != title))
    excerpt = next(iter(quotes), points[0] if points else title)
    tags = list(dict.fromkeys(filter(None, [badge, _clean_copy(project.get("brand_zh")), "动画短片"])))
    hashtags = " ".join("#" + t.replace(" ", "") for t in tags)

    def caption(*parts):
        return "\n".join(dict.fromkeys(filter(None, parts)))

    short = caption(title, excerpt, points[-1] if points and not quotes else "", hashtags)
    navigation = "\n".join(f"{c['time']} {c['chapter']}" for c in chapters)
    return {
        "title": title, "cover_title": cover_title or title, "duration_sec": round(duration, 2),
        "quote_excerpt": excerpt, "hashtags": tags, "chapters": chapters,
        "platforms": {
            "douyin": {"name": "抖音", "caption": short},
            "douyin_channels": {"name": "抖音 / 微信视频号", "caption": short},
            "channels": {"name": "微信视频号", "caption": caption(title, *points[:3], excerpt)},
            "xiaohongshu": {"name": "小红书", "title": title[:20],
                           "body": caption(*points[:8], excerpt, hashtags)},
            "bilibili": {"name": "B站", "title": title, "tags": tags,
                         "description": caption(*points[:12], excerpt, navigation, hashtags)},
        },
    }


def build_publish_copy(project, timed_scenes, subtitles, total_dur):
    data = _base_publish_copy(project, timed_scenes, subtitles, total_dur)
    platforms = data["platforms"]
    titles = project.get("platform_titles") or {}
    title = data["title"]
    key = data.get("cover_title") or title
    defaults = {"douyin": key[:24], "channels": f"一起看懂｜{key}",
                "bilibili": title, "xiaohongshu": platforms["xiaohongshu"]["title"]}
    if subtitles and any((sc.composition or {}).get("atlas_stage") for sc in timed_scenes):
        defaults.update(douyin=strip_markers(subtitles[0].raw_text)[:24],
                        xiaohongshu=f"一图看懂｜{key}"[:20],
                        bilibili=f"{title}｜{len(timed_scenes)} 幕图解")
    pinned = str(project.get("pinned_comment") or "").strip()
    if not re.search("还是|二选一|A.*B", pinned, re.I):
        pinned = f"看完《{key}》，你更想看 A 真实案例，还是 B 原理拆解？为什么？"
    data["pinned_comment"] = pinned
    for platform, default in defaults.items():
        item = platforms[platform]
        item["title"] = titles.get(platform) or default
        item["pinned_comment"] = pinned
        if "caption" in item and titles.get(platform):
            item["caption"] = item["title"] + "\n" + item["caption"].partition("\n")[2]
    platforms["douyin_channels"].update(platforms["douyin"], name="抖音 / 微信视频号")
    return data


def _base_publish_copy(
    project: Dict[str, Any],
    timed_scenes: Sequence[TimedScene],
    subtitles: Sequence[TimedSubtitle],
    total_dur: float,
) -> Dict[str, Any]:
    """根据剧本与时间轴自动组织抖音/视频号、小红书、B站发布文案与章节时间码。"""
    if not subtitles and not any(sc.get("lines") for sc in project.get("scenes", [])):
        return _visual_publish_copy(project, timed_scenes, total_dur)
    title = str(project.get("title", "CineLoom 作品")).strip()
    ep_meta = str(project.get("ep_meta", "")).strip()
    cover = project.get("cover") or {}
    cover_title = str(cover.get("title", title)).replace("\n", " ").strip()
    cover_sub = str(cover.get("sub", ep_meta)).strip()

    quotes = [strip_markers(sb.raw_text).strip() for sb in subtitles if sb.is_quote]
    hook_line = strip_markers(subtitles[0].raw_text).strip() if subtitles else cover_title
    quote_excerpt = "".join(quotes[:2]) if quotes else (strip_markers(subtitles[-1].raw_text).strip() if subtitles else "")

    keywords = _extract_keywords(project, subtitles)
    is_atlas = any(
        isinstance((sc.get("composition") or {}).get("atlas_stage"), dict)
        for sc in (project.get("scenes") or [])
    )
    default_tags = ["AI科普", "大模型", "3D图解"] if is_atlas else ["电影感动画", "历史人物", "深度故事"]
    base_tags = list(dict.fromkeys(keywords + default_tags))[:8]
    hashtag_str = " ".join(f"#{t.replace(' ', '')}" for t in base_tags)

    chapters = [
        {"time": format_mmss(sc.start_sec), "chapter": sc.chapter or f"第 {sc.index + 1} 幕"}
        for sc in timed_scenes
    ]
    chapter_lines = "\n".join(f"{c['time']} {c['chapter']}" for c in chapters)

    douyin_caption = f"{cover_title}\n{quote_excerpt}\n{hashtag_str}".strip()
    channels_caption = f"{cover_title}\n{cover_sub or hook_line}\n{hashtag_str}".strip()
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
            "douyin": {
                "name": "抖音",
                "caption": douyin_caption,
            },
            "douyin_channels": {
                "name": "抖音 / 微信视频号",
                "caption": douyin_caption,
            },
            "channels": {
                "name": "微信视频号（配 16:9 横版封面）",
                "caption": channels_caption,
            },
            "xiaohongshu": {
                "name": "小红书（配 3:4 竖版封面）",
                "title": xhs_title,
                "body": xhs_body,
            },
            "bilibili": {
                "name": "B站（配 16:9 横版封面 + 章节空降）",
                "title": title,
                "description": bili_desc,
                "tags": base_tags,
            },
        },
    }


def transcode_web_copy(
    master_mp4: Path,
    out_mp4: Path,
    max_mb: float = 45.0,
    duration_sec: float = 0.0,
    background: bool = False,
) -> Dict[str, Any]:
    """将大体积母版 MP4 转码为不超过 max_mb MiB 的高画质网页上传版（faststart + yuv420p）。"""
    if not master_mp4.exists():
        raise FileNotFoundError(f"找不到母版视频: {master_mp4}")
    cap_bytes = max(5.0, float(max_mb)) * 1024.0 * 1024.0
    src_bytes = master_mp4.stat().st_size
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    if src_bytes <= cap_bytes:
        shutil.copy2(master_mp4, out_mp4)
        return {
            "path": str(out_mp4.resolve()),
            "size_mb": round(src_bytes / (1024.0 * 1024.0), 2),
            "copied": True,
            "bitrate_kbps": 0,
        }

    dur = float(duration_sec or 0.0)
    if dur <= 0.5:
        from ..audio.tts import get_audio_duration
        dur = max(1.0, get_audio_duration(master_mp4))

    audio_kbps = 128
    # 留 8% 封装与码率波动余量确保稳落上限以内
    total_kbps = (cap_bytes * 0.92 * 8.0) / (dur * 1000.0)
    video_kbps = int(max(900, min(8000, total_kbps - audio_kbps)))
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.run(
        [
            ff, "-y", "-v", "error", *(["-threads", "2"] if background else []), "-i", str(master_mp4),
            "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
            *(["-threads", "2"] if background else []),
            "-b:v", f"{video_kbps}k", "-maxrate", f"{int(video_kbps * 1.25)}k",
            "-bufsize", f"{video_kbps * 2}k",
            "-c:a", "aac", "-b:a", f"{audio_kbps}k",
            "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
        creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS if background and os.name == "nt" else 0,
    )
    out_bytes = out_mp4.stat().st_size
    return {
        "path": str(out_mp4.resolve()),
        "size_mb": round(out_bytes / (1024.0 * 1024.0), 2),
        "copied": False,
        "bitrate_kbps": video_kbps,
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
    srt_path = export_srt_subtitles(subtitles, run_dir / f"{slug}.srt") if subtitles else None
    copy_data = build_publish_copy(project, timed_scenes, subtitles, total_dur)

    json_path = run_dir / "publish_copy.json"
    json_path.write_text(json.dumps(copy_data, ensure_ascii=False, indent=2), encoding="utf-8")

    platforms = copy_data["platforms"]
    p_dy = platforms["douyin"]
    subtitle_note = f"- **外挂字幕**：`{srt_path.name}`\n" if subtitles else ""
    p_xhs = copy_data["platforms"]["xiaohongshu"]
    p_bili = copy_data["platforms"]["bilibili"]
    md_text = (
        f"# {copy_data['title']} — 多平台发布包\n\n"
        "抖音 / 微信视频号分别使用下方第 1、4 节文案。小红书建议每天最多一条，避免同日连发。此建议仅用于本账号实验。\n\n"
        f"**置顶评论**  {copy_data['pinned_comment']}\n\n"
        f"- **成片时长**：{copy_data['duration_sec']}s\n"
        f"{subtitle_note}\n"
        f"## 1. {p_dy['name']}\n\n**标题**  {p_dy['title']}\n\n```\n{p_dy['caption']}\n```\n\n"
        f"## 2. {p_xhs['name']}\n\n"
        f"**标题**：{p_xhs['title']}\n\n```\n{p_xhs['body']}\n```\n\n"
        f"## 3. {p_bili['name']}\n\n"
        f"**标题**：{p_bili['title']}\n\n```\n{p_bili['description']}\n```\n"
    )
    if "channels" in platforms:
        md_text += f"\n## 4. 微信视频号\n\n**标题**  {platforms['channels']['title']}\n\n```\n{platforms['channels']['caption']}\n```\n"
    from .growth import manifest
    growth_path = run_dir / "growth.json"
    report = manifest(project, timed_scenes, subtitles, total_dur)
    growth_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path = run_dir / "publish_copy.md"
    md_path.write_text(md_text, encoding="utf-8")

    return {
        "srt_path": str(srt_path.resolve()) if srt_path else "",
        "publish_copy_md_path": str(md_path.resolve()),
        "publish_copy_json_path": str(json_path.resolve()),
        "publish_copy": copy_data,
        "growth_path": str(growth_path.resolve()),
    }
