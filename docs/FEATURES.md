# CineLoom 全量功能清单（代码真相源盘点）

<a id="render-budget"></a>
## 渲染模式与设备检查

导演台导出面板、单片、批量队列和 `tools/render_range.py` 提供 `--render-mode` 对应选项。模式作用于新任务，不修改系统电源方案或其他应用。网页端需重新启动服务并刷新页面。

| 模式 | 并行与绘图策略 |
| --- | --- |
| `balanced` 均衡（默认） | 自动并行最多两路。Windows 浏览器优先 D3D11，加速状态由实际浏览器决定。 |
| `fast` 极速 | 自动并行最多四路。导演台先尝试原生 GPU，命令行可搭配 `--backend gpu`。未通过兼容检查就回退到 Chromium。 |
| `background` 游戏后台 | 优先级高于手工并行数和后端选择。单路软件绘图，限制渲染子进程使用的逻辑处理器数，主片保留硬件编码探测。Web 轻量版若需重编码则限制 x264 线程。 |

自动并行在每个画幅启动前按 CPU、内存、帧数和 Windows 3D 引擎利用率选路数。读取到 3D 负载达到 80% 时最多开一路。读取失败时仍按 CPU 和内存预算运行。画幅内保持分片固定，手动指定并行数会跳过自动负载选择。后台模式在支持 CPU 亲和性的系统上将浏览器和主要编码子进程限制在允许集合与全机约四分之一逻辑处理器数的较小者内，最低一个。其余音频、封面、审片和驱动开销仍可能占用资源。

进度消息按最近几次帧计数估计剩余画面时间，不含最终混音及压缩。主片 `manifest.json` 和区间同名 `.manifest.json` 会记录后端、编码器、浏览器的实际适配器及 2D Canvas 状态。复用缓存时可能没有浏览器记录。硬件编码失败会回退 libx264。浏览器及编码器两条路径可独立回退。

```powershell
python tools/render_range.py presets/reloj_46.json 0 1 output/check.mp4 --render-mode balanced
python cineloom.py --script presets/reloj_46.json --aspect 9:16 --render-mode background --out-name background_check
```

<a id="v16-gpu"></a>
## V16 Phase 4 · `atlas_stage` 原生 GPU 加速渲染后端（`--backend gpu`）

```powershell
python cineloom.py --script presets/reloj_46.json --aspect 9:16 --fps 60 --backend gpu --out-name reloj_gpu
python tools/render_range.py presets/reloj_46.json 0 46.25 output/v16_phase4_demo/reloj_46_gpu.mp4 --backend gpu
```

- **可选混合快路径（默认仍严格保持 `--backend chromium`）**：新增 `src/renderer/{atlas_gpu,atlas_math,atlas_shaders}.py` 与 `src/renderer/atlas_bake.js`，采用「单次无头 Chromium 纹理预烘焙 + ModernGL（OpenGL 3.3 Core）全硬件 3D 针孔投影 / 双倍频世界网格 / 2.5D 立牌与前景尺道具 / 180° 多子帧 FBO 累积模糊 + 静帧零重复读回 + 直喂 FFmpeg 编码」。`moderngl` 为可选依赖，未安装或 OpenGL 不可用时不影响默认流程。
- **失败关闭与透明回退（`gpu_backend_support` / `try_gpu`）**：仅对已通过像素等价验证的纯 `atlas_stage` 特性开放 GPU 快路径（标准 `card` 含 `steps`、`reloj` 7 类 `folio` 模板、`character_standee` 含表演/姿态/问号与星标、`ruler` 前景视差道具、`glide/sweep/dive/rebound/orbit` 运镜与 `pivot`、轻量颗粒 `grain <= 0.05`）。遇到跨幕非零转场、`bridge`（`through/match/wipe/rack`）、`morph_chart`、`ink_marks`、`paper_marks`、`voxel_stack`、字幕或其他未验证特性，或运行时驱动异常时，自动记录中文原因并透明回退 `chromium`（写入 `render_backend: "chromium_fallback"` 与 `gpu_fallback_reason`）。
- **向后兼容缓存键**：[scene_cache.py](../src/renderer/scene_cache.py) 仅在 `backend != "chromium"` 时将 `backend` 与 `gpu_engine` 指纹写入缓存键，默认 Chromium 缓存键 100% 保持原样。
- **实机基准与像素门禁（AMD Radeon RX 9070，`presets/reloj_46.json` 1080×1920 60fps 2775 帧 4× 快门）**：
  - 像素等价（`evaluate_gpu_parity` 10 关键时刻）：平均 **SSIM 0.9929**，最低 **SSIM 0.9897**，平均 MAE **0.719 / 255**。
  - 整片耗时：GPU 合成编码 **17.26 秒**（160.75 fps，含预烘焙 4.55s + 合成编码 12.63s，9489 子帧采样、复用 336 静帧），含音轨封装总计 **18.14 秒**（对比 4 路 Chromium `libx264` 74.65s 提速 **4.12×**，对比 4 路默认 Chromium 623.41s 提速 **34.37×**）。
- **回归测试**：[test_v16_phase4_gpu_backend.py](../tests/test_v16_phase4_gpu_backend.py)（12 项测试，覆盖 CLI/缓存键不变性、特性拦截与回退、Python vs Node `spatial_atlas.js` 数学一致、乱序随机跳帧逐字节一致及实机 SSIM 像素门禁）。

<a id="v16-dispatch"></a>
## V16 Phase 3 · 防裁字封面与四平台草稿

### 从横屏成片做 3:4 封面

```powershell
python cineloom.py --script output/v16_demo/living_cards_demo.json --aspect 16:9 --anticrop-cover --profile draft --out-name v16_phase3_demo/pipeline
python cineloom.py --make-anticrop-cover output/v16_phase3_demo/demo_16x9.mp4
```

- [封面构建器](../src/engine/cover_builder.py) 的 `extract_best_keyframe` 在片长 18%、35%、55%、72% 处比较边缘与灰度离散程度。可传 `at_sec` 直取。[CLI](../cineloom.py) 独立模式从同目录 `publish_copy.json` 取封面标题，缺文件时用文件名。在成片旁写入 `*_keyframe.png`、`*_cover_3x4.png`、同名质检 JSON 和 `cover_mobile_240.png`。同名产物会更新。
- [流水线](../src/engine/pipeline.py) 的 `anticrop_cover=True`、剧本 `cover.anticrop_from_video: true` 或 `cover.theme: "anticrop_3x4"` 在 16:9 或 both 导出时启用。保留原 16:9 海报，竖版在成片完成后渲染，结果和清单包含 `cover_3x4_audit`。单独预览该主题时提供本地 `cover.keyframe_path`。标题使用 `cover.title`，可手动换行，徽章和导语用 `badge`、`sub`。
- 1080×1440 白底微网格，主画面完整放入 (60,485) 起的 960×540 区域，暗帧使用墨蓝框。`audit_cover_3x4` 检查左右各 54 px、底部 160 px、主画面灰度标准差和边缘强度。原图与 240 px 缩图的标题通过实际像素估算 WCAG 对比度，门槛 4.5∶1，缩图连续墨迹高度至少 9 px。该检查只能提示风险，需目检小图和平台裁切预览。

### 本地预填与人工复核

