# CineLoom 半程序化混合引擎 · Scene DSL 指南

CineLoom V4.5 引入了 **Semi-Procedural Hybrid Engine（半程序化混合引擎）**，把每一幕拆解为可自由组合的声明式图层：**程序化天光/气象 + 可插拔外部 SVG/PNG 剪影资产 + 统一剪影着色与逆光金边 + 声明式物理微动效 + 情绪驱动音景**。

写一期新题材（如苏轼、爱因斯坦、梵高、李白、居里夫人），**不再需要修改任何一行 JavaScript/Python 代码**，只需编写 JSON 剧本并按需放入几张 SVG/PNG 剪影素材即可。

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

## 二、分幕字段说明

每一幕支持以下顶层字段：

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `scene_id` | string | 半程序化场景写 `"hybrid"`；如需调用初代经典场景可写 `courtyard_hook` / `rainy_river_boat` / `four_lanterns_loss` / `study_rain_lamp` / `sunset_to_stars_epic` / `starlight_outro` |
| `chapter` | string | 右上角章节标题 |
| `mood` | string | 音景情绪标签：`dark` / `melancholy` / `tense` / `climax` / `calm` |
| `ambience` | string[] | 环境音声明：`["rain"]`、`["wind"]`（不写也会自动从粒子中推断） |
| `year` | string | 左上角 3D 翻页时钟显示字符（支持 2~6 位，如 `"1082"`、`"DAY 3"`；留空隐藏） |
| `year_sub` | string | 翻页时钟下方事件说明 |
| `lines` | string[] | 本幕口播与底部字幕，用 `【关键词】` 标出橙金高亮词 |
| `params` | object | HUD 叠加参数：`sky_hook`（3 行夜空大字）、`calligraphy`（右侧竖排烫金书法 `[主列, 副列]`）、`milestones`（幕内多次翻页）、`outro`（结尾落版卡）、`clock_unit`（自定义时钟后缀，默认 `" 年"`） |
| `composition` | object | **半程序化混合引擎图层声明**（见下文） |

---

## 三、`composition` 六大图层语法

### 1. 天光与昼夜渐变 (`sky`)
内置 8 套电影级天光预设：
- `moonlit_night`（月夜深蓝）
- `rainy_dusk`（阴雨灰蓝）
- `bamboo_mist`（烟雨竹青）
- `crimson_gloom`（暗红压迫，自动向深夜渐变）
- `sunset_to_stars`（落日赤金转璀璨星海）
- `golden_dawn`（破晓暖金）
- `starlight_deep`（静谧深空）
- `indoor_dark`（孤灯暗室）

也可以自定义颜色渐变数组：
```json
"sky": {
  "preset": "sunset_to_stars",
  "horizon": 690,
  "colors": ["#602416", "#B05226", "#EC9244"],
  "transition_to": ["#070B18", "#111A30", "#202A44"]
}
```

### 2. 天体、神光与群星 (`celestial`)
```json
"celestial": {
  "type": "sun",
  "x": 1030, "y": 650, "end_y": 510, "radius": 94,
  "god_rays": { "count": 16, "speed": 0.04, "alpha": 0.28, "color": "#FFE49C" },
  "stars": { "count": 190, "mode": "reveal_with_night", "milky_way": true }
}
```
- `type`: `"sun"` | `"moon"` | `"none"`
- `stars.mode`: `"always"`（常亮）或 `"reveal_with_night"`（随昼夜过渡逐渐点亮）

### 3. 远景与气象地貌 (`backdrop`)
按需启用流云、多层远山、波浪或波光海面、斜坡地面、室内拱形雨窗：
```json
"backdrop": {
  "clouds": { "count": 3, "color": "#1C2A40", "speed": 16, "alpha": 0.40 },
  "hills": [
    { "base_y": 665, "amp": 62, "freq": 0.0025, "phase": 0.9, "color": "#17292C" }
  ],
  "water": { "y": 515, "style": "waves", "color_top": "#213844", "color_bot": "#14242E" },
  "ground": { "y": 755, "color_top": "#0F1A1D", "color_bot": "#060B0D", "slope": true },
  "window_arch": { "x": 390, "y": 190, "w": 356, "h": 540, "lightning": true, "rain": true }
}
```
- `water.style`: `"waves"`（扁平波浪弧线）| `"shimmer"`（碎金/碎银倒影波光）| `"still"`（沉静暗河）

