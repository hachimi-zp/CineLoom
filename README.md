<div align="center">

# CineLoom · 影织

**半程序化 2D 剪影光影电影动画引擎**  
*Semi-Procedural 2D Layered Silhouette & Light Cinema Engine — 1080p 30fps, Cross-Platform, Zero After Effects, Zero Image APIs.*

<p>
  <img src="https://img.shields.io/badge/Python-3.10%2B-E4A853?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-6366F1?style=flat-square" alt="Cross Platform"/>
  <img src="https://img.shields.io/badge/Output-1080p%2030fps-2D3748?style=flat-square" alt="1080p 30fps"/>
  <img src="https://img.shields.io/badge/Engine-Semi--Procedural%20Canvas%20%2B%20SVG-3B82F6?style=flat-square" alt="Semi-Procedural"/>
  <img src="https://img.shields.io/badge/Alignment-Native%20%7C%20Whisper%20%7C%20VAD-10B981?style=flat-square" alt="Forced Alignment"/>
  <img src="https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square" alt="MIT License"/>
</p>

<br/>

<img src="docs/preview/demo_reel.gif" width="840" alt="CineLoom 1080p 30fps 实拍动效预览"/>

<sub>▲ 100% 本地逐帧渲染 · 程序化光影天气 + 可插拔矢量剪影资产 + 3D 机械翻页时钟 + 强制对齐字幕与情绪音景</sub>

</div>

---

## 视觉实拍一览

### 一、全新半程序化混合引擎（零改代码，换 SVG 剪影与 JSON 即出新题材）

以下是第 02 期《苏轼·定风波》（[`presets/sushi_dingfengbo_hybrid.json`](presets/sushi_dingfengbo_hybrid.json)）的真实渲染画面——全程未写一行新动画代码，完全由**程序化天光/粒子 + 可插拔 SVG 剪影资产 + 自动剪影着色与逆光金边**驱动：

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/preview/07_hybrid_bamboo_rain.jpg" alt="沙湖骤雨竹林与雨中行者剪影"/>
      <br/><sub><b>沙湖骤雨 · 半程序化混合</b>｜烟雨竹青天光 + 摇曳竹林 & 斗笠行者 SVG + 斜雨竹叶</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/preview/08_hybrid_golden_dawn.jpg" alt="破晓朝阳16道旋转光束与昂首诗人"/>
      <br/><sub><b>破晓朝阳 · 逆光金边剪影</b>｜破晓暖金 16 道旋转光束 + 悬崖古松 & 昂首诗人 + 竖排烫金书法</sub>
    </td>
  </tr>
</table>

### 二、经典全程序化场景（100% 向下兼容）

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/preview/01_courtyard_hook.jpg" alt="月夜庭院光柱与夜空大字开钩"/>
      <br/><sub><b>月夜庭院 · 体积光柱</b>｜圆月光晕、门缝暖光投射、飘落花瓣与夜空大字开钩</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/preview/02_rainy_ship_clock.jpg" alt="阴雨港湾航船与3D机械翻页时钟"/>
      <br/><sub><b>阴雨港湾 · 3D 翻页时钟</b>｜随浪摇晃冒烟航船、斜落细雨与物理翻牌年份时钟</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="docs/preview/03_sunset_godrays.jpg" alt="16道旋转太阳放射光束与前景剪影"/>
      <br/><sub><b>史诗逆光 · 放射光束</b>｜16 道缓慢旋转太阳神光、波光海面与前景英雄剪影</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/preview/04_starfield_birds.jpg" alt="落日沉海转群星飞鸟与竖排烫金书法"/>
      <br/><sub><b>暮色星海 · 竖排烫金书法</b>｜落日沉没点亮 190 颗群星、振翅飞鸟与渐变楷体书法</sub>
    </td>
  </tr>
</table>

### 三、同步产出 3:4 竖版电影封面（一鱼两吃）

