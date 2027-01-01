# CineLoom V16 升级路线图（交接给 Codex / 大傻龙）

> **编制**：Antigravity（总导演） · **日期**：2027-01-02 · **基线**：`D:\CineLoom-V15`（`a3b54cf`）  
> **已锁定核心审美红线（最高优先级，严禁违背）**：
> 1. **「A 版稳重克制流」为唯一默认运镜基准**：白底网格真 3D 透视桌面 + 黑线卡片 + 红绿重点 + 静态高清校园立牌 + 60fps 180° 快门动态模糊。视野稳、不发晕、文字和图表一眼读完。
> 2. **克制转场**：`through`（强推进/圆形穿越）、`whip`（大角度甩镜）仅保留引擎可选兼容，**默认正片不启用**；镜头表现力转向**卡片内部信息演化（数据变形、手绘墨迹批注、论文原页局部放大）**而非花哨移镜。
> 3. **发布安全红线**：任何多平台分发工具默认只做「上传并存草稿 / 填好定时停在发布按钮前」，**绝不未经创作者确认自动公开点击发布**。
> 4. **全向后兼容**：不得破坏 `presets/reloj_31.json`、`presets/reloj_46.json`、`presets/v15_gaokao_20s.json`、`presets/v15_gaokao_performance_20s.json` 及既有 264 项单测与 32 项 SVG 体检。

---

## 一、本轮新增调研的可借鉴开源项目（避开 V15 已调研的 6 个项目）

