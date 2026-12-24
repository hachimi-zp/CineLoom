"""CineLoom V5.0 AI 导演一键生成引擎（剧本 JSON + 专属矢量 SVG 剪影安全入库）。

支持两种零门槛工作流：
1. API 直连模式：配置任意 OpenAI 兼容大模型（DeepSeek / Kimi / 通义 / OpenAI / Gemini），
   输入一句主题/人物/名言，自动生成 6 幕半程序化 V5 剧本 + 本期专属单色 SVG 剪影；
2. 零 API 提示词模式：调用 `build_director_prompt(topic)` 生成带完整内置资产清单和 Schema 的提示词，
   交给任意网页版 AI 生成 JSON 后，粘贴到 Web 导演台导入同样会自动安全提取并保存 `generated_svgs`！
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

import requests

from ..config import PRESETS_DIR, SILHOUETTES_DIR, get_llm_config
from .stage_builder import list_available_characters, list_available_silhouettes
from .svg_audit import normalize_svg_text


def extract_json_object(raw: str) -> Dict[str, Any]:
    text = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    else:
        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last > first:
            text = text[first : last + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("返回的根节点必须是 JSON 对象")
    return data


def sanitize_svg(svg_text: str) -> str:
    """严格净化 LLM 生成的 SVG 剪影代码：去除脚本/事件/外链，确保合法 <svg> 标签。"""
    return normalize_svg_text(svg_text, force_monochrome=False)


def sanitize_and_save_generated_svgs(project: Dict[str, Any]) -> List[str]:
    """
    若剧本 JSON 中包含 `generated_svgs`（字典：{"silhouettes/xxx.svg": "<svg..."}），
    将其安全校验后自动保存到 `assets/silhouettes/` 并返回已保存的资产 ID 列表。
    """
    gen_map = project.get("generated_svgs")
    if not isinstance(gen_map, dict) or not gen_map:
        return []

    saved: List[str] = []
    SILHOUETTES_DIR.mkdir(parents=True, exist_ok=True)
    for raw_key, svg_code in gen_map.items():
        try:
            clean_svg = sanitize_svg(str(svg_code))
        except ValueError:
            continue
        # 严格限制文件名仅落入 assets/silhouettes/<safe_stem>.svg
        base = Path(str(raw_key)).name
        stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", Path(base).stem).strip("_")[:48]
        if not stem:
            continue
        dest = SILHOUETTES_DIR / f"{stem}.svg"
        dest.write_text(clean_svg, encoding="utf-8")
        saved.append(f"silhouettes/{dest.name}")
    return saved


def build_director_prompt(topic: str, style_note: str = "") -> Tuple[str, str]:
    """构造带完整内置资产库与 CineLoom V5.0 Scene DSL 规范的系统提示词与用户提示词。"""
    existing_assets = [it["id"] for it in list_available_silhouettes()]
    existing_chars = [it["id"] for it in list_available_characters()]
    assets_list_str = ", ".join(existing_assets) if existing_assets else "（暂无内置剪影，请全部在 generated_svgs 中生成）"
    chars_list_str = ", ".join(existing_chars) if existing_chars else "（可通过 cineloom.py --import-character 导入）"

    system_prompt = f"""你是 CineLoom V5.0 半程序化电影剪影动画引擎的首席视觉导演与人文编剧。
请严格按照以下铁律，仅输出一个合法的 JSON 对象（不要输出任何解释文字）：

【内容与节奏铁律】
1. 总口播字数严格控制在 170~205 个汉字之间（保证成片在 45~55 秒黄金区间），拆分为 6 幕（scenes）：
   - 第 1 幕（开钩）：第二人称强代入提问 + params.sky_hook（3 行夜空大字）；
   - 第 2~4 幕（递进）：真实可核查的历史年份、转折与细节，合理使用 year / year_sub / milestones（优先用 on_keyword 或 on_line 精准踩点，无需盲猜百分比）；
   - 第 5 幕（高潮）：点题名言原句！设置 `"is_quote_climax": true`（引擎会自动为原句叠加大厅混响与宋体字幕）+ 右侧竖排烫金书法 `params.calligraphy: ["四字主列", "三四字副列"]`；
   - 第 6 幕（落版）：创作者主导的金句余韵收束 + `params.outro: {{"eye", "title", "en", "cta"}}`。**绝对禁止**“下期想看谁/评论区点单/建议收藏/打工人/80%的人”等营销号套话！
2. 每句台词（lines）用 `【关键词】` 标出 1~2 处核心高亮词。

