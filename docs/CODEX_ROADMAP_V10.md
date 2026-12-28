# CineLoom V10 动效质感与空间白板升级路线图（Codex 执行 Spec）

> **基准提交**：`6133f67`（CineLoom V9.5+）  
> **对标参考**：B 站 `粉猫FAster`《AI 动画教学 01：模型/审美/音效/Harness》（`BV13K1QzFEHb`）&《AI 动画教学 02：速度曲线，让 AI 动画丝滑的关键》（`BV1oQCszdEVa`）  
> **总目标**：让 CineLoom 产出的纯代码 2.5D/3D 动画在**动效丝滑度、动态模糊、镜头动量衔接、空间叙事秩序与毫秒微音效**上达到或超越参考片水准，同时叠加 CineLoom 既有的 **日系 AI 娘立绘库（`jp_daily/` / `pearl/`）与 9:16/16:9 双画幅自动出片优势**。

---

## 执行原则（给 Codex 的硬约束）

1. **按三轮渐进落地，每轮独立提交并保持全部现有单测（126+）与 SVG 审计全绿**；不要一次性重写所有旧舞台破坏兼容性。
2. **遵守 [docs/SESSION_HANDOVER.md](SESSION_HANDOVER.md) 全部创作者红线**：
   - 9:16 手机安全区：`x ∈ [8%, 92%]`，`y ∈ [15.5%, 78%]`（有底部字幕时主内容留在 `y <= 70%`）；
   - 严禁露出 `CINELOOM` / `影织` 于片尾或画内文案；严禁营销套话与尬萌词；
   - 严禁提交未过审候选图、本地 BGM `.mp3` 或渲染 `.mp4` 进 Git。
3. **每轮必须跑可视化自检**：至少用 `--snapshot` 拍出 16:9 与 9:16 关键帧，并对照验收标准核验无裁切、无文字散架、无残影错位。

---

## 第一轮（P0 · 地基级丝滑质变，全引擎受益）

### P0-1 · AE 双数字贝塞尔曲线内核（`web/stage/core.js`）
- **痛点**：当前 `web/stage/core.js` 仅有 4 个基础弱曲线（`easeInOut` 为二次方 `2t²`，峰值速度仅 `2.0x`），动画发僵像 PPT。
- **实现要求**：
  1. 在 `web/stage/core.js` 新增高精度牛顿-二分混合求解器 `cubicBezier(x1, y1, x2, y2)`（误差 `< 1e-5`，对 `0/100` 与 `100/0` 等端点导数为 0 的极端控制点自动走二分兜底，严禁出现 `NaN`）与 `aeEase(inPct, outPct)`：
     - 映射公式：`aeEase(X, Y) => cubicBezier(X / 100, 0, 1 - Y / 100, 1)`，其中 `X, Y ∈ [0, 100]`。
  2. 注册 **3 大物理形态 · 5 个标准具名预设**（支持直接写 `"100/100"` / `"0/100"` / `"80/80"` 等任意双数字字符串，或具名别名）：
     - `"100/100"` / `"ae_snap"`：`cubicBezier(1.0, 0, 0.0, 1)`（强力推拉、镜头切换；`t ∈ [0.25, 0.75]` 完成 ~94% 位移，中段尖峰极锐利）
     - `"100/33"` / `"ae_charge"`：`cubicBezier(1.0, 0, 0.67, 1)`（前蓄力后爆发）
     - `"33/100"` / `"ae_glide"`：`cubicBezier(0.33, 0, 0.0, 1)`（轻快起势、长尾柔停）
     - `"0/100"` / `"ae_cue_out"`：`cubicBezier(0.0, 0, 0.0, 1)`（台球式缓出：卡片画外飞入、菜单弹出）
     - `"100/0"` / `"ae_drop_in"`：`cubicBezier(1.0, 0, 1.0, 1)`（落体式缓入：`0/100` 的精确时间镜像，用于高速吸走退场、切镜冲顶）
  3. 扩展 `applyEase(t, spec)`：兼容既有 `'linear' | 'ease_in' | 'ease_out' | 'ease_in_out' | 'ease_out_back'`，新增解析 `"X/Y"`（如 `"85/100"`）、`"cubic-bezier(...)"` 与上述 5 个预设名，并暴露 `sampleCurveVelocity(spec, t, dt = 1/60)`（中心有限差分数值速度，保证在 `100/100` 拐点及 `0/100` / `100/0` 端点均返回有限正数、不返回 `Infinity`/`NaN`，供动态模糊自适应判定与调试叠加层使用）。
  4. 在 `web/stage/hybrid_engine.js`（摄像机推拉、路径关键帧、资产入场）与 `web/stage/runtime.js`（转场进度）全面接入 `applyEase`。
