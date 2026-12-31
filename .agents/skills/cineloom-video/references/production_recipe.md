# CineLoom Video Production Recipe

## 1. 默认首选：原生 `9:16` 竖屏 · 纯 BGM 短平快模板（25–50s · 无 AI TTS）

```json
{
  "title": "主标题（冲突明确、不拖沓）",
  "brand_en": "CINELOOM",
  "brand_zh": "影织 · AI 科普",
  "ep_meta": "一句金句副题（不写免责声明）",
  "geo_tag": "AI FRONTIER · 2026.12",
  "format": "long_form",
  "audio_mode": "beat_sync",
  "bgm_id": "auto",
  "bgm_mood": "tension_tech",
  "bpm": 112,
  "micro_sfx": true,
  "micro_sfx_mode": "transitions_only",
  "sfx_dynamics": true,
  "default_transition": "none",
  "shutter_angle": 180,
  "shutter_samples": 4,
  "hud": { "minimal": true },
  "post_fx": { "grain": 0.0, "vignette": false },
  "cover": {
    "theme": "impact_atlas",
    "title": "第一行短冲突\n第二行强反问？",
    "impact_badge": "AI 实测",
    "cast": [
      { "title": "CLAUDE", "src": "character_packs/jp_daily/claude_school_think.png" },
      { "title": "GPT", "src": "character_packs/jp_daily/gpt_school_smile.png" }
    ]
  },
  "pinned_comment": "自然、克制的开放式提问（不写“评论区扣 A/B”）",
  "platform_titles": {
    "bilibili": "B站冲突+增量标题",
    "douyin": "抖音短平快钩子标题（≤30字）",
    "xiaohongshu": "小红书≤20字标题",
    "channels": "视频号6-16字无逗号短标题"
  }
}
```

> **原生 `9:16` 纯 BGM 编排要点**：
> - 严控全片 **`25–45s`（硬上限 ≤ 55s）**，每期只打透 1 个反转或 1 组对比；
> - 桌面节点按**纵向纵深排列（上下推镜）**，单拍用 `portrait_focus` 聚焦 1 张主卡铺满 82%–90% 屏宽，避免左右并排挤爆 1080px 宽度；
> - 画面叙事靠 3D 卡片大字（每行 ≤12 字）+ V15 `steps`（逐行高亮/换字/雷达轴点亮）+ `comparison`（单变量对照）+ P3-A `perform` 角色短动作与 4–6 字短气泡，不堆底部长字幕；
> - 读题或让观众思考的区间在 `atlas_stage.sfx_silence_windows` 留白；
> - 如需真人录制或离线原声干声（如 `episodes/gaokao/voice.flac`），改用 `"audio_mode": "dialogue"` 并传 `--audio`；仅当用户明确要求 TTS 时才传 `--tts seed_audio`。

## 2. 常用高质量静态立绘路径（`assets/character_packs/jp_daily/`）

| 角色 | 推荐立绘 |
| :--- | :--- |
| Claude | `character_packs/jp_daily/claude_school_think.png`（另有 `claude_casual_coat.png`、`claude_casual_sweat.png`） |
| GPT | `character_packs/jp_daily/gpt_school_smile.png`（另有 `gpt_casual_knit.png`、`gpt_casual_shock.png`） |
| DeepSeek | `character_packs/jp_daily/deepseek_school_blazer.png` |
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
  "beats": 8,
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

## 4. 一键校验、快拍、草稿与 `9:16` 竖屏渲染命令

保留 `transitions_only` 与 `sfx_dynamics: true`，它会同时为幕内运镜和跨幕转场配重心对齐的风声。**纯 BGM / 无人声版绝不要加 `--no-micro-sfx`**。换配乐重混时保留与当前画面同一时间线的 `micro_sfx.wav`，只混入一次。

```bash
P=presets/<your_episode>.json
BGM=assets/bgm/tension_tech/user_selected_bgm.mp3

# 0. 可选：先测本地 BGM 的 BPM 与鼓点
.venv/bin/python cineloom.py --detect-beats "$BGM" --json

# 1. 静态校验与时间轴预检（确认全片 25-50s、0 errors）
.venv/bin/python cineloom.py --script "$P" --growth-check
.venv/bin/python cineloom.py --script "$P" --validate

# 2. 9:16 竖屏快拍 + 240px 手机小图封面目检
.venv/bin/python cineloom.py --script "$P" --snapshot --aspect 9:16 --out-name _snap_9x16

# 3. 540p 节奏草稿快速审片（静音先看前 3 秒！）
.venv/bin/python cineloom.py --script "$P" --profile draft --aspect 9:16 \
  --bgm-file "$BGM" --bgm-volume 0.50 --workers 3 --out-name ep_draft

# 4. 正式 9:16 1080p60 母片（默认纯 BGM + 重心对齐运镜风声 + <45MB 网页版）
.venv/bin/python cineloom.py --script "$P" --aspect 9:16 --out-name ep_9x16 \
  --fps 60 --bgm-file "$BGM" --bgm-volume 0.50 --workers 3 \
  --shutter-angle 180 --shutter-samples 4 --web-copy

# 5. 可选：仅当用户明确要求横屏、实录干声或 TTS 时再叠加对应参数
#    - B站横屏另出：改为 --aspect 16:9
#    - 离线干声：加 --audio output/voice.wav --bgm-volume 0.36
#    - 温润 TTS：加 --tts seed_audio --speaker susu_female --voice-ref output/voice_auditions/A_susu_ref_clean.wav --bgm-volume 0.22

# 6. 回归测试与 SVG 体检
.venv/bin/python -m unittest discover -s tests
.venv/bin/python cineloom.py --audit-svg
```