【CineLoom V5.0 半程序化引擎规范】
1. 每一幕设置 `"scene_id": "hybrid"`、情绪 `"mood"`（dark / melancholy / tense / climax / calm）、环境音 `"ambience"`（["rain"] / ["wind"] / []）以及 `"composition"`。
2. `composition` 支持：
   - `camera`: `{{"preset": "dolly_in" | "dolly_out" | "pan_right" | "pan_left" | "crane_up" | "drift_handheld" | "static"}}`
   - `sky`: `{{"preset": "moonlit_night" | "rainy_dusk" | "bamboo_mist" | "crimson_gloom" | "sunset_to_stars" | "golden_dawn" | "starlight_deep" | "indoor_dark" | "cyber_twilight" | "warm_study", "horizon": 650}}`
   - `celestial`: `{{"type": "moon" | "sun" | "none", "x": 1040, "y": 540, "end_y": 500, "radius": 90, "god_rays": {{"count": 16, "speed": 0.04, "alpha": 0.26}}, "stars": {{"count": 160, "mode": "always" | "reveal_with_night", "milky_way": true}}}}`
   - `backdrop`: `clouds`, `hills`（数组）, `water`（style: waves | shimmer | still）, `ground`（slope: true）, `window_arch`（lightning: true）
   - `lights`: `[{{"type": "radial_glow" | "beam_cone", "x", "y", "radius"|"w_top"/"w_bot"/"h", "color", "alpha", "flicker": true}}]`
   - `assets`: 可插拔剪影素材数组，每项包含 `src`、`x` (0~1920)、`y` (0~1080)、`width`、`height`、`anchor: "bottom-center"`、`layer: "mid" | "fore"`、`tint: "#070A10"`、`rim_light`、`motion` 以及可选的轨迹关键帧 `path: {{"from": {{"x": 380}}, "to": {{"x": 1100}}, "ease": "ease_in_out"}}` 或 `keyframes`
   - `post_fx`（顶层或分幕可选）: `{{"grain": 0.03, "dof": {{"bg_blur": 1.2, "fore_blur": 1.6}}}}`
   - `transition`（分幕可选）: `"crossfade" | "light_leak" | "diagonal_slash" | "dip_black" | "horizontal_wipe"`；`subtitle_style`: `"cinema" | "karaoke" | "vertical_seal" | "kinetic_card"`
   - `particles`: `[{{"type": "rain"|"snow"|"petals"|"bamboo_leaves"|"embers"|"dust"|"birds"|"smoke", "count": 120}}]`
   - `cues`: 关键词视觉脉冲数组，如 `[{{"on_keyword": "暴雨", "action": "lightning_flash"|"rain_surge"|"star_burst"|"camera_shake"|"glow_pulse", "duration": 1.2, "intensity": 1.1}}]`
   - **V7.0 无眼三色扁平角色与 OP 级电影特效**：
     - 扁平角色资产（`characters/*.svg`）设置 `"tint": "original"`、`"motion": {{"type": "character_breathe", "amp": 5, "speed": 1.4}}`、方向性 `"rim_light"`，引擎自动为 `hair_flow` 施加无缝发丝微风波浪、`ribbon`/`accessory` 施加次级惯性摆动与星芒微闪；
     - `sunburst_rays`: 动态旋转放射光束底纹 `{{"count": 16, "color": "#F5BE68", "alpha": 0.16, "speed": 0.14}}`；
     - `volumetric_beams`: 斜射丁达尔体积光束 + 光尘 `{{"count": 4, "angle_deg": 28, "color": "#F7D28B", "alpha": 0.14, "dust_count": 28}}`；
     - `formula_write`: 数学公式/手稿逐字书写推导（伴随笔尖光晕火花）`{{"x": 1120, "y": 420, "parchment": true, "lines": ["..."], "caption": "...", "on_keyword": "..."}}`；
     - `diagonal_split`: OP 刀锋斜切双阵营对决分屏（`left`/`right` 各自配置 `label`, `bg_top`, `bg_bottom`, `accent`, `caption`, `asset`）；
   - **V6.5 高信息密度图解层（推荐每幕搭配 1~2 项以大幅提升画面信息量，均可绑定 `on_keyword` / `on_line` / `at`）**：
     - `overlays`: 画内动态标注数组，支持 `type: "big_stat"`（大号数字滚动 `from`/`to`/`unit`/`label`）、`type: "callout"`（分栏金句 + 手绘 `emphasis: "underline"|"circle"|"strike"|"box"`）、`type: "scroll_card"`（古卷轴/档案卡展开 + `circle_word` 自动红圈圈重点词）
     - `stroke_paths`: 动态路径描边数组（`points`, `dashed`, `arrow: true`, `brush_tip: true`, `end_marker: "cross"|"check"|"ring"`, `contours` 等高线）
     - `crowd_sim`: 10~150 人群体阵营模拟（`count`, `stages: [{{"at"|"on_keyword", "layout": "scatter"|"grid"|"ring"|"split", "groups": [{{"count", "color": "gold"|"red"|"slate"|"cyan", "raise_hand": true, "label"}}], "highlight_delta": "+8"}}]`）
     - `compare`: 多栏量化落差对比（`style: "bars"|"stacks"|"bowls"`, `items: [{{"label", "sub", "value": 0.9, "display_val", "color"}}]`）
   - 剪影资产支持 `accent_color: "#F5C36A"` 给披风/旗帜/领巾局部点色；顶层支持 `hud: {{"minimal": true}}` 与无口播纯节拍模式 `audio_mode: "bgm_only"`（分幕写 `duration_sec`）
