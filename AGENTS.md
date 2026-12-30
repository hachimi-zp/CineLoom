# AGENTS.md — CineLoom (影织) Engineering & Handoff Guide

This guide orients coding agents (Codex, Claude Code, Antigravity, etc.) working on **CineLoom**.

> **🎯 默认视频风格铁律（最高优先级 · 所有 AI 必须遵守）**
>
> 1. **唯一主风格基准**：所有正片与后续视觉开发默认以已发布的 **V11 极简 3D 空间图谱科普纪录片风格**（代表作：《AI 混战 1000 天》`presets/v11_ai_1000days_epic.json`、《一条提示词的环球旅行》`presets/v11_prompt_journey.json`）为准，执行 **[.agents/skills/v11-spatial-atlas-doc/SKILL.md](.agents/skills/v11-spatial-atlas-doc/SKILL.md)**：亮白 Apple/瑞士摄影棚网格桌面（`composition.atlas_stage` + `theme: "atlas_light"` + `finish: "studio"`）、真 3D 针孔透视空中漫游/弧线推拉/环绕拆解、抬卡读卡+景深虚化、极简描边字幕（`caption_style: "outline"`）、16:9 60fps 与音色克隆一致配音。
> 2. **角色立绘绝对静止原画**：AI 娘定位为空间桌面上的 **纯净静态高清 2.5D 立牌**（优先用 `claude_school_think.png`、`kimi_casual.png` 等已定稿立绘）。**严禁对角色立绘做 2D 切块皮影旋转、贴皮矢量假嘴、纵向橡皮拉伸、高频摆手/点头或持续呼吸晃动**。
> 3. **禁止跑偏到 2D 漫画大头对话风**：未经用户明确要求，**不得**将正片做成 2D 平面漫画分格/大头贴脸/粗黑气泡框风格；V14 `atlas_stage.take` 仅作为历史保留的可选副模式，**暂停继续向 2D 漫画表演方向扩展（不启动 V14 P3/P4）**，新引擎升级优先服务于 **3D 空间图谱科普纪录片** 的质感、3D 道具表现力与自动化编排。
>
> **🆕 2026-12-30 最新升级速览（已合入 `main` · 请直接复用，勿重复造轮子）**
> - **配音与纠音**（`src/audio/tts.py`, `src/config.py`）：长片 `Seed-Audio-1.5` 已内置多幕自动拆分 + 第 1 幕 `reference_audio` 全程音色克隆 + 主动 RMS 对齐；内置品牌纠音字典（`Qwen→千问`、`MoE→M o E` 等，支持剧本 `pronunciation` 覆盖）；新增单句/单幕局部补录（`--patch-audio` / `POST /api/patch-line`）。
> - **声明式口播精准踩点**（`src/engine/spatial_atlas.py`）：节点/连线/动作/镜头全面支持 `on_line`、`on_keyword`、`enter_on`、`enter_line`、`eliminated_on`、`flow_on`、`offset_sec` 与 `arrive_on`（直接兼容 `scenes[].lines` VAD 字幕，无需手工硬算绝对秒数）。
> - **V11 3D 资产与配乐扩容**（`web/stage/spatial_atlas.js`, `src/audio/atlas_bgm.py`）：新增 3 套亮白三拍开场变体（`versus_clash` / `timeline_pulse` / `question_flip`）、3 种原生 3D 科普道具（`chart_card` 趋势曲线卡、`radar_card` 五维雷达卡、`layer_tower` 可 `explode` 分层架构塔）、以及内置 112 BPM 四乐章科技 BGM（`bgm_id: "atlas_tech"` / `--bgm-file atlas_tech`）。
> - **AI 生剧本 & 发布闭环**（`generator.py`, `cover_builder.py`, `exporter.py`, `stage_builder.py`）：`--generate` 与 Web 导演台默认走 `mode="v11_atlas"`；每次渲染自动同时吐出 **3:4 + 16:9 双封面**，支持 `--web-copy` 压制 `<45 MiB` 上传版与四平台文案包；`stage_builder.py` 已改为按剧本用到的舞台**按需内联 JS**；全仓库 **230 项单测全绿**（详见 `docs/HANDOFF.md` 与 `docs/FEATURES.md`）。

