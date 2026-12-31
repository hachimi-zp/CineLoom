# CineLoom Video Production Recipe

## 1. 标准剧本顶层配置模板

```json
{
  "title": "主标题（冲突明确、不拖沓）",
  "brand_en": "CINELOOM",
  "brand_zh": "影织 · AI 科普",
  "ep_meta": "一句金句副题（不写免责声明）",
  "geo_tag": "AI FRONTIER · 2026.12",
  "format": "long_form",
  "bgm_id": "auto",
  "bgm_mood": "tension_tech",
  "micro_sfx": true,
  "micro_sfx_mode": "transitions_only",
  "bpm": 112,
  "default_transition": "none",
  "subtitle_style": "cinema",
  "shutter_angle": 180,
  "shutter_samples": 4,
  "hud": { "minimal": true },
  "post_fx": { "grain": 0.0, "vignette": false },
  "pronunciation": {
    "GPT-6.3": "G P T 六点三",
    "GPT": "G P T",
    "Claude 5.6": "Claude 五点六",
    "Gemini 4": "Gemini 四",
    "DeepSeek V4.1 Flash": "DeepSeek V 四点一 Flash",
    "Qwen4": "千问四",
    "AI": "A I",
    "MoE": "M O E",
    "Token": "token"
  },
  "cover": {
    "theme": "impact_atlas",
    "title": "第一行短冲突\n第二行强反问？",
    "impact_badge": "2027 前夜",
    "cast": [
      { "title": "CLAUDE", "src": "character_packs/jp_daily/claude_school_think.png" },
      { "title": "DEEPSEEK", "src": "character_packs/jp_daily/deepseek_school_blazer.png" }
    ]
  },
  "pinned_comment": "自然、克制的开放式提问（不写“评论区扣 A/B”）",
  "platform_titles": {
    "bilibili": "B站冲突+增量标题",
    "douyin": "抖音短平快钩子标题",
    "xiaohongshu": "小红书≤20字标题",
    "channels": "视频号6-16字无逗号短标题"
  }
}
```

## 2. 常用高质量静态立绘路径（`assets/character_packs/jp_daily/`）

| 角色 | 推荐立绘 |
| :--- | :--- |
| Claude | `character_packs/jp_daily/claude_school_think.png` |
| DeepSeek | `character_packs/jp_daily/deepseek_school_blazer.png` |
| GPT | `character_packs/jp_daily/gpt_casual_knit.png` |
| Gemini | `character_packs/jp_daily/gemini_casual_wave.png` |
| Qwen | `character_packs/jp_daily/qwen_school.png` |
| Kimi | `character_packs/jp_daily/kimi_casual.png` |

## 3. 3 秒瞬爆开场模板（第 1 幕独立 `world`）

```json
{
  "scene_id": "hybrid",
  "chapter": "开场主题",
  "act": 1,
  "transition": "none",
  "mobile_cut": true,
  "tone": "hook",
  "lines": ["一句直接抛出冲突或悬念的短句？"],
  "composition": {
    "atlas_stage": {
      "world": "intro_world",
      "theme": "atlas_light",
      "finish": "studio",
      "show_grid": true,
      "caption_style": "outline",
      "nodes": [
        {
          "id": "opener_vs",
          "kind": "prompt_showcase",
          "style": "hook_slam",
          "full_bleed": true,
          "hero_title": "核心反差上半句",
          "hero_subtitle": "核心悬念下半句？",
          "question": "1.8 秒弹出追问",
          "kicker": "短角标",
          "gallery": [
            "character_packs/jp_daily/claude_school_think.png",
            "character_packs/jp_daily/deepseek_school_blazer.png"
          ],
          "left_team": { "name": "左阵营" },
          "right_team": { "name": "右阵营" },
          "total_dur": 3.5
        }
      ],
      "camera_stops": [{ "cam_x": 0, "cam_y": 0, "zoom": 1.0, "tilt_x_deg": 0 }]
    }
  }
}
```

## 4. 一键校验、快拍与双画幅渲染命令

保留 `transitions_only`，它会同时为幕内运镜和跨幕转场配风声。无人声版也不要加 `--no-micro-sfx`。换配乐时如需重新混音，保留与当前画面同一时间线的 `micro_sfx.wav`，只混入一次。

```bash
P=presets/v11_opensource_catchup_growth.json
BGM=assets/bgm/tension_tech/user_selected_bgm.mp3
REF=output/voice_auditions/A_susu_ref_clean.wav

# 1. 静态校验与节奏体检
.venv/bin/python cineloom.py --script "$P" --growth-check
.venv/bin/python cineloom.py --script "$P" --cut full --validate
.venv/bin/python cineloom.py --script "$P" --cut short --validate

# 2. 双画幅快拍 + 240px 手机小图封面目检
.venv/bin/python cineloom.py --script "$P" --cut short --snapshot --aspect 9:16 --out-name _snap_short
.venv/bin/python cineloom.py --script "$P" --cut full  --snapshot --aspect 16:9 --out-name _snap_full

# 3. 正式渲染（温润 Seed-Audio-1.5 + 真实 BGM + 运镜与转场音效 + <45MB 网页版）
.venv/bin/python cineloom.py --script "$P" --cut short --aspect 9:16 --out-name ep_short \
  --fps 60 --tts seed_audio --speaker susu_female --voice-ref "$REF" \
  --bgm-file "$BGM" --bgm-volume 0.22 --workers 3 --shutter-angle 180 --shutter-samples 4 --web-copy

.venv/bin/python cineloom.py --script "$P" --cut full --aspect 16:9 --out-name ep_full \
  --fps 60 --tts seed_audio --speaker susu_female --voice-ref "$REF" \
  --bgm-file "$BGM" --bgm-volume 0.22 --workers 3 --shutter-angle 180 --shutter-samples 4 --web-copy

# 4. 回归测试与 SVG 体检
.venv/bin/python -m unittest discover -s tests
.venv/bin/python cineloom.py --audit-svg
```
