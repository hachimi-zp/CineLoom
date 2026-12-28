# AGENTS.md — CineLoom (影织) Engineering & Handoff Guide

This guide orients coding agents (Codex, Claude Code, Antigravity, etc.) working on **CineLoom** (`V9.5`).

> **⚡ Cross-Machine Active Handoff (READ FIRST)**: Before starting new episodes or refactors on another machine, read **[docs/SESSION_HANDOVER.md](docs/SESSION_HANDOVER.md)** for the latest completed episodes, creator style iron-rules, BGM library table, approved `jp_daily/` portraits, and prioritized `A1/B1/C1/D1` & `A2/B2/C2/D2` production queue.
>
> **🚀 V10 Motion-Craft & Spatial-Board Roadmap (Codex Spec)**: See **[docs/CODEX_ROADMAP_V10.md](docs/CODEX_ROADMAP_V10.md)** for the user-approved P0/P1/P2 engineering spec (AE dual-number cubic-bezier curves, 180° shutter motion blur + 60fps, momentum-match `CUT @ PEAK` transitions, `spatial_board` 3D shared-space whiteboard + AI-girl standees, `micro_sfx.py` UI/motion SFX synthesizer, and Harness guardrails).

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
# Run full unit test suite (currently 44 tests, ~7-10s)
.venv/bin/python -m unittest discover -s tests -v

# Audit all built-in SVGs for safety, viewBox, and rig structure
.venv/bin/python cineloom.py --audit-svg

# Validate a preset JSON statically (schema, assets, durations, keywords)
.venv/bin/python cineloom.py --script presets/last_pearl_v80_beat_sync.json --validate --json

# Fast keyframe snapshot preview (writes JPEGs without rendering full MP4)
.venv/bin/python cineloom.py --script presets/last_pearl_v80_beat_sync.json --snapshot --aspect 16:9 --out-name _snap_check

# Render a full 1080p MP4 (parallel headless Chrome + FFmpeg)
.venv/bin/python cineloom.py --script presets/last_pearl_v80_beat_sync.json --aspect 16:9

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
│   │   ├── soundscape.py             # Mood-driven orchestral/Foley soundscape synthesizer
│   │   ├── tts.py                    # Seed-Audio / Doubao / Edge-TTS / custom audio router
│   │   └── aligner.py                # 3-tier forced alignment (native bounds -> Whisper -> NumPy VAD)
│   ├── engine/
│   │   ├── timeline.py               # TimedScene/TimedSubtitle, keyword cues, V8.0 BPM `beats` scene builder
│   │   ├── stage_builder.py          # Self-contained HTML assembler; base64-inlines assets, packs & rigs
│   │   ├── pipeline.py               # End-to-end orchestration (voice/beat_sync -> BGM -> cover -> MP4 -> pack)
│   │   ├── validator.py              # Static storyboard/asset/keyword validator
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
│   ├── core.js                       # Canvas2D viewport, easing, RNG, film grain, clouds/hills/birds
│   ├── hybrid_engine.js              # Main 2.5D parallax composer, rig wave animation, proportional actor scaling
│   ├── cinema_fx.js                  # sunburst_rays, volumetric_beams, diagonal_split, formula_write,
│   │                                 # V8.0 editorial_quote (typewriter serif + soft scrim), flash_card
│   ├── story_primitives.js           # fractal_tree (hero + climb_zoom), quill_manuscript (real quill_src tracking),
│   │                                 # wave_zeros (true superscript), portrait_parade (custom src + beat pop)
│   ├── actor_engine.js               # Pure-vector procedural fallback actors
│   ├── infographic_engine.js         # big_stat, callout, scroll_card, stroke_paths, crowd_sim, compare
│   ├── runtime.js                    # Timeline playback, transitions (`diagonal_slash`, `light_leak`, ...), HUD
│   └── stage.css                     # 16:9 / 9:16 layout, subtitles, HUD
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

---

## 5. Strict Guardrails for Agents

1. **Character artwork**: Keep drafts, third-party reference sheets and rendered videos out of Git. Only commit explicitly approved character illustrations with attribution, source links and per-file usage terms alongside the files. See [the approved gallery](assets/character_packs/zipzippipe/README.md). Keep the default ignore rule for local character packs.
2. **Zero Hardcoded Local Paths**: Never commit absolute paths (`/Users/...`) into `presets/`, `src/`, or `tests/`. Use repo-relative asset IDs (`editorial/...`, `silhouettes/...`, `characters/...`).
3. **Preserve All Built-in Preset Validation**: `tests/test_skill_and_validator.py` validates every JSON in `presets/`. Any new or edited preset MUST pass `validate_project` with zero errors.
4. **Visual Self-Check Before Final Render**: When modifying Canvas2D rendering (`web/stage/*.js`), run `--snapshot` and visually inspect the generated frames before committing.

---

## 6. Suggested Next Steps for Codex

1. **Web Studio V8.0 UI Integration (`app.py` + `web/index.html`)**: Expose `audio_mode: "beat_sync"`, external BGM upload + `/api/detect_beats` BPM readout, and `assets/editorial/` asset picker in the local Web Director Studio.
2. **Exact Onset-List Scene Locking**: Extend `timeline.py` so scenes can lock directly to `beat_info["beat_times"]` from real variable-tempo MP3 tracks (not only fixed `60 / bpm`), preventing long-song tempo drift.
3. **9:16 Vertical Polishing for V8.0 Primitives**: Fine-tune `editorial_quote`, `flash_card`, and `portrait_parade` custom `src` heights for `1080×1920` vertical mobile safe zones and add a vertical snapshot test.
4. **Audio-Reactive Visual Pulse**: Pass beat timestamps into `window.__CINELOOM_CONFIG.beats` so `sunburst_rays`, `fractal_tree` pearls, and `portrait_parade` transitions pulse subtly on every kick drum automatically.
