<div align="center">

# CineLoom · 影织

**半程序化 2.5D 多画幅电影剪影动画引擎 · 双形态（本地生视频工具 + Agent Skill）**  
*Dual-Mode Cinema Engine (Web Director Studio + Agent Skill) — 16:9 + 9:16 + 3:4 Cover, Multi-Worker Parallel Render, Zero Image APIs.*

<p>
  <img src="https://img.shields.io/badge/Mode-Web%20Studio%20%2B%20Agent%20Skill-8B5CF6?style=flat-square" alt="Dual Mode"/>
  <img src="https://img.shields.io/badge/Python-3.10%2B-E4A853?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+"/>
  <img src="https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-6366F1?style=flat-square" alt="Cross Platform"/>
  <img src="https://img.shields.io/badge/Output-16:9%20%2B%209:16%20%2B%203:4-2D3748?style=flat-square" alt="Multi Aspect"/>
  <img src="https://img.shields.io/badge/Alignment-Native%20%7C%20Whisper%20%7C%20VAD-10B981?style=flat-square" alt="Forced Alignment"/>
  <img src="https://img.shields.io/badge/License-MIT-F59E0B?style=flat-square" alt="MIT License"/>
</p>

<br/>

<img src="docs/preview/demo_reel.gif" width="840" alt="CineLoom 1080p 30fps 实拍动效预览"/>

<sub>▲ 100% 本地逐帧渲染 · 2.5D 视差摄像机 + 可插拔 SVG 剪影资产 + 关键词精准踩点特效 + 多进程并行压制</sub>

</div>

---

## 视觉实拍一览

### 一、一份剧本，一鱼三吃：16:9 横屏 + 9:16 竖屏（手机安全区）+ 3:4 电影封面

以下是第 02 期《苏轼·定风波》（[`presets/sushi_dingfengbo_hybrid.json`](presets/sushi_dingfengbo_hybrid.json)）由**同一份 JSON 剧本**自动生成的全套规格——全程零手写动画代码：

<table>
  <tr>
    <td width="50%" align="center">
      <img src="docs/preview/07_hybrid_bamboo_rain.jpg" alt="16:9 沙湖骤雨竹林与雨中行者"/>
      <br/><sub><b>16:9 横屏 · 沙湖骤雨</b>｜烟雨竹青 + 2.5D 缓推 + 关键词触发闪电雷鸣与雨势骤增</sub>
    </td>
    <td width="50%" align="center">
      <img src="docs/preview/08_hybrid_golden_dawn.jpg" alt="16:9 破晓朝阳16道旋转光束"/>
      <br/><sub><b>16:9 横屏 · 也无风雨也无晴</b>｜破晓暖金 16 道光束 + 逆光金边剪影 + 金句大厅混响</sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" align="center">
      <img src="docs/preview/09_vertical_9x16_rain.jpg" width="230" alt="9:16 竖屏 沙湖骤雨"/>
      <br/><sub><b>9:16 竖屏正片</b>｜原生铺满 + 避让手机底栏与右侧点赞区</sub>
    </td>
    <td width="33%" align="center">
      <img src="docs/preview/10_vertical_9x16_dawn.jpg" width="230" alt="9:16 竖屏 破晓朝阳"/>
      <br/><sub><b>9:16 竖屏高潮</b>｜名言原句自动切换宋体字效与空间混响</sub>
    </td>
    <td width="33%" align="center">
      <img src="docs/preview/06_hybrid_sushi_cover.jpg" width="230" alt="3:4 电影感封面"/>
      <br/><sub><b>3:4 竖版电影封面</b>｜自动复用主体剪影，直发小红书/主页</sub>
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

---

## V5.0 核心能力

- **半程序化 2.5D 混合渲染引擎**：
  - **2.5D 视差虚拟摄像机**：支持 `dolly_in` / `dolly_out` / `pan_right` / `pan_left` / `crane_up` / `drift_handheld` 7 种运镜，按纵深分层施加视差系数（天空 `0.22x` → 远山 `0.55x` → 中景 `1.0x` → 前景 `1.36x`），赋予 2D 剪影立体电影镜头感。
  - **可插拔剪影资产槽位**：任意 `.svg` 或透明 `.png` 放进 `assets/silhouettes/`，自动离屏剪影着色与方向性逆光边缘光（Rim Light），并支持 6 种声明式物理微动效。
  - **16:9 + 9:16 响应式双画幅**：程序化天光、山海、粒子原生铺满 `1920×1080` 或 `1080×1920`，9:16 竖屏自动适配抖音/视频号/小红书手机安全区，支持单资产 `vertical` 独立微调。
- **关键词精准踩点 & 三层强制对齐**：
  - **三层自适应对齐**：原生词边界（Edge/豆包 V3）→ 可选远程 Whisper API / 本地 `faster-whisper` + 原文动态规划强制对齐 → **零依赖纯 NumPy VAD 静音气口吸附**。
  - **声画毫秒级踩点**：翻页时钟 `milestones`、熄灯 `sequence_extinguish` 和视觉脉冲 `cues`（`lightning_flash` 双闪闪电+远雷、`rain_surge` 暴雨骤增、`star_burst` 群星爆亮+星铃、`camera_shake` 镜头震动、`glow_pulse` 光晕脉动）均可直接绑定 `on_keyword` 或 `on_line`。