```powershell
$run = 'output/v16_phase3_demo'
$when = (Get-Date).AddDays(1).ToString('yyyy-MM-dd HH:mm')
python tools/publish_dispatch.py $run --platforms douyin,xhs,bilibili,channels --mode plan --auto-cover --schedule $when
python tools/publish_dispatch.py --login-only --platforms douyin,xhs,bilibili,channels
python tools/publish_dispatch.py $run --mode review --prefer-web --bili-zone "知识/科学科普"
python tools/publish_dispatch.py $run --mode draft --schedule $when
```

先运行离线计划。登录时在可见窗口扫码，完成后关闭对应窗口以释放 Profile。后两行都会向平台上传文件，请按需要二选一。**最终发布只能由创作者手动完成。**

| 平台与别名 | 标题 / 正文字数上限 | 其他字段 | 优先封面 | 本地定时校验 |
| --- | --- | --- | --- | --- |
| douyin | 30 / 1000 | 去重后最多 5 个话题 | 3:4 | 2 小时至 14 天 |
| xhs、xiaohongshu | 20 / 1000 | 规范化话题 | 3:4 | 1 小时至 14 天 |
| bilibili、bili | 80 / 2000 | 预留章节，1–10 个标签，每项最多 20 字，默认知识/科学科普、自制 | 16:9 | 2 小时至 15 天 |
| channels、weixin、wechat | 6–16 / 1000 | 短标题补足、边界截短，中文逗号换空格 | 横片 16:9，竖片 3:4 | 1 小时至 30 天 |

- [入口](../tools/publish_dispatch.py) 和 [字段映射](../src/publish/spec.py) 读取导出目录或 MP4 旁的 `publish_copy.json` 和双封面，可显式传 `--video`、`--copy`、`--cover-16x9`、`--cover-3x4`。`--prefer-web` 优先轻量副本。`--auto-cover` 在缺 3:4 时调用本机抽帧和无头截图，需要 16:9 视频。定时按本机时间严格解析 `YYYY-MM-DD HH:MM`，仅预填。
- [原生 CDP 驱动](../src/publish/driver.py) 使用本机 Edge/Chromium、aiohttp 与 asyncio.gather。四个平台分别使用回环调试端口和 `output/_publisher_profiles/<platform>/`，不导出 Cookie。每次报告写入 `output/_publisher_reports/`。两个目录均由 Git 忽略。
- `plan` 不访问后台。`review` 填完保留窗口。`draft` 为默认值，仅尝试唯一可见且通过黑名单检查的“存草稿”或“保存草稿”。`draft_clicked` 只说明点击已执行，仍需核对平台回执。无安全按钮时为 `ready_for_review`。出现扫码、控件缺失、上传未完成或异常分别检查 `login_required`、`incomplete` 或 `error`。平台自定义选择器、跨域 iframe 或分步上传可能需要人工补填。
- [回归](../tests/test_v16_phase3_publish_and_cover.py) 的 `base_urls` 或环境变量 `CINELOOM_DOUYIN_URL`、`CINELOOM_XHS_URL`、`CINELOOM_BILIBILI_URL`、`CINELOOM_CHANNELS_URL` 仅接受本机回环模拟地址。开启模拟时未配置的平台不会回退到真实站点。模拟 Profile 在各平台的 `_mock/` 下。

<a id="v16-living-cards"></a>
## V16 Phase 2 · 编辑部批注与同卡图表

- `card`（含 `study_sheet`）、`model_card`、`chart_card`、`radar_card` 和 `morph_chart` 可写 `ink_marks`。例子为 `{"type":"bracket","rect":[50,60,220,70],"side":"right","note":"峰值","at_marker":"peak"}`。矩形按卡内像素定位。支持 `highlight / circle / underline / bracket / strike`、`color / width / seed`，默认 0.42 秒画完并保留。`end_at` 指消失时刻（幕内秒数或触发对象），`fade_out` 指此前的淡出秒数。只给淡出时长时在幕尾或离场时消失。扫描页的 `paper_marks` 可用 `mark_style` 和 `color`，放大与回落共用同一路径，省略样式沿用红椭圆。
- `morph_chart` 需要 `title`、2–8 个带唯一 `id` 和 `label` 的 `items`，以及按时间排列且不重叠的 `steps`。每步指定 `mode`（`bar / stacked / line / compare`）和等长 `values`，双组对照另给 `values_b`。占比按数值绝对值归一化。默认用 `56/78` 缓动 0.72 秒，可按 ID 或从 0 开始的索引设置 `highlight`。三类图表均须标 `illustrative: true` 或提供 HTTP(S) 来源 `source` 与 ISO 日期 `as_of`。导演审查与增长报告共用来源检查，元数据检查不验证数据真伪。
- 两类动画共用 `t / at / at_marker + offset / on_word / on_keyword / on_line`。项目或本幕启用 `explicit_foley: true` 且批注设置 `sfx: "paper_slide"` 才播放拟音，`sfx_gain` 上限 0.14。静止卡面复用纹理，按绝对时间重建动画。
- 编译和审查见 `src/engine/{spatial_atlas,living_cards,stage_builder,director_review,atlas_review,growth}.py`，绘制见 `web/stage/{ink_marks,morph_chart,study_sheet,spatial_atlas}.js`，缓存与声音见 `src/renderer/scene_cache.py`、`src/audio/micro_sfx.py`。[回归测试](../tests/test_v16_living_cards.py)覆盖四种形态互转与 Chromium 乱序取帧。

<a id="v16-markers"></a>
## V16 Phase 1 · 语义时间锚点、波形标尺与稳定对齐

- **语义时间锚点（`atlas_stage.markers` & `at_marker`）**：支持在 `atlas_stage.markers` 中以幕内相对秒数（数字或 `{"t"}`）、比例（`{"at"}`）、拍号（`{"beat"}` + `beat_times`/`bpm`）、词标/关键词/行号（`on_word`/`on_keyword`/`on_line`）或链式锚点（`{"at_marker", "offset"}`）声明命名时间点，编译输出 `resolved_markers`（`{t, abs}`），自动拦截缺失引用、循环依赖与越界时间，且不修改原输入剧本。`camera_stops`（含 `arrive_on`）、`nodes`（`at_marker`/`enter_at_marker`）、`steps`、`graphics`、`paper_marks`、`actions`、`prop_cues`、`edges`、`timeline_spines` 与 `sfx_silence_windows` 全链路支持 `at_marker` + `offset`，并同步驱动运镜风声重心与单幕增量缓存隔离。源码：`src/engine/spatial_atlas.py`、`src/engine/timeline.py`、`src/renderer/scene_cache.py`。
- **导演台音频波形与锚点标尺**：新增 `/api/audio-peaks`（`GET`/`POST`，支持 `bgm_id`、`voice_id` 或受限 `output/`/`episodes/` 相对路径，严格拦截路径穿越），以 NumPy 返回归一化波形包络 `peaks` 与轻量瞬态 `beats`；`/api/preview-stage` 与 `/api/preview-audio` 同步返回每幕 `markers`。导演台预览条叠加音频波形与可点击锚点图钉，折叠面板「时间锚点 (Markers)」默认收起保持首页简洁，支持在线微调秒数实时刷新。源码：`src/audio/waveform.py`、`app.py`、`web/index.html`。
- **可选 `stable_ts` 中文防漂移对齐**：`ALIGN_MODES`、`cineloom.py --align stable_ts` 与 `src/audio/aligner.py` 新增可选本地 `stable_whisper` 词级对齐（`vad=True` + DP 剧本贴合）；未安装可选依赖时自动优雅回退至 `numpy_vad` / `proportional`，不触发远程请求。
- **回归覆盖**：[test_v16_markers_and_waveform.py](../tests/test_v16_markers_and_waveform.py)（12 项测试）。