> **⚡ Active Handoff (READ FIRST)**: 开始任何任务前，先阅读 **[docs/HANDOFF.md](docs/HANDOFF.md)**（当前进度与交接边界）与 **[docs/FEATURES.md](docs/FEATURES.md)**（代码真相源功能清单），历史参考见 [docs/SESSION_HANDOVER.md](docs/SESSION_HANDOVER.md)。
>
> **✅ V10 Motion-Craft, Spatial Board & Micro-SFX (Complete)**: P0/P1/P2 from **[docs/CODEX_ROADMAP_V10.md](docs/CODEX_ROADMAP_V10.md)** are implemented and verified. See **[docs/MOTION_V10.md](docs/MOTION_V10.md)** and **[docs/SPATIAL_BOARD.md](docs/SPATIAL_BOARD.md)** for concise usage guides.
>
> **🚀 V11 Spatial Atlas Long-Form Documentary Playbook**: For 1–3 minute true-3D perspective documentaries modeled on the flagship `presets/v11_ai_1000days_epic.json` (bright 3-beat `kinetic_trilogy` opener, 15-cast `jp_daily/` standees, 3D voxel stacks, spinning GPU prop, elimination brackets, and voice-cloned `Doubao-Seed-Audio-1.5` narration), read **[.agents/skills/v11-spatial-atlas-doc/SKILL.md](.agents/skills/v11-spatial-atlas-doc/SKILL.md)** and its visual benchmarks first.

---

## 1. Project Summary

**CineLoom** is a deterministic, local, browser-rendered 2.5D motion-graphics & anime-OP video engine.
A single JSON storyboard (`presets/*.json`) drives:
- **16:9 (1920×1080)** and **9:16 (1080×1920)** multi-worker headless Chrome CDP video rendering via FFmpeg;
- **3:4 (1080×1440)** vertical poster cover rendering;
- **Audio**: continuous narration (Seed-Audio / Doubao / Edge-TTS / custom audio + 3-tier alignment) **or** `audio_mode: "beat_sync"` BPM-locked music videos (`src/audio/beat_sync.py`);
- **Characters & Assets**:
  - Built-in procedural vector actors (`web/stage/actor_engine.js`);
  - **V7.1 HD Layered Auto-Rig + Turnaround Sheet Splitter + Automatic Head-Ratio Body-Type Scaling** (`src/engine/vtracer_rig.py`);
  - **V8.0 Editorial Silkscreen Assets & Beat-Sync Cinema Primitives** (`assets/editorial/`, `web/stage/cinema_fx.js`, `web/stage/story_primitives.js`).

---

## 2. Environment & Verification Commands

Use the local virtual environment (`.venv`) — Python 3.10+ (tested on Python 3.14 on macOS):

```bash
# Run full unit test suite (currently 165 tests)
.venv/bin/python -m unittest discover -s tests -v

# Audit all built-in SVGs for safety, viewBox, and rig structure
.venv/bin/python cineloom.py --audit-svg

# Validate a preset JSON statically (schema, assets, durations, keywords, V10 motion/contrast checks)
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --validate --json

# Fast keyframe snapshot preview with V10 motion velocity HUD overlay
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --snapshot --debug-motion --fps 60 --shutter-angle 180 --aspect both --out-name _snap_check

# Render a full 1080p 60fps MP4 with 180° adaptive shutter blur & micro-SFX
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --aspect 16:9 --fps 60 --shutter-angle 180 --bgm-file none

# Detect BPM & beat timestamps of any local MP3/WAV BGM
.venv/bin/python cineloom.py --detect-beats /path/to/track.mp3 --json

# Rig a local turnaround sheet (3-view PNG) into a Multi-Pose HD pack
.venv/bin/python cineloom.py --rig-sheet /path/to/3view.png --pack-char mychar --rig-mode hd

# Start local Web Director Studio (Flask on http://127.0.0.1:5188)
./start_studio.sh
```

**Always run** `.venv/bin/python -m unittest discover -s tests -v` and `.venv/bin/python cineloom.py --audit-svg` after code changes.

---

## 3. Repository Architecture