<table>
  <tr>
    <td width="28%" align="center">
      <img src="docs/preview/06_hybrid_sushi_cover.jpg" width="230" alt="苏轼定风波 3:4 电影封面"/>
      <br/><sub>半程序化混合封面（自定义剪影）</sub>
    </td>
    <td width="28%" align="center">
      <img src="docs/preview/05_cover_3x4.jpg" width="230" alt="泰戈尔 3:4 电影封面"/>
      <br/><sub>经典落日星海封面</sub>
    </td>
    <td width="44%" valign="middle">

一条 JSON 剧本同步渲染 **16:9 横屏正片（B站 / YouTube / 抖音横屏）** 与 **3:4 竖版电影封面（小红书 / 抖音主页）**，封面自动复用你的 SVG/PNG 主体剪影。

| 对比维度 | 传统 AI 拼图 / PPT | CineLoom · 影织 |
| :--- | :--- | :--- |
| **画风一致性** | 反复抽卡、风格漂移 | **自动剪影着色 + 逆光金边，100% 统一** |
| **扩展新题材** | 每期重做 AE 或写死代码 | **换 JSON + 拖入 SVG/PNG 剪影即出片** |
| **字幕对轨精度** | 外置干声容易字幕漂移 | **原生 / Whisper DP / NumPy VAD 三层对齐** |
| **运行门槛** | 依赖付费生图 API | **零密钥免费运行，支持 Win / macOS / Linux** |

</td>
  </tr>
</table>

---

## 核心能力

- **半程序化混合渲染引擎（Semi-Procedural Hybrid Engine）**：
  - **程序化天光与气象**：内置 8 套电影天光预设、日月轨迹、16 道旋转 God Rays、190 颗渐现群星与银河、视差远山/波浪海面/室内拱窗，以及雨、雪、花瓣、竹叶、余烬、尘埃、飞鸟、烟雾 8 种确定性粒子。
  - **可插拔剪影资产槽位**：任意 `.svg` 或透明底 `.png` 放进 `assets/silhouettes/`（或在 Web 导演台直接上传），引擎自动完成离屏纯色剪影化与方向性逆光边缘光（Rim Light），并支持声明式物理微动效（`sway` / `bob` / `drift` / `walk_bob` / `float` / `pan_zoom` / `sequence_extinguish`）。详见 [`docs/scene_dsl.md`](docs/scene_dsl.md)。
  - **100% 向下兼容**：原 V4 经典 6 个全程序化场景（泰戈尔第 01 期）开箱无缝运行。
- **三层自适应强制对齐引擎（Forced Alignment）**：
  - 彻底解决 `Seed-Audio-1.5` 与外部真人/剪映配音无时间戳导致的字幕漂移：
  - **Tier 1**：Edge-TTS / 豆包 V3 原生词边界 DP 字符映射；
  - **Tier 2**：可选远程 Whisper API（OpenAI / Groq 等）或本地 `faster-whisper` 提取词时间戳 + **SequenceMatcher 原文动态规划强制对齐**（100% 保留原始汉字与 `【关键词】` 标注）；
  - **Tier 3**：**零额外依赖的纯 NumPy 音频能量 VAD 静音气口吸附**，自动剥离前后静音并将句界吸附到真实语音停顿处。
- **多引擎连贯配音 & 情绪驱动电影音景**：
  - 支持 `auto` 智能路由（配置 `ARK_API_KEY` 时启用火山方舟 **Doubao-Seed-Audio-1.5**，配置豆包密钥时走豆包大模型，**未配任何密钥自动降级为零成本免费 Edge-TTS**），也支持导入外部 `.mp3/.wav` 干声。
  - 音景合成器按每幕 `mood`（`dark` / `melancholy` / `tense` / `climax` / `calm`）与 `ambience`（`rain` / `wind`）自动转调和声与淡入环境音，并在年份翻页节点打入双响机械咔哒声；外置 BGM 自动挖出 1.8kHz 中频人声槽。
