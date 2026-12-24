# CineLoom V6.0 Scene DSL Cheatsheet

Reference for authoring `presets/<slug>.json`. Keep payloads lean and declarative.

## Top-Level Structure

```json
{
  "title": "Episode Title",
  "brand_en": "QUOTES BEHIND",
  "brand_zh": "名言背后",
  "ep_meta": "1905 · Author · Location",
  "geo_tag": "LAT 46°56'N · LON 7°26'E · BERN",
  "default_transition": "crossfade | light_leak | dip_black | horizontal_wipe | none",
  "subtitle_style": "cinema | karaoke | vertical_seal | kinetic_card",
  "post_fx": { "grain": 0.03, "dof": { "bg_blur": 1.2, "fore_blur": 1.6 }, "warm_haze": 0.05 },
  "cover": {
    "theme": "sunset_stars | bamboo_rain | moon_night | golden_dawn",
    "eyebrow": "Series · Ep 03 · Name",
    "title": "Line 1\nLine 2",
    "sub": "One concise factual subtitle",
    "calligraphy": "Vertical Gold Phrase",
    "hero_asset": "silhouettes/poet_standing.svg",
    "bg_asset": "silhouettes/bamboo_grove.svg",
    "hero_x": 76, "hero_y": 760, "hero_width": 440, "hero_height": 580,
    "god_rays": true, "stars": true, "rain": false
  },
  "scenes": [ ... ]
}
```

## Scene Object (Hybrid Mode)

```json
{
  "scene_id": "hybrid",
  "chapter": "Chapter Name",
  "mood": "dark | melancholy | tense | climax | calm",
  "ambience": ["rain", "wind"],
  "is_quote_climax": false,
  "year": "1905",
  "year_sub": "Short historical label",
  "params": {
    "sky_hook": ["Line 1", "Line 2", "Line 3"],
    "calligraphy": ["MainCol", "SubCol"],
    "milestones": [
      { "on_line": 0, "year": "1903", "sub": "Event A" },
      { "on_keyword": "1905", "year": "1905", "sub": "Event B" }
    ],
    "outro": { "eye": "SERIES · NO.03", "title": "Title", "en": "English quote", "cta": "Closing thought" }
  },
  "composition": {
    "camera": { "preset": "dolly_in | dolly_out | pan_right | pan_left | crane_up | drift_handheld | static" },
    "sky": { "preset": "moonlit_night | rainy_dusk | bamboo_mist | crimson_gloom | sunset_to_stars | golden_dawn | starlight_deep | indoor_dark | cyber_twilight | warm_study", "horizon": 660 },
    "celestial": {
      "type": "sun | moon | none",
      "x": 1040, "y": 540, "end_y": 500, "radius": 92,
      "god_rays": { "count": 16, "speed": 0.04, "alpha": 0.26, "color": "#FFE49C" },
      "stars": { "count": 160, "mode": "always | reveal_with_night", "milky_way": true, "drift": false }
    },
    "backdrop": {
      "clouds": { "count": 3, "color": "#1C2A40", "speed": 16, "alpha": 0.4 },
      "hills": [{ "base_y": 670, "amp": 60, "freq": 0.0024, "phase": 0.8, "color": "#152030" }],
      "water": { "y": 660, "style": "waves | shimmer | still", "color_top": "#213844", "color_bot": "#09111A" },
      "ground": { "y": 755, "color_top": "#121A22", "color_bot": "#070A10", "slope": true },
      "window_arch": { "x": 390, "y": 190, "w": 356, "h": 540, "lightning": true, "rain": true }
    },
    "lights": [
      { "type": "radial_glow", "x": 1200, "y": 650, "radius": 220, "color": "#FFCF78", "alpha": 0.48, "flicker": true },
      { "type": "beam_cone", "x": 1200, "y": 640, "w_top": 84, "w_bot": 380, "h": 420, "skew": 50, "color": "#F8C66C", "alpha": 0.34, "flicker": true }
    ],
    "assets": [
      {
        "src": "silhouettes/poet_standing.svg",
        "x": 380, "y": 1098, "width": 440, "height": 580,
        "anchor": "bottom-center",
        "layer": "mid | fore",
        "tint": "#06070B",
        "rim_light": { "color": "#FFCA74", "dx": 4, "dy": -2, "blur": 5, "alpha": 0.45 },
        "motion": { "type": "static | sway | bob | drift | walk_bob | float | pan_zoom", "amp": 8, "speed": 1.6, "dx": 220 },
        "path": { "from": { "x": 380, "y": 820, "scale": 0.96 }, "to": { "x": 1120, "y": 820, "scale": 1.04 }, "ease": "ease_in_out" },
        "keyframes": [{ "at": 0.0, "x": 380, "opacity": 0 }, { "at": 0.2, "opacity": 1 }, { "at": 1.0, "x": 1120 }],
        "sequence_extinguish": { "on_keyword": "keyword", "glow_radius": 150, "smoke": true },
        "vertical": { "x": 270, "y": 1545, "width": 400, "height": 530 }
      }
    ],
    "particles": [
      { "type": "rain | snow | petals | bamboo_leaves | embers | dust | birds | smoke", "count": 120, "intensity": 1.0 }
    ],
    "cues": [
      { "on_keyword": "暴雨", "action": "lightning_flash | rain_surge | star_burst | camera_shake | glow_pulse", "duration": 1.3, "intensity": 1.1 }
    ]
  },
  "lines": [
    "First line with 【highlighted phrase】.",
    "Second line."
  ]
}
```

