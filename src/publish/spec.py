"""Resolve an export pack and compile local, reviewable platform fields."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta
from pathlib import Path

import imageio_ffmpeg

MODES = ("plan", "draft", "review")
# title characters, body characters, minimum lead hours, maximum lead days
LIMITS = {"douyin": (30, 1000, 2, 14), "xhs": (20, 1000, 1, 14),
          "bilibili": (80, 2000, 2, 15), "channels": (16, 1000, 1, 30)}
ALIASES = {"xiaohongshu": "xhs", "bili": "bilibili", "weixin": "channels", "wechat": "channels"}


def validate_mode(mode):
    if mode not in MODES:
        raise ValueError("只允许 plan、draft 或 review 模式")
    return mode


def normalize_platform(name):
    name = name.strip().lower()
    name = ALIASES.get(name, name)
    if name not in LIMITS:
        raise ValueError(f"不支持的平台 {name}")
    return name


def platform_list(names):
    items = names.split(",") if isinstance(names, str) else names
    result = list(dict.fromkeys(normalize_platform(p) for p in items))
    if not result:
        raise ValueError("至少选择一个平台")
    return result


def validate_schedule(platform, schedule, now=None):
    platform = normalize_platform(platform)
    if schedule is None:
        return None
    fmt = "%Y-%m-%d %H:%M"
    try:
        when = datetime.strptime(schedule, fmt)
        if when.strftime(fmt) != schedule:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("定时时间必须是有效的本地时间 YYYY-MM-DD HH:MM") from None
    delta = when - (now or datetime.now())
    hours, days = LIMITS[platform][2:]
    if delta <= timedelta(0):
        raise ValueError("定时时间必须晚于当前时间")
    if not timedelta(hours=hours) <= delta <= timedelta(days=days):
        raise ValueError(f"{platform} 定时时间须距现在至少 {hours} 小时且不超过 {days} 天")
    return schedule


def _checked(path, suffix):
    p = Path(path).resolve()
    if not p.is_file() or p.suffix.lower() != suffix:
        raise ValueError(f"找不到有效的 {suffix} 文件 {p}")
    return p


def discover_assets(source=None, *, video=None, copy=None, cover_16x9=None, cover_3x4=None, prefer_web=False):
    if not source and not video:
        raise ValueError("请指定导出目录、MP4 或 --video")
    src = Path(source or video).resolve()
    folder = src if src.is_dir() else src.parent
    if video or not src.is_dir():
        movie = _checked(video or src, ".mp4")
    else:
        movies = [p for p in folder.glob("*.mp4") if p.is_file()]
        if not movies:
            raise ValueError(f"未找到 MP4 成片 {folder}")
        movie = min(movies, key=lambda p: (p.stem.lower().endswith("_web") != prefer_web,
                                          "16x9" not in p.stem, -p.stat().st_size, p.name))
    stem = re.sub(r"(?:_(?:16x9|9x16)(?:_\d+p)?)?(?:_web)?$", "", movie.stem)
    if prefer_web and not movie.stem.endswith("_web") and not video:
        web = movie.with_name(movie.stem + "_web.mp4")
        if web.is_file():
            movie = web

    def cover(path, ratio):
        if path:
            return _checked(path, ".png")
        candidates = sorted(folder.glob(f"*cover_{ratio}.png"))
        match = folder / f"{stem}_cover_{ratio}.png"
        if match in candidates:
            return match
        if len(candidates) > 1:
            raise ValueError(f"发现多张 {ratio} 封面，请指定 --cover-{ratio}")
        if not candidates and ratio == "16x9" and (folder / f"{stem}_keyframe.png").is_file():
            return folder / f"{stem}_keyframe.png"
        return candidates[0] if candidates else None

    return {"video": movie, "copy": _checked(copy or folder / "publish_copy.json", ".json"),
            "cover_16x9": cover(cover_16x9, "16x9"), "cover_3x4": cover(cover_3x4, "3x4")}


def _chapters(data, item, text):
    lines, nav = [], []
    for line in text.splitlines():
        if re.match(r"^\s*(?:\d+:)?\d{1,3}:\d{2}(?:\s|$)", line):
            nav.append(line.strip())
        elif line.strip() != "—— 章节导航 ——":
            lines.append(line)
    for ch in item.get("chapters") or data.get("chapters") or []:
        nav.append(f"{ch['time']} {ch['chapter']}" if isinstance(ch, dict) else str(ch))
    suffix = "\n—— 章节导航 ——\n" + "\n".join(dict.fromkeys(nav)) if nav else ""
    return "\n".join(lines).strip(), suffix


def map_fields(data, platform, *, schedule=None, now=None, bili_zone=None):
    key = normalize_platform(platform)
    validate_schedule(key, schedule, now)
    entries = data.get("platforms") or {}
    item = entries.get(key) or next((entries[a] for a, k in ALIASES.items() if k == key and a in entries), {})
    if not item and key in ("douyin", "channels"):
        item = entries.get("douyin_channels", {})
    title_limit, body_limit = LIMITS[key][:2]
    warnings = []

    def clip(value, limit, label):
        if len(value) > limit:
            warnings.append(f"{label}从 {len(value)} 字截短到 {limit} 字")
        return value[:limit].strip()

    title = item.get("short_title") if key == "channels" else None
    title = " ".join((title or item.get("title") or data.get("title") or data.get("cover_title") or "").split())
    if key == "channels":
        title = " ".join(title.replace("，", " ").split())
        if len(title) < 6:
            warnings.append("短标题不足 6 字，已补足，请复核")
            for extra in (item.get("title"), data.get("title"), data.get("subtitle"), data.get("cover_title"),
                          item.get("subtitle"), "一起来看图解"):
                extra = " ".join(str(extra or "").replace("，", " ").split())
                if extra and extra not in title:
                    title = (title + " " + extra).strip()
                if len(title) >= 6:
                    break
        if len(title) > title_limit:
            cut = max([m.start() for m in re.finditer(r"[ |｜、。！？：,]", title[:17]) if m.start() >= 8] or [16])
            warnings.append(f"视频号短标题截短到 {cut} 字")
            title = title[:cut].rstrip()
    if not title:
        raise ValueError(f"{key} 缺少标题")
    title = clip(title, title_limit, "标题")
    body = item.get("body") or item.get("caption") or item.get("description") or data.get("description") or title
    raw = item.get("tags") or item.get("hashtags") or data.get("hashtags") or data.get("tags") or []
    if isinstance(raw, str):
        raw = re.split(r"[\s,，#]+", raw)
    hashtag = r"(?<![A-Za-z0-9])[#＃]([^\s#＃，。！？,!?]+)"
    raw = [*raw, *re.findall(hashtag, body)]
    body = re.sub(hashtag, "", body).strip()
    tags, seen = [], set()
    for value in raw:
        tag = re.sub(r"[\s#＃]+", "", str(value))
        if key == "bilibili":
            tag = clip(tag, 20, "标签")
        if tag and tag.casefold() not in seen:
            tags.append(tag)
            seen.add(tag.casefold())
    limit = {"bilibili": 10, "douyin": 5}.get(key, len(tags))
    if len(tags) > limit:
        warnings.append(f"话题只保留前 {limit} 个")
    fields = {"title": title, "tags": tags[:limit], "schedule": schedule, "warnings": warnings}
    suffix = ""
    if key == "bilibili":
        body, suffix = _chapters(data, item, body)
        if len(suffix) > body_limit:
            raise ValueError("B站章节导航已超出 2000 字，无法完整保留")
        fields.update(zone=bili_zone or item.get("zone") or data.get("bili_zone") or data.get("zone") or "知识/科学科普",
                      original="自制", tags=tags[:10] or ["科学科普"])
    if key == "channels":
        fields["short_title"] = title
    fields["body"] = (clip(body, body_limit - len(suffix), "正文") + suffix).strip() or title
    return fields


def build_plan(source=None, *, platforms=LIMITS, mode="draft", schedule=None, now=None,
               bili_zone=None, auto_cover=False, **paths):
    validate_mode(mode)
    assets = discover_assets(source, **paths)
    data = json.loads(assets["copy"].read_text(encoding="utf-8-sig"))
    now = now or datetime.now()
    fields = {p: map_fields(data, p, schedule=schedule, now=now, bili_zone=bili_zone)
              for p in platform_list(platforms)}
    video = assets["video"]
    reader = imageio_ffmpeg.read_frames(str(video))
    try:
        width, height = next(reader)["size"]
    finally:
        reader.close()
    if auto_cover and not assets["cover_3x4"]:
        from ..engine.cover_builder import render_anticrop_vertical_cover
        project = {"title": data.get("cover_title") or data.get("title"),
                   "ep_meta": data.get("subtitle") or data.get("quote_excerpt")}
        result = render_anticrop_vertical_cover(video, project=project, wide=assets["cover_16x9"])
        if not result["cover_3x4_audit"]["ok"]:
            raise ValueError(f"防裁字封面未通过质检，请检查 {result['audit_path']}")
        assets["cover_3x4"] = Path(result["cover_path"])
        assets["cover_16x9"] = assets["cover_16x9"] or Path(result["keyframe_path"])
    elif assets["cover_3x4"]:
        # A failed standalone/previous automatic attempt must not become uploadable on retry.
        audit = assets["cover_3x4"].with_suffix(".json")
        if audit.is_file() and json.loads(audit.read_text("utf-8-sig")).get("ok") is False:
            raise ValueError(f"竖版封面未通过质检，请检查 {audit}")
    for p, row in fields.items():
        wide = p == "bilibili" or (p == "channels" and width >= height)
        ratio = "16x9" if wide else "3x4"
        cover = assets["cover_" + ratio]
        if not cover:
            cover = assets["cover_3x4" if wide else "cover_16x9"]
            if not cover:
                raise ValueError(f"{p} 缺少封面，请指定封面或使用 --auto-cover")
            row["warnings"].append(f"缺少 {ratio} 封面，请人工核对裁切")
        row.update(video=str(video), cover=str(cover))
    return {"mode": mode, "platforms": fields}
