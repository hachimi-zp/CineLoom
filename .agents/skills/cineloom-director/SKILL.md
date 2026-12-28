---
name: cineloom-director
description: >-
  Direct and render cinematic 2.5D layered silhouette short films (16:9 horizontal,
  9:16 vertical, and 3:4 movie cover) using the local CineLoom engine. Use when the
  user asks to create a historical/literary/quote/biography short video, write a
  CineLoom script, craft custom silhouette SVG assets, visually inspect scene
  snapshots, or render MP4 films from a topic or existing JSON script.
---

# CineLoom Director Skill

Use this skill to act as an end-to-end visual director and renderer on top of the local **CineLoom V10.0** engine (2.5D silhouette films, anime-OP beat-sync reels, and 3D shared-space whiteboard explainers). Never guess asset paths, never skip validation, and always visually inspect rendered snapshots before committing to a full MP4 render.

## Environment Resolution

Locate the repository root containing `cineloom.py`. Prefer the project virtualenv interpreter:
- macOS / Linux: `.venv/bin/python` (fallback `python3`)
- Windows: `.venv\Scripts\python.exe` (fallback `python`)

Represent it as `$PY` below.

## End-to-End Director Workflow

### 1. Inventory Available Assets
Before writing a script, inspect all built-in silhouettes, Foley SFX, skies, cameras, and cue actions:
```bash
$PY cineloom.py --list-assets --json
```

### 2. Research Facts & Author the V5 Script
Read [references/dsl_cheatsheet.md](./references/dsl_cheatsheet.md) when you need exact field names. Save the new script to `presets/<topic_slug>.json`.

Follow these editorial rules strictly:
- **Pacing**: Keep total narration between **170 and 205 Chinese characters** (~45–55s, strictly under 60s), split across **6 scenes**.
- **Structure**:
  1. Scene 1 (Hook): Second-person emotional hook + `params.sky_hook` (3 lines in sky).
  2. Scenes 2–4 (Escalation): Verifiable historical years and concrete turning points; bind `milestones`, `sequence_extinguish`, and visual `cues` using `on_keyword` or `on_line` instead of guessing percentages.
  3. Scene 5 (Climax): Deliver the signature quote with `"is_quote_climax": true` (auto hall reverb + serif quote typography) and vertical gold calligraphy `params.calligraphy`.
  4. Scene 6 (Outro): Creator-led closing line via `params.outro` (`eye`, `title`, `en`, `cta`). Never write clickbait tropes ("打工人", "80%的人", "建议收藏") or audience-begging endings ("下期你想听什么").
- **Highlights**: Wrap 1–2 focal phrases per line in `【...】` for orange-gold subtitle emphasis.

### 3. Craft Missing Silhouette SVGs (or Convert Photos)
Reuse built-in silhouettes when appropriate (32 built-in cross-genre assets). If the topic requires a distinctive character, landmark, or prop not in `--list-assets`:
- Author 1–3 clean monochrome silhouette SVGs under `assets/silhouettes/<name>.svg` (optionally wrap dynamic sub-parts like `<g id="cloak">`, `<g id="flame">`, `<g id="wheel">`, `<g id="flag">` for automatic Layered SVG Rig animation), OR convert a user-supplied image via `$PY cineloom.py --silhouettize <photo> --out-asset <name> --json`.
- Read [references/svg_guide.md](./references/svg_guide.md) before authoring custom SVGs, and verify with `$PY cineloom.py --audit-svg --json`.

### 4. Static Validation (Mandatory Gate)
Run the static validator (which also audits referenced SVGs) and fix every error (and any duration > 60s or unmatched `on_keyword` warning):
```bash
$PY cineloom.py --script presets/<topic_slug>.json --validate --json
```
Do not proceed until `"ok": true` and `"missing_assets": []`.

### 5. Fast Visual Self-Check (Mandatory Before Full Render)
Render single keyframes for every scene plus the 3:4 cover in seconds (no TTS or MP4 overhead):
```bash
$PY cineloom.py --script presets/<topic_slug>.json --snapshot --aspect both --out-name _check_<topic_slug> --json
```
For V10 motion-craft or `spatial_board` scripts, add `--debug-motion --fps 60 --shutter-angle 180` to overlay the live `v(t)` velocity graph, active curve spec, shutter angle, and adaptive sample count (`1` on static frames vs `5` during motion):
```bash
$PY cineloom.py --script presets/<topic_slug>.json --snapshot --debug-motion --fps 60 --shutter-angle 180 --aspect both --out-name _check_<topic_slug> --json
```
Inspect the generated images (especially Scene 1, climax Scene 5, the 9:16 vertical shots, and `cover_3x4.png`) using your image-reading tool. Check:
- Foreground silhouettes sit naturally grounded (no awkward floating gap above the bottom edge).
- Rim light (`rim_light`) is subtle (`blur <= 6`, `alpha <= 0.5`) rather than a thick glowing halo.
- Titles, flip clock, vertical calligraphy, and subtitles do not overlap key focal silhouettes.
- In 9:16 vertical mode, add/tune per-asset `vertical: {x, y, width, height}` if any silhouette clips awkwardly, and keep key content inside the mobile safe zone (`x ∈ [8%, 92%]`, `y ∈ [15.5%, 78%]`).

Re-run `--snapshot` after adjustments until every frame looks clean.

### 6. V10 Motion Craft, Spatial Whiteboard & Micro-SFX Iron Rules

Apply these standards whenever authoring high-craft motion graphics, explainers, or `spatial_board` episodes (see `docs/MOTION_V10.md` and `docs/SPATIAL_BOARD.md`):

