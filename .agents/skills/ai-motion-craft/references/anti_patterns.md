# Visual & Motion Anti-Patterns (Living Lessons Log)

Read this log before designing a new animation. Whenever the user spots a visual or motion defect and you fix it, append a new 3-line entry at the bottom so the mistake never repeats.

---

### AP-01 · Flattening Curves to Fix Strobing
- **Symptom**: High-speed card or camera moves look choppy at 30fps, so the agent switches `100/100` to `ease_in_out` or `linear`.
- **Cause**: Flattening the curve destroys kinetic tension and reverts the piece to sluggish slide-deck motion.
- **Fix**: Keep `100/100`, `80/80`, or `0/100` and enable `60fps` + `180°` adaptive shutter motion blur (`--fps 60 --shutter-angle 180`).

### AP-02 · Naive Newton-Raphson NaN on `0/100`, `100/0`, or `100/100`
- **Symptom**: Extreme AE curves produce `NaN`, `Infinity`, or teleporting frames near `t = 0`, `t = 0.5`, or `t = 1`.
- **Cause**: `x'(u) = 0` at degenerate handles (`cubic-bezier(0,0,0,1)`, `(1,0,1,1)`, `(1,0,0,1)`).
- **Fix**: Always use hybrid Newton-bisection root-finding and clamped finite-difference velocity sampling; mirror `100/0` as `cubic-bezier(1, 0, 1, 1)` (never `(1, 0, 1, 0)`).

### AP-03 · Subframe Sampling Crossing a `zoom_match` Hard Cut
- **Symptom**: The first frame of an incoming `zoom_match` scene ghosts/blends the outgoing scene's card.
- **Cause**: Temporal shutter window `[t - d/2, t + d/2]` straddles the cut timestamp `t_cut`.
- **Fix**: Clamp shutter subframes on `zoom_match` to stay strictly on the active side of the hard cut.

### AP-04 · Detached Card Elements (`Δt != 0`)
- **Symptom**: A card's border lands first while its title, shadow, or bullets slide in separately and look "loose" or cheap.
- **Cause**: Applying staggered per-child delays or mismatched easings inside one visual unit.
- **Fix**: Bind border, shadow, header, body, and inner widgets to one Unified Parent transform (`Δt = 0.00s`, `0/100` entry).

### AP-05 · Over-Dense Slides & Broken 70/20/10 Hierarchy
- **Symptom**: Screen looks noisy and fatiguing, with multiple bright colors competing for attention.
- **Cause**: Filling >50% of the canvas with heavy boxes/gradients or failing contrast (`ink < 4.5:1`, `accent < 3:1`).
- **Fix**: Keep ~70% calm light grid canvas, ~20% dark structural ink, ~10% single semantic accent, and verify contrast via `validate_project`.

### AP-06 · 9:16 Content Clipped by Platform UI Chrome
- **Symptom**: Top headlines, bottom captions, or right-side edges are covered by Douyin / Xiaohongshu / Bilibili overlays.
- **Cause**: Scaling 16:9 layouts naively into 9:16 without safe-zone clamping.
- **Fix**: Enforce `x ∈ [8%, 92%]` and `y ∈ [15.5%, 78%]` (`y <= 70%` with subtitles) and verify with `--snapshot --aspect 9:16`.

<!-- Append new lessons below using this 3-line template:
### AP-XX · Short Title
- **Symptom**: What looked wrong in the rendered frame/video.
- **Cause**: Underlying math, timing, or layout root cause.
- **Fix**: Concrete parameter, rule, or check that resolved it.
-->