<a id="atlas-motion"></a>
## V15 桌面机位、纸面图解与区间试渲

以 [46.25 秒运镜预设](../presets/reloj_46_motion.json) 为例。原有 31 秒和 46 秒预设均未改动。[分镜交接与 A/B 复现](HANDOFF.md) 附制作机路径。

### 幕内转场

`composition.atlas_stage.camera_stops[]` 的非首个普通机位可加 `bridge`。省略时沿用原来的机位插值，不与 `orbit_node` 或特殊 `move` 混用。转场时长和声音提示沿用该机位设置。下例是 19.58 秒机位里的字段。

```json
{
  "bridge": {
    "kind": "through",
    "from": ["hilbert", 464, 761],
    "to": ["hardy", 450, 850],
    "cut": 0.42
  }
}
```

| kind | 样例起点 | 参数与用途 |
| --- | --- | --- |
| rack | 6.84 s | 根据两端距离切换纸卡清晰度。 |
| wipe | 15.77 s | 前景纸张滑过。可用 `label` 添加短标记。 |
| through | 19.58 s | 放大并对准两个圆心，中央圆形揭示下一张卡。 |
| whip | 23.39 s | 压缩中间移镜的时间，叠加偏航。 |
| match | 27.20 s | 两个矩形中心对齐，纸带过渡到奖金卡。 |
| pullback | 38.48 s | 降低中途放大率，拉开后揭示双人构图。 |

`through` 与 `match` 必填 `from` 和 `to`。各自使用卡片 ID 和左上角为原点的卡面像素坐标。目标限于整段在场、已入场且平放于桌面上的 `card` 或 `model_card`。请避开抬卡动作。可选 `cut` 是切换中心占总时长的比例，默认 0.5，范围 0.25 至 0.75。引擎会编译成世界坐标。修改卡片布局时无需另算世界坐标。样例中哈代卡的 `lead_dot` 提前显示一个圆点。

导演台在「空间白板 · 跳到节点」下展开「机位轨迹与落点」。白点为落点，橙点跟随播放头。轨迹取自预览舞台的 `cameraAt`。匹配剪辑会断开两张卡间的路径。点击白点或用下拉列表跳转。相邻和回访机位重合时用列表选择。适用于带轨迹的 Atlas 桌面，独立 take 模式不显示。

### 图解卡与论文局部放大

- 数学图解在 `card.study_sheet` 下配置。参考预设中的 `line` 节点。`title / subject / question` 为标题与提问，`condition / formula` 和 `coordinate / value` 分别为两组注释，`axis` 为轴说明，`t` 是幕内开始时间。此模板在 0 至 1 的横轴绘制示意点列，`x` 限于 0.44 至 0.56 以避让两侧文字。点位不代表实测零点。
- 已有论文图时，普通 `card` 配置 `src` 和 `paper_marks`。原图铺满卡面，建议宽高比一致。每个标注按 `[左, 上, 宽, 高]` 取卡面矩形，局部最大放大两倍，退回复位后保留圈注。各段在幕内按时间顺序排列，不能重叠或越界。此模式不与 `blank` 或 `study_sheet` 混用。示例为一张 900 × 1420 卡片的局部参数。

```json
{
  "paper_marks": [
    {"t": 1.2, "duration": 1.4, "rect": [90, 345, 420, 85]},
    {"t": 2.8, "duration": 1.5, "rect": [90, 497, 530, 92]}
  ]
}
```

### 只渲一段

`python tools/render_range.py presets/reloj_46_motion.json 18 22.8 output/reloj_motion/test.mp4` 直接渲染原时间轴上满足起点 ≤ 帧时刻 < 终点的画面。默认 9:16、1080p、60 fps。支持 `--aspect 16:9`、`--fps`、`--workers`。不读写分幕缓存，不替换母片。默认静音，`--mix` 可指定从第零秒对齐的完整本地音频或成片，按首帧时刻截取第一条音轨。工具使用预览时间轴。纯节拍项目有确定时长，依赖实录对齐的口播项目可能与最终成片有时差。

回归覆盖见 [test_atlas_bridges.py](../tests/test_atlas_bridges.py)。

## V15 本地更新 · 校园立绘与黎曼图解

- `web/stage/hybrid_engine.js` 预加载整图动作和双人对话的实际姿态，修复回退到基础立绘的问题。`web/stage/spatial_atlas.js` 修复带字幕快拍时的碰撞审查。回归见 `tests/test_v15_p4_spatial_sound.py`。
- `assets/character_packs/jp_daily/README.md` 列出新增 40 张、修色 3 张。Claude 和 GPT 各有 6 张配套校服动作。第三批为 Gemini、DeepSeek、Qwen、GLM 和 Grok 各补 2 张。高考篇预设绑定两张 Claude 新图。
- `src/engine/stage_builder.py` 按需加载 `web/stage/reloj.js`，供 `presets/reloj_31.json` 和 `presets/reloj_46.json` 使用。扩展版的 `folio: "history"` 根据年份绘制题号、零点、计数纸带和奖金卡，底部共用 1859 至 2026 年的时间刻度。该集专用图解绘制临界线、假设反例、时钟与证明卡，复用空间图谱机位及表演管线。详见 [复现说明](../episodes/reloj/README.md)。

> **盘点基线**：仓库 `main`（V15.0.0），增长与音频功能更新 `2026-12-31`。
> **盘点原则**：完全以当前仓库源码为唯一真相源，忽略过往对话记忆与旧交接文档中的规划陈述。  
> **状态口径**：`已实现`（已接通 CLI/Web/管线且可用）｜`实验中`（已有代码与测试/样片但偏专题或独立工具）｜`未接通入口`（代码存在但未挂入主 CLI 或 Web UI）｜`已废弃`（仅留向下兼容垫片，无活跃调用方）。

---

## V15 实验式科普与审片

[高考开头分镜](../presets/v15_gaokao_20s.json) · [高考表演与空间版分镜](../presets/v15_gaokao_performance_20s.json) · [复现命令](../episodes/gaokao/README.md) · [六部作品拆解和设计依据](BILIBILI_SIX_FILMS_REVIEW.md)

