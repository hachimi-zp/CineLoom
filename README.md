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

## 分层动画与拍点剪辑

在[本地导演台](#2-启动-web-导演台推荐)选择「按拍切镜」，上传配乐后点击「检测并应用拍点」，再为每一幕设置拍数。点击「音画同步试听」检查节奏。若已有手工校准的拍点，请先保存剧本副本，重新检测或手动调整 BPM 会替换原时间标记。

- **剪辑**　`beat_times` 按秒记录严格递增的拍点，`beats` 决定每幕跨几拍。首拍前的引子计入第一幕，最后一个标记之后按 BPM 延伸。没有拍点列表时可用固定 BPM 或 `duration_sec`。
- **构图**　`composition.print_stage.layout` 可选片头 `title`、远景 `orchard`、手部特写 `macro`、举果近景 `victory` 和双人分屏 `split`。分屏依次读取两张角色图，其他布局读取第一张。封面可设置 `cover.theme` 为 `print_stage`，再用 `cover.hero_asset` 指定本地图片。
- **竖屏**　全幅背景可用 `background_image.vertical.focus_x` 指定焦点，0 对应最左端，1 对应最右端。用 `editorial_quote.vertical` 单独设置竖屏字幕换行、字号和暗底高度。可参考[内置《最后一颗明珠》](presets/last_pearl_v80_beat_sync.json)。
- **缓存**　同名替换角色包、背景、羽毛笔或群像后，渲染器按文件内容更新对应分幕缓存。

### 怎样把动作复用到下一条视频

| 使用场景 | 可以沿用 | 需要调整 |
| --- | --- | --- |
| 同一张人物图，换文案、配乐或视频 | 复制原幕的 `composition`，包括 `assets[].puppet` | 改标题、引文和拍数。若只换景别，保留人物资产，修改布局 |
| 同一姿势，换动作 | 保留蒙版、关节和道具锚点 | 改 `puppet.action`，检查动作需要的图层是否齐全 |
| 换角色、姿势或裁图 | 沿用动作曲线和图层命名 | 按新原图重标轮廓、关节、遮挡补色和道具位置 |

在「导入 / 查看 JSON」中编辑剧本。把透明角色图放到 `assets/character_packs/` 下，`src` 使用相对 `assets/` 的路径。跨电脑复用时同时复制剧本和它引用的素材。仓库提供动画引擎、测试与内置版画预设。私人角色图、配乐、`presets/*.local.json` 样片剧本及渲染视频留在本地。

[动作引擎](web/stage/puppet.js)提供 `offer` 捧起、`reach` 伸手、`pick` 摘取、`victory` 举起、`present` 展示、`read` 阅读六种动作。手臂等主要动作按分幕进度播放，延长镜头会放慢动作。发丝、衣摆和翼膜按整片时间运动。动作能驱动已有图层，无法从单张图片自动推断新姿势或补画被挡住的部分。

**最小示例**　以下剧本使用仓库自带的羽毛笔演示如何让一个图层绕支点转动。保存到 `presets/pen.local.json`，无需另备角色图或音轨。

```json
{
  "title": "羽毛笔动作测试",
  "audio_mode": "silent",
  "hud": {"minimal": true},
  "scenes": [{
    "scene_id": "hybrid",
    "duration_sec": 3,
    "composition": {
      "print_stage": {"layout": "title", "title": "落笔之前"},
      "assets": [{
        "src": "editorial/quill_pen.png",
        "rig": false,
        "puppet": {
          "action": "read",
          "width": 600,
          "layers": [{
            "id": "hand",
            "box": [0, 0, 600, 669],
            "path": "M0 0 H600 V669 H0 Z",
            "pivot": [160, 560]
          }],
          "front": ["hand"],
          "prop": [24, 642]
        }
      }]
    }
  }]
}
```

```bash
python cineloom.py --script presets/pen.local.json --validate
python cineloom.py --script presets/pen.local.json --aspect 16:9 --bgm-file none --out-name pen
```

示例里的 `hand` 是动作控制的图层名。换成人物时，沿手臂外轮廓画 `path`，把 `pivot` 放在肘部，把 `prop` 放在手中道具的发光点。所有坐标都以原图左上角为原点，按 `width` 等比换算，`box` 依次为左、上、宽、高。

多图层角色按从前到后的顺序填写 `layers`。可用 `erase` 指定从底图挖去的轮廓，用 `fill` 补齐遮挡处，再把图层名分配到 `back` 或 `front`。例如耳坠层的 `parent` 可设为 `head`，让它随头部转动。移除 `puppet` 即可回到整张插画。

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

## V8.0 & V7.1 主要功能（节拍卡点 OP + 版画书卷引擎 + 高清头身比自动绑骨）

- **V8.0 BGM 节拍卡点引擎（`src/audio/beat_sync.py` + `audio_mode: "beat_sync"`）**：
  - 支持 `--detect-beats <audio>` 自动估算任意本地 MP3/WAV 的 BPM 与鼓点拍点（纯 NumPy 频谱通量，零 librosa 依赖）；
  - 内置无版权高燃旋律电音 OP 合成器（`synth_pv_electronic_bgm`，默认 124 BPM，支持自定义 `drop_beat` 爆发点），剧本分幕直接按 `"beats": 2 / 4 / 6` 毫秒级锁拍切镜。
- **V8.0 版画书卷视觉原语 & 内置历史版画库（`assets/editorial/`）**：
  - 开箱附带无眼三色扁平版画资产库（黎曼窗景、希尔伯特讲台、真实羽毛笔与欧几里得/欧拉/高斯/黎曼/希尔伯特/哈代/图灵+Bombe 机 7 位历史学者肖像），配合旗舰模板 [`presets/last_pearl_v80_beat_sync.json`](presets/last_pearl_v80_beat_sync.json) 即开即用；
  - 新增 `background_image`（全幅插画 Ken Burns 缓推）、`quill_manuscript.quill_src`（真实羽毛笔尖跟随公式笔画书写）、`editorial_quote`（书卷细宋体渐变暗衬逐字显现+署名）、`flash_card`（踩点年份/静默金句卡）以及支持定制肖像 `src` 的 `portrait_parade`。
- **V7.1 高清分层抠图自动绑骨 + 三视图切分 + 头身比自动缩放（`src/engine/vtracer_rig.py`）**：
  - `--rig-sheet` / `--rig-vtracer` 支持默认 `hd`（1440px 原画锐度分层 WebP-SVG + 发丝白洞精准剔除 + 2px 抗白边去污 + 16px 向内防撕裂补边）与 `flat`/`cel`/`raw`（Rust VTracer 纯矢量）；
  - 入包时自动测量头冠→鞋底与脸部头身比（区分 `adult` 成女 / `teen` 少女 / `chibi`），多角色同台默认按体格比例自然高矮并齐地平线，正/侧/背三视角锁定同一身高。
- **大体积多资产并行渲染稳态优化**：`video.py` 与 `snapshot.py` 统一改为 `file://` 本地文件载入舞台，彻底消除 macOS 多路并发 WebSocket `ENOBUFS` 缓冲溢出。
- **Agent 接手开发文档**：仓库根目录已提供 [`AGENTS.md`](AGENTS.md)，适配 Codex / Claude Code / Antigravity 等编程 Agent 快速接手架构、命令与红线规范。

---

## V7.0 核心能力（纯矢量多姿态 AI 娘演员引擎 + OP 电影特效 + 高信息密度融合）

- **纯矢量多姿态关节动画演员引擎（`web/stage/actor_engine.js` · 彻底告别静态贴图）**：
  - 将「角色造型」与「全身/半身关节姿态」解耦，基于社区主流 AI 娘二创人设（`claude` 星芒圣女、`gpt` 银白龙娘、`gemini` 星芒猫娘、`deepseek` 蓝鲸女仆）与 8 位历史学者 3/4 侧颜版画肖像（`scholar`：`euclid`/`euler`/`gauss`/`riemann`/`hilbert`/`hardy`/`turing`/`einstein`），全部采用无眼三色扁平矢量贝塞尔曲线实时绘制。
  - 同一角色可在不同分镜无缝切换真实动作与道具：`stand_lantern`（捧发光星仪提灯）、`climb_pick`（踩梯伸手摘金果+挎果篮）、`hero_apple`（正面展翼高举金果）、`hold_book`（双手捧烫金星芒典籍）、`present`（展翼摊手对峙）、`write_desk`（伏案执羽毛笔）、`podium_speech`（讲台举手演讲），长发波浪、龙翼扇动、裙摆与手指均实时关节驱动。
- **程序化史诗叙事原语 & OP 视觉冲击（`story_primitives.js` + `cinema_fx.js`）**：
  - `fractal_tree`：6 层苍劲金色分形知识之树 / 数学之树（支持生长动画、树顶明珠同心环、果实标签与 `climb_zoom` 透视冲顶）；
  - `quill_manuscript`：倾斜泛黄羊皮纸 + 跳动烛台 + **实时跟随笔迹移动的矢量羽毛笔**逐字书写公式；
  - `wave_zeros`：临界线发光正弦波动态延伸 + 零点明珠逐个点亮 + 指数上标大数爆发（如 `10^13`）；
  - `portrait_parade`：历史群像快切（自带斜切莫兰迪色带、背景金树、年代/定理/进度点）；
  - `diagonal_split` & `diagonal_slash`：刀锋斜切双阵营对决分屏（原生接入实时关节 AI 娘，16:9/9:16 双画幅自适应）与闪光斜切转场，叠加 `sunburst_rays` / `volumetric_beams`。
- **高信息密度视觉叙事层（V6.5 深度融合 · 电影氛围 × 信息密度）**：
  - **画内动态标注与古籍卷轴（`overlays`）**：支持 `big_stat`（大字滚动计数+脉冲环）、`callout`（画内分栏金句+手绘红圈/下划线/划掉/弧形字）、`scroll_card`（宣纸卷轴或暗色档案卡展开+自动红笔圈注原文重点词），全部支持 `on_keyword` 毫秒级触发。
  - **动态路径与关系绘制（`stroke_paths`）**：支持虚线/实线路线、方向箭头、发光笔尖、地图等高线及起终点打叉 `✕` / 打勾 `✓` / 标点动画。
  - **程序化群体阵营与量化对比（`crowd_sim` & `compare`）**：支持 10–150 人微缩剪影在 `scatter` / `grid` / `ring` / `split` 间平滑迁移、按比例阵营染色（赞成金/反对红/观望灰）、举手表态与 `+N` 阵营转化高亮环；内置柱/筹码/米碗 3 种量化对比组件。
  - **多色阵营点色 & 可选无口播节拍模式**：支持 `accent_color` 为披风/旗帜/领巾局部点色；支持 `audio_mode: "bgm_only"` 显式时长无口播卡点与 `hud.minimal` 极简无边框画布。
- **半程序化 2.5D 混合渲染引擎（P0 + P2）**：
  - **2.5D 视差虚拟摄像机**：支持 `dolly_in` / `dolly_out` / `pan_right` / `pan_left` / `crane_up` / `drift_handheld` 7 种运镜，按纵深分层施加视差系数（天空 `0.22x` → 远山 `0.55x` → 中景 `1.0x` → 前景 `1.36x`）。
  - **路径关键帧（Path Motion）+ 局部 SVG 分层骨骼（Layered SVG Rig）**：支持任意资产声明 `path: {from, to}` 或多点 `keyframes` 平滑穿行画面；SVG 内的语义 `<g id="cloak|flame|wheel|flag|sail|foliage|wing|exhaust">` 分组自动叠加披风飘动、烛火闪烁、车轮旋转与羽翼扇动。
  - **电影后处理与镜头转场**：内置分层景深虚化（DOF）、确定性 35mm 电影颗粒（Film Grain）、暖色大气辉光，以及 `crossfade` / `light_leak`（暖金光晕）/ `dip_black` / `horizontal_wipe` 转场。
  - **32 款跨题材通用剪影库 + 照片一键去底剪影化**：内置古风/科学航天/现代都市/历史建筑/自然意象共 32 个矢量剪影（含 14 个分层骨骼资产），并支持 `--silhouettize` 或 Web 上传普通 JPG/PNG 自动去底剪影化入库。
  - **16:9 + 9:16 响应式双画幅 + 4 套字幕排版**：支持经典描边（`cinema`）、同步语速逐词高亮（`karaoke`）、古风竖排印章（`vertical_seal`）与高潮大字金句卡（`kinetic_card`）。
- **单幕增量缓存 & 电影级声学混音（P0）**：
  - **单幕内容哈希缓存与局部重渲**：按幕计算确定性内容指纹并缓存中间分片，修改第 N 幕时仅重渲改动幕并无损拼接（`--only-scenes 3,4`），微调迭代提速 **4–6 倍**。
  - **广播级混音与内置零版权 Foley 采样**：`assets/sfx/` 开箱内置雨/风/雷/翻页/低频冲击波 5 套轻量声学 Foley 采样；混音链自动开启 **人声侧链闪避（Sidechain Ducking）**、金句大厅混响与 **`-14 LUFS` 平台响度标准化**。
- **一键发布包、批量连载与 AI 导演（P1 + P2）**：
  - **一键发布包**：每次渲染自动附带 `.srt` 外挂字幕 + 抖音/视频号/小红书/B站多平台发布文案与章节空降时间码（`publish_copy.md` / `.json`）。
  - **批量队列 & 系列母版（Series Kit）**：支持 `--batch` + `--series-kit` 统一锁死系列品牌、水印角标、字幕样式与自动期号，一次排队压制多期连载。
  - **AI 导演 + SVG 自动体检器**：直连任意 OpenAI 兼容模型或零密钥导出完整 V6 Prompt；新增 `--audit-svg` / `--validate` 保障 Agent 与人类手绘 SVG 一次过检。
- **V6 本地 Web 导演台（`app.py`）**：
  - 16:9 / 9:16 / 3:4 三画幅切换、**1:1 音画同步配音试听**、时间轴彩色 Cue 标点与无弹窗踩点器、画布鼠标直接拖拽缩放、照片上传自动剪影化、单幕增量缓存与批量队列弹窗。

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

### 2. 启动 Web 导演台（推荐）

```bash
./start_studio.sh    # macOS / Linux（Windows 可直接双击 启动工作台.bat 或运行 python app.py）
```

### 3. 命令行一键渲染与 AI 生成

```bash
# 1) 一鱼三吃 + 自动输出发布包（16:9 + 9:16 + 3:4 封面 + .srt 字幕 + 多平台文案）
python cineloom.py --script presets/einstein_1905_miracle.json --aspect both

# 2) 单幕局部重渲染（仅重渲第 3、4 幕，其余幕 0ms 复用磁盘缓存）
python cineloom.py --script presets/einstein_1905_miracle.json --only-scenes 3,4

# 3) 批量队列 + Series Kit 系列母版（统一栏目标/水印/自动期号）
python cineloom.py --batch presets/einstein_1905_miracle.json presets/vangogh_starry_night.json --series-kit docs/series_kit.example.json

# 4) 普通照片/AI 图一键去底剪影化入库
python cineloom.py --silhouettize portrait.jpg --out-asset hero_custom --cutout-mode silhouette

# 5) Agent / 人类通用自检原语：盘点资产 → SVG 体检 → 静态校验 → 秒级关键帧快拍
python cineloom.py --list-assets --json
python cineloom.py --audit-svg --json
python cineloom.py --script presets/vangogh_starry_night.json --validate --json
python cineloom.py --script presets/vangogh_starry_night.json --snapshot --aspect both --json

# 6) 一句话 AI 导演生成 / 零 API 导出完整 Prompt
python cineloom.py --generate "爱因斯坦 1905 奇迹年" --aspect both
python cineloom.py --dump-prompt "梵高在圣雷米疗养院画下《星空》"

# 7) V8.0 卡拍版画 OP 渲染与外部 BGM 节拍检测
python cineloom.py --script presets/last_pearl_v80_beat_sync.json --aspect 16:9
python cineloom.py --detect-beats /path/to/bgm.mp3 --json

# 8) V7.1 本地三视图自动切分绑骨（HD 分层骨骼 + 头身比体格自动测量）
python cineloom.py --rig-sheet /path/to/3view_sheet.png --pack-char mychar --rig-mode hd
```

### 常用命令行参数

| 参数 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `--script` | 剧本 JSON 路径 | `presets/sushi_dingfengbo_hybrid.json` |
| `--list-assets` | 列出全部剪影、Foley、天光、运镜、转场、字幕样式与骨骼枚举 | `false` |
| `--validate` | 静态校验剧本结构、时长、SVG 体检与 `on_keyword` 命中 | `false` |
| `--audit-svg` / `--fix-svg` | 对 `assets/silhouettes/` 全部 SVG 做质量安全体检与一键规范化 | `false` |
| `--snapshot` | 几秒拍出全片各幕关键帧 + 3:4 封面（供看图自检构图） | `false` |
| `--only-scenes` | 仅重渲指定分幕并复用其余幕缓存（1-based，如 `3` 或 `2-4`） | 空 |
| `--no-cache` / `--clear-cache` | 关闭本次增量缓存 / 清空磁盘分幕缓存 | `false` |
| `--silhouettize` | 普通图片/AI 图一键去底剪影化入库（配 `--cutout-mode` / `--out-asset`） | 空 |
| `--batch` / `--series-kit` | 多剧本批量连载渲染 + 系列母版覆盖 | 空 |
| `--aspect` | 画幅：`16:9` / `9:16` / `both`（横屏+竖屏+封面一鱼三吃） | `16:9` |
| `--workers` | 并行无头浏览器渲染路数（`0`=自动按核数与帧数决定，`1`=单路） | `0` |
| `--tts` / `--audio` / `--align` | 配音路由、外置干声与三层强制对齐策略 | `auto` |
| `--no-duck` / `--no-loudnorm` | 关闭人声侧链闪避 / 关闭 `-14 LUFS` 平台响度标准化 | `false` |
| `--json` | 以机器可读 JSON 输出结果（Agent Skill 友好） | `false` |

详细图层、运镜、关键词踩点与 Foley 采样语法见 [`docs/scene_dsl.md`](docs/scene_dsl.md)。

---

## 项目结构

```text
CineLoom/
├── .agents/skills/cineloom-director/  # 标准 Agent Skill（SKILL.md + V6 DSL/SVG 骨骼速查）
├── .github/workflows/ci.yml           # GitHub Actions CI（单测 + 全预设校验 + SVG 体检）
├── pyproject.toml                     # PEP 621 打包入口（cineloom / cineloom-studio）
├── AGENTS.md                          # Codex / AI 编程助手接手指南（架构、命令、DSL 协议与规范）
├── cineloom.py                        # V8.0 统一命令行主入口（卡拍/绑骨/增量缓存/剪影化/批量队列/体检）
├── app.py                             # 本地 Web 导演台后端（Flask, 5188）
├── start_studio.sh / 启动工作台.bat    # macOS/Linux 与 Windows 一键启动脚本
├── assets/
│   ├── editorial/                     # V8.0 无眼三色扁平版画库（黎曼窗景、希尔伯特讲台、羽毛笔与 7 位历史学者）
│   ├── characters/                    # V7.0 纯矢量萌系分层骨骼角色 SVG（claude / gpt / gemini / deepseek）
│   ├── silhouettes/                   # 32 款跨题材电影剪影资产库（含 14 款分层骨骼 SVG）
│   └── sfx/                           # 开箱内置 5 套零版权 Foley 采样（rain/wind/thunder/clock/boom）
├── presets/
│   ├── last_pearl_v80_beat_sync.json  # V8.0 旗舰模板：124 BPM 版画卡拍 OP（内置历史学者版画，可插拔角色包）
│   ├── ai_girls_riemann_op.json       # V7.0 旗舰样片：《最后一颗明珠》9 幕纯矢量多姿态 AI 娘复刻
│   ├── thought_experiment_bridge.json # 高信息密度思想实验：百人修桥博弈（V6.5 全特性标杆）
│   ├── sushi_dingfengbo_hybrid.json   # 古风名言：苏轼《定风波》
│   ├── einstein_1905_miracle.json     # 科学纪事：爱因斯坦 1905 奇迹年
│   ├── vangogh_starry_night.json      # 艺术传记：梵高与《星月夜》
│   └── v4_tagore_living.json          # 经典全程序化：泰戈尔
├── docs/
│   ├── series_kit.example.json        # Series Kit 系列母版配置模板
│   ├── scene_dsl.md                   # Scene DSL 与 2.5D 运镜/踩点文档
│   └── preview/                       # 16:9 / 9:16 / 3:4 实拍剧照与动图
├── src/
│   ├── config.py                      # 全局配置、天光/运镜/转场/字幕样式预设
│   ├── audio/                         # TTS 路由、三层强制对齐、情绪音景 + 内置 Foley 生成器
│   ├── engine/                        # 时间轴、校验器、发布包导出、SVG 体检/骨骼、照片剪影化、批量队列
│   └── renderer/                      # 跨平台浏览器、关键帧快拍、单幕增量缓存、多路并行 + 混音母带
├── web/
│   ├── index.html                     # 导演台（音画同步预览、拍点检测、竖屏取景、批量队列）
│   └── stage/                         # 模块化舞台引擎
│       ├── print_stage.js             # 插画分镜、道具光效与封面
│       └── puppet.js                  # 分层蒙版、关节运动与翼膜绘制
└── tests/                             # 自动化单元测试套件
```

---

## 运行测试

```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE). Copyright © 2026 hachimi-zp.
