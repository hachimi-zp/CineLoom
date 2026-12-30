<div align="center">

# CineLoom · 影织

**声明式 2.5D / 3D 电影级动效与竖屏短视频引擎（V12）**

用一份 JSON 剧本确定性编排 AE 级曲线动效、2.5D 共享空间白板、11+ 套原创竖屏视觉舞台、15 位日系角色立绘、微音效与多引擎旁白，一键输出 **16:9 横屏**、**9:16 手机安全区竖屏**、**3:4 海报封面** 及 **多平台发布文案包**。

[![Version](https://img.shields.io/badge/CineLoom-V12-6366F1?style=flat-square)](docs/DIRECTOR_V12.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square)](pyproject.toml)
[![Tests](https://img.shields.io/badge/Unit%20Tests-200%20Passing-10B981?style=flat-square)](tests/)
[![License](https://img.shields.io/badge/Code%20License-MIT-F59E0B?style=flat-square)](LICENSE)

[现有能力与选片指南](docs/CAPABILITIES.md) · [升级记录](docs/UPGRADE_HISTORY.md) · [快速开始](#快速开始) · [核心能力](#核心能力全景) · [原创舞台矩阵](#原创舞台引擎与样片索引) · [角色立绘库](#角色立绘库与骨骼驱动) · [命令行速查](#命令行与自动化工作流) · [换机交接](docs/SESSION_HANDOVER.md)

<br>

![CineLoom 动画示例](docs/preview/demo_reel.gif)

</div>

---

## 核心能力全景

**[V12 导演台与空间批注](docs/DIRECTOR_V12.md)** · [六秒纸面动效示例](presets/v12_card_graphics.json)展示圈划、数字、进度条和盖章怎样跟随卡片抬起、转正、落回。[实验室](presets/v12_lab.json)有七种教学道具。[现有能力](docs/CAPABILITIES.md)按镜头查预设，[升级历史](docs/UPGRADE_HISTORY.md)按版本查来源。

```sh
python cineloom.py --script presets/v12_card_graphics.json --review --aspect 16:9 --fps 60 --out-name paper_review
python cineloom.py --script presets/v12_lab.json --aspect 16:9 --fps 60 --bgm-file none --out-name lab
```

**V11 空间图谱** · [显存预算样片预设](presets/v11_memory_budget.json)通过一组连续镜头演示读卡与对焦、显卡拆解、体素压缩和缓存流向。参见[词时间戳、人物动作和渲染用法](docs/ATLAS_MOTION.md)。

CineLoom 采用 **「HTML5 Canvas2D 确定性渲染 + 无头 Chromium 多进程并发 + FFmpeg 演播室级混音」** 架构，天然兼顾 **Web 导演台可视化精调** 与 **AI Coding Agent（Codex / Claude Code / Antigravity）自动化生产** 双形态。

### 1. V10.0 丝滑动效与 60fps 快门模糊内核
- **AE 双数字贝塞尔曲线引擎（`aeEase(X, Y)`）**：内置 5 大高频电影动效预设——`ae_snap`（100/100 爆裂急停）、`ae_charge`（100/33 蓄力弹射）、`ae_glide`（33/100 优雅滑入）、`ae_cue_out`（0/100 干脆离场）、`ae_drop_in`（100/0 砸落定格），支持任意 `X/Y` 或 `cubic-bezier(...)` 及实时速度函数 `sampleCurveVelocity`。
- **180° 快门自适应动态模糊**：支持 `24 / 30 / 60 fps` 渲染与 `0°–360°` 快门角多子帧采样（`--shutter-angle 180 --shutter-samples 5`），静止帧自动单次绘制零额外开销，高速运镜自动拉出胶片级拖影。
- **动量峰值匹配切镜转场**：内置 `whip_pan_left`、`whip_pan_right`、`zoom_match`、`slide_match_up` 等峰值动量转场，在速度峰值点完成无痕接力切镜。
- **动效体检与调试 HUD**：`--validate` 自动校验曲线规范与 70/20/10 对比度；`--snapshot --debug-motion` 在关键帧上叠加实时速度曲线 $v(t)$、快门角与子帧采样数。详见 [docs/MOTION_V10.md](docs/DIRECTOR_V12.md)。

### 2. V10.0 共享 2.5D/3D 空间白板（`spatial_board`）
- **连续空间、跨幕无硬切**：相邻分幕共用同一 `world` 纸艺网格世界（`paper_studio` / `slate_lab` 70/20/10 配色），通过绝对时间镜头轨在任意节点间丝滑推拉摇移，同时保持确定性随机访问与多进程并发渲染。
- **多形态空间组件**：支持 Unified Parent `Δt=0` 卡片（`card`）、章节时间轴（`timeline_node`）、3D 立体倍率柱块（`bar_3d`）、实时速度曲线演示盒（`curve_plot`）、连线动画（`edges`），以及带底座与阴影的 **AI 娘 2.5D 亚克力立牌（`character_standee`）**。详见 [docs/SPATIAL_BOARD.md](docs/SPATIAL_BOARD.md)。

### 3. 五层电影景深矢量引擎与纪实 HUD
- **五层电影景深架构**：光源层（月晕 / 门缝体积光 / 16 道旋转放射光束） → 视差远山云层 → 动态叙事物件（摇晃航船、斜落细雨、逐一熄灭冒烟的水灯、振翅飞鸟、分形树、羽毛笔手稿） → 前景纯黑大剪影 / 全彩立绘 → 粒子氛围与竖排烫金书法。
- **纪实动态 HUD 与 3D 机械翻页时钟**：内置四角取景框线、顶部章节进度条、实时跳动 `FRAME` 帧号、3D 物理机械翻页年份时钟（仅变动数位执行上下翻落与落牌微震），以及底部厚黑描边 + `【关键词】` 高亮字幕。

| 16:9 横屏电影感 | 9:16 竖屏安全区 | 3:4 竖版海报封面 |
| :---: | :---: | :---: |
| <img src="docs/preview/07_hybrid_bamboo_rain.jpg" width="440" alt="沙湖骤雨横屏"> | <img src="docs/preview/09_vertical_9x16_rain.jpg" width="142" alt="竖屏雨景"> | <img src="docs/preview/06_hybrid_sushi_cover.jpg" width="186" alt="定风波封面"> |

### 4. 演播室级音频、自动卡拍与微音效管线
- **48kHz 立体声微音效引擎（`src/audio/micro_sfx.py`）**：内置 8 种程序化微音效（`whoosh_fast`、`whoosh_soft`、`card_pop`、`ui_tick`、`shutter_snap`、`chime_hit`、`sub_drop`、`riser_short`），在甩镜、相机位移、节点入场时自动触发，亦支持按能量峰值自动对齐外部 WAV/MP3。
- **BGM 自动节拍与高潮 Drop 窗口分析**：`--detect-beats <audio> --target-dur 35` 基于 1 秒滑动 RMS 能量曲线自动识别 BPM、小节线并输出 **Top 3 推荐 `bgm_start` 窗口**，让前 8 拍 Hook 精准踩进音乐 Drop。
- **多引擎自然配音与混音母带**：无缝路由 Seed-Audio-1.5 / 豆包语音 / Edge-TTS / 外置干声，配备三层强制对齐（原生词边界 → Whisper → NumPy VAD 气口吸附）、人声侧链闪避（Sidechain Ducking）、金句区间空间大厅混响（`is_quote_climax`）与 `-14 LUFS` 平台响度标准化。

### 5. Web 导演台 V10 与工程化加速
- **本地 Web 导演台（`http://127.0.0.1:5188`）**：支持分幕拖拽构图、实时音画预览、AE 动效速度山峰图、「分析 BGM 卡点」一键填参、微音效实时试听、多款专用舞台检查器与 34 张日系立绘缩略图直插。
- **高稳定并发渲染与增量缓存**：支持多 Worker 无头 Chromium 并行渲染、`--no-gpu` 开关与 Windows 单分片独立软件回退重试；按内容哈希执行单幕增量缓存（`--only-scenes 3,4` 仅重渲改动分幕）；`--snapshot --scene 3,5` 实现 2 秒级单幕视觉自检。
- **发布自动化闭环**：静态校验器自动执行 **6.5s 静态长镜头预警** 与 **全域营销词扫描**，渲染结束后自动导出 `.srt` 字幕及适配小红书 / 抖音 / 微信视频号 / B站的 `publish_copy.md` 多平台发布文案包。

---

## 原创舞台引擎与样片索引

除经典五层景深引擎外，CineLoom 内置十余套面向 **9:16 手机安全区（`x ∈ [8%, 92%]`, `y ∈ [15.5%, 78%]`）** 与 **3:4 竖版封面** 深度定制的原创舞台模块，杜绝“套壳复用”：

| 舞台引擎 (`composition.*`) | 视觉风格与核心演出 | 内置可跑样片 |
| --- | --- | --- |
| 混合舞台 | 14 秒短片，依次展示双人立牌、人物对话、漫画和白板柱图 | [两个人画画，能快一倍吗？](presets/parallel_pens.json) |
| `dialogue_stage` | [定时对话](docs/dialogue_stage.md)、干声唇动、手势与数据卡 | [涨跌各一半](presets/claude_dialogue.json) |
| `dialogue_stage.layout = comic` | [四格漫画](docs/comic.md)、气泡、拟声字和整页回顾 | [三万字的结论](presets/tea_comic.json) |
| `space_stage` | [空间信息图](docs/space.md)、共享相机、GLB 模型拆解和角色立牌 | [GPU](presets/space_gpu.json) · [双人版](presets/space_presenters.json) |
| `spatial_board` | V10 2.5D/3D 纸艺共享空间白板、跨幕连续运镜、亚克力立牌、3D 柱块 | [spatial_board_demo.json](presets/spatial_board_demo.json) |
| `hallucination_lab` | 支持暗黑测谎仪与 `style: "cute"` 马卡龙日系手账双画风（拍立得纸胶带立绘、假引用红笔划掉、人类 vs AI 对比） | [hallucination_lab.json](presets/hallucination_lab.json) |
| `arena_cards` | 深空星盘 RPG 六维雷达能力卡牌与一句话选型矩阵 | [arena_cards.json](presets/arena_cards.json) |
| `chinese_room` | 东方胡桃木密室光影、门缝递纸条、汉字→编码棱镜洪流、暖金/冷蓝大特写、孤灯逐句浮现 | [chinese_room.json](presets/chinese_room.json) |
| `agi_ladder` | L1→L5 破云升空高空高度计、晨雾→晴空→晚霞→深空平流层渐变 | [agi_ladder.json](presets/agi_ladder.json) |
| `debate_ring` | 高能霓虹辩论擂台、漫画抢麦气泡、双阵营闪电 VS 交锋 | [ai_debate_ring.json](presets/ai_debate_ring.json) |
| `midnight_chat` | 03:00 深夜手机微光聊天窗、「新建对话」记忆化作漫天金星尘消散（原生适配人声+字幕安全区） | [midnight_chat.json](presets/midnight_chat.json) |
| `sensory_prism` | 日光白金水晶棱镜折射、实时扩散去噪画海景、五感解锁画廊 | [sensory_prism.json](presets/sensory_prism.json) |
| `print_stage` + `puppet` | 版画叙事分屏 + 六动作分层关节木偶引擎（`offer / reach / pick / victory / present / read`） | [last_pearl_motion.json](presets/last_pearl_motion.json) |
| `hybrid`（V10 动效 / 经典 2.5D） | AE 曲线快门样片、经典古诗词 / 历史人物五层电影景深短片 | [motion_v10.json](presets/motion_v10.json) · [sushi_dingfengbo_hybrid.json](presets/sushi_dingfengbo_hybrid.json) |

---

## 角色立绘库与骨骼驱动

仓库内置多套高一致性透明底角色立绘与分层骨骼工具，开箱即可直接编排进任意舞台：

- **日系清透平涂日常库（`assets/character_packs/jp_daily/`）**：收录 **15 位 AI 娘、34 张 1024×1536 真透明 RGBA PNG**（学生装 + 日常常服，涵盖 GPT、Claude、Gemini、DeepSeek、MiMo、Kimi、MiniMax、Qwen、Grok、GLM、Seed、Hunyuan、Llama、Mistral、文心一言）。详见 [jp_daily/README.md](assets/character_packs/jp_daily/README.md)。
- **无脸立绘合集（`assets/character_packs/faceless/`）**：统一归档 **14 位角色、28 张无脸立绘与道具**（[`pearl/`](assets/character_packs/faceless/pearl/README.md) 11 张、[`zipzippipe/`](assets/character_packs/faceless/zipzippipe/README.md) 16 张、[`wenxin/`](assets/character_packs/faceless/wenxin/README.md) 1 张），详见 [faceless/README.md](assets/character_packs/faceless/README.md)。
- **V7.1 分层骨骼与三视图自动绑骨**：支持 `cineloom.py --rig-sheet` 将社区三视图自动拆分为正面/侧面/背面并绑定风吹发丝、衣摆与比例自适应缩放骨骼；[动作引擎 `puppet.js`](web/stage/puppet.js) 支持自定义关节 `pivot`、遮挡补色与道具发光锚点。

| MiMo · 校服 | GPT · 常服 | Claude · 校服 | DeepSeek · 校服 |
| :---: | :---: | :---: | :---: |
| <img src="assets/character_packs/jp_daily/mimo_school.png" width="160" alt="MiMo"> | <img src="assets/character_packs/jp_daily/gpt_casual_knit.png" width="160" alt="GPT"> | <img src="assets/character_packs/jp_daily/claude_school_think.png" width="160" alt="Claude"> | <img src="assets/character_packs/jp_daily/deepseek_school_blazer.png" width="160" alt="DeepSeek"> |

---

## 快速开始

### 环境要求
- **Python 3.10+**
- 本地已安装 **Chrome、Edge 或 Chromium**（无需手动下载 FFmpeg，依赖中的 `imageio-ffmpeg` 会自动提供）

### 安装与启动 Web 导演台

```bash
git clone https://github.com/hachimi-zp/CineLoom.git
cd CineLoom
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

python -m pip install -r requirements.txt
python app.py
```

启动后浏览器打开 `http://127.0.0.1:5188` 即可进入 **Web 导演台 V10**（Windows 亦可直接双击 `启动工作台.bat`，macOS / Linux 可运行 `./start_studio.sh`）。

> 如需配置 Seed-Audio / 豆包语音 / LLM 导演脚本生成，请复制 `.env.example` 为 `.env` 填入密钥；如需本地 Whisper 强制对齐，额外执行 `python -m pip install -r requirements-align.txt`。

### 30 秒出片示例

```bash
# 在同一条时间轴检查四种画面和微音效
python cineloom.py --script presets/parallel_pens.json --snapshot --aspect both --fps 60
python cineloom.py --script presets/parallel_pens.json --aspect 16:9 --fps 60 --shutter-angle 180 --bgm-file none

# 1) 体验 V10.0 60fps 空间白板 + 180° 快门动态模糊 + 微音效
python cineloom.py --script presets/spatial_board_demo.json --validate
python cineloom.py --script presets/spatial_board_demo.json --snapshot --aspect 9:16 --debug-motion
python cineloom.py --script presets/spatial_board_demo.json --aspect 9:16 --fps 60 --shutter-angle 180 --bgm-file none

# 2) 体验 9:16 竖屏卡拍短片（含 3:4 封面与四平台发布文案包）
python cineloom.py --script presets/hallucination_lab.json --aspect 9:16 --workers 4

# 3) 体验经典五层电影景深双画幅一鱼三吃（16:9 + 9:16 + 3:4 封面）
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both
```

---

## 命令行与自动化工作流

```bash
# 盘点全部剪影、日系立绘包、Foley、BGM、天光与运镜枚举
python cineloom.py --list-assets --json

# 静态体检（时长节奏预警 + 全域违禁词 + V10 动效校验 + SVG 安全审计）
python cineloom.py --script presets/agi_ladder.json --validate --json
python cineloom.py --audit-svg --json

# 秒级单幕快拍 + 动效速度曲线调试叠层（改一幕 2 秒出图）
python cineloom.py --script presets/chinese_room.json --snapshot --aspect 9:16 --scene 3,5 --debug-motion

# 自动分析本地 BGM 的 BPM、小节线与 Top 3 推荐高潮 Drop 窗口
python cineloom.py --detect-beats path/to/music.mp3 --target-dur 35 --json

# 单幕增量重渲（未改动分幕自动命中内容哈希缓存，4~6 倍提速）
python cineloom.py --script presets/einstein_1905_miracle.json --only-scenes 3,4

# Windows 并发避坑（必要时禁用 GPU 上下文切换为软件渲染）
python cineloom.py --script presets/motion_v10.json --aspect 9:16 --fps 60 --no-gpu --workers 4

# 批量队列 + Series Kit 统一栏目母版连载批产
python cineloom.py --batch presets/einstein_1905_miracle.json presets/vangogh_starry_night.json --series-kit docs/series_kit.example.json

# 将三视图 PNG 自动切分并绑骨为 Multi-Pose HD 角色包
python cineloom.py --rig-sheet views.png --pack-char mychar --rig-mode hd
```

> 完整参数见 `python cineloom.py --help`，剧本字段规范见 [docs/scene_dsl.md](docs/scene_dsl.md)。兼容 Agent Skills 的客户端可直接加载 [cineloom-director](.agents/skills/cineloom-director/SKILL.md) 与 [AGENTS.md](AGENTS.md)。

---

## 项目结构

```text
CineLoom/
├── cineloom.py                 # 统一 CLI 入口（校验 / 快拍 / 并发压片 / 批产 / 节拍分析 / 绑骨）
├── app.py                      # 本地 Flask Web 导演台 V10（http://127.0.0.1:5188）
├── src/
│   ├── audio/                  # TTS 路由、三层强制对齐、BGM 节拍与 RMS Drop 分析、微音效与氛围音景
│   ├── engine/                 # 时间轴、舞台组装器、封面构建器、空间白板、校验器、发布文案导出器、V7.1 绑骨
│   └── renderer/               # 无头 Chromium 多进程并发管道、180° 快门采样、单幕快拍、内容哈希缓存
├── web/
│   ├── index.html              # Web 导演台前端（AE 曲线面板、微音效试听、BGM 卡拍、立绘库直插）
│   └── stage/                  # Canvas2D 渲染核心（core / hybrid_engine / spatial_board / 10+ 专用舞台 / puppet）
├── assets/
│   ├── character_packs/        # jp_daily (有五官 15 角色 34 图) / faceless (无脸合集 14 角色 28 图)
│   ├── editorial/              # 版画插画、空间白板矢量贴图、中文屋与历史人物素材
│   ├── silhouettes/            # 32 套内置分层矢量剪影（全部通过 SVG 安全与骨骼审计）
│   └── sfx/                    # 免费 Foley 音效库
├── presets/                    # 20 套开箱即用的公开样片剧本（自定义本地脚本可保存为 *.local.json）
├── docs/                       # V10 动效指南、空间白板手册、DSL 规范、跨机交接文档
└── tests/                      # 200 项自动化单元测试（含真实 Chromium 安全区与动效像素探针）
```

---

## 测试与质量保障

```bash
# 运行全部 200 项自动化单元测试
python -m unittest discover -s tests -v

# 运行全部 32 项内置剪影 SVG 安全与骨骼结构审计
python cineloom.py --audit-svg --json
```

---

## 开源许可与素材署名

- **代码许可**：本项目全部引擎、导演台与脚本代码采用 [MIT 许可](LICENSE)。
- **离线渲染依赖**　空间信息图按需加载本地 Three.js，见 [MIT 许可](tools/space/THREE-LICENSE.txt)。
- **角色立绘声明**：`assets/character_packs/` 下的角色插画**不适用 MIT 许可**，请严格遵循对应目录的原作者署名、来源链接与非商业使用条款：
  - [茶话会漫画图集与署名](assets/character_packs/tea/README.md)
  - [日系清透平涂日常库（15 角色 34 图）](assets/character_packs/jp_daily/README.md)
  - [无脸 AI 娘立绘合集（14 角色 28 图：pearl / zipzippipe / wenxin）](assets/character_packs/faceless/README.md)