| 功能 | 使用与边界 | 入口 |
| --- | --- | --- |
| P0 片头交接 | `hook_slam` 和 `fast_hook` 保留最长 4 秒的内部动画，末帧保持至实际幕尾。紧随的图谱幕在零秒显示主体。显式延时、`present: false` 或 `allow_empty: true` 可保留原入场 | `src/engine/spatial_atlas.py` |
| P0 时间轴预检 | `--growth-check` 与 `growth.json` 的 `atlas_review` 列出无主体区间、缺少来源或示意标记的图表、首个 `payoff: true` 节点及其入场时刻、以及缺失姿态清单 `missing_poses`。超过 12 秒提示。没有标注时不推断承诺是否兑现 | `src/engine/{atlas_review,growth}.py` |
| P0 母片检查 | 图谱 master 导出后每秒抽取 10 帧灰度缩略图，按中部对比度和帧差报告至少 0.2 秒的近空画面、至少 6 秒的低运动段。读 `manifest.json` 的 `frame_checks`。用 `review_frames: false` 关闭。仅供复查，静帧和有意留白也可能触发 | `src/engine/{pipeline,atlas_review}.py` |
| P1 卡内步骤 | `card.items`、`chart_card` 和 `radar_card` 接受 `steps`。按行、点、轴高亮，支持换字及数值插值，可乱序取帧。多句共用超过 6 秒无新事件的画面记入 `review_holds` | `src/engine/atlas_steps.py`、`web/stage/spatial_atlas.js` |
| P1 运镜声与版本追踪 | `manifest.json` 增加 `engine_version`、导出 `script.json` 的 SHA-256、`micro_sfx_events`。每个候选声效标明保留、间隔过短、被更强事件替换、静音窗口抑制或类型不符。沿用 2.2 秒去重及 0.36 增益上限 | `src/audio/micro_sfx.py`、`src/engine/pipeline.py` |
| P2 单变量对照 | `variant_of` 继承同一量表。选择题只换 `reply`，测量只换 `value`。在同一张 `card` 内切换条件、重算、回顾前后结果 | `src/engine/{atlas_direction,atlas_steps}.py`、`web/stage/spatial_atlas.js` |
| P3-A 整图立绘表演与双人对话 | `actions[].type="perform"` 支持可复用整图短动作（`enter`/`exit`/`lean`/`rebound`/`speak`/`breath`/`react`）及 `action_presets`，以底座为锚点等比移动、停稳归位且关闭持续正弦浮动；独立于旧 `gesture`/`rigged`，眼睛/原画零修改；支持可选 `pose` 映射与缺失自动回退并写入 `missing_poses`；`dialogue` 支持单/双人说话听者切换、180° 防越轴正反打/反应镜头及空间投影气泡/反应符号（`question`/`sweat`/`shock`/`spark`），自动避开面部、字幕、卡片与分数并在立牌离场时一并离开 | `src/engine/{atlas_performance,spatial_atlas,stage_builder,atlas_review}.py`、`web/stage/spatial_atlas.js` |
| P4 空间叙事镜头与运镜声音 | 机位支持 `revisit_stop` / `revisit_node` 精准回访同一桌面或节点；`prop_cues` 扩展 `layer: "foreground"`、`parallax`、`pass_during_move` 与 `ruler`/`clip` 桌面道具，近景仅在移镜时短暂经过且接触阴影跟随地面落点；`sfx_dynamics: true` 按速度曲线重心对齐运镜风声并依位移/转向调节强弱，支持每机位 `sfx`/`sfx_gain` 与 `sfx_silence_windows` 读题留白；新增可选显式拟音 `paper_slide`/`stamp_hit`（`explicit_foley: true` 才启用，默认关闭不混入纯风声模式） | `src/engine/{spatial_atlas,atlas_direction}.py`、`src/audio/micro_sfx.py`、`web/stage/{atlas_direction,spatial_atlas}.js` |

### 编排步骤

在图谱的 `experiments` 声明数据，节点的 `steps` 引用实验 ID。步骤按时间顺序写，同一节点不能重叠，默认持续 0.42 秒。时间可用相对幕起点的 `t` 秒数、`at` 比例、`on_word`、`on_line` 或 `on_keyword`。索引从 0 开始。以下折线图片段可放入已有图谱。示意图应同时提供可见标记，实测数据应附 `source` 和单位。

```json
{
  "experiments": [
    {"id":"before","rule":"measurement","value":2,"max":10},
    {"id":"after","variant_of":"before","value":7}
  ],
  "nodes": [
    {"id":"curve","kind":"chart_card","illustrative":true,"tag":"示意","title":"处理量",
     "labels":["第一轮","第二轮"],"values":[2,2],"min":0,"max":10,
     "steps":[{"t":1,"index":0,"bind":"before"},{"t":2,"index":1,"bind":"after","duration":0.8}]}
  ]
}
```

普通卡用 `index` 和 `text` 替换某一行，或用 `prefix` 加 `bind` 拼入结果。图表用 `index` 选点，`series` 选数据组，`value` 或 `bind` 给终值。只写索引可单独高亮。对照卡用 `comparison.control` 与 `comparison.test` 选两份数据，步骤模式依次为 `inspect`、`replace`（绑定新条件）、`reveal`、`recap`。每次替换后须有一次揭晓。引擎只执行内置判分或读取给定数值，无模型调用。

## 《2027 前夜》双版制作与复盘

| 能力 | 已实现的入口和行为 | 源码 |
| --- | --- | --- |
| 首屏 | 默认 `hook_slam`，旧开场可设 `fast_hook`。首帧冲突、1.8 秒追问、零秒快门声。纯开场超过 5 秒触发提醒 | `src/engine/spatial_atlas.py`、`web/stage/spatial_atlas.js`、`src/audio/micro_sfx.py` |
| 竖屏 | 独立 `portrait_focus` 数组、投影与绕行同轴、图表字号和字幕安全区。CLI 与批量 `--cut short` 读取 `mobile_cut`、`cuts` 和精简台词 | `cineloom.py`、`src/engine/batch.py`、`src/engine/growth.py` |
| 双封面 | `impact_atlas` 与 `impact_badge` 或 `shock_stat`，标题超过 16 字或白字对比度低于 4.5 时提示。导演台与 `cover_mobile_240.png` 小图检查 | `web/index.html`、`src/engine/{cover_builder,validator,pipeline}.py`、`src/renderer/snapshot.py` |
| 多幕解说 | `narration_acts`、场景 `tone`、Seed 科技解说预设和外部参考，Edge 分幕调速调音高，裁剪前导静音并移动时间戳 | `src/config.py`、`src/audio/tts.py`、`src/engine/timeline.py` |
| 自动选曲 | `bgm_id: "auto"` + `bgm_mood`，已授权本地音频平滑循环，缺曲回退 `atlas_tech`。淡入 0.12 秒，侧链 2.4 比 1，释放 180 毫秒 | `src/audio/{atlas_bgm,soundscape}.py`、`src/renderer/video.py` |
| 发布与复盘 | 四平台差异标题、置顶评论、选题和前三句检查、`growth.json`、留存 CSV 映射与本地实验日志 | `src/engine/{generator,exporter,growth}.py`、`app.py` |

[复现、验收、来源和实验命令](HANDOFF.md) · [同源双剪辑预设](../presets/v11_opensource_catchup_growth.json)。实际平台效果待发布验证。

## 一、核心入口、注册表与扫描目录清单

### 1.1 核心入口文件

| 入口文件 | 角色 | 启动方式 |
| :--- | :--- | :--- |
| `cineloom.py` | 统一命令行总入口（校验、快拍、审片、渲染、批量、资产导入、AI 生成、节拍检测） | `.venv/bin/python cineloom.py ...` |
| `app.py` + `web/index.html` | 本地 Flask Web 导演台（默认端口 `5188`） | `./start_studio.sh` / `启动工作台.bat` / `.venv/bin/python app.py` |
| `src/engine/comic.py` | 四格漫画编排与漫画页导出，支持主 CLI 和独立入口 | `.venv/bin/python -m src.engine.comic ...` |
| `src/config.py` | 全局目录常量、画幅、TTS 音色、对齐模式、天光/转场/运镜/情绪元数据注册表 | 模块导入 |
| `src/engine/stage_builder.py` | 单文件 HTML 舞台汇编器（按剧本按需内联 `web/stage/` JS + `stage.css` 及离线资产） | 渲染与预览调用 |
| `src/engine/pipeline.py` | 端到端出片编排器（配音/卡拍 → 对齐 → 口型 → 微音效 → 封面 → MP4 → 发布包） | `cineloom.py` 与 `app.py` 调用 |

### 1.2 CLI 命令参数注册表（`cineloom.py:build_parser`）