```text
CineLoom/
├── cineloom.py                       # Unified CLI entrypoint
├── app.py                            # Local Flask Web Director Studio (port 5188)
├── src/
│   ├── config.py                     # Paths (EDITORIAL_DIR, CHARACTER_PACKS_DIR, ...), presets, APP_VERSION
│   ├── audio/
│   │   ├── beat_sync.py              # V8.0: NumPy spectral-flux BPM/beat detector + 124 BPM OP BGM synthesizer
│   │   ├── micro_sfx.py              # V10.0: 8-type 48kHz UI/motion micro-SFX synthesizer + auto event track + peak alignment
│   │   ├── soundscape.py             # Mood-driven orchestral/Foley soundscape synthesizer
│   │   ├── tts.py                    # Seed-Audio / Doubao / Edge-TTS / custom audio router
│   │   └── aligner.py                # 3-tier forced alignment (native bounds -> Whisper -> NumPy VAD)
│   ├── engine/
│   │   ├── timeline.py               # TimedScene/TimedSubtitle, keyword cues, V8.0 BPM `beats` scene builder
│   │   ├── spatial_board.py          # V10.0: Multi-scene shared-world absolute-time camera track compiler
│   │   ├── stage_builder.py          # Self-contained HTML assembler; base64-inlines assets, packs & rigs
│   │   ├── pipeline.py               # End-to-end orchestration (voice/beat_sync -> BGM -> micro_sfx -> cover -> MP4 -> pack)
│   │   ├── validator.py              # Static storyboard/asset/keyword/V10 motion & 70/20/10 contrast validator
│   │   ├── vtracer_rig.py            # V7.1: HD layered matting/defringe, VTracer flat/cel, 3-view sheet splitter,
│   │   │                             #       Multi-Pose pack protocol, automatic head-proportion body-type scaling
│   │   ├── svg_rig.py / svg_audit.py # Layered SVG `<g data-pivot>` extractor & security/quality auditor
│   │   ├── character_svg.py          # Low-level numpy matting, palette quantization, connected components
│   │   ├── image_cutout.py           # General photo-to-silhouette/cutout converter
│   │   ├── cover_builder.py          # 3:4 vertical poster HTML renderer
│   │   ├── exporter.py               # .srt & multi-platform publish copy generator
│   │   ├── batch.py                  # Series Kit & batch queue runner
│   │   └── generator.py              # LLM director prompt builder & script generator
│   └── renderer/
│       ├── video.py                  # Multi-worker headless Chrome CDP + FFmpeg pipe renderer (loads via file://)
│       ├── snapshot.py               # Fast CDP keyframe capture (loads via file://)
│       ├── scene_cache.py            # Per-scene content-hash chunk cache (`--only-scenes`)
│       └── browser.py                # Cross-platform Chrome/Edge/Chromium discovery
├── web/stage/
│   │   ├── core.js                   # Canvas2D viewport, V10 AE cubic-bezier solver & velocityGraph, RNG, film grain
│   │   ├── spatial_board.js          # V10.0: 3D tilted shared-space 70/20/10 whiteboard + 2.5D AI-girl standees
│   │   ├── hybrid_engine.js          # Main 2.5D parallax composer, rig wave animation, proportional actor scaling
│   │   ├── cinema_fx.js              # sunburst_rays, volumetric_beams, diagonal_split, formula_write,
│   │                                 # V8.0 editorial_quote (typewriter serif + soft scrim), flash_card
│   │   ├── story_primitives.js       # fractal_tree (hero + climb_zoom), quill_manuscript (real quill_src tracking),
│   │                                 # wave_zeros (true superscript), portrait_parade (custom src + beat pop)
│   │   ├── actor_engine.js           # Pure-vector procedural fallback actors
│   │   ├── infographic_engine.js     # big_stat, callout, scroll_card, stroke_paths, crowd_sim, compare
│   │   ├── runtime.js                # Timeline playback, V10 180° shutter sampling, momentum cuts, --debug-motion HUD
│   │   └── stage.css                 # 16:9 / 9:16 layout, subtitles, HUD
├── assets/
│   ├── editorial/                    # V8.0 non-AI-girl editorial silkscreen assets (riemann_window, hilbert_podium,
│   │                                 # quill_pen, scholars/{euclid,euler,gauss,riemann,hilbert,hardy,turing,bombe})
│   ├── silhouettes/                  # 32 general vector silhouettes (18 layered rigs)
│   ├── characters/                   # Built-in minimalist vector character SVGs
│   ├── character_packs/              # Local Multi-Pose packs (keep third-party fan art gitignored/out of git!)
│   └── sfx/                          # Royalty-free Foley WAVs (rain, wind, thunder, clock_click, impact_boom)
├── presets/                          # Built-in JSON storyboards (all validated in CI tests)
└── tests/                            # Unittest suite (`test_v71_vtracer_rig.py`, `test_v80_beat_sync_editorial.py`, ...)
```

---

## 4. Key V7.1 & V8.0 Technical Contracts