- **AI 导演一键生成（剧本 JSON + 专属 SVG 剪影）**：
  - 支持直连任意 OpenAI 兼容大模型（DeepSeek / Kimi / 通义 / OpenAI）一句话产出完整 6 幕 V5 剧本，并自动安全净化与入库本期专属单色 SVG 剪影；
  - 未配 API Key 也支持**零成本一键导出完整 V5 导演 Prompt**，发给任意网页版 AI 后粘回 JSON 同样自动提取并保存剪影。
- **多进程并行渲染 & 电影级声学混音**：
  - 支持多线程多路独立 Headless Chromium 并行分片渲染 + FFmpeg `-c:v copy` 无损拼合（`--workers`）；
  - 支持名言原句/金句区间自动叠加大厅空间混响（`is_quote_climax` / `>` 行首标记），以及 `assets/sfx/` 真实 Foley 采样覆盖（雨/风/雷/机械翻页声）。
- **V5 本地 Web 导演台（`app.py`）**：
  - 16:9 横屏 / 9:16 竖屏 / 3:4 封面三监视器实时切换、60fps 播放与时间轴拖拽、**画布鼠标直接拖拽移动与等比缩放剪影资产**、AI 导演生成弹窗、Foley/BGM/干声上传与多画幅并行导出。

---

## 双形态定位（同一内核，双外壳）

CineLoom 采用**「同一套底层渲染引擎 + 两套交互外壳」**设计，同时服务普通创作者与 AI Agent 工作流：

| 形态 | 适用人群 | 使用方式 |
| :--- | :--- | :--- |
| **形态 1：独立生视频工具** | 自媒体创作者 / 编导 | 启动本地 **Web 导演台**（`./start_studio.sh` 或 `启动工作台.bat`），在 16:9 / 9:16 / 3:4 监视器中直接鼠标拖拽剪影、调运镜与一键导出 |
| **形态 2：标准 Agent Skill** | Antigravity / Claude Code / Codex / Cursor 用户 | 内置 [`.agents/skills/cineloom-director/SKILL.md`](.agents/skills/cineloom-director/SKILL.md)，一句自然语言对话即可让 AI 自动查史实 → 写剧本 → 手绘专属 SVG 剪影 → `--validate` 静态校验 → `--snapshot` 拍帧看图自检 → 并行出片 |

### 作为 Agent Skill 使用

- **仓库内即开即用**：在 Antigravity 等支持 `.agents/skills/` 自动发现的客户端中打开本仓库，直接说 *「用 CineLoom 做一期讲梵高《星空》的 50 秒横竖屏视频」* 即可自动触发 `cineloom-director` Skill。
- **全局挂载（在任意工作目录呼唤 CineLoom）**：
  ```bash
  # macOS / Linux（挂载到全局 Agent Skills 目录）
  mkdir -p ~/.agents/skills
  ln -s "$(pwd)/.agents/skills/cineloom-director" ~/.agents/skills/cineloom-director
  ```

---

## 快速开始（Windows / macOS / Linux）

### 1. 环境准备
需要 **Python 3.10+** 与任意 Chromium 内核浏览器（Chrome / Microsoft Edge / Chromium，跨平台自动探测；FFmpeg 已内置）。

```bash
git clone https://github.com/hachimi-zp/CineLoom.git
cd CineLoom

python3 -m venv .venv
source .venv/bin/activate       # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> 可选：本地离线 Whisper 词级对齐可执行 `pip install -r requirements-align.txt`；不安装也可直接用内置零依赖的 **NumPy VAD 气口吸附对齐** 或 `.env` 配置 `WHISPER_API_KEY`。

### 2. 启动 V5 Web 导演台（推荐）

```bash
./start_studio.sh    # macOS / Linux（Windows 可直接双击 启动工作台.bat 或运行 python app.py）
```

### 3. 命令行一键渲染与 AI 生成

```bash
# 1) 一鱼三吃：同时渲染 16:9 横屏 + 9:16 竖屏 + 3:4 电影封面（自动多路并行加速）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both

# 2) 一句话让 AI 导演自动创作新剧本 + 专属 SVG 剪影并直接渲染（需 .env 中配置 LLM_API_KEY）
python cineloom.py --generate "爱因斯坦 1905 奇迹年：专利局小职员写下相对论" --aspect both

# 3) 零 API Key 导出完整 V5 导演 Prompt（交给任意网页版 AI 后粘入 Web 导演台导入）
python cineloom.py --dump-prompt "梵高在圣雷米疗养院画下《星空》"

# 4) 导入外部真人/剪映干声 + 自动强制对齐 + 指定 4 路并行
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --audio my_voice.mp3 --align auto --workers 4

# 5) Agent / 人类通用自检原语：盘点资产 → 静态校验 → 几秒拍出全片关键帧看图审片
python cineloom.py --list-assets --json
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --validate --json
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --snapshot --aspect both --json