- **专精 V4 的本地 Web 导演台（`app.py`）**：
  - 16:9 活场景 60fps 实时播放与**进度条任意帧拖拽**、3:4 封面一键切换、可视化分幕/天光/粒子/剪影图层编辑、上传自定义 SVG/PNG 剪影与干声/BGM、后台异步 1080p 渲染与历史画廊。

---

## 架构总览

```mermaid
flowchart LR
    A["剧本 JSON + SVG/PNG 剪影<br/>Scene DSL"] --> B["连贯配音引擎<br/>Seed-Audio / 豆包 / Edge / 外置干声"]
    B --> C["三层强制对齐器<br/>Native → Whisper DP → NumPy VAD"]
    C --> D["情绪音景 / BGM 混音<br/>mood 转调 · 雨风声 · 1.8kHz 人声槽"]
    C --> E["半程序化前端引擎 web/stage/<br/>跨平台 Chromium CDP 逐帧驱动"]
    D --> F["FFmpeg 压制交付<br/>16:9 1080p 成片 + 3:4 电影封面"]
    E --> F
```

---

## 快速开始（Windows / macOS / Linux）

### 1. 环境准备
需要 **Python 3.10+** 与任意 Chromium 内核浏览器（Chrome / Microsoft Edge / Chromium，跨平台自动探测，也可通过 `.env` 中 `CINELOOM_BROWSER` 手动指定；FFmpeg 已通过 `imageio-ffmpeg` 自动内置）。

```bash
git clone https://github.com/hachimi-zp/CineLoom.git
cd CineLoom

python3 -m venv .venv
# macOS / Linux:
source .venv/bin/activate
# Windows PowerShell:
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

> 可选：如需为外部干声/Seed-Audio 启用本地离线 Whisper 词级对齐，可额外执行 `pip install -r requirements-align.txt`；或者在 `.env` 中配置 `WHISPER_API_KEY` 走远程 Whisper API；不安装也不配置时，引擎会自动使用零依赖的 **NumPy VAD 气口吸附对齐**。

### 2. 启动本地 Web 导演台（推荐）

```bash
# macOS / Linux
./start_studio.sh
# Windows 可直接双击 启动工作台.bat，或运行：
python app.py
```

浏览器将自动打开 `http://127.0.0.1:5188`，可实时预览、拖动时间轴、上传剪影并一键导出成片。

### 3. 命令行一键渲染

```bash
# 1) 零密钥一键渲染：第 02 期半程序化混合引擎示例（苏轼《定风波》）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json

# 2) 向下兼容渲染：第 01 期经典全程序化示例（泰戈尔）
python cineloom.py --script presets/v4_tagore_living.json --out-name tagore_ep01

# 3) 导入外部配音 MP3/WAV + 强制对齐（auto 自动优选 Whisper / NumPy VAD）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --audio my_voice.mp3 --align auto

# 4) 挂载自定义 BGM（自动 1.8kHz 人声槽避让与淡入淡出）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --bgm-file assets/bgm/track.mp3 --bgm-volume 0.18

# 5) 纯人声模式（无 BGM，方便上传平台直接挂载官方热歌）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --bgm-file none

# 6) 仅秒出 3:4 竖版电影封面（调试构图和文案）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --cover-only
```

> 老命令 `python v4_cli.py ...` 已保留薄兼容入口，参数完全互通。

### 常用命令行参数

| 参数 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `--script` | 剧本 JSON 路径 | `presets/sushi_dingfengbo_hybrid.json` |
| `--tts` | 配音引擎：`auto` / `edge` / `seed_audio` / `doubao` | `auto`（无密钥自动用免费 Edge） |
| `--audio` | 外置干声 `.mp3/.wav` 路径（跳过 TTS 直接强制对轨） | 空 |
| `--align` | 时间轴对齐：`auto` / `native` / `whisper_api` / `whisper_local` / `vad` / `proportional` | `auto` |
| `--bgm-file` | `soundscape`（情绪音景）/ `none`（纯人声）/ 自定义音视频路径 | `soundscape` |
| `--bgm-start` | 自定义 BGM 截取起点（秒） | `0.0` |
| `--bgm-volume` | BGM 音量 | `0.22` |
| `--fps` | 帧率（`30` / `24`） | `30` |
| `--cover-only` | 仅渲染 3:4 电影封面 | `false` |

