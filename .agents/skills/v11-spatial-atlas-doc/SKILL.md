---
name: v11-spatial-atlas-doc
description: >-
  Direct, voice, and render 1-3 minute CineLoom V11 Spatial Atlas tech & AI
  documentaries (true 3D pinhole-perspective atlas, bright first-frame
  opener, 15-character jp_daily standees, 3D voxel stacks, spinning GPU props,
  elimination brackets, multi-act Doubao-Seed-Audio-1.5 voice cloning, and
  4-movement synced BGM). Use whenever creating a new long-form CineLoom V11
  documentary or replicating the flagship "AI 混战 1000 天" visual & audio look.
metadata:
  short-description: CineLoom V11 1-3 min Spatial Atlas documentary playbook & visual benchmark
---

# CineLoom V11 · Spatial Atlas Documentary Playbook

Use this skill to reproduce and iterate on the flagship **《AI 混战 1000 天》** (`presets/v11_ai_1000days_epic.json`) documentary look: bright Apple/Swiss studio light-grid aesthetic, true 3D pinhole-perspective camera roaming, upright `jp_daily/` AI-girl standees, extruded 3D data props, short conflict opener, seamless multi-act `Doubao-Seed-Audio-1.5` narration with `reference_audio` voice cloning, and 60fps `180°` shutter motion blur.

## 1. Visual Benchmark (Inspect First)

Before designing a new episode, open both approved benchmarks:
- **6-frame film benchmark** (3-beat bright opener + Claude standee + Qwen card + Kimi/Chinese squad): [references/visual_benchmark.jpg](references/visual_benchmark.jpg)
- **3:4 cover benchmark** (Claude academic vest × DeepSeek navy blazer): [references/cover_benchmark.png](references/cover_benchmark.png)

## 2. Non-Negotiable Visual & Pacing Rules

1. **New episodes open on the conflict in 2.5–4 seconds.**
   - Use a separate intro world. Use `prompt_showcase`, `full_bleed: true`, `style: "hook_slam"` or set `fast_hook: true` on a variant. Supply `hero_title`, `hero_subtitle`, `kicker`, two static portraits in `gallery`, then a concrete `question` at 1.8s. Use one short line with a stake. Skip greetings. Enter scene 2 with `zoom_match`.
   - Answer a specific open question every 20–30 seconds and set up the next one. In the final 5–8 seconds ask the audience to choose between two real alternatives in both narration and subtitles. Supply matching `pinned_comment` and four `platform_titles`.
   - Use scene `tone` values `hook`, `reveal`, `debate` and `--speaker tech_creator_female`. Use `bgm_id: "auto"` and `bgm_mood` set to tension_tech, upbeat_explain or epic_versus. Only put cleared local tracks in the matching folder under assets/bgm. Missing tracks fall back to atlas_tech.
   - Legacy three-beat modes remain available for earlier edits.
     - `kinetic_trilogy`: Floating white prompt bar typing + ripple → 12 Swiss model cards fanning in radial parallax → odometer (`0001 → 1000 DAYS`) + title lockup.
     - `versus_clash`: Dual-faction studio cards (`left_team` vs `right_team`) + `VS` medallion → side metric badges → title lockup.
     - `timeline_pulse`: Horizontal studio milestone rail (`milestones: [{year, title, color}]`) pulsing forward → alternating cards → title lockup.
     - `question_flip`: Floating question hero card (`question`) flipping 3D into clue cards (`clues: [{tag, title, color}]`) → title lockup.
2. **True-3D Pinhole Perspective Atlas (`composition.atlas_stage` + Studio Finish & Cinema Optics)**:
   - Share a single `world` name across Scenes 2–10 (`theme: "atlas_light"`, `finish: "studio"` on the first scene of the world, `show_grid: true`, `caption_style: "outline"`) so paper grain, beveled card edges, metallic highlights, PCB/heatsink details, and contact shadows stay consistent across the entire desk.
   - Built-in 3D educational props & cards (in addition to `model_card`, `card`, `voxel_stack`, `gpu_prop`, `memory_module`, `bracket_node`, `leaderboard`, `character_standee`):
     - `chart_card`: Dynamic 3D perspective trend/cost/speed curve card (`title`, `highlight_badge`, `unit`, `labels`, `series: [{name, color, values}]`, supports `read` action).
     - `radar_card`: Dynamic 3D perspective multi-axis capability radar card (`title`, `axes`, `series: [{name, color, values}]`, supports `read` action).
     - `layer_tower`: Explodable 3D isometric stacked architecture tower (`title`, `layers: [{label, sub, color}]`, supports `explode` action with two-pass zero-occlusion callout tags).
   - **Static Original-Art Portraits ONLY**: `character_standee` renders 100% uncut static high-res `jp_daily/` PNGs (`portrait_motion.js` cutout rotation and fake mouth are permanently disabled). Never use `atlas_stage.take` 2D comic heads for main documentaries.
   - Elevate camera choreography with cinema optics on `camera_stops`: `lens` (`1.10–1.28`), curved `arc` (`±180` to `±340`), mid-move `dolly` (`0.84–0.92`), and true 3D `orbit_node` pivot orbits (e.g., orbiting around `gpu_16g`, `vx_671b`, or `layer_tower` with `ease: "43/53"`).
   - **Declarative Spoken Sync (Preferred over Hardcoded `t:`)**:
     - Use `on_line`, `on_keyword`, `enter_on`, `enter_line`, `eliminated_on`, `flow_on`, `offset_sec`, and `camera_stops[].arrive_on` (now works directly with `scenes[].lines` VAD-aligned subtitles as well as `timed_captions`!).
   - Pair key spoken turning points with `actions` (see `docs/ATLAS_MOTION.md`):
     - `read`: lifts a `model_card`, `card`, `chart_card`, `radar_card`, `bracket_node`, or `leaderboard` upright to face the camera with creamy background bokeh blur (`ramp: 0.48–0.55`; never overlap two `read` actions).
     - `explode`: splits `voxel_stack`, `gpu_prop`, or `layer_tower` cleanly in 3D space.
     - `flow`: animated pulse duration (e.g. `1.15–1.35s`) on orthogonal/dashed/bracket `edges`.
     - Foreground `memory_module` (`present: true`): tuck cleanly at a lower corner during hero hardware orbits for layered shallow-DOF foreground parallax (always verify via snapshot that it never overlaps faces, labels, or subtitles).
   - Use `tilt_x_deg` in `22°–38°` for close/mid storytelling, `38°` for tournament elimination brackets & `layer_tower`, `44°–46°` for GPU orbits & finale panoramas. When orbiting a hardware prop next to a `character_standee`, include the standee in `focus_node` so the character's head never clips at the top edge.
