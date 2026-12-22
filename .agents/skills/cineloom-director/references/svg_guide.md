# CineLoom Silhouette SVG Authoring Guide

CineLoom automatically recolors any SVG placed in `assets/silhouettes/` via offscreen `source-in` tinting and adds directional rim lighting. Follow these rules so new custom assets match the cinematic aesthetic of existing scenes.

## Technical Requirements
1. **File path**: Save under `assets/silhouettes/<lowercase_snake_name>.svg`.
2. **Valid root**: Always include `xmlns="http://www.w3.org/2000/svg"` and an explicit `viewBox` (typical ratios: characters `0 0 360 480`, wide architecture/ships `0 0 540 320`, tall trees/towers `0 0 360 540`).
3. **Pure monochrome silhouette**: Fill shapes with `#000` (avoid gradients, embedded bitmaps, `<text>`, or `<script>`). Rely entirely on **outer contour readability** and **negative space**.
4. **Clean bottom baseline**: For `anchor: "bottom-center"` objects (people, trees, pavilions, towers), make the feet/base touch near the bottom of `viewBox` (`y ≈ height - 10`) so placement coordinates align predictably with hills/ground.

## Visual Craft Tips (Avoiding "Stick-Figure" Look)
- **Use flowing cubic/quadratic Bézier curves (`Q` / `C`)** for robes, hair, tree branches, roof eaves, and hills — avoid stacking plain raw circles and rectangles.
- **Add recognizable iconic props** to the outer silhouette contour (e.g., wide straw hat + bamboo staff, violin bow, quill pen, painter's easel, telescope, pocket watch chain, curved eaves, smoking chimney) so the subject reads unmistakably within 0.3 seconds.
- **Carve breathing gaps** (between limbs and staff, between pavilion pillars, between bamboo leaves) so the background glow and rim light shine cleanly through the silhouette.
- **Verify visually**: Immediately reference the new SVG in a scene, run `--audit-svg`, and inspect with `--snapshot` before rendering video.

## Layered SVG Rig Convention (Optional Dynamic Sub-Parts)
Wrap independent animated parts inside a `<g id="<role>">` group (with optional `data-pivot="nx,ny"` in normalized `0..1` coordinates) to automatically activate cinema-grade part motion:
- `cloak` / `flag` / `sail`: organic wind flutter & cloth shear
- `foliage`: gentle wind sway on tree canopy
- `flame` / `exhaust`: rapid organic flicker + automatic local warm glow
- `wheel`: smooth continuous rotation (locomotive wheels, celestial orrery rings)
- `wing`: rhythmic flapping (soaring eagle, satellite solar wings)
- `pendulum`: rhythmic swinging motion
