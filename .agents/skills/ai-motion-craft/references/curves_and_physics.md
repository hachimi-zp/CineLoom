# Curves, Shutter Motion Blur & Momentum Cuts

## 1. AE Dual-Number Notation (`X/Y`)

Map After Effects Speed Graph outgoing/incoming influence `(X, Y)` where `X, Y ∈ [0, 100]` to a standard CSS cubic-bezier:

```text
aeEase(X, Y) = cubic-bezier(X / 100, 0, 1 - Y / 100, 1)
```

### Analytical Properties & Solver Invariants
- For symmetric `aeEase(X, X)` with `p = X / 100 < 1`, exact midpoint velocity is:
  - `v(0.5) = 1 / (1 - p)` (e.g. `50/50 -> 2.0x`, `76/76 -> 4.17x`, `80/80 -> 5.0x`).
- For `100/100` (`cubic-bezier(1, 0, 0, 1)`), `x'(0.5) = 0` (vertical tangent at the midpoint):
  - `f(0.25) ≈ 0.030`, `f(0.5) = 0.500`, `f(0.75) ≈ 0.970` (~94% displacement in the middle half).
- For `0/100` (`cubic-bezier(0, 0, 0, 1)`) and `100/0` (`cubic-bezier(1, 0, 1, 1)`):
  - Exact time-reversal symmetry: `f_100_0(t) = 1 - f_0_100(1 - t)`.
  - Endpoint `x'(u) = 0` causes pure Newton-Raphson solvers to divide by zero or diverge.
- **Solver Requirement**: Always implement `cubicBezier(x1, y1, x2, y2)` with a **hybrid Newton-bisection solver** (`tolerance < 1e-5`, bisection fallback whenever `|x'(u)| < 1e-6` or the Newton step exits `[lo, hi]`).
- **Velocity Sampling**: Compute `sampleCurveVelocity(spec, t, dt = 1/60)` via clamped central finite difference `(f(min(1, t+dt)) - f(max(0, t-dt))) / (b - a)` so even `100/100`, `0/100`, and `100/0` always yield finite positive speeds (never `Infinity` or `NaN`).

## 2. 180° Shutter-Angle Motion Blur & 60fps

Single-instant sampling (`0°` shutter) makes crisp peak curves strobe. Fix strobing with temporal integration, never by weakening the curve:

```text
shutter_duration = (shutter_angle / 360) * (1 / fps)
```

- At `180°` and `60fps`, `shutter_duration ≈ 8.33 ms` (half a frame).
- Sample `N` evenly spaced subframes across `[t - shutter_duration/2, t + shutter_duration/2]` (default `N = 5`, range `3..8`) and average them into an accumulation canvas with normalized total weight `1.0` (mean frame brightness drift `< 2%`).
- **Adaptive Fast Path (Mandatory for Speed)**: Only accumulate `N` subframes when a transition, moving camera, animated curve, or entering/exiting asset is active in the current frame; fall back to `1` draw call on static/hold frames.
- **Physical Time Invariant**: Always evaluate animation state from physical seconds `t = frame_index / fps` so 24fps, 30fps, and 60fps move at identical real-world speed.
- **Cache Key Invariant**: Include `fps`, `shutter_angle`, and `shutter_samples` in any per-scene disk cache hash.

## 3. Momentum-Match `CUT @ PEAK` Transitions

Set momentum transitions on the **incoming** scene. Use a symmetric `0.22s` half-window (clamped to half the shorter adjacent scene for very short cuts):

| Transition | Outgoing (`100/0`) | Cut Point (`t = cut`) | Incoming (`0/100`) |
| :--- | :--- | :--- | :--- |
| `whip_pan_left` | Accelerates left out of frame | Shared moving seam | Enters from right at peak speed and settles |
| `whip_pan_right` | Accelerates right out of frame | Shared moving seam | Enters from left at peak speed and settles |
| `slide_match_up` | Pushes upward out of frame (ideal for 9:16) | Shared moving seam | Rises from bottom and brakes smoothly |
| `zoom_match` | Scales up `1.0x -> 1.38x` | Hard cut (subframes must NOT cross cut) | Scales `0.78x -> 1.0x` catching zoom inertia |

- Omitting `shutter_angle` in CineLoom automatically enables `180°` during momentum cuts; setting `shutter_angle: 0` disables all blur explicitly.
