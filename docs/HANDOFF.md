# CineLoom 当前交接 · V16 Phase 4 原生 GPU 加速后端（`--backend gpu`）

2027-01-02 · `feat/v15-campus-reloj` · 基线 `b0fafb7` · [使用说明](FEATURES.md#v16-gpu) · [路线图](V16_UPGRADE_ROADMAP.md)

## 游戏时优先用后台模式

本机是 Ryzen 7 9800X3D 和 RX 9070。旧版在 Windows 四路并行时指定 SwiftShader，浏览器里的 GPU 进程实际会消耗 CPU。已经移除多路强制 SwiftShader。当前在跑的旧进程不会热切换，重启导演台后下一次任务生效。

- 用户在打游戏时，命令行加 `--render-mode background`，导演台选「游戏后台」。单路软件绘制，给游戏保留 3D 资源，主视频继续探测 AMF。无需指定四路。
- 平时先用均衡模式和自动并行。需要极速时可加 `--render-mode fast --backend gpu`，先检查这个项目能否使用原生 GPU。含 `prompt_showcase` 的账单篇会回退 Chromium。回退后仍可用 RX 9070。
- 先用区间工具跑短段。检查旁边的 `.manifest.json` 中 `browsers` 的实际适配器和 Canvas 状态，以及 `encoder` 字段。以实测状态判断，不能只看任务管理器的进程名。用本机账单篇开头的 12 帧分别验证过 D3D11 和低优先级软件绘制，两种模式主视频都用了 `h264_amf`。这不是全片速度对比。

[参数和限制](FEATURES.md#render-budget) · [性能策略](../src/renderer/performance.py) · [回归测试](../tests/test_render_modes.py)

## V16 四阶段收官验收

V16 路线图全部 4 个阶段（Phase 1 `142db73` → Phase 2 `cd54bf3` → Phase 3 `b0fafb7` → Phase 4）均已落地并通过回归。五个受保护预设零改动，原有未跟踪目录 `episodes/reloj/line167/` 保持原状。Phase 4 审片与基准产物位于 Git 忽略的 `output/v16_phase4_demo/`：

| 文件 | 验收结果 |
| --- | --- |
| `reloj_46_gpu.mp4`、`reloj_46_gpu.manifest.json` | `presets/reloj_46.json`（46.25 秒，1080×1920，60 fps，2775 帧，180° 4× 快门采样，共 9489 子帧）。RX 9070 GPU 渲染 **17.26 秒**（预烘焙 4.55s + 合成编码 12.63s，160.75 fps），含封装 **18.14 秒**（153.01 fps）。 |
| `parity_gpu_vs_chromium.jpg`、`parity.json` | 10 个关键时刻（覆盖片头、立牌表演、3.05s 4× 快门模糊+前景尺穿越、四张历史卡、Claude/GPT 立牌与结尾）Chromium 与 GPU 并排对照：平均 **SSIM 0.9929**，最低 **SSIM 0.9897**，平均 MAE **0.719 / 255**，像素门禁全过。 |
| `benchmark_reloj_46.json`、`reloj_46_chromium_x264.mp4` | 完整基准对照：GPU（18.14s）对比 4 路 Chromium `libx264`（74.65s）提速 **4.12×**，对比 4 路默认 Chromium（623.41s）提速 **34.37×**。 |

新增 `src/renderer/{atlas_gpu,atlas_math,atlas_shaders}.py`、`src/renderer/atlas_bake.js`、`tests/test_v16_phase4_gpu_backend.py`；修改 `cineloom.py`、`src/engine/pipeline.py`、`src/renderer/scene_cache.py`、`tools/render_range.py` 及本交接与 `docs/FEATURES.md`。默认 `--backend chromium` 行为与缓存键 100% 不变；遇到未验证特性或无 OpenGL/ModernGL 环境时透明回退 Chromium。

## V16 Phase 3 · 防裁字封面与四平台草稿

2027-01-02 · `feat/v15-campus-reloj` · 基线 `cd54bf3` · [使用说明](FEATURES.md#v16-dispatch) · [路线图](V16_UPGRADE_ROADMAP.md)

## 交给 Antigravity 复核

修改留在工作区，未提交、未推送。五个受保护预设无差异，原有未跟踪目录 `episodes/reloj/line167/` 保持原状。以下审片材料均在 Git 忽略的 `output/v16_phase3_demo/`。

| 文件 | 复核重点 |
| --- | --- |
| `demo_16x9.mp4`、`demo_cover_16x9.png` | 2 秒，1920×1080，60 fps。取 Phase 2 的模拟报告与四轮柱图做横屏抽帧样本。 |
| `demo_cover_3x4_anticrop.png`、`cover_mobile_240.png` | 1080×1440，完整保留报告和图表两侧。另有同图标准文件名 `demo_cover_3x4.png`，供目录自动发现。 |
| `demo_cover_3x4_anticrop.json` | 原图标题 16.17∶1，手机缩图 19.33∶1，连续墨迹高度 25 px。左右和底部均 0 个危险像素。主画面灰度标准差 46.780，边缘强度 16.963。 |
| `publish_copy.json`、`dispatch_plan.json` | 四平台离线计划，示例定时 2027-01-03 11:40。复跑时改用有效未来时间。 |
| `pipeline_draft/manifest.json` | 另用 Phase 2 剧本跑通 12 秒 16:9、540p/24 草稿，实耗 36.42 秒。原横版封面保留，`cover_3x4_audit.ok` 为真。 |

修改 `cineloom.py`、`src/engine/{cover_builder,pipeline}.py`，独立模式和成片后处理共用一次抽帧、排版、缩图及像素质检。原 `src/engine/svg_audit.py` 直接运行时相对导入失败，已补独立入口，复用原审计逻辑。新增 `src/publish/{__init__,spec,driver}.py`、`tools/publish_dispatch.py`、`tests/test_v16_phase3_publish_and_cover.py`。沿用 exporter 文案结构、浏览器探测及本机 CDP，无新增强制依赖。文档更新在本页和 `docs/FEATURES.md`。

四路测试使用真实无头 Edge 与本地 aiohttp 服务器。服务器等四路请求到齐才下发表单。草稿 1.328 秒，复核 1.281 秒，验证视频、对应封面、正文、话题、分区、原创和定时字段。两轮均未触发发布，复核也未点击草稿。另测登录、草稿按钮缺失、混合危险文案和上传进度停在 35%。报告在 `output/_publisher_reports/`。模拟 Profile 在 `output/_publisher_profiles/<platform>/_mock/`，与真实登录隔离。

Python 3.12.10、Node 24.24.0 全量回归 298/298 通过（原 287 项与新增 11 项），耗时 108.711 秒，零跳过、零失败。直接执行 SVG 脚本和主 CLI 两条路径均为 32/32 通过。`git diff --check` 通过。

下一步由 Antigravity 看手机对照和审查代码，再决定是否提交。未访问真实登录后台，未上传至平台，未验证线上裁切提示或草稿回执。首次使用先核对离线计划和授权账号，再以 `review` 检查实际控件。若平台改版造成字段未确认，保留窗口人工处理。最终发布始终由创作者手动完成。

## V16 Phase 2 编辑部批注与同卡图表

2027-01-02 · `feat/v15-campus-reloj` · 基线 `142db73` · [功能与字段](FEATURES.md#v16-living-cards) · [路线图](V16_UPGRADE_ROADMAP.md)

## 交给 Antigravity 审片

Phase 2 已实现。改动留在工作区，未提交、未推送。保留原 5 个预设与 `episodes/reloj/line167/`。本地 `output/v16_demo/` 已忽略，包含以下审片材料。

| 文件 | 检查重点 |
| --- | --- |
| `living_cards_9x16.mp4` | 12.00 秒，1080×1920，60 fps，共 720 帧。运动期 180° 四采样。前半段在模拟报告上放大、荧光标记、圈数值、划线和加旁注。6 秒开始一次 glide，随后柱图变占比条再变折线。 |
| `frames/strip_living_cards.jpg`、`frames/living_*.jpg` | 从交付视频解码的九个时间点。6.2 秒正在移动，10.2 秒的数字仍在插值。 |
| `mobile_240_paper.png`、`mobile_240_morph.png` | 5.6 秒和 11.5 秒的手机读数检查。 |
| `living_cards_demo.json`、`paper_excerpt.png` | 模拟四轮缓存命中，36、60、96、48 次。两张卡均有示意标注。内置 atlas_tech 配乐，仅 6.5428 秒有一次轻风声。 |
| `seek_hashes.json`、`compat.json` | 3.4 秒和 8.4 秒跳走再返回，Chromium 的 RGBA 与 PNG 均逐字节一致。五个受保护预设的编译结果和各三张抽帧与基线一致。 |

新增 `src/engine/living_cards.py`、`web/stage/{ink_marks,morph_chart}.js` 和 `tests/test_v16_living_cards.py`。修改 `src/engine/{spatial_atlas,stage_builder,director_review,atlas_review}.py`、`src/renderer/scene_cache.py`、`src/audio/micro_sfx.py`、`web/stage/{spatial_atlas,study_sheet}.js` 及本交接和功能清单。增长报告通过已有的 `review_timeline` 读取统一来源检查。图表来源只有网址却没有日期时也会提示。

静态校验零错误，单幕超过 6.5 秒触发节奏提示。保留单幕以检查连续桌面移镜。增长报告没有主体空档、长停顿或缺失来源，母片抽检没有近空帧或长静止段。交付版音频经限峰，约 −14.1 LUFS，真峰值 −1.8 dBTP。

回归使用 Python 3.12 和 Node 24，287 项测试全部通过（含本阶段新增 11 项），无跳过。SVG 体检 32/32 通过。`git diff --check` 通过。完整差异见本地 `output/v16_demo/phase2.patch`，包括尚未跟踪的四个新文件。

Phase 2 的成片、九帧与手机缩图保留在原目录，供对照。

## V15 校园立绘与黎曼猜想竖屏版复现资料

2026-12-31 · V15.0.0 · [功能与参数](FEATURES.md) · [六部作品深度拆解](BILIBILI_SIX_FILMS_REVIEW.md) · [高考篇素材与复现](../episodes/gaokao/README.md) · [视频制作技能](../.agents/skills/cineloom-video/SKILL.md)

## 给 Gemini｜先看「08 → 零点」的 A/B 对照

保留 [31 秒原版](../presets/reloj_31.json) 和 [46.25 秒白色桌面版 A](../presets/reloj_46.json)。新增 [B 版预设](../presets/reloj_46_motion.json)。对照区间为 **18.00 至 22.80 秒**，这段只换了希尔伯特到哈代的移镜和落点动画。其他转场在区间外。请先给用户看过 A/B，再决定以后哪些选题沿用这套运镜。

- 制作机本地对照在 `output/reloj_motion/compare.mp4`，左 A 右 B。单列文件为同目录的 `A.mp4` 与 `B.mp4`。原曲、混音和 MP4 留在制作机。换机复现可按下方命令直接渲染两版。
- 下载仓库后，用浏览器打开[五步分镜导览](../episodes/reloj/archify/walkthrough.html)。[可编辑分镜](../episodes/reloj/archify/reloj.html) 按 Shift+E 修改。图上秒数对应原片，导览有独立的 18.99 秒时钟。
- 保留第一版白色网格桌面、黑线卡片、红绿重点和静态校园立绘。机位可以斜向越过桌面。角色只在内容需要时出现。

### 先看这 4.8 秒

| 正片时间 | 画面与验收重点 |
| --- | --- |
| 18.00–19.58 秒 | 先读完第 8 题。希尔伯特卡红圈中心为 (450,755)，实际要对准 8 的下半圈 (464,761)。 |
| 19.58–20.70 秒 | 1.12 秒移镜，切换中心在 20.0504 秒。移除同段前景尺，保留原风声。两个圆心分别投到同一个屏幕位置。 |
| 20.37 秒以后 | 哈代卡原本此时才开始出点。B 版先在 (450,850) 放一个零点，镜头落稳后让它跟随整列移动。到 22.80 秒应读清「无穷多个 ≠ 全部」。 |

先正常播放，再以 0.25 倍速看圆心。跳到 20.05 秒，再跳走、回来，画面应一致。在导演台展开「机位轨迹与落点」，用列表选第 10 个机位可落到 20.70 秒。看完再试第 14 个机位，纸带矩形过渡到奖金卡。

在项目根目录的虚拟环境执行。下列命令默认静音，持有配套成片或混音时可在每行末尾加 `--mix output/reloj_white/mix.m4a`。音乐与正式渲染见[本集说明](../episodes/reloj/README.md)。

```powershell
python tools/render_range.py presets/reloj_46.json 18 22.8 output/reloj_motion/rebuilt_A.mp4
python tools/render_range.py presets/reloj_46_motion.json 18 22.8 output/reloj_motion/rebuilt_B.mp4
```

### 已接入的升级

具体字段、兼容范围和例子见[功能清单](FEATURES.md#atlas-motion)。

| 优先级 | 现有实现 | 设计参考 |
| --- | --- | --- |
| P0 | 一幕内可用推进穿越、形状匹配、甩镜、前景遮挡、景深转换和拉远揭示。原预设不启用。 | [Motion Video Workflow](https://github.com/isaachang/motion-video-workflow/blob/main/docs/showcase/transitions-30s.mp4) |
| P1 | 论文截图可按矩形逐行放大圈注。本集使用矢量公式示意，未引用论文原页。 | [Notebook Video](https://github.com/hyt315/notebook-video) |
| P1 | 导演台按预览的真实机位画轨迹，点白点或列表跳转。首页保持原样。 | [Canvas Director](https://github.com/Haitang-Hub/Canvas-Director) |
| P2 | 临界线数学图解和按绝对帧取片段的试渲工具。 | [知识讲解示例](https://github.com/znyupup/knowledge-explainer-skill) · [Motion Studio](https://github.com/agentruntime-io/motion-studio) |

### Archify 分镜源文件

本次附带 [Archify 3.5.0](https://github.com/tt-a1i/archify/releases/tag/v3.5.0) 的两个独立 HTML 导出和[许可说明](../episodes/reloj/archify/licenses/)。图中连线仅表示讲解顺序，下排保留最初的试拍设计。预览用 1920×1080 的静音导览，竖屏画面、配乐和风声由 CineLoom 负责。

换机时可用[流程图源文件](../episodes/reloj/archify/reloj.workflow.json)和[导览源文件](../episodes/reloj/archify/reloj.story.json)离线重建。在项目根目录执行以下 PowerShell 命令，环境变量 `ARCHIFY_CLI` 指向官方发布包内的 `archify/bin/archify.mjs`。无需把它装成常驻技能。

```powershell
$demo = 'output/archify-review/demo'
New-Item -ItemType Directory -Force $demo | Out-Null
Copy-Item episodes/reloj/archify/reloj.*.json $demo
node $env:ARCHIFY_CLI render workflow "$demo/reloj.workflow.json" "$demo/reloj.html"
node $env:ARCHIFY_CLI story validate "$demo/reloj.story.json"
node $env:ARCHIFY_CLI story stage "$demo/reloj.story.json" "$demo/walkthrough.html"
```

图和导览是两个独立导出物。改完图要更新对应源文件并重新生成导览。图表不会自动修改 CineLoom 的镜头。此版 [Story Stage](https://github.com/tt-a1i/archify/blob/v3.5.0/archify/story/story-stage-runtime.js) 使用 1920×1080 画布，[Stage MP4 仅有画面](https://github.com/tt-a1i/archify/blob/v3.5.0/archify/references/story-authoring.md)。本次已验证本地编辑模式及全部五步跳转，暂不接入竖屏、配乐和风声的正式渲染流程。

## 当前交付记录

校园立绘更新基于 `1897e88`。P3-B 首批 3 张和第二批 9 张校服动作均已补齐，第三批补了 5 位角色共 10 张。`assets/character_packs/jp_daily/` 新增 40 张并修订 Gemini 3 张。拉取后可在浏览器中打开[本地图册](../assets/character_packs/jp_daily/index.html)查看新图及原图对照。仅制作机保留的完整压缩包为 `output/line_v15/CineLoom_Campus_43.zip`。

第二、三批增量包分别为 `output/line_v15/CineLoom_Campus_Addon_9.zip` 和 `output/line_v15/CineLoom_Campus_Addon_10.zip`。完整映射见 [poses.json](../assets/character_packs/jp_daily/poses.json)。已用 V15 预览编译器核对 15 位角色的全部 43 个动作路径。新 PNG 已逐项加入版本控制。原曲、成片和压缩包保留在制作机。

白色桌面扩展版使用 [reloj_46.json](../presets/reloj_46.json)，沿用第一版的开场、校园立绘和结尾。新增段落在第 16 至 31 秒。切换到新预设时，配套音频需按[复现说明](../episodes/reloj/README.md)剪辑。交付目录为 `output/reloj_white/`。

原版 `presets/reloj_31.json` 使用 Claude 和 GPT。交付 `output/line_v15/reloj_1080p.mp4` 与 `reloj_1080p_web.mp4`，封面 `cover.png`。原始管线记录见 `output/reloj_release/manifest.json`。用户提供的 MI RESPIRAR 本地文件不随项目分发。参见 [复现与出处](../episodes/reloj/README.md)。
> **历史企划**：[《不管时钟怎么说》9:16 纯 BGM 卡点企划](CONCEPT_RELOJ_9x16_BGM.md)（31 秒原版及 46.25 秒白色桌面扩展版已完成）。

## 当前状态与已推送提交记录

Gemini / Antigravity 已在同步 `1ed665c` 后的 `main` 上分阶段完成 **V15 P3-A** 与 **V15 P4** 开发、全量回归测试（259/259 PASS、SVG 32/32 PASS）与 20 秒高考篇横版样片验收，并已全部推送至 `origin/main`（未发布任何视频）。本机已补齐三批校服动作，未发布。

| 阶段 | 已推送提交 | 核心改动与文件 |
| --- | --- | --- |
| P3-A | `867c379` | 新增 `src/engine/atlas_performance.py`，接入 `src/engine/{spatial_atlas,stage_builder,atlas_review}.py` 与 `web/stage/spatial_atlas.js`：实现 `character_standee` 底座锚点等比短动作（`enter`/`exit`/`lean`/`rebound`/`speak`/`breath`/`react`）与动作预设解耦复用、启用表演时关闭旧正弦浮动、保持原画与眼睛零改动、可选姿态名解析与缺失回退及 `missing_poses` 缺口上报、单/双人说话听者切换与 180° 防越轴自动机位、空间投影气泡与反应符号（自动避开面部/字幕/答案/分数并随离场退出）。新增独立双人（Claude+GPT）与动作回归测试 `tests/test_v15_p3a_performance.py`。 |
| P4 | `44492b8` | 更新 `src/engine/{spatial_atlas,atlas_direction}.py`、`src/audio/micro_sfx.py`、`web/stage/{atlas_direction,spatial_atlas}.js`：新增机位回访（`revisit_stop`/`revisit_node`）、前景视差与移镜短暂经过道具（`layer: "foreground"`、`parallax`、`pass_during_move`、`ruler`/`clip`）及贴地阴影、按速度曲线重心对齐且依位移/转向调强弱的运镜风声（`sfx_dynamics`、`sfx`/`sfx_gain`、`sfx_silence_windows`），保留 `transitions_only` 幕内与跨幕风声、2.2s 去重与 0.36 增益上限，新增默认关闭的显式纸张/盖章拟音（`paper_slide`/`stamp_hit`，仅 `explicit_foley: true` 生效）。新增预设 `presets/v15_gaokao_performance_20s.json` 与测试 `tests/test_v15_p4_spatial_sound.py`。 |

## 20 秒高考篇表演与空间版样片验收（仅留本地）

- **新预设**：[presets/v15_gaokao_performance_20s.json](../presets/v15_gaokao_performance_20s.json)（保留原 [presets/v15_gaokao_20s.json](../presets/v15_gaokao_20s.json) 对照未改动；零生图、零付费 TTS，沿用 `output/gaokao15-voice.wav` 与 `episodes/gaokao/score.flac`）。
- **本地产物目录**：
  - 16:9 1080p60 母片与发布包：`output/gaokao15_performance/`（母片 `14M` + 网页轻量版 `14.48 MiB` + 双封面 + `cover_mobile_240.png` + `manifest.json` + `growth.json` + `micro_sfx.wav` + `.srt`）
  - 540p/24fps 节奏草稿：`output/gaokao15_performance_draft_draft/`（耗时 `14.7s`）
  - 横竖构图快照：`output/gaokao15_performance_stills/`（`scene_01_16x9.jpg` 与 `scene_01_9x16.jpg` 均已目检）
- **实测指标**：
  - 视频：`1920×1080`，`60 fps`，`180°` 快门，`4` 次采样，`20.00 秒` 共 `1200` 帧（WebCodecs 直编，3 路并行耗时 `27.16s`）。
  - 音频：`ebur128` 综合响度 `-13.7 LUFS`（LRA `1.5 LU`），真峰值 `-2.4 dBFS`；完整耳听 20 秒对白、配乐与 3 次运镜风声（`3.5454s` 轻推 `0.20`、`6.5716s` 轻移 `0.20`、`16.6872s` 回拉 `0.35`，全部对齐 `centroid_u = 0.42`；`4.1–6.1s` 读题与 `7.46–16.06s` 判分换序区保持干净留白）。
  - 自动体检与目检：`manifest.json` `frame_checks` 报告 `near_empty: []`、`low_motion: []`；`growth.json` `atlas_review` 报告 `empty_intervals: []`、`review_holds: []`、`late_payoff: false`；抽检 `0.20s / 2.65s / 3.60s / 5.00s / 8.90s / 15.50s / 16.80s / 18.60s` 全程关键帧确认首帧同显 5 分/0 分、Claude 仅在听到「怎么一分都没有」后反应不剧透 D、气泡/问号避开面部与考卷分数、前景木尺仅在 `3.60s` 与 `16.80s` 移镜时从左下边缘掠过并在停稳后消失、结尾回到精确首镜并自然停在角色反应。
- **回归测试**：`python -m unittest discover -s tests` 全部 **259 项通过**（含原 `test_v15_explainer.py`、`test_v10_micro_sfx.py` 及新增 P3-A/P4 专项测试），`python cineloom.py --audit-svg` **32/32 通过（失败 0）**。

## 已知边界与姿态清单

### 已知边界 / 注意事项
1. 空间投影气泡与反应符号通过候选四方位 + 与面部/卡片/字幕安全区最小重叠面积自动避让；在极窄 9:16 竖屏特写下若卡片几乎占满全屏，气泡会优先压向角色外上方，建议长台词仍走底部字幕、气泡保持 ≤6 字短词。
2. 前景 `pass_during_move` 道具依赖世界坐标投影加视差系数，需结合镜头 `zoom`/`cam_y` 做快拍或草稿目检确认进出屏幕边缘位置（避免在静止画面遮挡文字）。
3. `presets/v15_gaokao_performance_20s.json` 中 `explicit_foley` 默认关闭（纯风声模式）；如需纸张滑过或盖章拟音，可在剧本显式设置 `"explicit_foley": true` 并写明 `sfx_events`。

### P3-B 校服姿态进度

高考篇已经接入 Claude 的两张姿态。浏览器现预加载表演与双人对话中的姿态图片，更新脚本后可直接定位到动作发生的帧审图。

| 角色 | 保留的旧图 | 这套立绘的六个动作 |
| --- | --- | --- |
| Claude | `claude_school_think.png` | `school_grieved`、`school_puzzled`、`school_smug`、`school_shock`、`school_raise_hand`、`school_point` |
| GPT | `gpt_school_smile.png` | `school_grieved`、`school_puzzled`、`school_smug`、`school_shock`、`school_raise_hand`、`school_explain` |

在 `assets/character_packs/jp_daily/poses.json` 中按角色键取出动作映射，写入立牌的 `poses`。

已更新 `presets/v15_gaokao_performance_20s.json` 的两条 poses 映射。测试同时覆盖有图解析和缺图回退。另修复了横版字幕审查的 direction 作用域报错。

## 校园立绘复现记录

<a id="p3b-handoff"></a>
### P3-B 复现与美术基准

[日常立绘库与署名](../assets/character_packs/jp_daily/README.md) 基准为 34 张 1024 × 1536 RGBA 透明 PNG（`.gitignore` 忽略 `assets/character_packs/` 新文件，新图确认后须逐张 `git add -f -- 具体文件路径` 并用 `git ls-tree -r --name-only origin/main -- assets/character_packs/jp_daily` 复核）。

- **美术基准**　新校服图以 GPT 讲解、Claude 疑惑为画风参照。Gemini 按画面左玫红、右金黄区分瞳色。GLM 采用正脸揉眼版。每张 1024 × 1536 RGBA，整图使用。
- **新电脑同步与基线复现**：
```sh
git pull --ff-only origin main
python -m unittest discover -s tests
python episodes/gaokao/opening.py
python cineloom.py --script presets/v15_gaokao_performance_20s.json --growth-check
```
- **当前进度**　259 项回归与 32 项 SVG 审计通过。下次同步前核对 [新增清单](../assets/character_packs/jp_daily/README.md)，确认每个 PNG 都在目标分支中。

## P0–P2 已交付基线

- 深度拆解报告及配套文件已推送到 GitHub 的 `main`，提交 `9f4dc45`。V15 P0–P2 实现和样片工程已推送至 GitHub 的 `main`，提交 [3448d8b](https://github.com/hachimi-zp/CineLoom/commit/3448d8b)。母片、快照和导出包均留在本机。
- [V15 分镜](../presets/v15_gaokao_20s.json) 的母片在 `output/gaokao15_final/`，同目录提供网页副本、SRT、双封面、240 px 封面检验、干声、运镜声轨和导出清单。横竖快照在 `output/v15_final_stills/`。竖版仅做了构图快照检查。
- 横版实测 1920×1080，60 fps，180° 快门，4 次采样，20.00 秒共 1200 帧。AAC 48 kHz 立体声，综合响度 −13.7 LUFS，真峰值 −2.4 dBTP。3 路导出耗时 30.21 秒。运镜风声在 3.615、6.650、16.780 秒。首帧呈现分差，时间轴未报空档。母片按 10 fps 抽检未报近空或长静止段。
- [V14 漫画版](../tools/render_gaokao_open.py) 和 V15 都取自高考篇原声，时长与综合响度一致。旧版先给角色反应，新版先给两份答卷，后者提前剪入了原片中段的判分实验。旁白顺序、字幕和画风均有变化，不能据此单独判断哪个因素提高留存。

## P0–P2 改动记录

| 阶段 | 改动与文件 |
| --- | --- |
| P0 | `src/engine/spatial_atlas.py` 将快速片头可见期延长到实际幕尾并处理下一幕入场。`atlas_review.py`、`growth.py`、`pipeline.py` 与 `cineloom.py` 增加主体空档、承诺兑现、图表标注检查和母片复核。导出清单写入版本与脚本摘要。 |
| P1 | `src/engine/atlas_steps.py` 与 `web/stage/spatial_atlas.js` 实现按词、行和时间触发卡内更新、数字插值、折线点与雷达轴联动。乱序取帧、快门采样和静帧缓存共用步骤时间。`src/audio/micro_sfx.py` 记录保留和合并理由。 |
| P2 | `src/engine/atlas_direction.py` 继承同一规则与量表。比较卡依次扫描、换序、重判、回顾。离散得分只显示合法分值。`episodes/gaokao/opening.py` 从无损干声剪出 20 秒，无需外部 API。 |

[《专家》预设](../presets/v11_stop_persona_myth.json) 现于片头后首张卡展示“给加班族写晚餐广告”的改写，雷达图注明作者示意并按台词点亮。已检查分镜与快照，未重做该期完整视频。旧的 `output/persona_myth_full/`、`output/persona_myth_short/` 与 `output/eve2027_final_*/` 保留历史版本，不能替代当前工程的导出。

## P0–P2 验收记录

按[离线复现说明](../episodes/gaokao/README.md)生成。长短版分别用 `--cut full --validate`、`--cut short --validate` 校验。新增回归覆盖位于 `tests/test_v15_explainer.py`。

```sh
python -m unittest discover -s tests -v
python cineloom.py --audit-svg
```

- 测试通过 252 项，SVG 通过 32 项。5.102 秒片头压力样例在 3.50、4.00、4.23、5.10 秒仍有标题，5.12、5.30 秒能看见新卡片。画面检查为启发式提示，需配合人工审片。
- 审片时先静音看 3 秒，确认能读出矛盾。约 13 秒换序完成，先猜结果再看盖章。片尾检查能否分清自拟输入、程序提取和现实阅卷。单选规则仅对应 [GAOKAO-Bench 指定版本](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/bench_function.py#L39-L54)。

## 已发布的《专家》与复盘

据远端交接提交 [890b65a](https://github.com/hachimi-zp/CineLoom/commit/890b65a)，2026-12-31 17:02–17:09 已将《别再喊AI当专家！披件白大褂不涨智商，3招让它秒变靠谱》16:9 横版发布至 B 站、抖音、小红书和微信视频号，抖音另有 3:4、4:3 双封面。下一步按 24 小时窗口复盘分平台播放、完播与互动。请使用[发布时仓库预设](https://github.com/hachimi-zp/CineLoom/blob/890b65a/presets/v11_stop_persona_myth.json)和当时实际导出的 growth.json 核对时间，勿把已发布成绩记到本轮未发布的 V15 预设。

选题阶段可运行 `python -m src.engine.growth check "选题" "第一句" "第二句" "第三句"`。发布后从后台取得留存 CSV，首行为 `second,retention_pct`，时间递增、留存以 0–100 表示。将同一观察窗口的实际指标保存成 JSON 对象，百分数键用 `_pct` 后缀。

```bash
python -m src.engine.growth record output/persona_myth_full/growth.json --platform bilibili --variant B --window 24h --metrics "$(cat metrics.json)" --retention retention.csv
```

记录默认写入 `output/experiments.jsonl`。报告按区间下降百分点列出前五处、对应台词和区间末镜头，同平台、窗口、片名和剪辑与最近另一版本比较。若时间采样稀疏，先复看整个区间。建议固定正片先测封面，再固定封面测开场。B 站封标 ≥4 星、3 秒跳出 ≤25%、抖音 2 秒跳出 ≤35% 为观察目标。小红书一天最多一条仅为本账号实验安排。

## 既有本地交付记录（保留在本机 `output/`，不随 Git 同步，尚未上传任何平台）

1. **《2027 前夜：美国御三家强得离谱，开源凭什么还没出局？》**
   - Windows 审片目录：`D:\MindCardStudio\output\catchup_2027\审片`（1920×1080 60fps `138.91s`、`preview.mp4` 34.42 MB / `master.mp4` 83.89 MB / 双封面 / `voice_master.wav` / `master.srt` / `核查来源.md` / 四平台文案）。
   - 事实口径与剧本已在 `77b2c16` 合入 `origin/main`（`presets/v11_opensource_catchup.json`）。本轮交付使用独立新版预设。
2. **《为什么你总觉得以前的互联网更好玩？》（互联网正在失去活人感）**
   - Windows 独立 GPU（ModernGL）交付目录：`D:\MindCardStudio\output\internet_alive`（1920×1080 60fps `04:34.77`、`preview.mp4` 39.97 MB / `film.mp4` 244.90 MB / 双封面 / 63 条对齐字幕 / 四平台文案 / `核查来源.md`）；未上传平台。
