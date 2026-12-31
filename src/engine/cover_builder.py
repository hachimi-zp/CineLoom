"""通用 3:4 竖版电影感封面构建器（支持主题切换 + 任意可插拔 SVG/PNG 主体剪影）。"""

from __future__ import annotations

import html
import json
import math
import random
from typing import Any, Dict

from .stage_builder import ROOM_IMAGE_FIELDS, _read_stage_file, file_to_data_uri, resolve_asset_path

COVER_THEMES: Dict[str, Dict[str, str]] = {
    "sunset_stars": {
        "bg": "linear-gradient(180deg,#080D1B 0%,#18223C 42%,#6E3824 72%,#D8843B 100%)",
        "sun_core": "#FFF3C8",
        "sun_mid": "#F29E4B",
        "hill": "#171620",
        "accent": "#F2BC61",
    },
    "bamboo_rain": {
        "bg": "linear-gradient(180deg,#0C181C 0%,#1D3438 46%,#3A5B5B 78%,#7A8F7E 100%)",
        "sun_core": "#F8F3D8",
        "sun_mid": "#B4C9B2",
        "hill": "#0E1A1D",
        "accent": "#E8C677",
    },
    "moon_night": {
        "bg": "linear-gradient(180deg,#060B16 0%,#112038 50%,#1F324D 84%,#2A3E54 100%)",
        "sun_core": "#FFF7DE",
        "sun_mid": "#9DB6E0",
        "hill": "#0B111C",
        "accent": "#F3C368",
    },
    "golden_dawn": {
        "bg": "linear-gradient(180deg,#111D30 0%,#353D52 40%,#9B6244 72%,#EAA558 100%)",
        "sun_core": "#FFF6D4",
        "sun_mid": "#F5B35C",
        "hill": "#12151E",
        "accent": "#F8CC74",
    },
}


