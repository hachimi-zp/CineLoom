# CineLoom 当前工作交接 · V11 空间图谱全套产品优化（P0–P2 全部落地）

2026-12-30 · `main` · **V14.0.0** · [全量功能清单](FEATURES.md) · [V11 主风格规范](../.agents/skills/v11-spatial-atlas-doc/SKILL.md)

> **🎯 默认主风格铁律（最高优先级）**
>
> - **唯一正片主风格**：以已发布的 **《AI 混战 1000 天》**（`presets/v11_ai_1000days_epic.json`）与 **《一条提示词的环球旅行》**（`presets/v11_prompt_journey.json`）为基准——亮白摄影棚网格桌面 + 真 3D 针孔透视空间图谱 + 极简描边字幕 + 16:9 60fps。
> - **AI 娘角色定位**：纯净静态高清 2.5D 立牌，严禁 2D 切块皮影旋转、贴皮假嘴、橡皮拉伸或身体摇晃。
> - **V14 漫画模式**：`atlas_stage.take` 仅作为可选副模式冻结保留，不用于默认正片、不开发 P3/P4。

## 1. 本轮已完成（全部 7 项产品优化 + 旗舰新片实战落地）

- **旗舰新片《开源模型，为什么一年就追上了闭源巨头？》**（`presets/v11_opensource_catchup.json`）：
  - 8 幕 4 大幕 `140.23s`（2 分 20.2 秒）1080p60 旗舰 V11 3D 空间图谱科普纪录片（《AI 混战 1000 天》姊妹篇）；
  - 全链路实战验证今日全部新能力：`versus_clash` 双阵营亮白开场、`chart_card`（-95% 成本暴跌曲线）、`layer_tower`（开源四层加速栈 3D 拆解）、`radar_card`（五维能力雷达）、声明式口播踩点、4 幕自动首幕音色克隆 + `Qwen→千问`/`MoE` 纠音 + **分幕锁定 DP-VAD 对齐**（4 幕锚定 · 19/19 句间停顿全命中，听音逐句核验 23/23 句零飘移）、112 BPM 四乐章 `atlas_tech` BGM；
  - 产物位于本地 `output/v11_opensource_catchup/`（1080p60 母版 + 网页轻量版 `40.39 MiB` + 纯净干声 `voice_master.wav` + `3:4` & `16:9` 双封面 + `.srt` + 四平台发布文案包，未做任何平台发布，等待用户审片）。
- **音画同步根因修复（`per_act_vad` + 中英音节计重）**（`src/audio/tts.py`、`src/audio/aligner.py`、`src/engine/timeline.py`、`src/engine/pipeline.py`）：
  - `SynthesisResult.act_spans` 透传多幕真实起止时间，`align_acts_to_audio` 在每幕精确窗口内独立运行全局 DP-VAD 停顿匹配；
  - `_spoken_units` 修正中英混排音节计重（避免 `GPT-4` / `Claude` / `Gemini` / `DeepSeek` / `Token` 按字母数虚高 2.5 倍导致单句偏慢）；
  - `pipeline.py` 自动保留 `voice_master.wav` 与 `voice_acts_manifest.json` 便于后续局部补录。

- **P0-1 多幕自动音色克隆 + 读音词典 + 单句局部补录**（`src/config.py`、`src/audio/tts.py`、`src/engine/timeline.py`、`cineloom.py`、`app.py`）：
  - 新增 `DEFAULT_PRONUNCIATION_MAP` 与 `apply_pronunciation_map`（自动将口播中的 `Qwen`→`千问`、`MoE`→`M o E`、`DeepSeek-R1`、`GPT-4o` 等纠音，支持剧本 `pronunciation` 覆盖且不改显示字幕）；
  - 新增 `synthesize_multi_act_voice` 与长片自动拆幕：Seed-Audio-1.5 自动以第 1 幕前 10 秒 MP3 作为 `reference_audio` 驱动后续全幕、自动匹配主动 RMS 响度并存档 `acts/manifest.json`；
  - 新增 `patch_voice_segment` + CLI `--patch-audio/--patch-start/--patch-end/--patch-text` + Web API `POST /api/patch-line`，支持单句/单幕局部重配并余弦交叉淡变无缝拼接回原音轨。
- **P0-2 `atlas_stage` 声明式口播精准踩点**（`src/engine/spatial_atlas.py`）：
  - 全面打通 `on_line` / `on_keyword` / `enter_on` / `enter_line` / `eliminated_on` / `eliminated_line` / `flow_on` / `offset_sec` 与 `occurrence`；
  - 升级 `camera_stops[].arrive_on`，同时支持 `timed_captions`、普通 `scenes[].lines` VAD 对齐字幕与句号索引；声明式 `actions` 自动安全贴边防越界。