## Safe Coordinate Ranges (16:9 Base Stage `1920x1080`)
- Top HUD occupies `y < 140`; flip clock sits around `x: 104..380, y: 158..330`. Set `"hud": {"minimal": true}` to hide corner chrome for uncluttered visual essays.
- Right calligraphy occupies `x: 1560..1800, y: 180..720`.
- Bottom subtitles occupy `y: 920..1020`.
- Grounded foreground silhouettes (`anchor: "bottom-center"`) should use `y: 1085..1105` so their base bleeds cleanly past the bottom edge without floating.

## V6.5 High-Information-Density Visual Essay Layers (Inside `composition`)
Every item supports `on_keyword` / `on_line` / `at` triggering (and works in narrated OR `"audio_mode": "bgm_only"` explicit `duration_sec` mode):

```json
"overlays": [
  { "type": "big_stat", "on_keyword": "投票", "x": 960, "y": 290, "from": 20, "to": 78, "unit": "人", "label": "赞成修桥", "color": "gold" },
  { "type": "callout", "at": 0.15, "x": 960, "y": 230, "text": "划掉【费用平摊】", "emphasis": "strike", "emphasis_color": "red" },
  { "type": "scroll_card", "at": 0.1, "theme": "parchment", "title": "《策略文献》", "lines": ["发展进步势力", "争取中间势力", "孤立顽固势力"], "circle_word": "争取", "seal": "原文" }
],
"stroke_paths": [
  { "at": 0.12, "points": [[420, 620], [960, 560], [1480, 440]], "color": "gold", "dashed": true, "arrow": true, "brush_tip": true, "start_marker": "ring", "start_label": "低滩", "end_marker": "check", "end_label": "高岸", "contours": { "cx": 960, "cy": 540, "rings": 4 } }
],
"crowd_sim": {
  "count": 100,
  "stages": [
    { "at": 0.0, "layout": "scatter", "groups": [{ "count": 100, "color": "slate" }] },
    { "on_keyword": "表决", "layout": "grid", "groups": [{ "count": 20, "color": "gold", "raise_hand": true, "label": "20人 赞成" }, { "count": 10, "color": "red", "raise_hand": true, "label": "10人 反对" }, { "count": 70, "color": "slate", "label": "70人 观望" }] },
    { "on_keyword": "改址", "layout": "grid", "highlight_delta": "+8", "groups": [{ "count": 28, "color": "gold", "raise_hand": true, "label": "28人 赞成" }, { "count": 2, "color": "red", "raise_hand": true, "label": "2人 反对" }, { "count": 70, "color": "slate", "label": "70人 观望" }] }
  ]
},
"compare": {
  "style": "bowls",
  "at": 0.12,
  "items": [
    { "label": "年年有余", "sub": "出钱无压力", "value": 0.95, "display_val": "余钱", "color": "gold" },
    { "label": "刚够温饱", "sub": "省一顿饭", "value": 0.58, "display_val": "口粮", "color": "cyan" },
    { "label": "入不敷出", "sub": "出工不出钱", "value": 0.24, "display_val": "饭钱", "color": "red" }
  ]
}
```
Also set `"accent_color": "#EE5A52"` on any rigged SVG asset (`cloak`/`flag`/`sail`/`accent`/`scarf`) to apply faction accent coloring on top of a dark silhouette.

## V7.0 Pure-Vector Articulated AI-Girl Actors, Story Primitives & OP FX (Inside `composition`)
Drive multi-pose pure-vector characters (`claude`, `gpt`, `gemini`, `deepseek`, `scholar`) directly in JSON with ZERO bitmap stickers, plus procedural storytelling primitives (`fractal_tree`, `quill_manuscript`, `wave_zeros`, `portrait_parade`) and OP cinema FX (`diagonal_split`, `diagonal_slash`, `sunburst_rays`, `volumetric_beams`):

```json
"transition": "diagonal_slash",
"actors": [
  { "character": "claude", "pose": "stand_lantern", "x": 470, "y": 1030, "scale": 1.72, "facing": "right" },
  { "character": "gpt", "pose": "climb_pick", "x": 1240, "y": 980, "scale": 1.55, "facing": "left" },
  { "character": "scholar", "variant": "riemann", "pose": "write_desk", "x": 1240, "y": 710, "scale": 1.48 }
],
"fractal_tree": { "mode": "hero | climb_zoom", "x": 660, "y": 960, "scale": 1.25, "fruit_tags": [{"x": 360, "y": 310, "label": "IMO 金牌"}] },
"quill_manuscript": { "x": 1040, "y": 465, "candle": true, "lines": ["ζ(s) = Σ 1 / nˢ", "= Πₚ (1 − p⁻ˢ)⁻¹"], "year_label": "1859", "sub_label": "Göttingen" },
"wave_zeros": { "y": 355, "amp": 108, "color": "#F5C95F", "stat_text": "10^13", "stat_sub": "个零点被验证 · 无一例外" },
"portrait_parade": { "items": ["euclid", "euler", "gauss", "riemann", "hilbert", "hardy", "turing"] },
"diagonal_split": {
  "slash_color": "#FFFDF8",
  "left":  { "label": "GPT",    "bg_top": "#1A1636", "bg_bottom": "#483E7D", "accent": "#B7A9FF", "caption": "有人爬梯子，", "actor": { "character": "gpt", "pose": "present", "scale": 1.98 } },
  "right": { "label": "Claude", "bg_top": "#2D160E", "bg_bottom": "#8A4121", "accent": "#F39D54", "caption": "有人另辟蹊径。", "actor": { "character": "claude", "pose": "hold_book", "scale": 1.98 } }
}
```
