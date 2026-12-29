# Micro-SFX Pairing & Executable Verification Harness

## 1. Built-in 48kHz Micro-SFX Palette

Always give kinetic events tactile, restrained audio punctuation (loudness-normalized cleanly underneath voice and above subtle BGM, zero clipping):

| `type` | Duration | Visual Event Pairing | Typical Gain |
| :--- | :--- | :--- | :--- |
| `whoosh_fast` | `0.24s` | `whip_pan_left/right`, `100/100` rapid camera moves | `0.65–0.85` |
| `whoosh_soft` | `0.42s` | `80/80` or `33/100` spatial board camera glides | `0.45–0.65` |
| `card_pop` | `0.11s` | `0/100` card, callout, or standee pop-in | `0.55–0.75` |
| `ui_tick` | `0.045s` | Bullet reveal, step counter, chart tick, typewriter beat | `0.35–0.55` |
| `shutter_snap` | `0.08s` | `zoom_match` / `diagonal_slash` crisp cut | `0.60–0.80` |
| `chime_hit` | `0.35s` | Highlighted conclusion, key milestone, focus lock | `0.50–0.70` |
| `sub_drop` | `0.55s` | Major section title or dramatic contrast reveal | `0.60–0.80` |
| `riser_short` | `0.65s` | Short anticipation swell right before a peak cut | `0.45–0.65` |

### Custom Local Audio & Peak Alignment
- External `.wav` / `.mp3` files under `assets/sfx/` can be referenced directly in `sfx_events`.
- Always align external SFX by their **short-time energy peak** (not file start!) so the perceived hit lands within `< 15 ms` of the visual cut or pop frame.
- Avoid overcrowding: space micro-SFX cues by at least `80–120 ms` unless intentionally layering a `riser_short` into a `shutter_snap`.

## 2. Executable Verification Harness (Before Declaring Done)

Never ship an animated script or renderer change without passing all 3 gates:

### Gate A — Static & Contrast Validation
```bash
.venv/bin/python cineloom.py --script presets/<slug>.json --validate --json
```
Confirm:
- `"ok": true` and `"missing_assets": []`;
- No invalid `ease` syntax warnings;
- No 70/20/10 contrast ratio warnings (`ink >= 4.5:1`, `accent/warn >= 3:1`);
- No unintentional `0°` shutter warning on `100/100`, `spatial_board`, or momentum cuts;
- No >6.5s static dead-scene warning on fast-cut pieces.

### Gate B — Motion HUD Snapshot & Visual Diff
```bash
.venv/bin/python cineloom.py --script presets/<slug>.json --snapshot --debug-motion --fps 60 --shutter-angle 180 --aspect both --out-name _check_<slug> --json
```
Inspect rendered 16:9 and 9:16 frames with your image-reading tool against [visual_refs/ref_16x9_spatial_craft.jpg](visual_refs/ref_16x9_spatial_craft.jpg) and [visual_refs/ref_9x16_mobile_safe.jpg](visual_refs/ref_9x16_mobile_safe.jpg):
- Top-right HUD confirms expected curve name, finite `v(t)`, `180°`, `1 samples` on static holds, and `5 samples` during motion/transitions.
- No clipped headlines, colliding cards, floating detached text, or safe-zone violations.

### Gate C — Unit Tests & SVG Integrity (When Modifying Engine Code)
```bash
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python cineloom.py --audit-svg
```
All tests and SVG audits must pass with zero regressions before committing.
