<div align="center">

# CineLoom · 影织

**声明式 2.5D / 3D 确定性动效与短视频生产引擎（V15.0.0）**

*用一份 JSON 剧本替代“人工 AE 熬夜”与“AI 生视频抽卡”，一键输出 16:9 横屏 + 9:16 竖屏 + 3:4 & 16:9 双封面 + `<45MB` 网页上传版 + 四平台发布文案包*

[![Version](https://img.shields.io/badge/Release-V15.0.0-6366F1?style=flat-square)](docs/FEATURES.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Tests-252%20Passing-10B981?style=flat-square)](tests/)
[![Agent Ready](https://img.shields.io/badge/AI%20Agent-3%20Skills%20%26%20CLI-8B5CF6?style=flat-square)](AGENTS.md)
[![License](https://img.shields.io/badge/Code%20License-MIT-F59E0B?style=flat-square)](LICENSE)

[为什么做 CineLoom](#为什么需要-cineloom) · [工作流架构](#端到端生产闭环) · [核心能力](#四大核心能力) · [样片与舞台](#原创舞台与成片效果) · [30 秒上手](#快速开始) · [全量功能清单](docs/FEATURES.md)

<br>

<!-- TODO: 建议剪一条 30-45 秒带配音/微音效/卡点 BGM 的 MP4，拖进 GitHub Issue 获取直链贴在此处（GitHub README 支持原生有声播放），再附 B站/小红书成片链接 -->
![CineLoom 动效预览](docs/preview/demo_reel.gif)

</div>

---

## 为什么需要 CineLoom？

在知识科普、产品解读、财经/科技分析与商业信息图短视频场景中，创作者和内容运营团队长期卡在两难之间：

- **人工做 AE / 剪映**：成片精致、文字准确，但一条 60 秒 2.5D 动效片往往耗时数小时，改一句文案或换一版画幅（横转竖）几乎等于重做。
- **端到端文生视频 / 口播数字人**：生成快，但前者文字易幻觉、镜头一致性难控、单条推理成本高；后者长期纯口播容易同质化、缺乏视觉信息密度导致完播率见顶。

**CineLoom 选择了第三条路：声明式剧本 + 确定性引擎 + AI Agent 编排。**

| 维度 | 传统人工（AE / 剪映） | 端到端文生视频（抽卡式） | **CineLoom（确定性编排）** |
| :--- | :--- | :--- | :--- |
| **文字与排版可控性** | 高（全手动精调） | 低（易乱码、不可精确对齐） | **极高（像素级安全区 + 按词触发镜头）** |
| **单条边际成本** | 人力成本极高 | 需按次消耗生视频/生图 API | **近乎为 0（本地渲染，零生图 API）** |
| **改稿与局部迭代** | 牵一发动全身 | 重新抽卡，无法保底原镜头 | **2 秒单幕快拍审片 + 保守可见性增量重渲** |
| **多端分发适配** | 横竖屏与封面分别重做 | 单一画幅输出 | **一份剧本一鱼三吃（16:9 + 9:16 + 3:4 封面 + 文案包）** |
| **批量与栏目化生产** | 难以标准化复制 | 风格漂移严重 | **Series Kit 母版 + 批量队列 + 3 套 AI Agent Skill** |

---

## 端到端生产闭环

CineLoom 采用 **「HTML5 Canvas2D / 离线 Three.js 确定性渲染 + 无头 Chromium 多进程并发 + FFmpeg 演播室级混音」** 架构，原生支持 **Web 导演台可视化精调** 与 **AI Coding Agent（Codex / Claude Code / Antigravity）自动化生产** 双形态：

```mermaid
flowchart LR
    A["输入：JSON 剧本<br/>(人工 / LLM / Agent Skill)"] --> B["静态体检与风控 (--validate)<br/>6.5s 长镜头预警 · 违禁词扫描 · 曲线与对比度校验"]
    B --> C["音画对齐管线<br/>TTS/干声三级对齐 · 30Hz 口型 · BGM 卡拍 · 48kHz 微音效"]
    C --> D["多进程确定性渲染<br/>Canvas2D + Three.js GLB + 60fps 180°快门模糊 + 增量缓存"]
    D --> E["审片闭环 (--snapshot / --review)<br/>2 秒抽帧定位风险镜头 · 仅重渲改动分幕"]
    E --> F["一鱼三吃导出<br/>16:9 横屏 · 9:16 安全区竖屏 · 3:4 封面 · SRT & 四平台文案"]
```

<!-- TODO: 后续跑通公开账号实战后，取消注释并填入真实效率与内容播放数据
### 实测生产效率与内容验证

| 指标 | 传统人工工作流 | CineLoom 实测 | 提升幅度 |
| :--- | :--- | :--- | :--- |
| 单条 60s 知识动效视频制作耗时 | ~4–6 小时 | **~20 分钟** | 提效 10x+ |
| 单幕改稿重出耗时 | 30 分钟+ | **~15 秒（增量缓存）** | — |
| 画面生成 API 成本 | 按条计费 | **¥0（本地确定性渲染）** | — |
| 公开账号验证（[查看成片合集](#)） | — | 已产出 XX 条，最高单条播放 XX 万 | — |
-->

---

## 四大核心能力

### 1. 电影级曲线动效与连续 2.5D/3D 空间导演引擎（V10–V15）
- **AE 双数字贝塞尔与 180° 快门模糊**：内置 `ae_snap` / `ae_charge` / `ae_glide` / `ae_cue_out` / `ae_drop_in` 曲线与 **60fps 180° 自适应动态模糊**（静止帧零额外开销，高速运镜拉出胶片拖影），支持峰值动量无痕切镜。详见 [V10 动效规范](docs/MOTION_V10.md)。
- **真 3D 透视空间图谱与按词到达运镜**：跨幕共享同一纸艺/工程桌面世界（6 套视觉主题），支持 `sweep / rebound / dive / orbit / follow` 五种摄影机运动；通过 `arrive_on` 将机位精准锁死在字幕关键词或逐词时间戳上，同时内嵌离线 **Three.js GLB 3D 模型拆解**（GPU/芯片/内存条）与 7 种 AI 教学道具。详见 [V12 导演台指南](docs/DIRECTOR_V12.md) 与 [V11 空间图谱](docs/ATLAS_MOTION.md)。
- **V13 连续叙事与确定性判分**：新增**跨幕固定 ID 道具接力**（`prop_cues`，如纸飞机/铅笔无缝续飞）、**无 `eval` 确定性实验判分绑定**（`experiments` + `graphics.bind`，自动驱动纸面圈注/印章/进度条）、**漫画反应分格**（`panels`）以及**保守可见性增量缓存**（改幕外静止卡不再触发全片重渲）。完整样片见 [高考篇归档工程](episodes/gaokao/README.md) 与 [presets/v13_gaokao.json](presets/v13_gaokao.json)。

### 2. 为短视频完播率与批量分发而生的“运营级护栏”
- **9:16 手机防遮挡安全区**：内置 **10+ 套原创竖屏视觉舞台**（36 份可运行预设），严格约束主视觉与字幕在 `x ∈ [8%, 92%]`、`y ∈ [15.5%, 78%]` 安全区内，避免被抖音/小红书/视频号 UI 遮挡。
- **发布前自动化静态风控（`--validate`）**：自动识别 **超过 6.5 秒的静态长镜头**（防观众滑走）、扫描 **全域违禁/敏感营销词**、审计 SVG 安全性与 70/20/10 配色对比度。
- **一鱼三吃 + 栏目化批产**：同一份剧本自动输出 `16:9` 横屏、`9:16` 竖屏、14 套主题可选的 `3:4` 竖版海报封面、`.srt` 字幕及适配小红书/抖音/视频号/B站的 `publish_copy.md` 文案包；配合 `--batch` + `--series-kit` 实现统一母版的连载批产。

### 3. 演播室级声音、微音效与自动卡拍管线
- **三级强制音画对齐与 30Hz 口型同步**：无缝路由 Seed-Audio-1.5 / 豆包语音 / Edge-TTS / 外置干声，按「原生词边界 → Whisper → NumPy VAD 气口吸附」三级兜底对齐，自动提取 30Hz 嘴型开合度驱动角色对话。
- **48kHz 程序化微音效（Micro-SFX）**：内置 8 种程序化微音效（`whoosh_fast`、`card_pop`、`shutter_snap`、`sub_drop` 等）与 3D 空间动效声，在甩镜、相机位移与卡片入场时毫秒级触发。
- **BGM 自动卡点与母带混音**：`--detect-beats` 自动识别 BPM 与 Top 3 高潮 Drop 窗口，配合人声侧链闪避（Sidechain Ducking）、金句厅堂混响与 `-14 LUFS` 响度标准化，成片直接满足平台发布标准。

### 4. Web 导演台 + AI Agent 工程化协同（拒绝“盲改抽卡”）
- **本地 Web 导演台（`http://127.0.0.1:5188`）**：可视化拖拽构图、调整机位与桌面光影、查看「审片与素材清单」并跳转风险帧、一键替换角色立绘、试听微音效与触发「仅重渲本幕」。
- **为 AI Coding Agent 设计的 Eval 闭环**：内置 [AGENTS.md](AGENTS.md) 工程规范、**3 套 Agent Skills**（`cineloom-director` / `ai-motion-craft` / `v11-spatial-atlas-doc`）与 **217 项自动化单元测试**；通过 `--snapshot --debug-motion`（2 秒级单幕抽帧+速度曲线 HUD）与 `--review` 自动审片，让 AI Agent 能够像剪辑师一样“先看帧、再定位、只重渲出错的分幕”。

---

## 原创舞台与成片效果

| 16:9 横屏电影景深 | 9:16 竖屏安全区 | 3:4 竖版海报封面 |
| :---: | :---: | :---: |
| <img src="docs/preview/07_hybrid_bamboo_rain.jpg" width="420" alt="16:9横屏样片"> | <img src="docs/preview/09_vertical_9x16_rain.jpg" width="138" alt="9:16竖屏样片"> | <img src="docs/preview/06_hybrid_sushi_cover.jpg" width="180" alt="3:4海报封面"> |

内置 **15 位角色 34 张高清透明日常立绘**、**28 张无脸立绘**、**32 套安全审计分层矢量剪影**及三视图自动绑骨工具（`--rig-sheet`），开箱即可编排进任意舞台：

| MiMo · 校服 | GPT · 常服 | Claude · 校服 | DeepSeek · 校服 |
| :---: | :---: | :---: | :---: |
| <img src="assets/character_packs/jp_daily/mimo_school.png" width="150" alt="MiMo"> | <img src="assets/character_packs/jp_daily/gpt_casual_knit.png" width="150" alt="GPT"> | <img src="assets/character_packs/jp_daily/claude_school_think.png" width="150" alt="Claude"> | <img src="assets/character_packs/jp_daily/deepseek_school_blazer.png" width="150" alt="DeepSeek"> |

<details>
<summary><strong>点击展开：全部原创舞台引擎与代表性可运行预设（共 36 份）</strong></summary>

| 舞台引擎 (`composition.*`) | 视觉风格与适用场景 | 可运行预设 |
| :--- | :--- | :--- |
| V15 对照实验 | 固定规则，替换输入，联动答案、圈画、计分和图表。附片头与成片检查 | [高考篇 20 秒](presets/v15_gaokao_20s.json) · [离线复现](episodes/gaokao/README.md) |
| V13 连续导演图谱 (`atlas_stage`) | 跨幕固定道具接力、确定性实验判分绑定、漫画反应分格 | [v13_gaokao.json](presets/v13_gaokao.json) · [高考篇工程](episodes/gaokao/README.md) |
| V12 纸面动效 & 实验室 | 卡片抬起/转正/落回随动批注、7 种 AI 教学道具 | [v12_card_graphics.json](presets/v12_card_graphics.json) · [v12_lab.json](presets/v12_lab.json) |
| V11 空间图谱 | 连续镜头读卡对焦、显卡拆解、体素压缩与缓存流向 | [v11_memory_budget.json](presets/v11_memory_budget.json) |
| 离线 Three.js 3D 信息图 (`space`) | 本地 GLB 2.0 模型按部件拆解/复原、3D 柱图/树图与双人立牌 | [space_gpu.json](presets/space_gpu.json) · [space_presenters.json](presets/space_presenters.json) |
| 混合舞台 & 共享空间白板 | 14 秒串烧多舞台 / V10 2.5D 纸艺共享空间白板与 3D 柱块 | [parallel_pens.json](presets/parallel_pens.json) · [spatial_board_demo.json](presets/spatial_board_demo.json) |
| `dialogue_stage` / `comic` | [定时对话](docs/dialogue_stage.md)（30Hz 唇动+数据卡）与 [四格漫画](docs/comic.md) | [claude_dialogue.json](presets/claude_dialogue.json) · [tea_comic.json](presets/tea_comic.json) |
| `hallucination_lab` | 暗黑测谎仪 / 马卡龙日系手账双画风（AI 避坑科普） | [hallucination_lab.json](presets/hallucination_lab.json) |
| `arena_cards` / `debate_ring` | 深空星盘 RPG 六维雷达卡牌 / 霓虹双阵营辩论擂台 | [arena_cards.json](presets/arena_cards.json) · [ai_debate_ring.json](presets/ai_debate_ring.json) |
| `chinese_room` / `agi_ladder` | 东方密室光影隐喻 / L1→L5 破云升空高度计 | [chinese_room.json](presets/chinese_room.json) · [agi_ladder.json](presets/agi_ladder.json) |
| `midnight_chat` / `sensory_prism` | 深夜手机微光对话窗 / 水晶棱镜折射与扩散去噪画廊 | [midnight_chat.json](presets/midnight_chat.json) · [sensory_prism.json](presets/sensory_prism.json) |
| `print_stage` + `puppet` / `hybrid` | 版画分层关节木偶 / 经典古诗词与历史五层电影景深 | [last_pearl_motion.json](presets/last_pearl_motion.json) · [sushi_dingfengbo_hybrid.json](presets/sushi_dingfengbo_hybrid.json) |

</details>

---

## 快速开始

### 环境要求
- **Python 3.10+**
- 本地已安装 **Chrome、Edge 或 Chromium**（FFmpeg 通过依赖 `imageio-ffmpeg` 自动提供，无需手动配置）

### 1. 安装并启动 Web 导演台

```bash
git clone https://github.com/hachimi-zp/CineLoom.git
cd CineLoom
python -m venv .venv

# macOS / Linux
source .venv/bin/activate
# Windows PowerShell
# .\.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
python app.py
```

启动后访问 `http://127.0.0.1:5188` 即可打开 Web 导演台（Windows 支持双击 `启动工作台.bat`，macOS / Linux 可运行 `./start_studio.sh`）。

> 如需接入 Seed-Audio / 豆包语音或 LLM 剧本生成，请复制 `.env.example` 为 `.env` 填写密钥；如需本地 Whisper 强制对齐，额外安装 `python -m pip install -r requirements-align.txt`。

### 2. 先看草稿，再导出成片

在导演台「多画幅并行导出」中选择视频档位。单片、批量队列和命令行共用同一组设置。

| 选项 | 横屏 | 竖屏 | 帧率 |
| --- | --- | --- | --- |
| `--profile draft` 草稿 | 960 × 540 | 540 × 960 | 24 |
| `--profile preview` 预览 | 1280 × 720 | 720 × 1280 | 30 |
| `--profile master` 成片（默认） | 1920 × 1080 | 1080 × 1920 | 按所选帧率，默认 30 |

草稿和预览会覆盖本次视频导出的 `--fps`，输出目录分别追加 `_draft` 和 `_preview`。两个档位保留原构图、音轨、字幕和 3:4 封面，缓存按实际尺寸与帧率分开。网页实时画布、关键帧快拍与审片保持原设计尺寸。判断高速运动和切镜节奏时建议用目标帧率再看一次。

```bash
python cineloom.py --version
python cineloom.py --script presets/v12_card_graphics.json --profile draft --aspect both --bgm-file none --out-name paper
python cineloom.py --script presets/v12_card_graphics.json --profile preview --aspect both --bgm-file none --out-name paper
python cineloom.py --comic stories/tea.json output/read/tea.json --page-dir output/read
```

全片都使用图谱舞台时，草稿直接在 540p 画布绘制。离线渲染会复用静止画面，慢动作减少快门采样，快速切镜保留完整采样。详见[高考篇三档实测](episodes/gaokao/README.md#渲染基准)。

- 默认 `--workers 0` 在每次导出前读取 CPU 负载和可用内存，自动选择 1–4 路。固定对比可以指定 `--workers 4`。已有环境可用 `python -m pip install "psutil>=5.9"` 补装负载检测依赖。
- macOS 上全图谱项目默认优先使用 WebCodecs 直编 H.264。其他平台可设置 `CINELOOM_HWENC=webcodecs` 试用。直编失败则整片回退至 libx264。指定 `CINELOOM_HWENC=libx264` 走传统编码，`CINELOOM_CANVAS_JPEG=0` 可在传统路径上强制浏览器截图。
- 需要固定运动模糊采样次数时设置 `CINELOOM_ADAPTIVE_BLUR=0`。设置 `CINELOOM_RENDER_STATS=1` 可查看各渲染进程的画布绘制帧数、复用帧数和总采样次数。

在剪影资产库点击「全库 SVG 体检」，可查看骨骼数量、错误与警告。该操作仅读取文件。四格对白的配音与整页导出见[漫画指南](docs/comic.md)。

### 3. 用《2027 前夜》出一稿两版

横片保留技术原理，竖片用独立短口播与手机机位。两条命令都生成封面、字幕、四平台发布文案与复盘时间轴。使用 Edge 需要联网。

```bash
python cineloom.py --script presets/v11_opensource_catchup_growth.json --growth-check
python cineloom.py --script presets/v11_opensource_catchup_growth.json --cut full --aspect 16:9 --fps 60 --tts edge --rate +6% --bgm-volume 0.29 --out-name eve2027_full
python cineloom.py --script presets/v11_opensource_catchup_growth.json --cut short --aspect 9:16 --fps 60 --tts edge --rate +6% --bgm-volume 0.29 --out-name eve2027_short
```

在导演台选择高对比双封面并打开「手机小图」即可检查 240px 缩略图。分幕解说、曲库目录、验收结果和留存 CSV 格式见[交接文档](docs/HANDOFF.md)。

### 4. 体验核心出片工作流

```bash
# 体验 V12/V13 纸面随动批注（含自动审片）与 AI 实验室教学道具
python cineloom.py --script presets/v12_card_graphics.json --review --aspect 16:9 --fps 60 --out-name paper_review
python cineloom.py --script presets/v12_lab.json --aspect 16:9 --fps 60 --bgm-file none --out-name lab

# 体验 60fps 空间白板 + 180° 快门动态模糊 + 2 秒单幕动效体检
python cineloom.py --script presets/spatial_board_demo.json --validate
python cineloom.py --script presets/spatial_board_demo.json --snapshot --aspect 9:16 --debug-motion
python cineloom.py --script presets/spatial_board_demo.json --aspect 9:16 --fps 60 --shutter-angle 180 --bgm-file none

# 体验 16:9 横屏 + 9:16 竖屏 + 3:4 封面 + 四平台发布文案包“一鱼三吃”
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both
```

<details>
<summary><strong>点击展开：高频 CLI 自动化命令与工程目录结构</strong></summary>

### 高频 CLI 命令速查

```bash
# 1. 静态体检（6.5s 长镜头预警 + 全域违禁词 + 动效校验 + SVG 审计）
python cineloom.py --script presets/agi_ladder.json --validate --json
python cineloom.py --audit-svg --json

# 2. 秒级单幕快拍 + 速度曲线 HUD（改一幕 2 秒确认视觉效果）
python cineloom.py --script presets/chinese_room.json --snapshot --aspect 9:16 --scene 3,5 --debug-motion

# 3. 自动分析 BGM 节拍与 Top 3 推荐高潮 Drop 窗口
python cineloom.py --detect-beats path/to/music.mp3 --target-dur 35 --json

# 4. 单幕增量重渲（内容哈希命中未改动分幕，4–6x 提速）
python cineloom.py --script presets/einstein_1905_miracle.json --only-scenes 3,4

# 5. 栏目化批量队列生产（统一母版 Series Kit）
python cineloom.py --batch presets/einstein_1905_miracle.json presets/vangogh_starry_night.json --series-kit docs/series_kit.example.json

# 6. 三视图自动切分绑骨
python cineloom.py --rig-sheet views.png --pack-char mychar --rig-mode hd
```

### 目录结构

```text
CineLoom/
├── cineloom.py                 # 统一 CLI 入口（体检 / 快拍 / 审片 / 并发渲染 / 批产 / 卡拍 / 绑骨）
├── app.py                      # 本地 Web 导演台（http://127.0.0.1:5188）
├── src/
│   ├── audio/                  # TTS 路由、三级强制对齐、30Hz 口型、BGM 节拍分析、48kHz 微音效
│   ├── engine/                 # 时间轴、空间图谱与 V15 导演引擎、风控校验器、封面与四平台文案导出器
│   └── renderer/               # 无头 Chromium 多进程管道、180° 快门采样、保守可见性内容哈希缓存
├── web/                        # Web 导演台前端 + Canvas2D 核心引擎 + 离线 Three.js + 10+ 原创舞台
├── assets/                     # 角色立绘包、版画插画、32 套安全审计剪影、教学 GLB、Foley 音效库
├── presets/                    # 36 份内置可运行样片剧本库
├── episodes/                   # 完整归档成片工程（含高考篇音画与判分演示）
├── tests/                      # 43 个测试文件、217 项自动化单元测试
└── .agents/skills/             # 统一视频制作 Skill（cineloom-video，支持 Codex/Agent 直接加载）
```

</details>

---

## 文档导航

- **权威能力与盘点**：[全量功能清单（代码真相源）](docs/FEATURES.md) · [现有能力与选片指南](docs/CAPABILITIES.md)
- **进阶玩法与规范**：[V12 导演台与空间批注](docs/DIRECTOR_V12.md) · [V11 空间图谱](docs/ATLAS_MOTION.md) · [V10 动效规范](docs/MOTION_V10.md) · [空间白板](docs/SPATIAL_BOARD.md) · [剧本字段 DSL](docs/scene_dsl.md)
- **演进与 Agent 协作**：[版本升级记录](docs/UPGRADE_HISTORY.md) · [Agent 工程协作指南](AGENTS.md)

---

## 开源协议与素材版权声明

- **引擎代码**：基于 [MIT License](LICENSE) 开源。
- **内置角色立绘素材**：`assets/character_packs/` 下的社区角色插画**不适用 MIT 许可**，使用或二次分发前请严格遵循各目录注明的原作者署名、来源链接与非商业使用条款：
  - [日系清透平涂日常库（15 角色 34 图）](assets/character_packs/jp_daily/README.md)
  - [无脸立绘合集（14 角色 28 图）](assets/character_packs/faceless/README.md)
  - [茶话会漫画图集](assets/character_packs/tea/README.md)
