# CineLoom V5.0 半程序化 2.5D 电影引擎 · Scene DSL 指南

CineLoom V5.0 把每一幕拆解为可自由组合的声明式图层：**2.5D 视差虚拟摄像机 + 程序化天光气象 + 可插拔外部 SVG/PNG 剪影资产 + 关键词精准踩点脉冲 + 金句原句混响 + 16:9 / 9:16 响应式双画幅**。

写一期新题材（苏轼、爱因斯坦、梵高、李白、居里夫人），**无需写任何前端或后端代码**，只需 JSON 剧本（或用 AI 导演一键生成剧本 + 专属 SVG 剪影）。

---

## 一、最小剧本骨架

```json
{
  "title": "名言背后02：苏轼《定风波》",
  "brand_en": "QUOTES BEHIND",
  "brand_zh": "名言背后",
  "ep_meta": "1079–1082 · 苏轼 · 黄州沙湖道中",
  "geo_tag": "LAT 30°27'N · LON 114°52'E · HUANGZHOU",
  "cover": {
    "theme": "bamboo_rain",
    "eyebrow": "名言背后 · 第 02 期 · 苏轼",
    "title": "写下「一蓑烟雨任平生」前\n他在黄州淋过怎样的雨",
    "sub": "1079 乌台诗案 · 1082 沙湖遇雨",
    "calligraphy": "一蓑烟雨任平生",
    "hero_asset": "silhouettes/poet_walking_rain.svg",
    "bg_asset": "silhouettes/bamboo_grove.svg",
    "rain": true
  },
  "scenes": [ ... ]
}
```

---

## 二、分幕字段与金句混响

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `scene_id` | string | 半程序化场景写 `"hybrid"`；兼容初代经典 6 场景 |
| `chapter` | string | 右上角章节名 |
| `mood` | string | 音景情绪：`dark` / `melancholy` / `tense` / `climax` / `calm` |
| `ambience` | string[] | 环境音：`["rain"]`、`["wind"]`（优先加载 `assets/sfx/` 真实 Foley 采样，缺省时用内置合成） |
| `is_quote_climax` | bool | 设为 `true` 时，该幕所有名言原句自动叠加**演播室大厅混响**并切换为衬线宋体金句字幕 |
| `quote_lines` | int[] | 仅指定本幕第 N 句（0-based）为名言原句（也可直接在台词行首加 `>` 标记） |
| `year` / `year_sub` | string | 左上角 3D 机械翻页时钟（支持 2~6 位字符，留空隐藏） |
| `lines` | string[] | 台词数组，用 `【关键词】` 标出橙金高亮词 |
| `params` | object | `sky_hook`、`calligraphy`、`milestones`（支持 `on_keyword` / `on_line` 精准踩点）、`outro`、`clock_unit` |
| `composition` | object | **V5.0 半程序化 2.5D 图层声明** |

---

## 三、`composition` 核心图层语法

### 1. 2.5D 视差虚拟摄像机 (`camera`)
按纵深施加差异化位移与缩放（Sky `0.22x` → Hills `0.55x` → Mid `1.00x` → Fore `1.36x` → Particles `1.12x`），让 2D 剪影拥有真实电影景深：
```json
"camera": {
  "preset": "dolly_in",
  "zoom_from": 1.0,
  "zoom_to": 1.08,
  "pan_x": 0,
  "pan_y": -12,
  "handheld": 0.25
}
```
支持 7 种预设：`dolly_in` / `dolly_out` / `pan_right` / `pan_left` / `crane_up` / `drift_handheld` / `static`。

### 2. 天光 (`sky`) 与天体 (`celestial`)
内置 8 套天光预设：`moonlit_night`、`rainy_dusk`、`bamboo_mist`、`crimson_gloom`、`sunset_to_stars`、`golden_dawn`、`starlight_deep`、`indoor_dark`。

```json
"sky": { "preset": "golden_dawn", "horizon": 690 },
"celestial": {
  "type": "sun",
  "x": 1030, "y": 650, "end_y": 510, "radius": 94,
  "god_rays": { "count": 16, "speed": 0.04, "alpha": 0.28 },
  "stars": { "count": 160, "mode": "reveal_with_night", "milky_way": true }
}
```

### 3. 远景与气象地貌 (`backdrop`)
支持 `clouds`、`hills`（数组）、`water`（`style`: `waves` | `shimmer` | `still`）、`ground`（`slope: true`）、`window_arch`（`lightning: true`）。

### 4. 可插拔剪影资产槽位 (`assets`) 与竖屏独立微调
引擎自动把任意 `.svg` / 透明 `.png` 统一着色为电影剪影并叠加方向性逆光边缘光（Rim Light）；在 9:16 竖屏模式下会自动智能重排，也可通过 `vertical` 字段精细覆盖竖屏构图（在 Web 导演台切到 9:16 后直接鼠标拖拽即可自动写入 `vertical`）：

```json
"assets": [
  {
    "src": "silhouettes/poet_walking_rain.svg",
    "x": 620, "y": 865, "width": 330, "height": 440,
    "anchor": "bottom-center",
    "layer": "mid",
    "tint": "#080E11",
    "rim_light": { "color": "#B8DFD8", "dx": 3, "dy": -2, "blur": 4, "alpha": 0.34 },
    "motion": { "type": "walk_bob", "amp": 9, "speed": 1.6, "dx": 280 },
    "vertical": { "x": 450, "y": 1340, "width": 340, "height": 450 }
  }
]
```
- `sequence_extinguish` 支持用 `on_keyword` / `on_line` 替代手猜 `at`，例如 `{ "on_keyword": "黄州", "glow_radius": 150, "smoke": true }`。

### 5. 关键词精准踩点视觉脉冲 (`cues`)
不再靠盲猜百分比，直接绑定到任意台词关键词或行号，同时驱动**画面脉冲 + 同步音效**（如 `lightning_flash` 自动触发远雷轰鸣、`star_burst` 自动触发星铃泛音、`rain_surge` 自动拉高雨声）：

```json
"cues": [
  { "on_keyword": "倾盆骤雨", "action": "lightning_flash", "duration": 1.3, "intensity": 1.15 },
  { "on_keyword": "倾盆骤雨", "action": "rain_surge", "duration": 2.4, "intensity": 1.25 },
  { "on_keyword": "倾盆骤雨", "action": "camera_shake", "duration": 0.7, "intensity": 0.75 }
]
```
支持的动作：`lightning_flash`（双闪闪电 + 雷声）、`rain_surge`（暴雨瞬时增强）、`star_burst`（群星爆亮 + 星铃）、`camera_shake`（阻尼镜头震动）、`glow_pulse`（光源呼吸脉动）。

### 6. 粒子 (`particles`) 与体积光 (`lights`)
- 粒子：`rain`、`snow`、`petals`、`bamboo_leaves`、`embers`、`dust`、`birds`、`smoke`；
- 光源：`beam_cone`（梯形体积光锥）、`radial_glow`（径向暖晕），均支持 `flicker: true`。

---

## 四、真实 Foley 音效覆盖 (`assets/sfx/`)

将 CC0 或自定义音频放入 `assets/sfx/`（或在 Web 导演台直接上传），音景合成器会自动加载替代程序化环境音：
- `rain.wav` / `.mp3` — 真实雨声底噪
- `wind.wav` / `.mp3` — 真实微风/竹涛声
- `thunder.wav` / `.mp3` — 闪电 `lightning_flash` 配套真实远雷声
- `clock_click.wav` / `.mp3` — 3D 翻页时钟真实机械咔哒声