3. 现有内置剪影资产（可直接复用）：{assets_list_str}
   现有无眼三色扁平角色骨骼资产（支持原色+发丝波浪）：{chars_list_str}
4. **专属 SVG 剪影生成**：如果本期人物/核心建筑/道具不在内置列表中，请直接创造 1~3 个专属纯黑单色矢量剪影（造型利落、电影剪影构图、`viewBox="0 0 400 480"`、仅用 `#000` 填充，可动部件如披风/烛火/车轮/旗帜可包入 `<g id="cloak|flame|wheel|flag">` 触发局部骨骼动画），放入顶层 `"generated_svgs": {{"silhouettes/custom_xxx.svg": "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 480'>...</svg>"}}`，并在对应分幕的 `assets[].src` 和 `cover.hero_asset` 中引用它！
5. 顶层必须包含 `title`、`brand_en`、`brand_zh`、`ep_meta`、`geo_tag`、`cover`（含 `theme`: sunset_stars|bamboo_rain|moon_night|golden_dawn, `eyebrow`, `title`, `sub`, `calligraphy`, `hero_asset`）、`scenes`（6 幕）和可选的 `generated_svgs`。"""

    user_prompt = f"请为以下主题创作一期完整的 CineLoom V5.0 电影感剪影动画剧本与专属 SVG 剪影：\n主题：{topic.strip()}"
    if style_note.strip():
        user_prompt += f"\n补充风格/视角要求：{style_note.strip()}"
    return system_prompt, user_prompt


def generate_project_with_llm(
    topic: str,
    style_note: str = "",
    api_key: str = "",
    base_url: str = "",
    model: str = "",
    save_preset: bool = True,
) -> Dict[str, Any]:
    """调用 OpenAI 兼容大模型一键生成完整 V5 剧本 JSON 并安全入库专属 SVG 剪影。"""
    cfg = get_llm_config()
    eff_key = (api_key or cfg["api_key"]).strip()
    eff_url = (base_url or cfg["base_url"]).strip().rstrip("/")
    eff_model = (model or cfg["model"]).strip()

    if not eff_key:
        raise RuntimeError(
            "未配置 LLM_API_KEY。请在 .env 中填入任意 OpenAI 兼容密钥（如 DeepSeek / Kimi / 通义 / OpenAI），"
            "或使用「复制导演 Prompt」零成本在网页版 AI 中生成后导入。"
        )

    sys_p, usr_p = build_director_prompt(topic=topic, style_note=style_note)
    headers = {
        "Authorization": f"Bearer {eff_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": eff_model,
        "temperature": 0.72,
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": usr_p},
        ],
    }

    resp = requests.post(f"{eff_url}/chat/completions", headers=headers, json=payload, timeout=150)
    if resp.status_code != 200:
        raise RuntimeError(f"LLM 请求失败 (HTTP {resp.status_code}): {resp.text[:400]}")

    data = resp.json()
    content = (((data.get("choices") or [{}])[0]).get("message") or {}).get("content", "")
    if not content:
        raise RuntimeError(f"LLM 返回内容为空: {str(data)[:300]}")

    project = extract_json_object(content)
    if not isinstance(project.get("scenes"), list) or not project["scenes"]:
        raise ValueError("生成的 JSON 中缺少有效的 scenes 数组")

    saved_svgs = sanitize_and_save_generated_svgs(project)
    # 清理掉巨型内联 SVG 文本，保持保存到 presets 的剧本轻量干净
    project_clean = {k: v for k, v in project.items() if k != "generated_svgs"}

    preset_path_str = ""
    if save_preset:
        slug = re.sub(r"[\\/:*?\"<>|\s]+", "_", str(project_clean.get("title", topic))).strip("_")[:32] or "generated"
        preset_path = PRESETS_DIR / f"gen_{slug}.json"
        preset_path.write_text(json.dumps(project_clean, ensure_ascii=False, indent=2), encoding="utf-8")
        preset_path_str = str(preset_path.resolve())

    return {
        "project": project_clean,
        "saved_svgs": saved_svgs,
        "preset_path": preset_path_str,
        "model_used": eff_model,
    }