### 4. 可插拔剪影资产槽位 (`assets`)
把任意 `.svg` 或透明底 `.png` 放进 `assets/silhouettes/`（或在 Web 导演台直接上传），引擎会自动将其统一着色为电影剪影、叠加逆光边缘光（Rim Light）并赋予物理微动效：

```json
"assets": [
  {
    "src": "silhouettes/poet_walking_rain.svg",
    "x": 620, "y": 865, "width": 330, "height": 440,
    "anchor": "bottom-center",
    "layer": "mid",
    "tint": "#080E11",
    "rim_light": { "color": "#B8DFD8", "dx": 4, "dy": -2, "blur": 10, "alpha": 0.46 },
    "motion": { "type": "walk_bob", "amp": 9, "speed": 1.6, "dx": 280 }
  }
]
```

| 属性 | 可选值与说明 |
| :--- | :--- |
| `layer` | `"mid"`（中景，位于体积光之下）或 `"fore"`（前景纯黑大剪影） |
| `tint` | 任意十六进制色（如 `"#06070B"`），传 `"original"` 则保留素材原色 |
| `rim_light` | 逆光边缘轮廓光：`{ color, dx, dy, blur, alpha }` |
| `motion.type` | `static` / `sway`（微风摇摆）/ `bob`（随浪摇晃+前进）/ `drift`（视差平移）/ `walk_bob`（步频前行）/ `float`（轻盈悬浮）/ `pan_zoom`（镜头缓推） |
| `sequence_extinguish` | `{ "at": 0.4, "glow_radius": 150, "smoke": true }` — 在幕内进度达到 `at` 时颤抖熄灭并升起孤烟 |

### 5. 体积光束与局部暖光 (`lights`)
```json
"lights": [
  { "type": "radial_glow", "x": 1345, "y": 670, "radius": 240, "color": "#FFCF78", "alpha": 0.52, "flicker": true },
  { "type": "beam_cone", "x": 1345, "y": 650, "w_top": 86, "w_bot": 380, "h": 420, "skew": 60, "color": "#F8C66C", "alpha": 0.34, "flicker": true }
]
```

### 6. 全屏确定性粒子 (`particles`)
支持自由叠加：`rain`、`snow`、`petals`、`bamboo_leaves`、`embers`、`dust`、`birds`、`smoke`：
```json
"particles": [
  { "type": "rain", "count": 145, "slant": 0.30, "intensity": 1.05 },
  { "type": "bamboo_leaves", "count": 38, "color": "#102020", "intensity": 0.95 }
]
```

---

## 四、内置矢量剪影资产库 (`assets/silhouettes/`)

| 文件名 | 适用场景 |
| :--- | :--- |
| `poet_walking_rain.svg` | 雨中斗笠蓑衣、执杖漫步人物 |
| `poet_standing.svg` | 宽袍昂首侧影（通用文人/思想家/高潮前景） |
| `bamboo_grove.svg` | 摇曳修竹（配 `sway` + `bamboo_leaves`） |
| `pavilion_eaves.svg` | 飞檐翘角江南古亭（配 `radial_glow` / `beam_cone`） |
| `wooden_boat.svg` | 乌篷孤舟（配 `bob` + `water: waves`） |
| `lantern_warm.svg` | 古典长明灯/河灯（配 `sequence_extinguish`） |
| `mountain_pine.svg` | 悬崖苍劲古松 |
| `lighthouse.svg` | 海岸高耸灯塔（适合近代史/科学/航海题材 + `beam_cone`） |
