# CineLoom 当前工作交接 · V14 P0–P2 已交付（待用户确认）

2026-12-30 · `main` · **V14.0.0** · [全量功能清单](FEATURES.md) · [复现脚本](../tools/render_gaokao_open.py)

> **当前停靠点**：V14 P0–P2（镜头语言 + 三人分层动作 + 漫画分格气泡与高考开头 20 秒样片）已全部完成验收并推上 GitHub。**按用户指令停下等待样片确认，尚未启动 P3 场景互动或 P4 自动导演，未做任何平台发片。**

## 1. 已完成（V14 P0–P2）

- **P0 镜头语法与连续性**：新增 `src/engine/takes.py:compile_take` 与 `web/stage/takes.js:CineTakes`，支持 8 种镜头（`shoulder` 越肩 / `reverse` 正反打 / `pov` 主观 / `rack` 移焦 / `wipe` 遮挡 / `reaction` 反应 / `pullback` 拉远 / `follow` 跟随 + `auto` 自动选镜）、越轴检测（`reset_axis` 显式换空间）及防连续三次同运镜校验。
- **P1 三人分层动作与 24 动作复用**：在 `web/stage/portrait_motion.js` 接通 Claude（`claude_casual_coat.png`）、GPT（`gpt_school_smile.png`）、Gemini（`gemini_casual_wave.png`）三人的分层手臂/头发/30Hz 局部时钟唇动（`src/audio/lip_sync.py`），实现 24 个动作（`ACTIONS`）与矢量道具复用；严格保留原画眼睛，无自动眨眼或改眼。
- **P2 漫画分格与高考开头 20 秒重做**：支持 7 种版式（`solo`/`duo`/`slash`/`lead`/`strip`/`inset`/`burst`）、5 种对白气泡、6 种漫画情绪、字幕避让与双卷对比判分；落地 `presets/v14_gaokao_open.json`（8 幕 20.0 秒，复用原配音前 18.45 秒 + 尾段配乐，保留 `presets/v13_gaokao.json` 与 `episodes/gaokao/*.flac` 未改动）。
- **样片导出与验收**：通过 `tools/render_gaokao_open.py --workers 4` 导出 1080p60 / 180° / 4 次采样 / 16:9 / 1200 帧样片至本地 `output/gaokao14/AI_娘参加高考_·_谁在出题_16x9_1080p.mp4`（耗时 `26.13s`，`VFR=0`，`mean -17.2 dB`，`max -2.3 dB`，已人工核对 12 帧接触表确认名牌、标题与人脸零遮挡）。
- **回归测试与体检**：修复 `tests/test_v14_takes.py` 中 `TimedSubtitle.raw_text` 字段名（包含无头 Chromium 实测全部 24 动作、7 版式、8 镜头、6 情绪与 5 气泡），全仓库 **222/222 单元测试全绿** + **32/32 SVG 体检 PASS**。

## 2. 本轮修改与新增文件

- 新增：`src/engine/takes.py`、`web/stage/takes.js`、`presets/v14_gaokao_open.json`、`tools/render_gaokao_open.py`、`tests/test_v14_takes.py`
- 修改：`src/audio/lip_sync.py`、`src/config.py`、`src/engine/{pipeline,spatial_atlas,stage_builder,validator}.py`、`web/stage/{hybrid_engine,portrait_motion,spatial_atlas}.js`、`README.md`、`pyproject.toml`、`docs/{FEATURES,HANDOFF,SESSION_HANDOVER}.md`

## 3. 已知边界与约束

- 手势与动作基于已有立绘切片和矢量道具，非逐帧重画；仅 Claude 风衣、GPT 校服、Gemini 挥手三张图带专用分层配置，其余 `jp_daily/` 立绘保持呼吸与视差。
- 本地样片 `output/gaokao14/` 不随 Git 分发；运行 `.venv/bin/python tools/render_gaokao_open.py --workers 4` 可随时无损复现。

## 4. 下一步动作（等用户审片确认后执行）

1. 等待用户审看 `output/gaokao14/AI_娘参加高考_·_谁在出题_16x9_1080p.mp4`（20 秒样片）并反馈镜头节奏、漫画版式与三人表演意见。
2. 确认后由用户决定：继续微调 P0–P2 / 用 V14 重做完整版高考篇 / 或启动下一阶段（P3 场景互动 / P4 自动导演）。