| 领域 | 开源项目 | 核心可借鉴点 | 明确**不**照搬的部分 |
| --- | --- | --- | --- |
| **语义时间轴与波形对拍** | [motion-canvas/motion-canvas](https://github.com/motion-canvas/motion-canvas)（20.8k+ ★） | `waitUntil('marker')` 语义锚点机制 + 音频波形时间轴可视化拖拽校准，改一句台词或挪音乐无需人肉改 20 处秒数 | 不照搬 TS/JSX 编译链，保留 CineLoom 纯 JSON 声明式剧本 |
| **中文零漂移词级对齐** | [jianfch/stable-ts](https://github.com/jianfch/stable-ts) · [m-bain/whisperX](https://github.com/m-bain/whisperX) | 轻量无额外权重依赖的中文字符/词级防漂移时间戳对齐（`stable-ts`），以及复杂长片音轨强制对齐（`whisperX`） | 不强绑在线付费 API，设为可选离线增强对齐后端 |
| **手绘墨迹编辑部批注** | [rough-stuff/rough](https://github.com/rough-stuff/rough) · [rough-stuff/rough-notation](https://github.com/rough-stuff/rough-notation) | 3.8KB 级手绘质感标注（荧光笔涂抹、红笔圈注、双下划线、括号、划除），给白底卡片与 `paper_marks` 注入 Vox / 纸媒编辑部触感 | 不用杂乱涂鸦草稿风破坏白桌面的瑞士网格整洁感；须用确定性种子防 60fps 帧间闪烁 |
| **同卡平滑数据变形图** | [vizzuhq/vizzu-lib](https://github.com/vizzuhq/vizzu-lib) | 同一张图表内「柱状图 ↔ 折线图 ↔ 堆叠占比 ↔ 散点」原地几何插值变形，不切镜就能讲清数量与结构变化 | 不引入重型 WASM 运行时，直接用原生 Canvas 2D 实现轻量确定性 `morph_chart` 节点 |
| **多平台本地分发与封面适配** | [dreammis/social-auto-upload](https://github.com/dreammis/social-auto-upload) · [biliup/biliup](https://github.com/biliup/biliup) | 抖音 / 小红书 / B站 / 微信视频号本地持久化 Cookie 并发上传 + 定时发布/存草稿架构，彻底解决浏览器串行填表太慢和标签页互顶问题 | 严禁绕过平台验证或静默全自动直发，默认 `--mode draft` 或人工核对后发布 |
| **原生 GPU 200fps 渲染后端** | [skia-python](https://github.com/kyamagu/skia-python) · [moderngl/moderngl](https://github.com/moderngl/moderngl) · [3b1b/manim](https://github.com/3b1b/manim) | `skia-python` 矢量/字体高速光栅化为纹理 + `moderngl` 在 RX 9070 上离屏 3D 透视 + 180° 多子帧模糊合成直喂 FFmpeg（已在 `internet_alive` 实测 228 fps） | 不重写全部旧舞台，仅优先加速主力 `atlas_stage` 渲染路径并保留 Chromium 为 100% 兜底基准 |
| **节拍重拍与微拟音同步** | [CPJKU/madmom](https://github.com/CPJKU/madmom) / [librosa/librosa](https://github.com/librosa/librosa) · [comunita/syncfusion](https://github.com/comunita/syncfusion) | 准确区分小节重拍（downbeat）与普通拍，以及视觉动作起点同步轻量化触点拟音（纸张/笔锋划线声） | 不上重型扩散音频生成模型拖慢出片，保持轻量确定性合成 |

---

## 二、V16 分阶段施工路线（按 ROI 严格排序）

### Phase 1（P0-A）：语义时间锚点 `markers` + 导演台音频波形标尺（借鉴 Motion Canvas + stable-ts）

**要解决的痛点**：改一句台词、换一段 BGM 或挪 0.2 秒卡点，目前要手动改十几个 `t` / `steps` / `camera_stops` 时间戳，极易错位。

**具体任务**：
1. **引擎语义锚点编译器**（`src/engine/spatial_atlas.py`、`src/engine/timeline.py`）：
   - 在 `atlas_stage` 支持顶层 `markers: { "hilbert_in": 16.24, "hardy_in": 20.05, ... }`（可手动指定秒数，也可由 `beats` / `beat_index` 或 `on_keyword` 自动解析）。
   - `camera_stops[]`、`nodes[].steps[]`、`prop_cues[]`、`paper_marks[]`、`sfx_silence_windows[]` 统一支持 `at_marker` + `offset`（如 `{"at_marker": "hardy_in", "offset": -0.47}`），在编译期解算成绝对时间，**完全兼容既有纯秒数写法**。
2. **导演台底部音频波形 & 锚点标尺**（`web/index.html`、`app.py`）：
   - 新增后端接口 `/api/audio-peaks`（用 NumPy 快速抽样输出 400–800 点波形包络 + 检测到的重拍/气口位置，毫秒级返回）。
   - 导演台时间轴叠加轻量化波形条与可点击的 `markers` 竖线（拖动/修改某个 marker 秒数时实时刷新预览，并支持一键写回 JSON）。
3. **可选 `stable-ts` 中文零漂移对齐后端**（`src/audio/aligner.py`）：
   - 在 `align_mode` 增加可选 `"stable_ts"`（未安装时优雅回退现有 VAD / Whisper，不增加强依赖）。

**验收标准**：
- 挪动单个 `marker` 秒数，依赖它的机位、卡内步骤、静音窗口与风声自动同步偏移且保持 100% 随机跳帧确定性。
- 新增单测覆盖 `markers` 解析、循环/缺失报错提示、向后兼容与 `/api/audio-peaks`。

---

### Phase 2（P0-B）：编辑部「活卡片」双组件——手绘墨迹批注 `ink_marks` + 原地数据变形图 `morph_chart`（借鉴 Rough Notation + Vizzu）

**要解决的痛点**：定调「A 版稳重克制流」后，镜头不炫技，就需要**卡片内部极致的清晰度与视觉叙事爽感**来拉满完播率。

**具体任务**：
1. **确定性手绘墨迹批注 `ink_marks`**（新建 `web/stage/ink_marks.js`，接入 `web/stage/spatial_atlas.js` & `web/stage/study_sheet.js`）：
   - 支持 5 种克制耐看的编辑部笔触：`highlight`（半透明荧光笔横涂）、`circle`（手绘红/绿微歪椭圆圈）、`underline`（双笔锋下划线）、`bracket`（侧边括号批注）、`strike`（斜笔划除）。
   - 采用基于 `node.id + mark_index` 的确定性伪随机抖动（**零帧间抖动**，满足 60fps 随机跳帧与 180° 快门采样完全一致）。
   - 既可用于普通 `card` / `study_sheet`，也可直接叠在 `paper_marks`（真实论文/官网截图局部放大）上，实现「放大原页 → 荧光笔高亮一句关键数据 → 红笔圈出结论」的王牌科普镜效！
   - 可选绑定轻微笔锋/纸张微音效（默认关闭或超低增益 `<= 0.14`，绝不抢戏）。
2. **同卡原地数据变形图 `morph_chart`**（新建 `web/stage/morph_chart.js`，在 `src/engine/spatial_atlas.py` 注册新 `kind: "morph_chart"`）：
   - 支持单张白底卡片内通过 `steps[]` 在 `bar`（柱状图）↔ `stacked`（堆叠占比条）↔ `line`（折线趋势）↔ `compare`（双组对照）之间做**元素级平滑插值变形**（同一数据项的颜色与标签连续跟踪，观众一眼看懂结构变化，无需切镜）。
   - 保留强制 `illustrative: true` 或 `source + as_of` 事实合规门禁（复用现有 `director_review` / `growth` 校验）。

**验收标准**：
- 用 `tools/render_range.py` 产出一支 12 秒 9:16 60fps 样片 `output/v16_demo/living_cards_9x16.mp4`（保持 A 版稳重机位）：前 6 秒演示真实网页/论文局部放大 + `ink_marks` 荧光笔/红圈，后 6 秒演示 `morph_chart` 柱状→占比→趋势变形。
- 关键帧抽检手机 240px 缩略图与正片可读性、随机跳帧逐字节一致、单测全过。

---

### Phase 3（P1）：四平台极速预填/存草稿分发器 + 3:4 防裁字封面生成器（借鉴 social-auto-upload + biliup）

**要解决的痛点**：当前通过通用浏览器 Agent 逐个填 4 个平台耗时 15–20 分钟，且容易发生标签页覆盖、上传沙盒清理和 16:9 封面在抖音/小红书被裁字告警。

**具体任务**：
1. **3:4 防裁字智能封面适配**（`src/engine/cover_builder.py`、`cineloom.py`）：
   - 横屏视频导出时，自动从 16:9 成片关键帧重构一张**带顶部留白大标题 + 中下部主画面居中**的专用 3:4 竖版推荐封面（彻底消除抖音「文字展示不全」警告，同时保留 16:9 横版封面给 B 站与视频号）。
2. **四平台并发预填/草稿 CLI `tools/publish_dispatch.py`**（参考 `social-auto-upload` 本地 Playwright 持久化上下文设计）：
   - 读取任意输出目录的 `publish_copy.json`、`*_cover_16x9.png`、`*_cover_3x4.png` 与主 `.mp4`。
   - 支持本地独立 Profile/Cookie 持久化（`output/_publisher_profiles/`，严禁入 Git），支持 `--platforms douyin,xhs,bilibili,channels` 与 `--schedule "2027-01-03 11:40"`。
   - **安全铁律**：默认 `--mode draft`（四平台并发上传、自动填好标题/正文/话题/对应比例封面/定时时间后**保存草稿**，或 `--mode review` 保持页面停在最终发布按钮前供人工点击确认），**严禁提供无确认静默直发开关**。

**验收标准**：
- 离线单测覆盖 `publish_copy.json` → 四平台字段映射（字符上限截断、B站分区/标签、小红书 20 字标题、视频号 6–16 字短标题、定时时间校验）及 3:4 封面 240px 对比度/安全区检查。
- 实测本地单次启动 4 平台并发预填耗时控制在 90 秒内（不含首次扫码）。

---

### Phase 4（P2）：`atlas_stage` 原生 GPU（Skia + ModernGL）加速渲染后端（借鉴 skia-python + moderngl）

**要解决的痛点**：长片（2–5 分钟 1080p 60fps）走 Chromium CDP 仍需数分钟，而本机 RX 9070 在 `internet_alive` 上已实测达到 **228 fps**。

**具体任务**：
1. 抽象 `src/renderer/atlas_gpu.py`（可选 `--backend gpu`，默认仍保持 `chromium` 不变）：
   - 静态/步进卡片纹理通过 `skia-python`（或 Chromium 一次性预烘焙卡片纹理集）缓存到 GPU 纹理图集。
   - 桌面网格、真 3D 针孔投影（与 `spatial_atlas.js:makeProjector` 数学完全一致）、静态立牌、接触阴影与 180° 多子帧累积模糊全部在 `moderngl` 离屏 FBO 内完成，直接 pipe RGBA 进 FFmpeg。
2. **像素等价门禁**：在 `reloj_46.json` 抽取 10 个关键时间点，校验 `--backend gpu` 与 `--backend chromium` 的 SSIM / 均方误差与首帧/落点对齐精度，只有通过一致性验收的节点类型才走 GPU 快路径，遇未支持节点自动透明回退 Chromium。

**验收标准**：
- `reloj_46.json`（46.25s，2775 帧，1080×1920 60fps 4×快门采样）整片渲染时间压进 **20 秒内**（对比 Chromium 提速 ≥5×），画质视觉等价、随机跳帧一致。

---

## 三、给大傻龙（Codex）的直接派单指令（分期执行，每期独立验收）

> 每次只派一个 Phase，做完由 Antigravity（总导演）逐帧验收再开下一期，严禁一次铺太大失控：

1. **第一棒（建议先跑）**：*“按 `docs/V16_UPGRADE_ROADMAP.md` 执行 **Phase 1（P0-A）**：实现 `atlas_stage.markers` 语义时间锚点、`at_marker` 编译与导演台 `/api/audio-peaks` 波形标尺，附完整单测并保持 264 项旧测试全绿，不改动原版预设。”*
2. **第二棒**：*“按 `docs/V16_UPGRADE_ROADMAP.md` 执行 **Phase 2（P0-B）**：实现确定性手绘批注 `ink_marks` 与原地数据变形图 `morph_chart`，并用 `tools/render_range.py` 渲染 12 秒 A 版稳重流对照样片 `output/v16_demo/living_cards_9x16.mp4` 交导演审片。”*
3. **第三棒**：*“按 `docs/V16_UPGRADE_ROADMAP.md` 执行 **Phase 3（P1）**：补齐横屏自动生成防裁字 3:4 封面 + 四平台本地安全预填/存草稿分发器 `tools/publish_dispatch.py`（严守不自动点发布红线）。”*
4. **第四棒**：*“按 `docs/V16_UPGRADE_ROADMAP.md` 执行 **Phase 4（P2）**：落地可选 `--backend gpu`（Skia + ModernGL）加速管线并用 `reloj_46.json` 跑像素对齐与耗时基准。”*