- **验收**：
  - 新增 `tests/test_v10_motion_curves.py`（Node 或 Chromium 执行验证，或同构 Python/JS 校验）：
    - 对称 `aeEase(X, X)` 在 `t=0.5` 的解析速度满足 $v(0.5) = 1 / (1 - X/100)$（例如 `aeEase(50, 50)` 为 `2.0x`，`aeEase(80, 80)` 在 `[4.8, 5.2]` 区间）；
    - `aeEase(100, 100)` 满足 `f(0.25) < 0.05`、`f(0.5) ≈ 0.5`、`f(0.75) > 0.95`，且 `sampleCurveVelocity("100/100", 0.5)` 为有限值并显著高于 `ease_in_out`（`> 4.0x`）；
    - `aeEase(0, 100)` 在 `t=0.12` 速度约 `2.05x`、显著高于 `t=0.72` 且单调递减；`aeEase(100, 0)` 满足精确时间镜像 `f_100_0(t) ≈ 1 - f_0_100(1 - t)`；
    - 既有 5 种旧缓动字符串行为 100% 向下兼容。

### P0-2 · 180° 快门动态模糊 + 原生 60fps 管线（`runtime.js` + `video.py` + `cineloom.py`）
- **痛点**：强张力尖峰曲线（`100/100`、`0/100`）在单时间点采样（`0°` 快门）下必然跳格频闪；绝不能磨平曲线，必须引入快门时间积分动态模糊。
- **实现要求**：
  1. 在 `web/stage/runtime.js` 暴露可选快门混合渲染入口 `window.__renderShutterAt(t, frameIdx, shutterAngle, samples)`（也可通过 `window.__CINELOOM_CONFIG.shutter_angle` / `shutter_samples` 配置）：
     - 快门时长 `shutterDur = (shutterAngle / 360) * (1 / fps)`（`180°` 时为半帧时长）；
     - 复用一块离屏 accumulation canvas，在 `[t - shutterDur * 0.5, t + shutterDur * 0.5]` 内等距采样 `N` 个子帧（默认 `samples=5`，可配 `3..8`），以等权或三角核权重叠加绘制到主画布；
     - **自适应快路径（必做）**：若当前幕处于静止稳态（无转场、且本幕活跃曲线瞬时速度低于阈值、且未强制开启 `force_blur`），自动退化为 `1` 次绘制（零额外性能损耗）；仅在转场期、相机快速运动期或资产入/退场加速窗开启多子帧混合！
     - 同步支持 `global.__CINELOOM_CONFIG.fps = 60`（所有 `t = fi / fps` 严格按物理秒计算，30fps 与 60fps 速度完全一致）。
  2. 在 `cineloom.py`、`src/engine/pipeline.py`、`src/engine/stage_builder.py` 与 `src/renderer/video.py` 透传参数：
     - `--shutter-angle`（float，默认 `0`，推荐 `180`）
     - `--shutter-samples`（int，默认 `5`）
     - `--fps` 扩展验证支持 `24 | 30 | 60`（硬件编码 `h264_videotoolbox / h264_nvenc / h264_amf / libx264` 均保持 crisp 码率）。
  3. 确保 `src/renderer/scene_cache.py` 将 `shutter_angle`、`shutter_samples`、`fps` 纳入内容哈希，参数改动自动失效旧缓存。