3. **Subtitle & Headline Cleanliness**:
   - Always use `caption_style: "outline"` (minimal cinema white text with crisp dark stroke, zero black box) driven by `atlas_stage.timed_captions` with strict half-open intervals `[start, end)`.
   - Never leave overlapping or stale subtitles across cuts; any `full_bleed` backdrop must paint an opaque canvas fill first.
4. **Approved Cast & Cover Defaults (`assets/character_packs/jp_daily/`)**:
   - **Claude**: Use `claude_school_think.png` (round glasses, brown knitted vest, holding a book) for both video standee and 3:4 cover — NOT `claude_casual_coat.png`.
   - **Kimi**: Use `kimi_casual.png` (navy rainbow-prism hoodie + pleated skirt) for standee, card thumb, and gallery — NOT `kimi_school.png`.
   - **Cover (`cover.theme: "impact_atlas"`)**: Set a short impact_badge and two title lines totaling at most 16 characters. Inspect cover_mobile_240.png. Pair complementary academy/school outfits (e.g., `claude_school_think.png` × `deepseek_school_blazer.png`).
5. **Default Aspect Ratio, Dual Covers & Web Upload Copy**: Mark the short scenes with `mobile_cut: true` and supply `mobile_lines` preserving cue words and indices. Set per-stop `portrait_focus` to a smaller group when needed. Render **90–150 s with `--cut full --aspect 16:9` and 50–75 s with `--cut short --aspect 9:16`** at `60fps` + `--shutter-angle 180 --shutter-samples 4` (pipeline automatically outputs BOTH `cover_3x4.png` + `cover_16x9.png` dual covers and 4-platform publish copy; add `--web-copy` to also produce a `<45 MiB` `faststart` web upload MP4).

## 3. Built-In Multi-Act Voice Cloning, Pronunciation, Patching & 4-Movement BGM

For 1.5–3 minute documentaries (`"format": "long_form"`, `"bgm_id": "atlas_tech"`):

1. **Built-In Multi-Act Auto Voice Cloning (`src/audio/tts.py`)**: Assign `"act": 1..4` on scenes (or let `"format": "long_form"` auto-group scenes into ~185-char acts). `synthesize_continuous_voice` now automatically runs `synthesize_multi_act_voice`: synthesizes Act 1 first, extracts a 10s MP3 `reference_audio` from Act 1 for Acts 2..N, matches active RMS across all acts, and saves backups + `acts/manifest.json`.
2. **Built-In Pronunciation Map & Single-Line Patching**:
   - `DEFAULT_PRONUNCIATION_MAP` automatically corrects `Qwen → 千问`, `MoE → M o E`, `DeepSeek-R1`, `GPT-4o` in spoken TTS only (display subtitles stay untouched); customize per script via top-level `"pronunciation": {...}`.
   - To re-record a single mispronounced sentence without regenerating the whole film, use `cineloom.py --patch-audio <base.wav> --patch-start <s> --patch-end <e> --patch-text "..."` (or Web Studio `单幕局部补录` / `POST /api/patch-line`).
3. **Built-In 4-Movement Tech BGM (`src/audio/atlas_bgm.py`)**: Set `"bgm_id": "atlas_tech"` (or `--bgm-file atlas_tech --bgm-volume 0.24`) to synthesize a 112 BPM 4-movement documentary stereo track aligned to scene boundaries automatically (no one-off script needed).
4. **AI Script Bootstrap (`--generate-mode v11_atlas`)**: `cineloom.py --generate "<topic>" --opener-style versus_clash` and Web Studio AI modal now default to V11 Spatial Atlas schema.
5. **On-Demand Stage Bundling**: `stage_builder.py` bundles only the stage JS files actually used by the script (`detect_required_stage_files`).

## 4. Mandatory Verification Gate

1. **Static validation**: `validate_project(proj)` must return `ok=True, 0 errors, 0 warnings`.
2. **Pre-render visual check**: Capture fast CDP keyframes for frame zero, the 1.8s question and the cut to scene 2 plus changed character scenes and 3:4 cover (`_capture_shots_async` / `--snapshot`) and inspect with `read_file` BEFORE rendering the full 60fps MP4.
3. **Post-render MP4 check**: Because 2.5-min 60fps MP4s exceed 100 MB, extract a 6-frame contact sheet from the rendered MP4 via `imageio_ffmpeg` + `PIL` into conversation scratch and visually verify via `read_file`.
4. **Regression tests & clean Git**: Run `unittest tests/test_spatial_atlas.py tests/test_skill_and_validator.py` and `cineloom.py --audit-svg`. Never commit `.env`, `output/`, or scratch media.

## Supporting Reference

- Copy-pasteable JSON blocks, `reference_audio` voice-cloning snippet, and exact render CLI: read [references/production_recipe.md](references/production_recipe.md).
