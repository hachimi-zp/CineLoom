---
name: v11-spatial-atlas-doc
description: >-
  Direct, voice, and render 1-3 minute CineLoom V11 Spatial Atlas tech & AI
  documentaries (true 3D pinhole-perspective atlas, bright 3-beat kinetic
  opener, 15-character jp_daily standees, 3D voxel stacks, spinning GPU props,
  elimination brackets, multi-act Doubao-Seed-Audio-1.5 voice cloning, and
  4-movement synced BGM). Use whenever creating a new long-form CineLoom V11
  documentary or replicating the flagship "AI 混战 1000 天" visual & audio look.
metadata:
  short-description: CineLoom V11 1-3 min Spatial Atlas documentary playbook & visual benchmark
---

# CineLoom V11 · Spatial Atlas Documentary Playbook

Use this skill to reproduce and iterate on the flagship **《AI 混战 1000 天》** (`presets/v11_ai_1000days_epic.json`) documentary look: bright Apple/Swiss studio light-grid aesthetic, true 3D pinhole-perspective camera roaming, upright `jp_daily/` AI-girl standees, extruded 3D data props, 3-beat kinetic opener, seamless multi-act `Doubao-Seed-Audio-1.5` narration with `reference_audio` voice cloning, and 60fps `180°` shutter motion blur.

## 1. Visual Benchmark (Inspect First)

Before designing a new episode, open both approved benchmarks:
- **6-frame film benchmark** (3-beat bright opener + Claude standee + Qwen card + Kimi/Chinese squad): [references/visual_benchmark.jpg](references/visual_benchmark.jpg)
- **3:4 cover benchmark** (Claude academic vest × DeepSeek navy blazer): [references/cover_benchmark.png](references/cover_benchmark.png)

## 2. Non-Negotiable Visual & Pacing Rules

1. **Bright 3-Beat `kinetic_trilogy` Opener (Never Static > 5s, Never Dark Box)**:
   - Never open a bright-studio documentary with an out-of-place dark terminal box or a single model's character portrait, and never leave an opening frame static for 10+ seconds.
   - Use `kind: "prompt_showcase"`, `full_bleed: true`, `style: "kinetic_trilogy"` with 3 visual beats synced to the opening 3 sentences:
     - **Beat 1 (`0 → beat1_end`, ~5s)**: Clean bright studio grid + floating white ChatGPT-style prompt bar typing the hook + emerald click ripple.
     - **Beat 2 (`beat1_end → beat2_end`, ~3.5s)**: Shockwave bursts into 12 crisp white Swiss model cards fanning out in radial parallax with emerald vector connectors.
     - **Beat 3 (`beat2_end → total_dur`, ~4s)**: Optically centered tabular odometer racing `0001 → 1000 DAYS` + emerald divider wipe + bold Chinese title lockup zooming smoothly (`zoom_match`) into Scene 2.
2. **True-3D Pinhole Perspective Atlas (`composition.atlas_stage` + Studio Finish & Cinema Optics)**:
   - Share a single `world` name across Scenes 2–10 (`theme: "atlas_light"`, `finish: "studio"` on the first scene of the world, `show_grid: true`, `caption_style: "outline"`) so paper grain, beveled card edges, metallic highlights, PCB/heatsink details, and contact shadows stay consistent across the entire desk.
   - Elevate camera choreography with cinema optics on `camera_stops`: `lens` (`1.10–1.28`), curved `arc` (`±180` to `±340`), mid-move `dolly` (`0.84–0.92`), and true 3D `orbit_node` pivot orbits (e.g., orbiting around `gpu_16g` or `vx_671b` with `ease: "43/53"`).
   - Pair key spoken turning points with `actions` (see `docs/ATLAS_MOTION.md`):
     - `read`: lifts a `model_card`, `card`, `bracket_node`, or `leaderboard` upright to face the camera with creamy background bokeh blur, then settles back (`ramp: 0.48–0.55`; never overlap two `read` actions).
     - `explode`: splits `voxel_stack` cubes row/col/layer in mid-air or disassembles `gpu_prop` along depth into green PCB + aluminum heatsink + spinning dual-fan shroud.
     - `flow`: animated pulse duration (e.g. `1.15–1.35s`) on orthogonal/dashed/bracket `edges`.
     - Foreground `memory_module` (`present: true`): tuck cleanly at a lower corner during hero hardware orbits for layered shallow-DOF foreground parallax (always verify via snapshot that it never overlaps faces, labels, or subtitles).
   - Use `tilt_x_deg` in `22°–38°` for close/mid storytelling, `38°` for tournament elimination brackets, `44°–46°` for GPU orbits & finale panoramas. When orbiting a hardware prop next to a `character_standee`, include the standee in `focus_node` so the character's head never clips at the top edge.