# 6) 向下兼容渲染第 01 期经典全程序化示例（泰戈尔）
python cineloom.py --script presets/v4_tagore_living.json --out-name tagore_ep01
```

### 常用命令行参数

| 参数 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `--script` | 剧本 JSON 路径 | `presets/sushi_dingfengbo_hybrid.json` |
| `--list-assets` | 列出全部剪影、Foley 音效、天光、运镜与踩点枚举 | `false` |
| `--validate` | 静态校验剧本结构、时长、缺失剪影与 `on_keyword` 命中 | `false` |
| `--snapshot` | 几秒拍出全片各幕关键帧 + 3:4 封面（供看图自检构图） | `false` |
| `--json` | 以机器可读 JSON 输出结果（Agent Skill 友好） | `false` |
| `--aspect` | 画幅：`16:9` / `9:16` / `both`（横屏+竖屏+封面一鱼三吃） | `16:9` |
| `--workers` | 并行无头浏览器渲染路数（`0`=自动按核数与帧数决定，`1`=单路） | `0` |
| `--generate` | AI 导演一键生成新剧本与专属 SVG 剪影 | 空 |
| `--dump-prompt` | 零密钥导出 V5 导演完整 Prompt | 空 |
| `--tts` | `auto`（无密钥自动用免费 Edge）/ `edge` / `seed_audio` / `doubao` | `auto` |
| `--audio` | 外置干声 `.mp3/.wav` 路径（跳过 TTS 直接强制对轨） | 空 |
| `--align` | `auto` / `native` / `whisper_api` / `whisper_local` / `vad` / `proportional` | `auto` |
| `--bgm-file` | `soundscape`（情绪音景）/ `none`（纯人声）/ 自定义音视频路径 | `soundscape` |
| `--fps` | 帧率（`30` / `24`） | `30` |

详细图层、运镜、关键词踩点与 Foley 采样语法见 [`docs/scene_dsl.md`](docs/scene_dsl.md)。

---

## 项目结构

```text
CineLoom/
├── .agents/skills/cineloom-director/  # 标准 Agent Skill（SKILL.md + DSL/SVG 速查手册）
├── cineloom.py                    # V5.1 统一命令行主入口（含 --validate / --snapshot / --list-assets）
├── app.py                         # V5 本地 Web 导演台后端（Flask, 5188）
├── start_studio.sh / 启动工作台.bat # macOS/Linux 与 Windows 一键启动脚本
├── assets/
│   ├── silhouettes/               # 内置 8 款电影感矢量剪影资产库（支持 AI 自动生成扩充）
│   └── sfx/                       # 可选真实 Foley 采样槽（rain / wind / thunder / clock_click）
├── presets/
│   ├── sushi_dingfengbo_hybrid.json  # 第 02 期：苏轼《定风波》（V5 全特性标杆）
│   └── v4_tagore_living.json         # 第 01 期：泰戈尔（经典全程序化标杆）
├── docs/
│   ├── scene_dsl.md               # V5.0 Scene DSL 与 2.5D 运镜/踩点文档
│   ├── preview/                   # 16:9 / 9:16 / 3:4 实拍剧照与动图
│   └── 《名言背后》脚本与出片铁律.md
├── src/
│   ├── config.py                  # 全局配置、运镜/天光/LLM 预设
│   ├── audio/
│   │   ├── tts.py                 # Seed-Audio / 豆包 / Edge-TTS 统一路由与自动降级
│   │   ├── aligner.py             # 三层强制对齐（原生 / Whisper DP / NumPy VAD）
│   │   └── soundscape.py          # 情绪驱动音景 + 真实 Foley 采样混音 + 雷闪/星铃/翻页声
│   ├── engine/
│   │   ├── timeline.py            # 时间轴建模、关键词踩点解析与金句混响区间提取
│   │   ├── validator.py           # 剧本静态校验（字数时长/缺失剪影/关键词命中）
│   │   ├── stage_builder.py       # 16:9 / 9:16 双画幅舞台组装与资产内联
│   │   ├── cover_builder.py       # 通用 3:4 电影封面构建器
│   │   ├── generator.py           # AI 导演剧本 + SVG 剪影安全生成引擎
│   │   └── pipeline.py            # 多画幅并行渲染端到端流水线
│   └── renderer/
│       ├── browser.py             # 跨平台 Chrome/Edge/Chromium 探测与静态 PNG 渲染
│       ├── snapshot.py            # 几秒极速多幕关键帧自检快拍器
│       └── video.py               # 多进程并行 CDP 渲染 + FFmpeg 金句混响混音
├── web/
│   ├── index.html                 # V5 导演台（三画幅预览 / 画布拖拽缩放 / AI 生成弹窗）
│   └── stage/                     # 独立前端渲染模块（CSS / Core / Classic / Hybrid 2.5D / Runtime）
└── tests/                         # 自动化单元测试（20 项）
```

---

## 运行测试

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE). Copyright © 2026 hachimi-zp.