| 类别 | 参数 |
| :--- | :--- |
| **版本与漫画** | `--version`、`--comic 故事.json 剧本.json [--voice-dir 目录] [--page-dir 目录]` |
| **资产与体检** | `--list-assets`, `--validate`, `--audit-svg`, `--fix-svg`, `--json` |
| **预览与审片** | `--growth-check`, `--snapshot`, `--review`, `--debug-motion`, `--scene`, `--cover-only` |
| **渲染与缓存** | `--profile {master,draft,preview}`, `--script`, `--cut {full,short}`, `--aspect {16:9,9:16,both}`, `--fps {24,30,60}`, `--shutter-angle`, `--shutter-samples {3..8}`, `--workers`, `--no-gpu`, `--no-cache`, `--only-scenes`, `--clear-cache`, `--out-name`, `--web-copy`, `--web-copy-mb` |
| **批量与系列** | `--batch`, `--series-kit` |
| **配音与音频** | `--tts {auto,seed_audio,doubao,edge}`, `--speaker`, `--voice-ref`, `--resource-id`, `--voice`, `--rate`, `--audio`, `--align {auto,native,whisper_api,whisper_local,vad,proportional}`, `--bgm-file`（含 `atlas_tech` 四乐章科技 BGM）, `--bgm-start`, `--bgm-volume`, `--detect-beats`, `--target-dur`, `--no-micro-sfx`, `--no-duck`, `--no-loudnorm`, `--no-export-pack`, `--patch-audio`, `--patch-start`, `--patch-end`, `--patch-text`, `--patch-out` |
| **AI 脚本与素材入库** | `--generate`, `--generate-mode {v11_atlas,v5_silhouette}`, `--opener-style {hook_slam,kinetic_trilogy,versus_clash,timeline_pulse,question_flip}`, `--style-note`, `--generate-only`, `--dump-prompt`, `--silhouettize`, `--cutout-mode`, `--out-asset`, `--import-character`, `--char-colors`, `--posterize-anime`, `--bust-crop`, `--char-palette`, `--character-prompt`, `--rig-vtracer`, `--rig-sheet`, `--rig-mode {hd,flat,cel,raw}`, `--rig-colors`, `--split-head`, `--pack-char`, `--pack-pose` |

### 1.3 Flask Web API 路由表（`app.py`）

| 路由 | 方法 | 处理函数 | Web UI 接入 |
| :--- | :--- | :--- | :--- |
| `/` | GET | `index` | 主页面 (`web/index.html`) |
| `/api/assets`, `/api/meta` | GET | `api_assets`, `api_meta` | 已接入 |
| `/api/micro-sfx/<kind>`, `/api/bgm/<name>` | GET | `api_micro_sfx`, `api_bgm` | 已接入 |
| `/api/preview-stage`, `/api/preview-audio`, `/api/preview-cover`, `/api/patch-line` | POST | `api_preview_stage`, `api_preview_audio`, `api_preview_cover`（支持 `3:4`/`16:9`）, `api_patch_line`（局部单句/单幕补录） | 已接入 |
| `/api/validate`, `/api/director-review`, `/api/clear-cache` | POST | `api_validate`, `api_director_review`, `api_clear_cache` | 已接入 |
| `/api/audit-svgs` | GET | `api_audit_svgs` | 剪影资产库 → 全库 SVG 体检 |
| `/api/import-json`, `/api/director-prompt`, `/api/generate-script` | POST | `api_import_json`, `api_director_prompt`, `api_generate_script` | 已接入 |
| `/api/upload-silhouette`, `/api/import-character`, `/api/upload-sfx`, `/api/upload-voice`, `/api/upload-bgm` | POST | 对应上传与入库接口 | 已接入 |
| `/api/analyze_bgm`, `/api/detect_beats` | POST | `api_detect_beats`（双路由绑定同一函数） | 已接入 |
| `/api/render`, `/api/batch-render`, `/api/jobs/<job_id>`, `/api/history`, `/api/open-folder` | POST/GET | 渲染任务队列、历史记录与打开目录 | 已接入 |
| `/files/<path:rel_path>`, `/assets/<path:rel_path>` | GET | `serve_output_file`, `serve_asset_file` | 静态产物与素材服务 |

### 1.4 本次扫描目录清单

- **已扫描目录**：根目录入口脚本、`src/`（全部 37 个文件，含 `src/engine/`、`src/audio/`、`src/renderer/`）、`web/stage/`（全部 32 个 JS 与 `stage.css`）、`web/index.html`（API 调用点扫描）、`tools/space/`、`stories/`、`episodes/`、`assets/`（目录与文件类型统计）、`presets/`（文件清单统计）、`docs/`（标题与重点文档对比）、`.agents/skills/`、`tests/`（测试文件清单）。

---

## 二、按模块全量功能清单