### A. V7.1 HD Layered Character Rig & Proportional Scaling (`src/engine/vtracer_rig.py`)
- Default mode is `mode="hd"` (1440px RGBA layers embedded as WebP inside `<svg data-rig-engine="hd_layered">` with 16px inward occlusion bleed-padding on `hair_back` so 14-band wind wave never tears). Use `mode="flat"` for crisp 3–5 color eyeless vector prints.
- `_measure_character_stature(fg, rgba)` excludes ahoge/horns/ears to find true crown-to-feet `body_span_ratio`, and `_detect_head_proportion` measures smooth warm-neutral facial skin (`R - B >= 3`, `R >= G - 2`, `grad < 16` — rejects cool white dresses/hair) to compute `head_scale`, `body_type` (`adult` / `teen` / `chibi`), and `proportion_scale`.
- `rig_turnaround_sheet_to_pack` propagates `front`'s `stature_scale` to `side` and `back` in `pack.json` so multi-view turns keep identical character height.
- Stage renderers (`hybrid_engine.js`, `cinema_fx.js`) default to `actor.scale_mode = "proportional"` (adult builds naturally taller with matched face widths; set `scale_mode: "uniform"` to force equal pixel height).

### B. V8.0 Beat-Sync & Editorial Primitives
- Set `"audio_mode": "beat_sync"`, `"bpm": 124.0`, optional `"drop_beat": 32`, and per-scene `"beats": N`.
  - If `--bgm-file` is omitted or `"beat_sync"`, `pipeline.py` synthesizes a matching 124 BPM track via `synth_pv_electronic_bgm`.
  - If `--bgm-file /path/to/music.mp3` is given without `"bpm"`, `pipeline.py` auto-detects BPM via `detect_audio_beats`.
- New `composition` blocks supported in `hybrid_engine.js` / `cinema_fx.js` / `story_primitives.js`:
  - `background_image`: `{ src, scale, offset_x, offset_y, darken }` (full-bleed 16:9 artwork with Ken Burns parallax).
  - `quill_manuscript.quill_src`: path to transparent quill asset (e.g. `"editorial/quill_pen.png"`) + `quill_nib_x`, `quill_nib_y` so the real quill physically tracks each ink character.
  - `editorial_quote`: `{ epigraph, lines, attribution, y, scrim_h, font_size, typewriter, align }` (refined serif + soft bottom gradient scrim, no thick cartoon stroke).
  - `flash_card`: `{ hero, sub, bottom_highlight }` or `{ minimal_line }` (beat-cut year / dramatic pause cards).
  - `portrait_parade`: supports `bottom_bar: "flush"` and per-item `src` (e.g. `"editorial/scholars/euclid.png"`), `band_color`, `side`, `height`, falling back to `CineActorEngine` when `src` is absent.
- **Important CDP Transport Invariant** (`src/renderer/video.py` & `snapshot.py`):
  - Always write `stage.html` into the worker's temp profile dir and launch Chrome directly with `stage_file.as_uri()` (NEVER send multi-MB HTML strings via CDP `Page.setDocumentContent`, which hits macOS `Errno 55 No buffer space available` under 4 parallel workers).

### C. V10.0 Motion Craft, Spatial Whiteboard, Micro-SFX & Harness Contracts
- **AE Dual-Number Speed Curves (`web/stage/core.js`)**: `aeEase(X, Y)` maps `X/Y` (`0..100`) to `cubic-bezier(X/100, 0, 1 - Y/100, 1)` via hybrid Newton-bisection solver (`< 1e-5` error, safe on degenerate `0/100` & `100/0` endpoints).
  - Named aliases: `ae_snap` (`100/100`), `ae_charge` (`100/33`), `ae_glide` (`33/100`), `ae_cue_out` (`0/100`), `ae_drop_in` (`100/0`). Also accepts arbitrary `"X/Y"` strings, CSS `"cubic-bezier(...)"`, and legacy names.
  - `sampleCurveVelocity(spec, t, dt)` and `velocityGraph(ctx, spec, phase, w, h, dt)` are shared between `--debug-motion` snapshots and the Web Studio side panel.
- **180° Adaptive Shutter Motion Blur & 60fps (`runtime.js`, `video.py`, `scene_cache.py`)**:
  - CLI flags: `--fps {24,30,60}`, `--shutter-angle <0..360>`, `--shutter-samples <3..8>` (default `5`), `--debug-motion` (with `--snapshot`). All three parameters are hashed into `scene_cache.py`.
  - Adaptive fast path: static/hold frames execute 1 draw call; moving cameras/assets/transitions accumulate `N` subframes across `[t - shutterDur/2, t + shutterDur/2]`. Omitted `shutter_angle` auto-enables `180°` exclusively on momentum cuts; explicit `0` disables all blur.
- **Momentum-Match `CUT @ PEAK` Transitions (`runtime.js`, `src/config.py`)**:
  - `whip_pan_left`, `whip_pan_right`, `zoom_match` (`1.38x -> 0.78x`, subframe sampling clamped to avoid crossing hard cut), `slide_match_up` (declared on the **incoming** scene).