#### A. AE Dual-Number Speed Curves (`X/Y` → `cubic-bezier(X/100, 0, 1 - Y/100, 1)`)
Do not settle for flat default `ease_in_out` on energetic motion. Choose curves by physical intent:

| Spec / Alias | Bezier Form | Physical Feel & When to Use |
| :--- | :--- | :--- |
| `"100/100"` / `ae_snap` | `cubic-bezier(1, 0, 0, 1)` | Crisp snap push/pull, high-energy transitions (94% displacement in middle half) |
| `"80/80"` | `cubic-bezier(0.8, 0, 0.2, 1)` | Default `spatial_board` camera roam (`5.0x` midpoint velocity, snappy yet readable) |
| `"100/33"` / `ae_charge` | `cubic-bezier(1, 0, 0.67, 1)` | Charge up then burst forward (impact reveal / buildup) |
| `"33/100"` / `ae_glide` | `cubic-bezier(0.33, 0, 0, 1)` | Quick departure with long silky landing (text panels / camera settle) |
| `"0/100"` / `ae_cue_out` | `cubic-bezier(0, 0, 0, 1)` | Billiard-ball ease-out: offscreen cards, menus, standee pop-in |
| `"100/0"` / `ae_drop_in` | `cubic-bezier(1, 0, 1, 1)` | Gravity ease-in (mirror of `0/100`): pull-out exits & peak-cut acceleration |

#### B. 180° Shutter Motion Blur & 60fps Rule
- **Never flatten a sharp curve to hide strobing** — keep sharp curves and render with `--fps 60 --shutter-angle 180` (default `--shutter-samples 5`).
- Static/hold frames automatically take the 1-sample fast path (zero extra cost). Only moving camera/asset/transition windows accumulate subframes.
- Omitting `shutter_angle` automatically enables `180°` during momentum transitions; setting `shutter_angle: 0` disables all blur (validator will warn on `100/100`, `spatial_board`, or momentum cuts).

#### C. Momentum-Match `CUT @ PEAK` Transitions
Set `transition` on the **incoming** scene (`whip_pan_left`, `whip_pan_right`, `zoom_match`, `slide_match_up`). Outgoing footage accelerates with `100/0` into the cut and incoming footage catches the momentum with `0/100` (subframe sampling never crosses the `zoom_match` hard cut).

#### D. 70 / 20 / 10 Spatial Whiteboard & Unified Parent (`Δt = 0.00s`)
- Share a single `composition.spatial_board.world` across consecutive scenes so the perspective camera roams smoothly between nodes with zero hard cuts.
- Respect the **70 / 20 / 10** palette discipline (`paper_studio` warm grid or `slate_lab` cool grid): validator enforces contrast `ink >= 4.5:1` and `accent/warn >= 3:1` against `paper`.
- Supported node kinds: `card`, `timeline_node`, `bar_3d`, `curve_plot`, and `character_standee` (transparent `jp_daily/` portraits rendered as 2.5D acrylic standees). All card parts share one parent transform (`Δt = 0.00s`). Pair with `cover.theme = "spatial_poster"`.

#### E. Millisecond Micro-SFX Pairing (`src/audio/micro_sfx.py`)
Auto-triggers on whip pans, zoom/slash cuts, camera glides, and board node entrances (disable via `--no-micro-sfx` or `"micro_sfx": false`). Explicit `sfx_events` (top-level or per-scene) support `t`, `at`, or `on_keyword`:

| Built-in `type` | Duration | Typical Visual Event |
| :--- | :--- | :--- |
| `whoosh_fast` | `0.24s` | `whip_pan_left/right`, `100/100` fast camera whips |
| `whoosh_soft` | `0.42s` | Smooth `spatial_board` camera glide / dolly |
| `card_pop` | `0.11s` | `0/100` card or standee pop-in |
| `ui_tick` | `0.045s` | Bullet reveal, number tick, typewriter step |
| `shutter_snap` | `0.08s` | `zoom_match` / `diagonal_slash` crisp cut |
| `chime_hit` | `0.35s` | Key takeaway / highlighted conclusion |
| `sub_drop` | `0.55s` | Major title / contrast reveal |
| `riser_short` | `0.65s` | Short anticipation swell before peak cut |

Local WAV/MP3 filenames under `assets/sfx/` can also be passed as `type` and are automatically energy-peak aligned.

### 7. Final Parallel Render, Incremental Re-Render & Delivery
Once snapshots pass visual inspection, run the production render (automatically enables incremental scene cache, voice sidechain ducking, `-14 LUFS` loudness normalization, and exports `.srt` + multi-platform publish copy):
```bash
$PY cineloom.py --script presets/<topic_slug>.json --aspect both --out-name <topic_slug> --json
```
- When tweaking only 1–2 scenes after a render, pass `--only-scenes 3,4` to re-render just those scenes and reuse cached MP4 chunks for all unchanged scenes (4–6x faster).
- For multi-episode series batch rendering with unified branding/watermark/numbering, use `--batch <script1> <script2> --series-kit <kit.json>`.
- Omit `--tts` (defaults to `auto`: uses Seed-Audio-1.5 / Doubao when keys exist in `.env`, or gracefully falls back to zero-key Edge-TTS).
- If the user provides their own voice recording, pass `--audio <path> --align auto`.
- If the user only asks for a preview or cover, use `--cover-only` or stop after `--snapshot`.

Report the exact paths of the generated `16:9` MP4, `9:16` MP4, `3:4` cover, `.srt` subtitles, and `publish_copy.md`, and mention that the user can launch `./start_studio.sh` (or `启动工作台.bat`) to preview synced audio or drag-and-drop refine any silhouette in the Web Director Studio.