### 模块 1：空间图谱与 V11–V15 导演引擎（核心主力）

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| V14 镜头语法与漫画表演系统 (`atlas_stage.take`) | 可选副模式（非默认主风格，已冻结扩展）：支持 8 种镜头（`shoulder`/`reverse`/`pov`/`rack`/`wipe`/`reaction`/`pullback`/`follow` + `auto` 防越轴）、7 种漫画分格版式、5 种对白气泡、6 种漫画情绪、字幕避让与双卷对比判分；角色立绘强制走完整高清静态原画 | 实验中（可选副模式，主风格为 V11 空间图谱） | `src/engine/takes.py:compile_take,SHOTS,ACTIONS,LAYOUTS,BUBBLES,FX`, `web/stage/takes.js:CineTakes`, `presets/v14_gaokao_open.json` |
| V14 高考开场 20 秒样片复现脚本 | 按原无损配音/配乐一键复现 8 幕 20 秒 1080p60 样片（`output/gaokao14/`） | 已实现 | `tools/render_gaokao_open.py` |
| 真 3D 针孔透视空间图谱 (`atlas_stage`) | 连续同 `world` 场景共享桌面坐标系，支持 `model_card`、`card`、`chart_card`（动态趋势曲线卡）、`radar_card`（多维能力雷达卡）、`layer_tower`（可拆解 3D 分层架构塔）、`voxel_stack`、`gpu_prop`、`memory_module`、`bracket_node`、`leaderboard`、`prompt_showcase`、`character_standee`、时间轴与 4 种连线 | 已实现 | `src/engine/spatial_atlas.py:compile_atlases`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 对照开场计数与引语 | 横屏 `versus_clash` 可选 `counter.value`、`counter.label` 与两侧 `quote`，数字递增后依次展示两种场景。未指定计数时沿用原版 | 已实现 | `web/stage/spatial_atlas.js`、`presets/v11_opensource_catchup.json` |
| 对照卡与竖版封面文字 | 无缩略图的 `bracket_node` 可用 `symbol` 指定卡面短语。3:4 海报标题支持两行排版 | 已实现 | `web/stage/spatial_atlas.js`、`web/stage/spatial_board.js` |
| 传统亮白三拍动态开场（4 套变体） | 全屏亮白摄影棚三段式开场：支持 `kinetic_trilogy`（搜索框→12卡→里程表）、`versus_clash`（双阵营 VS 对决）、`timeline_pulse`（水平时间轴脉冲）、`question_flip`（悬念问题卡 3D 翻转） | 已实现 | `web/stage/spatial_atlas.js:CineSpatialAtlas` (`prompt_showcase`) |
| 声明式口播同步动作与连线脉冲 | 支持 `read`（抬卡转正+景深虚化，含 `chart_card`/`radar_card`）、`explode`（体素/显卡/`layer_tower` 拆解）、`resize`、`flow` 脉冲；全面支持 `on_line`/`on_keyword`/`enter_on`/`enter_line`/`eliminated_on`/`flow_on`/`arrive_on`（兼容普通 `lines` 对齐字幕与 `offset_sec`） | 已实现 | `src/engine/spatial_atlas.py:compile_atlases,_compile_actions`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 摄影棚材质与电影机位光学 | `finish: "studio"` 开启纸面颗粒/压边/金属高光/接触阴影；机位支持 `lens`、`orbit_node`、`arc`、`dolly` 及 V12 `move`（`glide`/`sweep`/`rebound`/`dive`/`orbit`/`follow`）与 `arrive_on` 关键词落点 | 已实现 | `src/engine/spatial_atlas.py:compile_atlases`, `web/stage/spatial_atlas.js:CineSpatialAtlas` |
| 桌面 6 套主题与 7 种实验室道具 (`lab_prop`) | 主题 `atlas_light`/`paper_studio`/`slate_lab`/`engineering`/`blueprint`/`night_desk`；实验室道具 `tokens`/`library`/`multimodal`/`distill`/`reasoning`/`puzzle`/`agent` | 已实现 | `web/stage/lab_props.js:CineLab`, `web/stage/spatial_atlas.js`, `presets/v12_lab.json` |
| 透视卡面投影 MG 图层 (`nodes[].graphics`) | 在 `card`/`model_card` 纸面局部坐标绘制 `text`/`number`/`stamp`/`box`/`bar`/`circle`/`underline`/`strike`/`check`/`answer`，随卡片一起透视与抬卡 | 已实现 | `src/engine/spatial_atlas.py`, `web/stage/spatial_atlas.js`, `presets/v12_card_graphics.json` |
| V13 跨幕固定 ID 道具接力 (`prop_cues`) | 以固定 ID 跨幕继承 `plane`/`pencil` 的位置、朝向与可见性，支持 `flight.prop_id` 无缝续飞与 `retire` 退场 | 已实现 | `src/engine/atlas_direction.py:compile_props`, `web/stage/atlas_direction.js:CineDirection` |
| V13 统一实验判分绑定 (`experiments` + `graphics.bind`) | 编译期执行确定性 `last_choice` / `measurement` 计算并绑定到文本、圈注、印章、数字与进度条（无 `eval`/无外网） | 已实现 | `src/engine/atlas_direction.py:add_results,bind_layer`, `presets/v13_gaokao.json` |
| V13 漫画反应分格 (`panels`) | 在图谱中插入 `left`/`right`/`center` 漫画速度线分格，支持 `nod`/`bounce`/`lean`/`shock` 与非重叠校验 | 已实现 | `src/engine/atlas_direction.py:compile_panels`, `web/stage/atlas_direction.js:CineDirection` |
| 旅程专用 3D 道具集 (`journey_prop`) | 9 种叙事道具（`keyboard`/`earth`/`servers`/`tokens`/`attention`/`decode`/`stream`/`timing`/`letter`）与纸飞机跨幕飞行 | 已实现 | `web/stage/journey.js:CineJourney`, `src/engine/spatial_atlas.py`, `presets/v11_prompt_journey.json` |

### 模块 2：V10 动效内核、2.5D 混合舞台与共享空间白板

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| AE 双数字贝塞尔与速度分析 | 解析 `X/Y` 与 `cubic-bezier(...)`，混合牛顿-二分求根与实时速度采样，内置 `ae_snap`/`ae_charge`/`ae_glide`/`ae_cue_out`/`ae_drop_in` | 已实现 | `web/stage/core.js:CineCore`, `src/engine/validator.py:valid_ease` |
| 180° 快门自适应动态模糊与峰值切镜 | 24/30/60fps、`0°–360°` 快门多子帧累积（静止帧走单次采样快路径）、`whip_pan_left`/`whip_pan_right`/`zoom_match`/`slide_match_up` 与 `--debug-motion` 速度曲线 HUD | 已实现 | `web/stage/runtime.js:CineStageRuntime,__renderShutterAt`, `src/config.py:MOMENTUM_TRANSITIONS` |
| V10 共享空间白板 (`spatial_board`) | 70/20/10 配色（`paper_studio`/`slate_lab`）的 2.5D/3D 倾斜共享白板，含 `card`/`timeline_node`/`bar_3d`/`curve_plot`/`character_standee` | 已实现 | `src/engine/spatial_board.py:compile_boards`, `web/stage/spatial_board.js:CineSpatialBoard` |
| 2.5D 混合剪影舞台与经典 6 场景 | 支持 10 套天光、7 种运镜、视差图层、轨迹关键帧、关键词踩点 `cues`、景深/颗粒后处理及 6 套经典程序化场景 | 已实现 | `web/stage/hybrid_engine.js:CineHybridEngine`, `web/stage/presets_classic.js:CineClassicScenes` |
| MG 信息图、电影特效与故事组件 | 信息图（`big_stat`/`callout`/`scroll_card`/`stroke_paths`/`crowd_sim`/`compare`）、电影特效（`sunburst_rays`/`volumetric_beams`/`diagonal_split`/`formula_write`/`editorial_quote`/`flash_card`）、故事组件（`fractal_tree`/`quill_manuscript`/`wave_zeros`/`portrait_parade`） | 已实现 | `web/stage/infographic_engine.js:CineInfographicEngine`, `web/stage/cinema_fx.js:CineCinemaFx`, `web/stage/story_primitives.js:CineStoryPrimitives` |
| V4 兼容转发层 | 将旧版 `v4_living_engine` 符号转发到重构后的 `src.engine`/`src.audio` | 已废弃 | `src/v4_living_engine.py`（全仓无活跃导入） |

### 模块 3：原创专题舞台与 Three.js 离线 3D 空间引擎

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 离线 Three.js GLB 空间信息图 (`space`) | 内嵌裁剪版 Three.js + GLTFLoader，支持本地无扩展 GLB 2.0 模型按部件拆解/复原、3D 柱图/树图/卡片/立牌与 3D 空间动效声 | 已实现 | `src/engine/space.py:validate_space,check_glb`, `web/stage/space.js:CineSpace`, `web/stage/space3d.min.js`, `src/audio/motion_fx.py`, `tools/space/` |
| 对话舞台与四格漫画 (`dialogue_stage`) | 支持双人/单人对话、气泡、30Hz 干声驱动口型、四格漫回顾与 3:4 漫画整页导出 | 已实现 | `web/stage/dialogue.js:CineDialogue`, `web/stage/comic.js:CineComic`, `src/engine/comic.py:compile_story,export_pages`（独立 CLI `python -m src.engine.comic`） |
| 采样温度专题舞台 (`temperature` / `temperature_v3`) | 扭蛋机/分支叙事与 V3 导演精修镜头解释采样温度 | 已实现 | `web/stage/temperature.js:CineTemperature`, `web/stage/temperature_v3.js:CineTemperatureV3` |
| 丝网版画舞台与分层木偶 (`print_stage`) | 丝网版画排版与 6 套分层插画木偶动作驱动 | 已实现 | `web/stage/print_stage.js:CinePrint`, `web/stage/puppet.js:CinePuppet` |
| 10 套 AI 科普/辩论专题竖屏舞台 | 赛博电影 (`cyber_stage`)、推理显微镜 (`micro_stage`)、谣言击碎 (`shatter_stage`)、幻觉实验室 (`hallucination_stage`)、竞技场能力卡 (`arena_stage`)、中文房间 (`room_stage`)、AGI 升空 (`agi_stage`)、AI 辩论 (`debate_stage`)、深夜聊天 (`chat_stage`)、感官棱镜 (`prism_stage`) | 已实现（各用独立预设格式） | `web/stage/cyber_cinema.js`, `llm_micro.js`, `myth_shatter.js`, `hallucination_lab.js`, `arena_cards.js`, `chinese_room.js`, `agi_ladder.js`, `debate_ring.js`, `midnight_chat.js`, `sensory_prism.js` |