- **3D Perspective Shared-Space Whiteboard (`web/stage/spatial_board.js`, `src/engine/spatial_board.py`)**:
  - Consecutive scenes sharing `composition.spatial_board.world` compile into one seekable absolute-time camera track (random-access & multi-worker safe, zero crossfade/hard cut).
  - Node kinds: `card`, `timeline_node`, `bar_3d`, `curve_plot`, `character_standee` (renders `jp_daily/` portraits as 2.5D acrylic standees). Unified Parent (`Δt = 0.00s`) keeps every card element locked together.
  - Themes: `paper_studio` & `slate_lab` following **70 / 20 / 10** contrast rules (`validator.py` enforces `ink >= 4.5:1`, `accent/warn >= 3:1` against `paper`). Cover template: `spatial_poster`.
- **Millisecond Micro-SFX (`src/audio/micro_sfx.py`)**:
  - 8 built-in 48kHz stereo procedural SFX: `whoosh_fast`, `whoosh_soft`, `card_pop`, `ui_tick`, `shutter_snap`, `chime_hit`, `sub_drop`, `riser_short`, plus peak-aligned local `assets/sfx/*.wav|mp3`.
  - Auto-extracts transition, camera glide, and board entrance cues + explicit `sfx_events` (`t`/`at`/`on_keyword`). Mixed into FFmpeg (`micro_sfx.wav`), toggleable via `--no-micro-sfx` or `"micro_sfx": false`, and auditionable in Web Studio via `GET /api/micro-sfx/<kind>`.
- **Web Director Studio V10 (`app.py`, `web/index.html`)**:
  - Right-hand "动效与声音" panel controls per-target AE curves (with live Canvas `v(t)` preview), `180°` blur, `24/30/60 fps`, micro-SFX toggle & audition, and `spatial_board` node jumping.

---

## 5. Strict Guardrails for Agents

1. **Character artwork**: Keep drafts, third-party reference sheets and rendered videos out of Git. Only commit explicitly approved character illustrations with attribution, source links and per-file usage terms alongside the files. See [the approved gallery](assets/character_packs/faceless/zipzippipe/README.md). Keep the default ignore rule for local character packs.
2. **Zero Hardcoded Local Paths**: Never commit absolute paths (`/Users/...`) into `presets/`, `src/`, or `tests/`. Use repo-relative asset IDs (`editorial/...`, `silhouettes/...`, `characters/...`).
3. **Preserve All Built-in Preset Validation**: `tests/test_skill_and_validator.py` validates every JSON in `presets/`. Any new or edited preset MUST pass `validate_project` with zero errors.
4. **Visual Self-Check Before Final Render**: When modifying Canvas2D rendering (`web/stage/*.js`), run `--snapshot` and visually inspect the generated frames before committing.

---

## 6. Suggested Next Steps

1. **Complete `jp_daily/` Portrait Pack Sync**: Follow the checklist at the top of [docs/SESSION_HANDOVER.md](docs/SESSION_HANDOVER.md) to finish adding the remaining 16 approved portraits from home.
2. **Tier-2 Episode Production (`A2/B2/C2/D2`)**: Produce the next 4 flagship episodes in `docs/SESSION_HANDOVER.md`, leveraging V10 `spatial_board` + `180°` 60fps motion blur + `micro_sfx` where visual explanation shines.
3. **Exact Onset-List Scene Locking & Audio-Reactive Pulse**: Extend `timeline.py` / `window.__CINELOOM_CONFIG.beats` so variable-tempo MP3 tracks can lock cuts directly to detected `beat_times` and drive subtle kick-synced visual pulses.

---

## 项目记忆与交接规则

本仓库采用“代码为唯一真相源 + 文档分层”机制，所有 AI 编程助手必须遵守：

1. **开工必读**：开始任务前，先阅读 `docs/HANDOFF.md`（当前进度）和 `docs/FEATURES.md`（全量功能清单）。若文档与代码不一致，以代码为准并主动提示差异。
2. **禁止堆叠历史交接文件**：不要新建带日期的 handoff 文件；交接信息统一覆盖更新 `docs/HANDOFF.md`。
3. **盘点功能必须扫代码**：当要求整理“所有功能”时，不得仅依赖对话记忆或历史文档，必须扫描入口、路由/命令/组件注册文件并附带源码路径。
4. **收工必更新**：每次完成功能开发、变更或重构，结束前同步执行：
   - 原地更新 `docs/FEATURES.md` 中受影响的功能条目、状态与路径（无变更则写明无变更）；
   - 覆盖更新 `docs/HANDOFF.md`（已完成、修改文件、未完成/阻塞点、下一步具体动作）。