def _print_cover(cov: Dict[str, Any]) -> str:
    """Reuse opening-shot artwork and stage drawing primitives at poster dimensions."""
    hero = resolve_asset_path(str(cov.get("hero_asset", "")))
    if not hero:
        raise ValueError("星夜封面缺少 cover.hero_asset")
    settings = {
        "print_stage": {"layout": "poster", "eyebrow": str(cov.get("eyebrow", "")),
                        "title": str(cov.get("title", "")), "english": str(cov.get("sub", ""))},
        "assets": [{"src": "hero"}],
    }
    data = json.dumps(settings, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<style>body {{margin:0;background:#101525}}canvas {{display:block}}</style>
<canvas width="1080" height="1440"></canvas>
<img id="hero" hidden src="{file_to_data_uri(hero)}">
<script>
window.__CINELOOM_CONFIG = {{}};
{_read_stage_file('core.js')}
{_read_stage_file('print_stage.js')}
CineCore.setViewport(1080,1440,'3:4');
window.addEventListener('load', () => {{
    const ctx = document.querySelector('canvas').getContext('2d');
    CinePrint.render(ctx, {data}, .74, .55, () => document.getElementById('hero'));
}});
</script></html>"""


def _cyber_cover(cov: Dict[str, Any]) -> str:
    """Original 3:4 cyber-anthology poster using CineCyber without Pearl template reuse."""
    panels_in = cov.get("panels") or []
    img_tags = []
    panel_cfg = []
    for idx, pn in enumerate(panels_in):
        if not isinstance(pn, dict) or not pn.get("src"):
            continue
        p = resolve_asset_path(str(pn["src"]))
        if not p:
            continue
        key = f"cp_{idx}"
        img_tags.append(f'<img id="{key}" hidden src="{file_to_data_uri(p)}">')
        panel_cfg.append({
            "src": key,
            "name": str(pn.get("name", "")),
            "debut": str(pn.get("debut", "")),
            "accent": str(pn.get("accent", "#76C7FF")),
        })
    settings = {
        "cyber_stage": {
            "layout": "cyber_poster",
            "eyebrow": str(cov.get("eyebrow", "1956 DARTMOUTH ── 2026")),
            "title": str(cov.get("title", "")),
            "english": str(cov.get("sub", "")),
            "panels": panel_cfg,
        }
    }
    data = json.dumps(settings, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<style>body {{margin:0;background:#040712}}canvas {{display:block}}</style>
<canvas width="1080" height="1440"></canvas>
{"".join(img_tags)}
<script>
window.__CINELOOM_CONFIG = {{}};
{_read_stage_file('core.js')}
{_read_stage_file('cyber_cinema.js')}
CineCore.setViewport(1080,1440,'3:4');
window.addEventListener('load', () => {{
    const ctx = document.querySelector('canvas').getContext('2d');
    CineCyber.render(ctx, {data}, 1.2, 1.0, (k) => document.getElementById(k));
}});
</script></html>"""


def _portrait_cover(cov: Dict[str, Any]) -> str:
    shatter = cov["theme"] == "shatter_poster"
    stage, script, renderer = (
        ("spatial_board", "spatial_board.js", "CineSpatialBoard") if cov["theme"] == "spatial_poster" else
        ("dialogue_stage", "comic.js", "CineComic") if cov["theme"] == "comic_poster" else
        ("dialogue_stage", "dialogue.js", "CineDialogue") if cov["theme"] == "dialogue_poster" else
        ("agi_stage", "agi_ladder.js", "CineAgiLadder") if cov["theme"] == "agi_poster" else
        ("chat_stage", "midnight_chat.js", "CineMidnightChat") if cov["theme"] == "midnight_poster" else
        ("prism_stage", "sensory_prism.js", "CineSensoryPrism") if cov["theme"] == "prism_poster" else
        ("debate_stage", "debate_ring.js", "CineDebateRing") if cov["theme"] == "debate_poster" else
        ("room_stage", "chinese_room.js", "CineChineseRoom") if cov["theme"] == "chinese_room_poster" else
        ("arena_stage", "arena_cards.js", "CineArenaCards") if cov["theme"] == "arena_poster" else
        ("hallucination_stage", "hallucination_lab.js", "CineHallucinationLab")
        if cov["theme"] == "hallucination_poster" else
        ("shatter_stage", "myth_shatter.js", "CineMythShatter") if shatter else
        ("micro_stage", "llm_micro.js", "CineLlmMicro")
    )
    images, cast = [], []
    members = cov.get("cast") or []
    if shatter:
        members = (members or cov.get("assets") or [])[:4]
    for member in members:
        if shatter and isinstance(member, str):
            member = {"src": member}
        if not isinstance(member, dict):
            continue
        path = resolve_asset_path(str(member.get("src") or ""))
        if path and path.is_file():
            key = f"portrait{len(images)}"
            images.append(f'<img hidden id="{key}" src="{file_to_data_uri(path)}">')
            entry = {**member, "src": key}
            if stage == "arena_stage":
                entry["_paper"] = str(member["src"]).startswith("character_packs/antigravity/")
            cast.append(entry)
    if stage == "room_stage":
        cov = dict(cov)
        for key in ROOM_IMAGE_FIELDS:
            path = resolve_asset_path(cov.pop(key, ""))
            if path:
                images.append(f'<img hidden id="{key}" src="{file_to_data_uri(path)}">')
                cov[key] = key
    config = {stage: {**cov, "cast": cast, "layout": cov["theme"]}}
    data = json.dumps(config, ensure_ascii=False).replace("<", "\\u003c")
    return f"""<!doctype html><html><meta charset="utf-8">
<style>body{{margin:0}}canvas{{display:block}}</style>
<canvas width="1080" height="1440"></canvas>{"".join(images)}
<script>
{_read_stage_file('core.js')}
{_read_stage_file(script)}
CineCore.setViewport(1080,1440,'3:4');
window.addEventListener('load', () => {{
    const ctx = document.querySelector('canvas').getContext('2d');
    const comp = {data};
    const portraits = new Map();
    for (const item of comp.arena_stage?.cast || []) {{
        const image = document.getElementById(item.src);
        if (item._paper) portraits.set(item.src, CineCore.keyPaper(image));
    }}
    {renderer}.render(ctx, comp, 1.2, 1, key => portraits.get(key) || document.getElementById(key));
}});
</script></html>"""


def impact_lines(title):
    lines = [line.strip() for line in str(title).splitlines() if line.strip()]
    if len(lines) > 1:
        return lines[0], "".join(lines[1:])
    title = "".join(lines)
    mid = (len(title)+1)//2
    return title[:mid], title[mid:]


def _impact_cover(project, wide):
    from .growth import impact_color
    cov = project.get("cover") or {}
    first, second = impact_lines(cov.get("title") or project.get("title", "CineLoom"))
    badge = cov.get("impact_badge") or cov.get("shock_stat") or cov.get("badge") or "CINELOOM"
    members = cov.get("cast") or [node for sc in project.get("scenes", [])
        for node in ((sc.get("composition") or {}).get("atlas_stage") or {}).get("nodes", [])
        if node.get("kind") == "character_standee"]
    images = []
    for member in members[:2]:
        src = member.get("src") if isinstance(member, dict) else member
        path = resolve_asset_path(src) if src else None
        if path and path.is_file():
            images.append(f'<img src="{file_to_data_uri(path)}">')
    width, height = (1920, 1080) if wide else (1080, 1440)
    solo = len(images) == 1
    center = 32 if wide and solo else 50
    line_width = (1110 if wide else 1010) if images else width*.89
    size = min(179 if wide else 156, int((line_width-70)/max(len(first),len(second),1)))
    return f"""<!doctype html><meta charset="utf-8"><style>
    *{{box-sizing:border-box}}body{{margin:0;width:{width}px;height:{height}px;overflow:hidden;
    position:relative;color:#0f172a;font:950 {size}px/1.15 'PingFang SC','Microsoft YaHei',sans-serif;
    background:linear-gradient(110deg,#ffe3cc 17%,transparent 17% 77%,#cde2ff 77%),
    repeating-linear-gradient(#dce2ed 0 1px,transparent 1px 62px),
    repeating-linear-gradient(90deg,#dce2ed 0 1px,transparent 1px 62px),#f9fafb}}
    img{{position:absolute;width:{49 if wide else 81}%;top:{-3 if wide else 1}%;
    filter:drop-shadow(0 12px 15px #18274030)}}
    img:first-of-type{{left:{51 if solo and wide else 9 if solo else -10 if wide else -14}%}}
    img+img{{right:{-10 if wide else -14}%}}
    main{{position:absolute;top:{49 if wide or not images else 73}%;left:{center}%;transform:translate(-50%,-50%) rotate(-3deg);
    text-align:center;white-space:nowrap;letter-spacing:-.04em}}
    div{{margin:auto;width:fit-content;box-shadow:0 12px 0 #0f172a22;border-radius:16px;
    background:white;padding:.065em .18em .1em;-webkit-text-stroke:.025em}}
    div+div{{background:{impact_color(cov)};color:white}}
    b{{display:inline-block;background:#0f172a;color:#ffc84c;font-size:{min(76,750//max(1,len(str(badge))))}px;
    letter-spacing:.01em;border-radius:12px;padding:12px 30px;margin-bottom:19px}}
    </style>{''.join(images)}<main><b>{html.escape(str(badge))}</b><div>{html.escape(first)}</div>
    <div>{html.escape(second)}</div></main>"""


def mobile_proof(wide, vertical):
    """Export a side-by-side proof at feed width, without changing the masters."""
    from PIL import Image
    proof = Image.new("RGB", (496, 320), "#e5e7eb")
    for path, x, h in ((wide, 0, 135), (vertical, 256, 320)):
        with Image.open(path) as im:
            proof.paste(im.resize((240, h), Image.Resampling.LANCZOS), (x, (320-h)//2))
    dest = wide.parent / "cover_mobile_240.png"
    proof.save(dest)
    return str(dest.resolve())


def build_vertical_cover_html(project: Dict[str, Any]) -> str:
    """生成 1080x1440 (3:4) 电影感竖版封面 HTML，支持任意剪影素材与主题配色。"""
    cov = project.get("cover") or {}
    if cov.get("theme") == "impact_atlas":
        return _impact_cover(project, False)
    theme_key = str(cov.get("theme", "sunset_stars"))
    if theme_key == "space_poster":
        from .space import poster_html
        return poster_html(cov)
    if theme_key == "print_stage":
        return _print_cover(cov)
    if theme_key in ("micro_poster", "shatter_poster", "hallucination_poster", "arena_poster", "chinese_room_poster",
                     "agi_poster", "debate_poster", "midnight_poster", "prism_poster", "dialogue_poster", "comic_poster", "spatial_poster"):
        return _portrait_cover(cov)
    if theme_key == "cyber_poster":
        return _cyber_cover(cov)
    theme = COVER_THEMES.get(theme_key, COVER_THEMES["sunset_stars"])

    eyebrow = html.escape(str(cov.get("eyebrow", project.get("brand_zh", "CineLoom · 影织"))))
    raw_title = str(cov.get("title", project.get("title", "电影感矢量短片")))
    title = html.escape(raw_title).replace("\n", "<br>")
    sub = html.escape(str(cov.get("sub", project.get("ep_meta", ""))))
    raw_calli = cov.get("calligraphy", "")
    if isinstance(raw_calli, (list, tuple)):
        raw_calli = " ".join(str(x) for x in raw_calli if str(x).strip())
    calli = html.escape(str(raw_calli))
    show_rays = cov.get("god_rays", True) is not False
    show_stars = cov.get("stars", True) is not False
    show_rain = bool(cov.get("rain", False))

    rng = random.Random(abs(hash(raw_title)) % 100000)
    stars = ""
    if show_stars:
        stars = "".join(
            f'<circle cx="{rng.randint(36, 1044)}" cy="{rng.randint(60, 820)}" r="{round(rng.uniform(1.1, 3.2), 1)}" '
            f'fill="{"#FFE8B3" if i % 4 == 0 else "#F5F3EE"}" opacity="{round(rng.uniform(0.35, 0.92), 2)}"/>'
            for i in range(110)
        )

    rays_svg = ""
    if show_rays:
        rays = []
        for ri in range(12):
            ang = ri * (360 / 12)
            rays.append(
                f'<polygon points="540,940 {540 + 1100 * math.cos(math.radians(ang - 6)):.1f},{940 + 1100 * math.sin(math.radians(ang - 6)):.1f} '
                f'{540 + 1100 * math.cos(math.radians(ang + 6)):.1f},{940 + 1100 * math.sin(math.radians(ang + 6)):.1f}" '
                f'fill="url(#rayG)" opacity="0.22"/>'
            )
        rays_svg = "".join(rays)

    rain_svg = ""
    if show_rain:
        drops = []
        for _ in range(72):
            rx = rng.randint(20, 1060)
            ry = rng.randint(40, 1380)
            rl = rng.randint(28, 56)
            op = round(rng.uniform(0.14, 0.34), 2)
            drops.append(
                f'<line x1="{rx}" y1="{ry}" x2="{rx - int(rl * 0.22)}" y2="{ry + rl}" '
                f'stroke="#DCEAF2" stroke-width="1.8" opacity="{op}"/>'
            )
        rain_svg = "".join(drops)

    # 可插拔前景主体剪影（支持 cover.hero_asset 传任意 silhouettes/*.svg 或外部 PNG）
    hero_src = str(cov.get("hero_asset", "silhouettes/poet_standing.svg")).strip()
    hero_path = resolve_asset_path(hero_src) if hero_src else None
    hero_x = int(cov.get("hero_x", 64))
    hero_y = int(cov.get("hero_y", 745))
    hero_w = int(cov.get("hero_width", 460))
    hero_h = int(cov.get("hero_height", 620))

    # 可选背景配景剪影（如竹林/古亭/灯塔）
    bg_asset_html = ""
    bg_src = str(cov.get("bg_asset", "")).strip()
    if bg_src:
        bg_path = resolve_asset_path(bg_src)
        if bg_path:
            bg_uri = file_to_data_uri(bg_path)
            bg_asset_html = (
                f'<img src="{bg_uri}" style="position:absolute;right:-30px;bottom:140px;width:520px;'
                f'opacity:0.42;filter:brightness(0) saturate(100%);pointer-events:none;z-index:4;"/>'
            )

    if hero_path:
        hero_uri = file_to_data_uri(hero_path)
        is_color_hero = (
            str(cov.get("hero_tint", "")).strip().lower() == "original"
            or "characters/" in hero_src.replace("\\", "/")
            or (hero_path.suffix.lower() == ".svg" and "flat_character" in hero_path.read_text(encoding="utf-8", errors="ignore")[:260])
        )
        hero_filter = (
            "drop-shadow(0 0 18px rgba(246,195,108,0.42))"
            if is_color_hero
            else "brightness(0) drop-shadow(3px -2px 5px rgba(246,195,108,0.34))"
        )
        hero_html = (
            f'<img src="{hero_uri}" style="position:absolute;left:{hero_x}px;top:{hero_y}px;'
            f'width:{hero_w}px;height:{hero_h}px;object-fit:contain;z-index:8;pointer-events:none;'
            f'filter:{hero_filter};"/>'
        )
    else:
        hero_html = ""

    calli_html = f'<div class="vcal">{calli}</div>' if calli else ""

    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    html,body{{width:1080px;height:1440px;overflow:hidden;background:#0A0E1A;color:#F8F3E8;
      font-family:'Noto Serif SC','Songti SC','STSong',serif;}}
    .wrap{{position:relative;width:1080px;height:1440px;background:{theme['bg']};overflow:hidden;}}
    .top{{position:absolute;top:76px;left:76px;right:76px;z-index:12;}}
    .eye{{font-size:24px;letter-spacing:5px;color:{theme['accent']};font-weight:700;margin-bottom:22px;}}
    .tit{{font-size:66px;font-weight:900;line-height:1.34;color:#FAF6EC;text-shadow:0 8px 30px rgba(0,0,0,0.65);}}
    .sub{{font-family:'Noto Sans SC','PingFang SC','Microsoft YaHei',sans-serif;font-size:26px;color:rgba(246,238,224,0.84);margin-top:22px;letter-spacing:1.5px;}}
    .vcal{{position:absolute;right:74px;top:520px;z-index:12;writing-mode:vertical-rl;text-orientation:upright;
      font-family:'Kaiti SC','STKaiti','KaiTi','Noto Serif SC',serif;
      font-size:74px;font-weight:900;letter-spacing:12px;
      background:linear-gradient(180deg,#FFF3C4 0%,#F1C15E 52%,#C98A2E 100%);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;
      filter:drop-shadow(0 6px 20px rgba(0,0,0,0.85));}}
    </style></head><body><div class="wrap">
    <svg viewBox="0 0 1080 1440" style="position:absolute;inset:0;width:1080px;height:1440px;z-index:2;">
      <defs>
        <radialGradient id="rayG" cx="50%" cy="65%" r="65%">
          <stop offset="0%" stop-color="#FFE4A3" stop-opacity="0.9"/>
          <stop offset="100%" stop-color="{theme['sun_mid']}" stop-opacity="0"/>
        </radialGradient>
        <radialGradient id="sunG" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stop-color="{theme['sun_core']}" stop-opacity="1"/>
          <stop offset="50%" stop-color="{theme['sun_mid']}" stop-opacity="0.55"/>
          <stop offset="100%" stop-color="{theme['sun_mid']}" stop-opacity="0"/>
        </radialGradient>
      </defs>
      {rays_svg}
      {stars}
      <circle cx="540" cy="960" r="240" fill="url(#sunG)"/>
      <circle cx="540" cy="960" r="102" fill="{theme['sun_core']}"/>
      <path d="M 0 1020 Q 260 950 540 1005 Q 820 1050 1080 980 L 1080 1440 L 0 1440 Z" fill="{theme['hill']}"/>
      <path d="M 620 690 Q 635 674 650 688 Q 665 674 680 690" fill="none" stroke="#F8E9C8" stroke-width="3.5" opacity="0.72"/>
      <path d="M 700 640 Q 712 628 724 639 Q 736 628 748 640" fill="none" stroke="#F8E9C8" stroke-width="2.8" opacity="0.65"/>
      <path d="M 0 1440 L 0 1200 Q 210 1150 420 1235 Q 540 1285 620 1440 Z" fill="#06070B"/>
      {rain_svg}
    </svg>
    {bg_asset_html}
    {hero_html}
    <div class="top">
      <div class="eye">{eyebrow}</div>
      <div class="tit">{title}</div>
      <div class="sub">{sub}</div>
    </div>
    {calli_html}
    </div></body></html>"""


def build_horizontal_cover_html(project: Dict[str, Any]) -> str:
    """生成 1920x1080 (16:9) 横版电影/科普封面 HTML（适配 B 站 / 微信视频号 / YouTube）。"""
    cov = project.get("cover") or {}
    if cov.get("theme") == "impact_atlas":
        return _impact_cover(project, True)
    theme_key = str(cov.get("theme", "spatial_poster"))
    has_atlas = any(
        isinstance((sc.get("composition") or {}).get("atlas_stage"), dict)
        for sc in (project.get("scenes") or [])
    )
    use_studio = theme_key in ("spatial_poster", "space_poster", "dialogue_poster", "comic_poster") or has_atlas or bool(cov.get("cast"))

    raw_title = str(cov.get("title", project.get("title", "CineLoom 作品")))
    title_html = html.escape(raw_title).replace("\n", "<br>")
    sub_text = str(cov.get("subtitle") or cov.get("sub") or project.get("ep_meta") or "").strip()
    sub_html = html.escape(sub_text)
    badge_text = str(cov.get("badge") or cov.get("eyebrow") or project.get("brand_zh") or "CINELOOM · 3D 空间图谱").strip()
    badge_html = html.escape(badge_text)
    accent = html.escape(str(cov.get("accent") or "#0E9F6E"))

    if use_studio:
        cast_items = []
        raw_cast = cov.get("cast") or []
        if not raw_cast:
            # 自动从 atlas_stage 的 character_standee 节点提取最多 2 位主角
            seen_src = set()
            for sc in project.get("scenes") or []:
                atlas = (sc.get("composition") or {}).get("atlas_stage") or {}
                for nd in atlas.get("nodes") or []:
                    if nd.get("kind") == "character_standee" and nd.get("src") and nd["src"] not in seen_src:
                        seen_src.add(nd["src"])
                        raw_cast.append({"title": nd.get("title") or nd.get("id", ""), "src": nd["src"]})
                        if len(raw_cast) >= 2:
                            break
                if len(raw_cast) >= 2:
                    break

        for idx, member in enumerate(raw_cast[:3]):
            if not isinstance(member, dict):
                continue
            src = str(member.get("src") or "").strip()
            path = resolve_asset_path(src) if src else None
            if not path or not path.is_file():
                continue
            cast_items.append(
                {
                    "title": html.escape(str(member.get("title") or member.get("name") or "")),
                    "uri": file_to_data_uri(path),
                    "idx": idx,
                }
            )

        n_cast = len(cast_items)
        cast_html_parts = []
        for i, item in enumerate(cast_items):
            if n_cast == 1:
                right_px, height_px, z_idx = 110, 960, 10
            elif n_cast == 2:
                right_px = 410 if i == 0 else 48
                height_px = 930 if i == 0 else 910
                z_idx = 11 if i == 0 else 10
            else:
                right_px = [520, 270, 32][i]
                height_px = [860, 910, 860][i]
                z_idx = [10, 12, 11][i]
            pill = f'<div class="cast-pill">{item["title"]}</div>' if item["title"] else ""
            cast_html_parts.append(
                f'<div class="cast-slot" style="right:{right_px}px;z-index:{z_idx};">'
                f'<img src="{item["uri"]}" style="height:{height_px}px;"/>{pill}</div>'
            )
        cast_block = "".join(cast_html_parts)
        title_size = 96 if len(raw_title.replace("\n", "")) <= 12 else (80 if len(raw_title.replace("\n", "")) <= 18 else 68)

        return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
        *{{box-sizing:border-box;margin:0;padding:0}}
        html,body{{width:1920px;height:1080px;overflow:hidden;background:#F6F7F4;color:#111827;
          font-family:'PingFang SC','Noto Sans SC','Microsoft YaHei',sans-serif;}}
        .wrap{{position:relative;width:1920px;height:1080px;overflow:hidden;
          background:
            radial-gradient(circle at 76% 46%, rgba(14,159,110,0.11) 0%, rgba(246,247,244,0) 52%),
            linear-gradient(135deg, #FBFBF9 0%, #F2F4F0 58%, #EBF0EC 100%);}}
        .grid{{position:absolute;inset:0;z-index:1;
          background-image:
            linear-gradient(rgba(17,24,39,0.055) 1px, transparent 1px),
            linear-gradient(90deg, rgba(17,24,39,0.055) 1px, transparent 1px);
          background-size:64px 64px;}}
        .frame{{position:absolute;inset:42px;border:2px solid rgba(17,24,39,0.12);border-radius:28px;z-index:2;pointer-events:none;}}
        .left{{position:absolute;left:108px;top:148px;width:900px;z-index:15;}}
        .badge{{display:inline-flex;align-items:center;gap:12px;padding:12px 24px;border-radius:999px;
          background:#111827;color:#FFFFFF;font-size:24px;font-weight:800;letter-spacing:2.5px;
          box-shadow:0 12px 28px rgba(17,24,39,0.16);margin-bottom:40px;}}
        .badge-dot{{width:12px;height:12px;border-radius:50%;background:{accent};display:inline-block;}}
        .title{{font-size:{title_size}px;font-weight:900;line-height:1.18;letter-spacing:-1px;color:#0F172A;
          text-wrap:balance;text-shadow:0 2px 0 rgba(255,255,255,0.9);margin-bottom:32px;}}
        .bar{{width:136px;height:10px;border-radius:999px;background:{accent};margin-bottom:32px;}}
        .sub{{font-size:34px;font-weight:650;line-height:1.45;color:#475569;max-width:780px;}}
        .footer{{position:absolute;left:108px;bottom:84px;z-index:15;display:flex;align-items:center;gap:18px;
          font-size:22px;font-weight:700;letter-spacing:2px;color:#64748B;}}
        .footer-tag{{padding:8px 18px;border-radius:10px;background:#FFFFFF;border:1.5px solid rgba(17,24,39,0.12);color:#0F172A;}}
        .cast-slot{{position:absolute;bottom:-24px;display:flex;flex-direction:column;align-items:center;pointer-events:none;}}
        .cast-slot img{{object-fit:contain;filter:drop-shadow(0 26px 32px rgba(15,23,42,0.22));}}
        .cast-pill{{position:absolute;bottom:64px;padding:8px 22px;border-radius:999px;
          background:rgba(255,255,255,0.92);border:2px solid #0F172A;color:#0F172A;
          font-size:22px;font-weight:800;letter-spacing:1.5px;box-shadow:0 8px 20px rgba(15,23,42,0.12);}}
        </style></head><body><div class="wrap">
          <div class="grid"></div>
          <div class="frame"></div>
          <div class="left">
            <div class="badge"><span class="badge-dot"></span>{badge_html}</div>
            <div class="title">{title_html}</div>
            <div class="bar"></div>
            <div class="sub">{sub_html}</div>
          </div>
          <div class="footer">
            <span class="footer-tag">1080P · 60FPS</span>
            <span>3D SPATIAL ATLAS DOCUMENTARY</span>
          </div>
          {cast_block}
        </div></body></html>"""

    # 经典暗色电影横版封面回退
    theme = COVER_THEMES.get(theme_key, COVER_THEMES["sunset_stars"])
    hero_src = str(cov.get("hero_asset", "")).strip()
    hero_path = resolve_asset_path(hero_src) if hero_src else None
    hero_html = ""
    if hero_path:
        hero_uri = file_to_data_uri(hero_path)
        hero_html = (
            f'<img src="{hero_uri}" style="position:absolute;right:110px;bottom:30px;height:860px;object-fit:contain;'
            f'z-index:8;filter:drop-shadow(0 18px 36px rgba(0,0,0,0.55));"/>'
        )
    return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>
    *{{box-sizing:border-box;margin:0;padding:0}}
    html,body{{width:1920px;height:1080px;overflow:hidden;background:#0A0E1A;color:#F8F3E8;
      font-family:'Noto Serif SC','Songti SC','STSong',serif;}}
    .wrap{{position:relative;width:1920px;height:1080px;background:{theme['bg']};overflow:hidden;}}
    .left{{position:absolute;left:110px;top:170px;width:980px;z-index:12;}}
    .eye{{font-size:28px;letter-spacing:5px;color:{theme['accent']};font-weight:700;margin-bottom:28px;}}
    .tit{{font-size:88px;font-weight:900;line-height:1.25;color:#FAF6EC;text-shadow:0 8px 30px rgba(0,0,0,0.65);}}
    .sub{{font-family:'Noto Sans SC','PingFang SC',sans-serif;font-size:32px;color:rgba(246,238,224,0.86);margin-top:28px;}}
    </style></head><body><div class="wrap">
      {hero_html}
      <div class="left">
        <div class="eye">{badge_html}</div>
        <div class="tit">{title_html}</div>
        <div class="sub">{sub_html}</div>
      </div>
    </div></body></html>"""


def build_cover_html(project: Dict[str, Any], aspect: str = "3:4") -> str:
    """统一封面构建入口：支持 3:4（小红书/抖音竖版）与 16:9（B站/视频号横版）。"""
    if str(aspect or "").strip() in ("16:9", "16x9", "landscape", "horizontal"):
        return build_horizontal_cover_html(project)
    return build_vertical_cover_html(project)