3. **Subtitle & Headline Cleanliness**:
   - Always use `caption_style: "outline"` (minimal cinema white text with crisp dark stroke, zero black box) driven by `atlas_stage.timed_captions` with strict half-open intervals `[start, end)`.
   - Never leave overlapping or stale subtitles across cuts; any `full_bleed` backdrop must paint an opaque canvas fill first.
4. **Approved Cast & Cover Defaults (`assets/character_packs/jp_daily/`)**:
   - **Claude**: Use `claude_school_think.png` (round glasses, brown knitted vest, holding a book) for both video standee and 3:4 cover — NOT `claude_casual_coat.png`.
   - **Kimi**: Use `kimi_casual.png` (navy rainbow-prism hoodie + pleated skirt) for standee, card thumb, and gallery — NOT `kimi_school.png`.
   - **Cover (`cover.theme: "spatial_poster"`)**: Pair complementary academy/school outfits (e.g., `claude_school_think.png` × `deepseek_school_blazer.png`).
5. **Default Aspect Ratio**: Render **16:9 horizontal ONLY (`--aspect 16:9`)** at `60fps` + `--shutter-angle 180 --shutter-samples 4`, unless the user explicitly asks for 9:16 vertical.

## 3. Multi-Act Voice, Pronunciation & BGM Pipeline

For 1.5–3 minute documentaries (`"format": "long_form"`, `"audio_mode": "dialogue"`):

1. **Split into 3–4 Acts (30–50s each)** and synthesize **`act1` first** with Volcengine Ark **`Doubao-Seed-Audio-1.5`** (`susu_female`).
2. **Backup Originals Before Any Edit**: Always archive `act1..actN` (`*_v1_backup.mp3`) immediately after a good take.
3. **Mandatory All-Act Voice-Cloning Consistency Rule (Critical!)**: `Doubao-Seed-Audio-1.5` samples slight voice variations on every independent call. NEVER generate `act2..actN` independently without a voice reference — ALWAYS pass a 10-second base64 `data:audio/mp3;base64,...` clip of `act1.wav` as `role: "reference_audio"` when generating `act2`, `act3`, ..., `actN` (and on any partial re-synthesis), then listen to every inter-act seam (`±6s` around each boundary) to verify 100% seamless timbre across the entire film.
4. **Chinese TTS Pronunciation Dictionary**:
   - Write **`千问`** instead of `Qwen` in spoken narration text (and match subtitle text to `千问家族...` for clean reading).
   - Spell out large Chinese numerals cleanly (`六千七百亿`, `三百七十亿`, `十六 G`) instead of raw digits so prosody stays natural.
5. **Exact Alignment, Spoken `t:` Lock & 4-Movement BGM**:
   - Normalize per-act RMS to match `act1`, align each act with `align_lines_to_audio(..., align_mode="vad")` (target >90% pause hits), stitch acts with `0.42s` breathing gaps + `1.65s` tail into `narration.wav`, and write exact per-scene `duration_sec` & `timed_captions` into the preset.
   - Lock EVERY `camera_stop`, node entrance, red-`×` `eliminated_t`, and `read`/`explode` action to **exact spoken seconds (`t:`)** computed from `timed_captions` (never rough `at:` percentages), and give each spotlighted model in a rapid roll-call its own dedicated camera stop rather than diagonally framing distant cards.
   - Compose a 112 BPM 4-movement documentary BGM (`bgm_volume: 0.24`) whose musical intensity shifts on the exact act boundary timestamps (`act1` airy bells → `act2` pulse bass/pluck → `act3` energetic 4-on-the-floor clash → `act4` warm panoramic reprise).

## 4. Mandatory Verification Gate

1. **Static validation**: `validate_project(proj)` must return `ok=True, 0 errors, 0 warnings`.
2. **Pre-render visual check**: Capture fast CDP keyframes for the 3 opener beats (`2.8s, 4.1s, 6.8s, 10.6s`) plus changed character scenes and 3:4 cover (`_capture_shots_async` / `--snapshot`) and inspect with `read_file` BEFORE rendering the full 60fps MP4.
3. **Post-render MP4 check**: Because 2.5-min 60fps MP4s exceed 100 MB, extract a 6-frame contact sheet from the rendered MP4 via `imageio_ffmpeg` + `PIL` into conversation scratch and visually verify via `read_file`.
4. **Regression tests & clean Git**: Run `unittest tests/test_spatial_atlas.py tests/test_skill_and_validator.py` and `cineloom.py --audit-svg`. Never commit `.env`, `output/`, or scratch media.

## Supporting Reference

- Copy-pasteable JSON blocks, `reference_audio` voice-cloning snippet, and exact render CLI: read [references/production_recipe.md](references/production_recipe.md).