- **P0-3 AI 一键生剧本升级到 V11 3D 空间图谱**（`src/engine/generator.py`、`cineloom.py`、`app.py`、`web/index.html`）：
  - 新增 `build_v11_atlas_prompt` 与 `--generate-mode {v11_atlas,v5_silhouette}`（CLI 与 Web 导演台默认 `v11_atlas`），支持指定 4 套亮白三拍开场变体，保留 `v5_silhouette` 向下兼容。
- **P1-4 双画幅封面（3:4 + 16:9）+ 网页上传轻量版 + 四平台发布文案**（`src/engine/cover_builder.py`、`src/engine/exporter.py`、`src/engine/pipeline.py`）：
  - 新增 `build_horizontal_cover_html`（1920×1080 Apple/瑞士极简摄影棚横版封面，含 `text-wrap: balance` 自动均衡折行）与 `build_cover_html`，`pipeline.py` 每次自动输出 `cover_3x4.png` + `cover_16x9.png` 双封面；
  - 新增 `transcode_web_copy` 与 `--web-copy [--web-copy-mb 45]`，自动输出 `<45 MiB` `faststart` 网页上传版；`build_publish_copy` 补齐抖音、微信视频号、小红书、B站四平台文案与智能 AI 科普标签。
- **P1-5 V11 3D 视觉资产扩容 + 四乐章极简科技 BGM**（`web/stage/spatial_atlas.js`、`src/audio/atlas_bgm.py`、`src/audio/soundscape.py`）：
  - 新增 3 套亮白三拍开场变体：`versus_clash`（双阵营对决）、`timeline_pulse`（时间轴脉冲）、`question_flip`（悬念问题卡 3D 翻转）；
  - 新增 3 种原生 3D 科普道具：`chart_card`（动态趋势/成本曲线卡，支持 `read`）、`radar_card`（五维能力雷达对照卡，支持 `read`）、`layer_tower`（两遍绘制零遮挡可拆解 3D 分层架构塔，支持 `explode`）；
  - 新增 `synth_atlas_documentary_bgm`（112 BPM 48kHz 立体声四乐章极简科技 BGM，通过 `bgm_id: "atlas_tech"` 或 `--bgm-file atlas_tech` 启用）。
- **P2-6 按需 JS 打包**（`src/engine/stage_builder.py`）：
  - 新增 `detect_required_stage_files`，按剧本实际使用的舞台引擎与节点按需内联 JS（纯 V11 图谱剧本跳过 20+ 套无关实验舞台与 Three.js 运行库）。
- **P2-7 Web 导演台微调补齐**（`app.py`、`web/index.html`）：
  - 新增 `16:9 封面` 实时切换标签、`单幕局部补录` 与 `单幕快看` 按钮、V11 模式与 4 种开场变体选择器，以及 `atlas_tech` BGM 下拉项。
- **测试与视觉核验**：新增 `tests/test_v15_product_upgrades.py`（8 项测试覆盖全部 7 项能力 + 真实无头 Chromium 渲染验证），抽帧检查 `16:9` 封面、3 套开场变体与 3 种 3D 道具并修复 `layer_tower` 标签层级与 `radar_card` 顶部间距；全仓单元测试与 32/32 SVG 体检全部通过。

## 2. 本轮新增与修改文件

- 新增：`src/audio/atlas_bgm.py`、`tests/test_v15_product_upgrades.py`
- 修改：`src/config.py`、`src/audio/tts.py`、`src/audio/soundscape.py`、`src/engine/timeline.py`、`src/engine/spatial_atlas.py`、`src/engine/generator.py`、`src/engine/cover_builder.py`、`src/engine/exporter.py`、`src/engine/pipeline.py`、`src/engine/stage_builder.py`、`web/stage/spatial_atlas.js`、`cineloom.py`、`app.py`、`web/index.html`、`docs/FEATURES.md`、`docs/HANDOFF.md`

## 3. 未完成 / 阻塞点

- 无阻塞；所有 P0–P2 优化已通过测试与视觉验收并推上 GitHub。

## 4. 下一步具体动作

1. 等待用户审看新旗舰成品 `output/v11_opensource_catchup/开源模型，为什么一年就追上了闭源巨头？_16x9_1080p.mp4`（含 40.27 MiB 网页上传版与 3:4 & 16:9 双封面）；
2. 审片确认后按用户指令微调或安排多平台定时发布（小红书 / 抖音 / 微信视频号 / B站）。