---

## 半程序化混合剧本速览

完整图层与动效语法请参阅 [`docs/scene_dsl.md`](docs/scene_dsl.md)：

```json
{
  "scene_id": "hybrid",
  "chapter": "沙湖骤雨",
  "mood": "melancholy",
  "ambience": ["rain", "wind"],
  "year": "1082",
  "year_sub": "三月七日 · 沙湖道中遇雨",
  "params": { "calligraphy": ["穿林打叶", ""] },
  "composition": {
    "sky": { "preset": "bamboo_mist", "horizon": 650 },
    "assets": [
      {
        "src": "silhouettes/poet_walking_rain.svg",
        "x": 620, "y": 865, "width": 330, "height": 440,
        "layer": "mid", "tint": "#080E11",
        "rim_light": { "color": "#B8DFD8", "dx": 3, "dy": -2, "blur": 4, "alpha": 0.34 },
        "motion": { "type": "walk_bob", "amp": 9, "speed": 1.6, "dx": 280 }
      }
    ],
    "particles": [{ "type": "rain", "count": 145 }, { "type": "bamboo_leaves", "count": 38 }]
  },
  "lines": [
    "一〇八二年春，他在沙湖道中撞上【倾盆骤雨】，同行人个个狼狈奔逃。",
    "唯有苏轼拄着竹杖【慢慢走着】，边淋雨边唱起了《定风波》："
  ]
}
```

---

## 项目结构

```text
CineLoom/
├── cineloom.py                    # 统一命令行主入口（v4_cli.py 保留向下兼容）
├── app.py                         # 专精 V4 的本地 Web 导演台后端（Flask, 5188）
├── start_studio.sh / 启动工作台.bat # macOS/Linux 与 Windows 一键启动脚本
├── assets/silhouettes/            # 内置 8 款电影感矢量剪影资产库（支持自由扩充）
├── presets/
│   ├── sushi_dingfengbo_hybrid.json  # 第 02 期：苏轼《定风波》（半程序化混合引擎标杆）
│   └── v4_tagore_living.json         # 第 01 期：泰戈尔（经典全程序化场景标杆）
├── docs/
│   ├── scene_dsl.md               # 半程序化混合引擎 Scene DSL 完整文档
│   ├── preview/                   # 实拍动图与高清剧照
│   └── 《名言背后》脚本与出片铁律.md
├── src/
│   ├── config.py                  # 全局路径与引擎配置
│   ├── audio/
│   │   ├── tts.py                 # Seed-Audio-1.5 / 豆包 / Edge-TTS 统一路由与自动降级
│   │   ├── aligner.py             # 三层强制对齐（原生 / Whisper DP / NumPy VAD 气口吸附）
│   │   └── soundscape.py          # 情绪标签驱动的 NumPy 立体声电影音景合成器
│   ├── engine/
│   │   ├── timeline.py            # 时间轴建模与无缝跨幕边界对齐
│   │   ├── stage_builder.py       # 前端模块装配与本地 SVG/PNG Data URI 内联
│   │   ├── cover_builder.py       # 通用 3:4 电影封面构建器
│   │   └── pipeline.py            # 端到端 V4 渲染流水线
│   └── renderer/
│       ├── browser.py             # 跨平台 Chrome/Edge/Chromium 探测与静态 PNG 渲染
│       └── video.py               # CDP 逐帧驱动 + FFmpeg 压制与演播室级混音
├── web/
│   ├── index.html                 # V4 导演台前端界面（实时播放/拖拽进度/资产管理）
│   └── stage/                     # 独立前端渲染模块（CSS / Core / Classic / Hybrid / Runtime）
└── tests/                         # 自动化单元测试（对齐 / 混合舞台 / 音景 / 浏览器探测）
```

---

## 运行测试

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE). Copyright © 2026 hachimi-zp.