- **验收**：
  - `tests/test_v10_shutter_blur.py`：对同一张 `100/100` 高速横移卡片，在峰值速度帧比较 `shutter_angle=0` 与 `shutter_angle=180` 渲染结果，确认 `180°` 存在平滑运动拖影（边缘过渡像素占比显著提升且无整帧黑屏/偏暗，平均亮度误差 `< 2%`）；静止帧自动走 1x 快路径。

### P0-3 · 动量匹配峰值切镜转场（Momentum Match · `CUT @ PEAK`）
- **痛点**：现有 `crossfade` / `horizontal_wipe` 属于独立双画面叠化，两镜速度在切点归零，缺少 AE 剪辑的连贯推力。
- **实现要求**：
  1. 在 `web/stage/runtime.js` 与 `src/config.py` (`TRANSITION_OPTIONS`) 新增 3 种动量接力转场：
     - `whip_pan_left` / `whip_pan_right`：切点前 `0.22s` 前镜用 `100/0` 高速加速甩出，切点瞬间切换到后镜并用 `0/100` 从高速冲入并丝滑刹停；
     - `zoom_match`：前镜 `100/0` 快速推进放大至 `1.38x`，峰值切点切入后镜从 `0.78x` 用 `0/100` 承接冲量落回 `1.0x`；
     - `slide_match_up`：前镜 `100/0` 上推离场，后镜 `0/100` 从下高速接力落位（极适合 9:16 竖屏信息流快切！）。
  2. 支持转场期自动触发 `P0-2` 的 `180°` 快门动态模糊（即使普通帧走 1x 快路径，转场窗口自动开启子帧模糊！）。
- **验收**：
  - 新增对应转场单测 + 60fps 对比小样，确认切点前后速度曲线连续无停顿。

---

## 第二轮（P1 · 3D 透视共享空间舞台 + 毫秒级微音效，直接对标并反超参考片）

### P1-1 · 3D 透视共享空间白板舞台引擎（`web/stage/spatial_board.js`）
- **核心设计**：把参考片最吸睛的“浅色网格 3D 倾斜无限白板 + 镜头在节点间丝滑穿梭”工程化为 CineLoom 原生舞台引擎，并融合我们的日系 AI 娘立绘作为 **3D 桌面立牌**（视觉记忆点直接超越纯图表白板！）。
- **视觉与工程规范**：
  1. **70 / 20 / 10 克制美学主题系统**：
     - 默认 `theme: "paper_studio"`：~70% 暖白细网格画布（`#F6F5F1` + `#E6E4DC` 网格线）、~20% 炭黑结构描边与字色（`#181A1F`）、~10% 语义强调色（默认松石绿 `#1F8A70` + 警示砖红 `#D94E3B`，支持主题覆盖）；
     - 额外支持 `theme: "slate_lab"`（浅冷灰科技纸艺）以防连载撞脸。
  2. **共享世界坐标系 + 虚拟 3D 透视摄像机**：
     - 剧本在 `composition.spatial_board` 中声明 `nodes[]`（位于同一无限平面 `(wx, wy, w, h)` 的卡片、流程图块、3D 柱状图块、曲线演示盒、AI 娘 3D 立牌）和 `edges[]`（带流动虚线/箭头的节点连接线）；
     - 每幕（或幕内 `camera_stops[]`）只需声明目标 `focus_node`（或 `(cam_x, cam_y, zoom, tilt_x_deg, yaw_deg)`）与 `ease: "100/100"`，相机自动在世界坐标间用透视投影（Canvas2D 梯形透视/CSS3D 矩阵，兼容无头 Chrome 100% 稳定渲染）平滑漫游——**跨幕之间共享世界状态，零硬切！**
  3. **Unified Parent 铁律（`Δt = 0.00s`）**：
     - 每张卡片的外框、标题栏、正文字块、阴影、内置微图表、小标签严格绑定同一局部变换矩阵与同一条 `0/100` 入场曲线，绝不散架错位。
  4. **特色高质感模块（节点 `kind`）**：
     - `card`：圆角细描边白卡 + 柔和接触阴影 + 编号胶囊标签 + 要点清单；
     - `bar_3d`：带顶面/侧面受光层次的微 3D 立体柱状块（复刻 EP01 经典对比柱与 1×/2×/3× 飞轮柱）；
     - `curve_plot`：实时渲染 `s(t)` 位移曲线与 `v(t)` 速度山峰曲线 + 同步运动小滑块；
     - `character_standee`：把 `jp_daily/` 或 `pearl/` 透明立绘渲染为带底座阴影、略微前倾立于网格白板上的 **2.5D 亚克力立牌**（支持 `0/100` 弹起与呼吸微动）；
     - `timeline_node`：主干水平/纵向进度节点轨道（类似 EP01/EP02 的 `PART 01 → PART 02 → PART 03` 全局俯瞰总览！）。
  5. **双画幅自适应**：
     - 同时完美支持 **16:9 横屏深度教学/科普** 与 **9:16 竖屏快节奏拆解**（竖屏下自动收窄卡片宽度并强制锁定 `x ∈ [8%, 92%], y ∈ [15.5%, 78%]` 安全区），并配套 `spatial_poster` 3:4 封面模板。