### 模块 4：角色立绘、骨骼驱动与视觉资产管线

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 日常立绘库与静态原画立绘演出 | `assets/character_packs/jp_daily/` 含 15 位 AI 娘共 34 张 PNG；`portrait_motion.js` 与 `takes.js` 保持完整高清静态原画直绘（零切块、零假嘴、零摇晃呼吸变形），人物节奏由镜头推拉、漫画分格入场、气泡与情绪符承载 | 已实现 | `web/stage/portrait_motion.js:CinePortrait`, `web/stage/takes.js:CineTakes`, `assets/character_packs/jp_daily/` |
| 程序化矢量角色引擎 | 零素材时的纯矢量人物回退绘制 | 已实现 | `web/stage/actor_engine.js:CineActorEngine` |
| V7.1 HD 分层自动抠图、VTracer 矢量化与三视图切分 | 支持 `hd`/`flat`/`cel`/`raw` 绑骨、颈部拆头 `--split-head`、三视图自动切分为 Multi-Pose 角色包及头身比例自动缩放 | 已实现 | `src/engine/vtracer_rig.py:rig_image_with_vtracer,rig_turnaround_sheet_to_pack,import_character_pack_pose` |
| V7.0 扁平角色 SVG 导入与静图去底剪影化 | 将二次元原图/普通照片转为 2~6 色分层矢量 SVG 或纯黑剪影/保色抠图资产入库，并可输出标准重绘提示词 | 已实现 | `src/engine/character_svg.py:convert_image_to_character_svg`, `src/engine/image_cutout.py:convert_image_to_asset` |
| 分层 SVG 骨骼提取与安全/质量体检 | 解析 `<g data-pivot>` 与命名部件，执行 SVG 安全、viewBox 与骨骼审计并支持 `--fix-svg` 自动修复 | 已实现 | `src/engine/svg_rig.py:extract_svg_rig_spec`, `src/engine/svg_audit.py:audit_silhouettes_dir,normalize_svg_text` |

### 模块 5：音频、配音、对齐与演播室混音

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 多引擎连贯配音、多幕音色克隆与局部补录 | 支持火山方舟 `Doubao-Seed-Audio-1.5`（长篇自动拆幕并用首幕 `reference_audio` 全程音色克隆 + RMS 响度对齐）、豆包 V3/V1、Edge-TTS 及外置干声；内置品牌读音纠音词典（`DEFAULT_PRONUNCIATION_MAP` + 剧本 `pronunciation` 覆盖）与单句/片段无损补录拼接（`patch_voice_segment` / `--patch-audio` / `/api/patch-line`） | 已实现 | `src/audio/tts.py:synthesize_continuous_voice,synthesize_multi_act_voice,patch_voice_segment,apply_pronunciation_map`, `src/config.py:DEFAULT_PRONUNCIATION_MAP` |
| 三级时间轴强制对齐与分幕锚定 DP-VAD | 自适应链路：原生词边界 DP → Whisper API → 本地 faster-whisper → **分幕锁定全局动态规划 VAD（`align_acts_to_audio` + 中英音节计重 `_spoken_units`，消除多幕语速差与英文品牌名权重偏移）** → 字数比例回退；支持 `atlas_captions` 无口播字幕保留 | 已实现 | `src/audio/aligner.py:align_lines_to_audio,align_acts_to_audio,align_lines_with_numpy_vad,_spoken_units`, `src/engine/timeline.py:build_voice_and_timeline` |
| 30Hz 干声嘴型同步 | 从音频能量提取 30Hz 帧级口型开合度并绑定到对话与 `gesture` 场景 | 已实现 | `src/audio/lip_sync.py:mouth_levels,attach_lips` |
| 节拍检测与高燃卡拍电音 BGM | NumPy 频谱通量 BPM/鼓点检测、推荐剪辑窗与 124 BPM 程序化电子卡拍 BGM 合成 | 已实现 | `src/audio/beat_sync.py:detect_audio_beats,synth_pv_electronic_bgm,resolve_beat_scene_durations` |
| V11 四乐章极简科技纪录片 BGM | 112 BPM 纯 NumPy 48kHz 立体声合成，自动贴合分幕切点演进（首拍脉冲与钟琴→拨弦低音→高潮→暖和弦尾声），通过 `bgm_id: "atlas_tech"` 或 `--bgm-file atlas_tech` 启用 | 已实现 | `src/audio/atlas_bgm.py:synth_atlas_documentary_bgm` |
| 情绪驱动原声与 Foley 音景合成 | 按分幕情绪合成弦乐/钢琴/雷雨环境音及内置 5 种 Foley WAV 包 | 已实现 | `src/audio/soundscape.py:synth_cinematic_soundscape,generate_builtin_foley_pack` |
| 48kHz 毫秒级微音效与 3D 空间动效声 | 8 种程序化微音效 + 本地 SFX 峰值对齐自动轨道 + `micro_sfx_mode: "transitions_only"` 保留幕内运镜及转场风声，过滤点击和快门声 + `space` 舞台运动音效 | 已实现 | `src/audio/micro_sfx.py:synthesize,collect_events,_filter_transitions_only,render_track`, `src/audio/motion_fx.py:motion_track` |
| FFmpeg 演播室混音 | 支持 BGM 人声侧链闪避（`--no-duck` 可关）、金句高潮厅堂混响、`-14 LUFS` 响度标准化（`--no-loudnorm` 可关） | 已实现 | `src/renderer/video.py` |

