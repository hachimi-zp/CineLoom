# 70/20/10 Spatial Whiteboard Layout & Visual Anchors

## 1. Visual Anchor Sheets (Read Before Designing)

Inspect these self-rendered golden reference frames before writing a new spatial board or UI explainer:
- **16:9 Widescreen Benchmark**: [visual_refs/ref_16x9_spatial_craft.jpg](visual_refs/ref_16x9_spatial_craft.jpg) — timeline overview, 3D bar block comparison, 2.5D AI-girl acrylic standees, live `s(t)+v(t)` curve plot, and `--debug-motion` HUD.
- **9:16 Vertical Safe-Zone Benchmark**: [visual_refs/ref_9x16_mobile_safe.jpg](visual_refs/ref_9x16_mobile_safe.jpg) — mobile-safe framing without cropping or subtitle collision.
- **3:4 Poster Cover Benchmark**: [visual_refs/ref_cover_3x4.jpg](visual_refs/ref_cover_3x4.jpg) — clean title hierarchy + character standee framing.

## 2. The 70 / 20 / 10 Palette & Contrast Rules

| Share | Role | `paper_studio` (Default Warm) | `slate_lab` (Cool Tech) | Min Contrast vs `paper` |
| :--- | :--- | :--- | :--- | :--- |
| ~70% | Background paper & subtle grid | `#F6F5F1` / grid `#E6E4DC` | `#EDF2F7` / grid `#D7E0EB` | — |
| ~20% | Structural ink, borders, body copy | `#181A1F` | `#182436` | **`>= 4.5:1`** (WCAG AA) |
| ~10% | Semantic accent & alert highlight | `#1F8A70` / warn `#D94E3B` | `#3567B4` / warn `#BB4956` | **`>= 3.0:1`** |

- Reserve saturated accent colors for focal numbers, active pills, velocity peaks, and primary connecting arrows. Never flood entire cards with neon backgrounds.
- Keep card shadows soft, grounded, and low-opacity; avoid heavy black drop shadows or muddy glow halos.

## 3. Shared World Coordinates & Camera Continuity

- Place all nodes (`wx, wy, w, h`) on one continuous tilted perspective plane (`world: "default"` across consecutive scenes in CineLoom).
- Navigate by camera stops (`focus_node` or `cam_x, cam_y, zoom, tilt_x_deg, yaw_deg`) with `80/80` or `100/100` easing instead of hard-cutting isolated slides.
- Use `isolate: true` when focusing a single dense node so peripheral cards softly recede rather than competing for attention; list all nodes in `focus_node: [...]` when zooming out for an overview.

## 4. Unified Parent Law (`Δt = 0.00s`)

Every card or diagram node must apply **one shared local transform** to its container, border, header pill, text lines, shadow, and inner chart with the exact same start time and `0/100` entry curve. Never animate a box with one timing and its text with a delayed fade-in that drifts behind the frame.

## 5. Standard Node Vocabulary

- `card`: rounded crisp-bordered white card + tag pill + concise bullet list (optional `motion_ease` demo slider).
- `timeline_node`: chapter spine nodes connected by animated dashed/solid edges for macro overview shots.
- `bar_3d`: isometric/extruded 3D bar blocks with lit top/side faces for quantitative comparisons (`1x / 2x / 5x`).
- `curve_plot`: synchronized `s(t)` displacement + `v(t)` velocity peak graph with live moving dot.
- `character_standee`: transparent cel-shaded character portrait (`assets/character_packs/jp_daily/`) rendered as a 2.5D acrylic desktop standee with pedestal shadow and subtle breathing motion.

## 6. Safe Zones & Typography Discipline

- **9:16 Mobile Safe Zone (Hard Rule)**: Keep all primary cards, standee faces, and text inside `x ∈ [8%, 92%]` and `y ∈ [15.5%, 78%]` (stay `y <= 70%` when bottom subtitles are active) to clear Douyin / Xiaohongshu / Bilibili / Channels UI chrome.
- **16:9 Widescreen**: Keep generous margins (`>= 6%` horizontal, `>= 10%` vertical); leave the top-right corner clear when capturing `--debug-motion` HUD frames.
- **Copy Restraint**: Write crisp, high-density factual copy. Never include marketing clichés (`建议收藏`, `80%的人`, `打工人`, `颠覆认知`), forced cutesy filler, audience-begging outros, or engine branding (`CINELOOM` / `影织`) inside episode frames.