- **验收**：
  - 新增 `web/stage/spatial_board.js`、`presets/spatial_board_demo.json`、`tests/test_spatial_board.py`（含 Chromium 边界与安全区检测）；
  - 渲染一支 30–40s `60fps + 180°` 样片（包含总览俯瞰 → 推入 4 张卡片 & 3D 柱块 → AI 娘立牌登场 → 曲线演示 → 拉远收尾）。

### P1-2 · 毫秒级动效微音效合成器（`src/audio/micro_sfx.py`）
- **痛点**：现有 `soundscape.py` 仅有 5 种环境/大音效，缺少卡片弹出、镜头甩切、节点点亮、刻度跳动等精细微音效，视频容易显“干”。
- **实现要求**：
  1. 新增纯 NumPy 零依赖参数化合成模块 `src/audio/micro_sfx.py`，内置 **8 种干净克制的现代动效微音效**（48kHz 立体声，高频柔和无爆音）：
     - `whoosh_fast`（0.24s，匹配 `whip_pan` / `100/100` 相机高速切换）
     - `whoosh_soft`（0.42s，匹配缓推拉镜头移动）
     - `card_pop`（0.11s，清脆木质/气泡低频弹性，匹配 `0/100` 卡片飞入）
     - `ui_tick`（0.045s，极短机械微咔哒，匹配要点逐条点亮/打字/数字步进）
     - `shutter_snap`（0.08s，利落快门切镜音）
     - `chime_hit`（0.35s，温暖泛音叮声，匹配重点结论/高亮节点）
     - `sub_drop`（0.55s，克制低频下潜，匹配大标题/反差揭晓）
     - `riser_short`（0.65s，短促扫频抬升，匹配冲顶前蓄力）
  2. **自动动效事件轨（Auto SFX Timeline）**：
     - 从 `timed_scenes` 自动提取转场时刻（`whip_pan/zoom_match/diagonal_slash` → `whoosh_fast` / `shutter_snap`）、`spatial_board` 节点入场与镜头切换时刻、以及剧本显式声明的 `sfx_events: [{"t" | "at" | "on_keyword", "type": "card_pop", "gain": 0.7}]`；
     - 同样支持加载 `assets/sfx/` 本地外部 WAV/MP3 素材并自动按能量峰值对齐到事件点（`align_sfx_peak`）。
  3. 接入 `src/engine/pipeline.py` 与 `src/renderer/video.py`：独立生成 `micro_sfx.wav` 并在 FFmpeg 混音图中叠加在 BGM 之上、人声之下（默认不触发过强侧链挤压，响度保持 `-14 LUFS` 干净透亮），支持 CLI 开关 `--no-micro-sfx`。
