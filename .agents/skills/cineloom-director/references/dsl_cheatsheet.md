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
- Top HUD occupies `y < 140`; flip clock sits around `x: 104..380, y: 158..330`.
- Right calligraphy occupies `x: 1560..1800, y: 180..720`.
- Bottom subtitles occupy `y: 920..1020`.
- Grounded foreground silhouettes (`anchor: "bottom-center"`) should use `y: 1085..1105` so their base bleeds cleanly past the bottom edge without floating.
