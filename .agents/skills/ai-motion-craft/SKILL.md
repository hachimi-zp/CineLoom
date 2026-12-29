---
name: ai-motion-craft
description: >-
  Craft cinema-smooth, code-rendered 2.5D/3D motion graphics, explainers, and
  animated UI scenes with AE dual-number speed curves, 180-degree shutter motion
  blur, momentum-matched cuts, 70/20/10 shared-space whiteboard layouts, and
  millisecond micro-SFX. Use whenever authoring, upgrading, or visually critiquing
  code-driven animations (CineLoom, Canvas2D, HTML/CSS, Remotion, or SVG motion)
  to eliminate stiff LLM default easing, strobing, cluttered slides, and dry cuts.
metadata:
  short-description: Cinema-grade motion curves, 180° blur, spatial boards & micro-SFX
---

# AI Motion Craft

Apply this skill to turn stiff, slide-like code animations into fluid, cinema-grade motion graphics across CineLoom, Canvas2D, HTML/CSS, or Remotion.

## Core Craft Laws (Non-Negotiable)

1. **Reject Flat Default Curves**: Never leave energetic motion on `linear` or weak quadratic `easeInOut` (peak ~1.5–2.0x). Specify motion with **AE dual-number notation `X/Y`** (`cubic-bezier(X/100, 0, 1 - Y/100, 1)`).
2. **Sharp Curves + 180° Shutter Blur, Never Flattened Curves**: If a snappy curve strobes at 30/60fps, **never flatten the curve**—enable **180° shutter motion blur** (multi-subframe temporal accumulation) and target **60fps**. Keep stationary/hold frames on a 1-sample fast path.
3. **Momentum Match (`CUT @ PEAK`)**: For consecutive cuts with motion, accelerate out with `100/0`, cut at peak velocity, and catch momentum in the next shot with `0/100`. Never let speed drop to zero on both sides of a kinetic cut.
4. **Unified Parent (`Δt = 0.00s`)**: A card's border, header, body copy, shadow, badge, and inner chart must share one parent transform and one easing curve. Elements must never drift or assemble out of sync.
5. **70 / 20 / 10 Visual Restraint & Shared Space**: Prefer one tilted 3D shared-space whiteboard where a virtual camera roams between nodes over disconnected hard-cut slides. Keep ~70% light paper/grid canvas, ~20% dark structural ink (`>= 4.5:1`), and ~10% semantic accents (`>= 3:1`).
6. **Millisecond Micro-SFX**: Pair motion landmarks (card pops, camera whips, ticks, focus chimes) with subtle 48kHz micro-SFX aligned to the visual peak.

## Quick Curve Decision Table

| AE `X/Y` | Alias / CSS | Use For |
| :--- | :--- | :--- |
| `100/100` | `ae_snap` · `cubic-bezier(1, 0, 0, 1)` | High-tension camera snaps & punchy pushes (~94% move in middle half) |
| `80/80` | `cubic-bezier(0.8, 0, 0.2, 1)` | Default spatial whiteboard camera roam (`5.0x` midpoint velocity) |
| `100/33` | `ae_charge` · `cubic-bezier(1, 0, 0.67, 1)` | Charge-up then burst forward (dramatic reveal) |
| `33/100` | `ae_glide` · `cubic-bezier(0.33, 0, 0, 1)` | Brisk start with long, silky settle (text panels, camera land) |
| `0/100` | `ae_cue_out` · `cubic-bezier(0, 0, 0, 1)` | Billiard-ball entry: offscreen cards, menus, standee pop-ins |
| `100/0` | `ae_drop_in` · `cubic-bezier(1, 0, 1, 1)` | Gravity exit (exact mirror of `0/100`): pull-outs & pre-cut acceleration |

## Visual-First Execution Workflow

Follow this 4-step harness loop whenever creating or polishing an animated piece:

1. **Anchor Visually Before Coding**:
   - Inspect [references/visual_refs/ref_16x9_spatial_craft.jpg](references/visual_refs/ref_16x9_spatial_craft.jpg) (16:9 spatial board, 3D bars, standees, curve plots) or [references/visual_refs/ref_9x16_mobile_safe.jpg](references/visual_refs/ref_9x16_mobile_safe.jpg) (9:16 mobile safe zone) before writing layout or styling code.
   - Scan [references/anti_patterns.md](references/anti_patterns.md) so known visual/motion mistakes are not repeated.
2. **Design Curves, Motion & Sound Together**:
   - Choose explicit `X/Y` curves for every camera move, entrance (`0/100`), exit (`100/0`), and momentum transition.
   - Bind micro-SFX events to transitions, camera moves, and card entrances.
3. **Run Hard Verification & Visual Diff**:
   - Run automated static/bounds validation first (in CineLoom: `cineloom.py --script <path> --validate --json`).
   - Capture keyframes with motion HUD enabled (in CineLoom: `--snapshot --debug-motion --fps 60 --shutter-angle 180 --aspect both`).
   - Open the rendered frames side-by-side against the reference sheet and verify: breathing room matches 70/20/10, zero text clipping/overlap, mobile safe zone `x ∈ [8%, 92%], y ∈ [15.5%, 78%]` respected in 9:16, static frames report `1 samples`, moving frames report multi-sample `180°` blur.
4. **Close the Flywheel**:
   - Whenever the user critiques a frame and you fix it, append a concise 3-line entry (symptom, root cause, verified fix) to [references/anti_patterns.md](references/anti_patterns.md).

## Supporting References (Load Only When Needed)

- **Exact curve math, Newton-bisection solver invariants, 180° shutter accumulation & `CUT @ PEAK` transitions**: read [references/curves_and_physics.md](references/curves_and_physics.md).
- **70/20/10 palette tokens, WCAG contrast ratios, 3D whiteboard node grammar & 9:16 safe zones**: read [references/spatial_layout_70_20_10.md](references/spatial_layout_70_20_10.md).
- **8-type micro-SFX cue mapping, energy-peak alignment & executable verification checklist**: read [references/micro_sfx_and_harness.md](references/micro_sfx_and_harness.md).
- **Visual & motion failure log (read before authoring; append after fixing critiques)**: read [references/anti_patterns.md](references/anti_patterns.md).