### 模块 6：渲染内核、增量缓存、审片与发布导出

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 视频分档导出 | CLI 与导演台单片、批量支持 draft 540p/24、preview 720p/30、master 1080p。固定布局视口，按档位调整像素密度。 | 已实现 | `src/config.py:video_settings`、`src/engine/pipeline.py`、`src/renderer/video.py` |
| 图谱原生草稿与自适应快门 | 全图谱视频草稿使用原生 540p 画布与 1× 纹理，投影沿用设计尺寸。按缓动速度与相机位移调整采样，转场、强制模糊保留原采样数。用 `CINELOOM_ADAPTIVE_BLUR=0` 固定采样上限对应的次数。 | 已实现 | `web/stage/{runtime,spatial_atlas}.js` |
| 静帧复用和漫画遮挡 | 同幕、同字幕、同机位且可证明可见图层静止时复用上一帧，每帧仍按原时间戳输出。完全不透明的漫画背景遮挡下跳过场景绘制。 | 已实现 | `web/stage/spatial_atlas.js:holdKey,render`、`web/stage/runtime.js:exportFrame` |
| 图谱 WebCodecs 直编 | macOS 自动模式下全图谱工程优先浏览器 AVC 编码，按幕输出 Annex B 后由 FFmpeg 封装。编码失败整片改用 libx264。常规路径支持画布 JPEG 或网页截图。编码器、采样策略纳入分幕缓存。[高考篇实测](../episodes/gaokao/README.md#渲染基准) | 已实现 | `src/engine/pipeline.py`、`src/renderer/{video,scene_cache}.py`、`web/stage/runtime.js` |
| 自动并发 | 每次启动导出时按可用内存、CPU 使用率、核数和总帧数决定 1–4 路，手动指定优先。 | 已实现 | `src/renderer/video.py:resolve_worker_count`、`psutil` |
| 图谱卡片纹理 | 投影剔除后再生成纹理，带动画图层的空白卡片复用纸底和阴影。每个舞台最多保留 16,777,216 像素卡片纹理，超限淘汰最久未使用项。 | 已实现 | `web/stage/spatial_atlas.js` |
| 无头 Chromium 多进程并发 CDP 渲染 | 常驻浏览器池 + 多路并发分片管道送 FFmpeg，自动探测硬件 H.264 编码（如 macOS `h264_videotoolbox`）与 `--no-gpu` 开关 | 已实现 | `src/renderer/video.py`, `src/renderer/browser.py:find_browser_executable` |
| 单幕内容哈希增量缓存 + V13 保守可见性裁剪 | 按引擎代码指纹 + 场景可见节点/资产/字幕求 SHA-256 键，`--only-scenes` 局部重渲无损 `concat`；V13 `outside_card` 避免改幕外静止卡引发全片重渲 | 已实现 | `src/renderer/scene_cache.py:compute_scene_cache_entries,parse_only_scenes`, `src/renderer/visibility.py:outside_card` |
| 极速关键帧快拍与 V12/V13 自动审片 | `--snapshot` 按幕拍关键帧与 3:4 封面；`--review` 自动覆盖落稳、读卡、拆解、飞行中段/交接前后、漫画分格与道具落点，输出 `review.json` 及投影/笔杆遮挡预警 | 已实现 | `src/renderer/snapshot.py`, `src/engine/director_review.py:review_shots,review_project,source_complete` |
| 静态剧本与动效对比度校验器 | 校验结构、缺失资产、SVG 合法性、关键词命中、AE 曲线语法、70/20/10 对比度、`atlas_stage` 动作/道具/分格边界 | 已实现 | `src/engine/validator.py:validate_project` |
| 按需舞台 JS 打包器 | 依据剧本实际用到的舞台类型与节点（`detect_required_stage_files`）按需内联对应 JS 模块，避免全量打包 32 套历史实验引擎 | 已实现 | `src/engine/stage_builder.py:detect_required_stage_files,build_master_stage_html` |
| 双画幅封面（3:4 + 16:9）、轻量上传版与四平台发布包 | 自动同步渲染 `3:4` 竖版 + `16:9` 横版摄影棚封面（`build_cover_html`）、支持 `--web-copy` 压制 `<45 MiB` 网页上传版（`transcode_web_copy`），并输出 `.srt` 与抖音/视频号/小红书/B站四平台文案包 | 已实现 | `src/engine/cover_builder.py:build_vertical_cover_html,build_horizontal_cover_html,build_cover_html`, `src/engine/exporter.py:transcode_web_copy,export_publish_pack` |
| AI 导演剧本生成（默认 V11 空间图谱）与批量队列 / 系列母版 | 支持 `mode="v11_atlas"`（默认 · 生成 V11 3D 空间图谱长片剧本，默认 hook_slam，保留 4 种传统变体）及 `v5_silhouette` 经典模式；`--batch` + `--series-kit` 批量套用系列母版 | 已实现 | `src/engine/generator.py:build_v11_atlas_prompt,build_director_prompt,generate_project_with_llm`, `src/engine/batch.py:run_batch_queue,apply_series_kit` |

### 模块 7：本地 Web 导演台、Agent Skills 与工具脚本

| 功能 | 说明 | 状态 | 源码路径与关键符号 |
| :--- | :--- | :--- | :--- |
| 本地 Web 导演台 | 实时预览 iframe（支持 `16:9` / `9:16` / `3:4 封面` / `16:9 封面` 四视图切换）、单幕局部补录与单幕快看、V11 空间图谱默认 AI 生剧本、动效曲线编辑、微音效试听、静态角色换图、审片点跳转、单幕重渲、批量队列与历史记录 | 已实现 | `app.py`, `web/index.html` |
| 项目内 Agent Skill（统一唯一版） | `cineloom-video`（整合联网事实核查、V11 3D 空间图谱、满屏双画幅、`impact_atlas` 封面、温润人声 + 运镜与转场音效与四平台质检规范；旧冗余 Skill 已清理） | 已实现 | `.agents/skills/cineloom-video/SKILL.md` |
| Three.js 离线运行库与教学模型构建脚本 | 打包 `web/stage/space3d.min.js` 及生成 `assets/models/` 下教学 GLB 的独立 Node 脚本 | 实验中（离线维护工具，非主运行链路） | `tools/space/vendor.mjs`, `tools/space/chip.mjs`, `tools/space/package.json` |
| 高考篇完整归档工程 | 含无损配音/原创配乐 `.flac`、字幕、台词、交互式 HTML 判分演示与复现文档 | 已实现 | `episodes/gaokao/` |

---

## 三、未深入读取范围与文档-代码差异项

### 3.1 本次未深入逐行读取的目录或文件（防止漏扫）

- `tests/`（46 个测试文件、共 241 项用例）：仅列出文件清单并运行过全量测试通过，未逐行审阅全部历史测试断言。
- `presets/`（39 份剧本 JSON）：已校验全部预设的两种剪辑选择，未逐份人工审片。
- `web/index.html`（3066 行）：仅扫描了全部 `/api/*` 请求端点与核心交互绑定，未逐行审查前端样式与所有表单边界校验逻辑。
- `web/stage/space3d.min.js`（3550 行）：压缩打包后的 Three.js 运行库，未人工展开阅读源码。
- `web/stage/` 中 10 套专题竖屏舞台 JS 的内部绘图细节：已确认导出对象与 `stage_builder.py`/`hybrid_engine.js` 接线关系，未逐行审阅每个 canvas 动画参数。
- `assets/` 下的二进制图片/音频/GLB 文件与 `tools/space/package-lock.json`：仅做目录分类与数量统计。

### 3.2 文档与代码差异清单

#### A. 仍需区分的能力

- 导演台可拖拽平面素材。完整三维物体拖拽和时间轴编辑仍属后续规划。
- `jp_daily` 已收录 15 位角色的 34 张立绘。旧交接记录中的补图任务已完成。
- 草稿和预览是 MP4 导出档位，沿用设计分辨率计算空间图谱可见性。关键帧审片与实时编辑保持原规格。

#### B. 入口核对

- 包版本、导演台元数据与命令行显示对应 V15.0.0。通过 `python cineloom.py --version` 检查。
- 四格漫画已接入主 CLI。SVG 体检可在网页查看结果，修复仍需显式运行 CLI。
- [高考篇](../episodes/gaokao/README.md)提供 V13 分镜和音轨。[当前交接](HANDOFF.md)记录本轮验收。
- **`tools/space/` 离线构建工具链**：仓库实际包含打包 Three.js 与生成教学 GLB 的 Node 工具（`vendor.mjs`、`chip.mjs`），多数概览文档未登记其存在。
- **`src/v4_living_engine.py` 兼容层与空资产目录**：`src/v4_living_engine.py` 已无任何业务引用；`assets/bgm/`、`assets/characters/`、`assets/voices/` 仅在启动时自动创建，Git 仓库内目前为 0 文件。