- **验收**：
  - 新增 `tests/test_v10_micro_sfx.py`：验证 8 种音效波形无 NaN/削波、峰值精确对齐事件时间戳（误差 `< 15ms`），且端到端 FFmpeg 混音图正常输出 48kHz 立体声 AAC。

---

## 第三轮（P2 · Harness 飞轮与导演台体验收口）

### P2-1 · 动效审美铁律 Harness（`validator.py` + `AGENTS.md` + `SKILL.md`）
1. 在 `src/engine/validator.py` 新增 V10 动效体检告警（不破坏旧预设 `ok=True`）：
   - 对使用 `spatial_board` 或显式 `whip_pan` / `100/100` 曲线的剧本，检查 `shutter_angle` 是否为 `0` 并提示建议开启 `180°`；
   - 校验 `ease` 字段语法合法性（标准名 / `X/Y` 双数字 / `cubic-bezier(...)`）；
   - 校验 `spatial_board` 节点的 `focus_node` 引用完整性与 70/20/10 对比度基本约束。
2. 更新 `.agents/skills/cineloom-director/SKILL.md` 与 `AGENTS.md`：写入 **AE 双数字曲线选型表、180° 动态模糊铁律、峰值切镜规则、70/20/10 配色与微音效配音表**，形成参考片强调的“沉淀 Skill 越做越快”飞轮。
3. 在 `--snapshot` 增加可选 `--debug-motion` 开关：在快拍画面角落叠加当前帧的 `v(t)` 速度曲线缩略图与 `shutter_angle` 状态，方便质检。

### P2-2 · Web 导演台 V10 控件（`web/index.html` + `app.py`）
1. 在导演台侧栏增加：
   - 5 档 AE 双数字曲线选择器（附实时 Canvas `v(t)` 山峰速度预览图）；
   - `180° 动态模糊` 开关与 `30 / 60 fps` 导出切换；
   - `微音效（Micro-SFX）` 开关与单音效试听按钮；
   - `spatial_board` 节点列表快速跳转预览。

---

## 给 Codex 的直接开干指令模板（复制即用）

> **Round 1 指令（先做 P0）**：  
> 请阅读 `docs/CODEX_ROADMAP_V10.md`、`AGENTS.md` 和 `docs/SESSION_HANDOVER.md`，先完整实施 **第一轮（P0-1 AE 双数字贝塞尔曲线内核 + P0-2 180° 快门动态模糊与 60fps 管线 + P0-3 动量匹配峰值切镜转场）**。补齐对应单元测试，确保全套 `unittest` 与 `--audit-svg` 全绿，并用 `--snapshot` 和一段 10 秒 60fps 对比测试确认 180° 模糊与峰值切镜无跳格/偏暗，完成后提交到 git 并汇报结果，等我确认再进入第二轮 P1。
>
> **Round 2 指令（再做 P1）**：  
> 继续按 `docs/CODEX_ROADMAP_V10.md` 实施 **第二轮（P1-1 `spatial_board` 3D 透视共享空间舞台 + AI 娘立牌 + `spatial_poster` + P1-2 `micro_sfx.py` 毫秒微音效合成器与自动事件轨）**。生成 16:9 和 9:16 关键帧检查安全区与 Unified Parent 完整性，渲染一支 30 秒 60fps 180° 动态模糊标杆样片到 `output/`（不提交 mp4），全部单测通过后提交代码。
>
> **Round 3 指令（最后收口 P2）**：  
> 按 `docs/CODEX_ROADMAP_V10.md` 实施 **第三轮（P2-1 Harness 动效校验与 Skill 沉淀 + P2-2 Web 导演台曲线/模糊/微音效控件）**，跑全套测试并更新交接文档。
