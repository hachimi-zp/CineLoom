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

Use this skill to act as an end-to-end visual director and renderer on top of the local **CineLoom V6.0** engine. Never guess asset paths, never skip validation, and always visually inspect rendered snapshots before committing to a full MP4 render.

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
Inspect the generated images (especially Scene 1, climax Scene 5, the 9:16 vertical shots, and `cover_3x4.png`) using your image-reading tool. Check:
- Foreground silhouettes sit naturally grounded (no awkward floating gap above the bottom edge).
- Rim light (`rim_light`) is subtle (`blur <= 6`, `alpha <= 0.5`) rather than a thick glowing halo.
- Titles, flip clock, vertical calligraphy, and subtitles do not overlap key focal silhouettes.
- In 9:16 vertical mode, add/tune per-asset `vertical: {x, y, width, height}` if any silhouette clips awkwardly.

Re-run `--snapshot` after adjustments until every frame looks clean.

### 6. Final Parallel Render, Incremental Re-Render & Delivery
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
