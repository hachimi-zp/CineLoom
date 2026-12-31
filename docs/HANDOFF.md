# CineLoom 当前交接 · 新标杆选题《别再喊AI当专家》双版审片

2026-12-31 · V14.0.0 · 主线同步至最新提交。[功能清单](FEATURES.md) · [四平台诊断](TRAFFIC_DIAGNOSIS_AND_GROWTH_TECH_PLAN.md) · [统一视频制作 Skill](../.agents/skills/cineloom-video/SKILL.md)

## 当前状态

[横版 AI 科普对标研究](BILIBILI_CREATOR_BENCHMARK_CODEX.md) 收录 12 个账号、26 条作品及高考篇重剪提案。

后续出片保留幕内运镜和跨幕转场的风声，包括无人声版与换配乐版。使用 `micro_sfx_mode: "transitions_only"`，成片抽听时分别检查两类声音。

已按同赛道头部爆款标杆（抖音 6.6 万赞《别再让AI当专家》+ B站 554 万播日常痛点+底层原理路线）完成全新一期强网感成片《别再喊AI当专家！披件白大褂不涨智商，3招让它秒变靠谱》，剧本已入库 [presets/v11_stop_persona_myth.json](../presets/v11_stop_persona_myth.json)。用户审片确认主攻 **16:9 横版** 并已于 **2026-12-31 17:02–17:09** 全部立即发布至 **B 站、抖音、小红书、微信视频号** 四大平台（其中抖音同步补齐独立 3:4 竖封面与 4:3 横封面双封面），后续待 24h 窗口复盘四平台播放、完播与互动数据。

正片继续严格遵循 V11 亮白摄影棚、真三维空间图谱、100% 静态整张立绘和描边字幕，采用已确认的最佳音频组合（火山方舟 `Seed-Audio-1.5` 温润 A 号女声 `A_susu_ref_clean.wav` + 用户自选节奏 BGM `assets/bgm/tension_tech/user_selected_bgm.mp3` + `micro_sfx_mode: "transitions_only"` 运镜与转场音效），完整通过 P0 审稿门禁（横竖双版均 100% 兑现全部 3 招、结尾无自相矛盾且无刻意“站队”、两篇一手论文沃顿 2025.12 + EMNLP 2024 联网核查一致）。

| 本机目录 | 画面 | 时长 | 场景 / 台词 | 渲染与音频验收 |
| --- | --- | --- | --- | --- |
| `output/persona_myth_short/` | 1080×1920 | 96.21 秒 | 7 幕 / 17 句 | **9:16 满屏竖版审片版**（母版 `70M` + 轻量版 `38M` + 3:4 封面 + 240px 小图检验）；响度 `-13.8 LUFS` / 峰值 `-1.9 dBFS`，分幕 VAD 命中 10/10，整段人声/英文发音/BGM 平衡已人工逐段听检通过 |
| `output/persona_myth_full/` | 1920×1080 | 143.04 秒 | 8 幕 / 28 句 | **16:9 横屏深度审片版**（母版 `106M` + 轻量版 `39M` + 16:9 封面 + B站章节空降）；响度 `-13.7 LUFS` / 峰值 `-2.2 dBFS`，单遍走完 159.7s BGM 无接缝循环，分幕 VAD 命中 21/21，开场/中段/收尾已人工听检通过 |
| `output/eve2027_final_full/` | 1920×1080 | 159.69 秒 | 8 幕 / 37 句 | 上期《2027 前夜》本地归档（剧本已在 `da8017a` 完成 3 项 P0 修正） |
| `output/eve2027_final_short/` | 1080×1920 | 82.31 秒 | 6 幕 / 20 句 | 上期《2027 前夜》满屏竖版归档 |

均为 60fps，180° 快门，4 次采样，3 路渲染。成片、干声与本地 `*.mp3` 曲库留在本机，不随仓库同步。`docs/FEATURES.md` 本轮无功能结构变更。

## 本轮改动

- **2026-12-31 16:05 字幕引擎自动换行升级 + 确认专注 16:9 横版路线**：
  - 在 `web/stage/spatial_atlas.js` 新增 `wrapCaptionLines` 与 `renderCaptionBlock`：超出安全宽度的字幕按中英文词元与标点避头尾规则（kinsoku）自动均衡换行为 2+ 行，不再通过 Canvas `maxWidth` 横向压扁字体；配套新增单测 `test_caption_multiline_wrap_without_compression`。
  - 用户审片确认 V11 三维空间图谱风格更契合 **16:9 横版**（竖版会裁切宽画幅并排卡片与空间纵深），后续制作与发布统一主攻 **16:9 横版成片**（本轮 `output/persona_myth_full/` 横版最长字幕 39 字，在 `1651px` 安全宽度内天然单行无压缩）。
- **2026-12-31 16:00 全新标杆样片 `presets/v11_stop_persona_myth.json` 制作与双版出片**：
  - **一手文献联网核查**：核对沃顿商学院 Generative AI Labs 2025 年 12 月《Prompting Science Report 4: Playing Pretend: Expert Personas Don't Improve Factual Accuracy》（6 个前沿模型，GPQA Diamond 198 道博士题 & MMLU-Pro）与 EMNLP 2024 Zheng et al.《When "A Helpful Assistant" Is Not Really Helpful》（162 种人设、4 个模型家族、2,410 道事实题），确保片中数字与结论 100% 忠实一手来源。
  - **强网感口语重构 + 满屏竖版适配**：开场约 3.3 秒切入主桌，口播重构为“忽悠瘸了 / 披件白大褂不涨智商 / 别封官，甩现场 / 别画饼，划红线 / 别盲猜，甩样板 / 老实交代，你对话框里是不是还躺着二十年资深专家？”，收口自然带回对话框而不刻意催促站队。
  - **质检全绿**：`--cut full` / `--cut short` 校验均为 `0 errors, 0 warnings`；8 张多帧快照 + 240px 双封面目检通过；242/242 单元测试通过；32/32 SVG 体检通过；双版音频 `ebur128` 与全片耳听通过。
- **2026-12-31 15:08 P0 审稿门禁固化（`da8017a`）**：已修复 `presets/v11_opensource_catchup_growth.json` 中的 3 项 P0 逻辑与事实漏洞，并将 P0 审稿门禁写入统一 Skill `.agents/skills/cineloom-video/SKILL.md` 与 `~/.codex/skills/cineloom-video/SKILL.md`。
- **首屏和移动端**。在 `src/engine/spatial_atlas.py`、`web/stage/spatial_atlas.js` 中加入 `hook_slam` 和 `fast_hook`。首帧显示对决，1.8 秒追问，样片约 2.75 秒切入桌面。竖屏按安全区计算绕行、读卡投影和字幕，可用 `camera_stops[].portrait_focus` 指定更小的节点组合。首幕保持独立 world。自动剪短音频可能截断语义，因此时长由口播决定，超过 5 秒有非阻塞提示。
- **封面和剪辑**。`cover_builder.py`、`validator.py`、`snapshot.py`、`pipeline.py`、`web/index.html` 提供 `impact_atlas`、角标、双封面、240px 拼图及标题和对比度检查。导演台在封面模式切换模板和手机小图。CLI 和批量队列使用 `--cut full|short`。无标记时两版均保留全部场景，有 `mobile_cut: true` 时短片只取入选幕。显式 `cuts` 优先。短版可另写 `mobile_lines`、`mobile_headline`、`mobile_composition`、`mobile_sfx_events`、`mobile_duration_sec`。改台词后同步检查关键字、行号及跨幕引用。
- **声音**。`src/config.py`、`src/audio/{tts,atlas_bgm,micro_sfx,soundscape}.py`、`src/engine/{timeline,pipeline}.py` 和 `src/renderer/video.py` 已接入前导静音裁剪、首帧快门声、分幕语气、曲库、平滑循环、0.12 秒音乐淡入和侧链避让。侧链阈值 0.055、比例 2.4、释放 180 毫秒。外置成品干声保留原时轴。场景 `tone` 优先于 `narration_acts: [{"act":1,"tone":"hook"}]`。可用 hook、reveal、debate。Seed-Audio 保持首幕参考或用 `--voice-ref` 指定有权使用的本地样本，搭配 `--speaker tech_creator_female` 或 `punchy_explainer`。本机没有 Seed 密钥，仅用模拟响应验证参考传递。样片实用 Edge 晓晓分幕调速、调音高、统一响度。
- **本地选曲**。把已确认授权的音频放进 `assets/bgm/tension_tech/`、`upbeat_explain/` 或 `epic_versus/`，也可放在 `assets/bgm/` 下以槽位和下划线作为文件名前缀。设 `bgm_id: "auto"` 和 `bgm_mood`，按文件名稳定选取。明确指定 `none` 可关闭。本机曲库为空，Sound 配乐未能保存，样片采用升级后从首拍进入的 `atlas_tech`。未打包外部曲目。
- **创作和复盘**。`generator.py`、`app.py`、仓库内 V11 Skill 同步首句冲突、每 20–30 秒递进问题和最后 5–8 秒双选收口。`exporter.py` 和 `growth.py` 输出四平台文案、置顶评论、创作检查与真实出片时间轴。评分为启发式写作检查，不能预测播放量。

## 复现与验收

在仓库根目录使用已激活的项目虚拟环境执行以下命令。Edge 需要网络，重合成时长可能略有变化。`--aspect both` 只改变画幅，要两种节奏需各渲染一次。

```bash
P=presets/v11_opensource_catchup_growth.json
python cineloom.py --script "$P" --growth-check
python cineloom.py --script "$P" --cut full --validate
python cineloom.py --script "$P" --cut short --validate
python cineloom.py --script "$P" --cut full --snapshot --aspect 16:9 --out-name gsn_full
python cineloom.py --script "$P" --cut short --snapshot --aspect 9:16 --out-name gsn_short
python cineloom.py --script "$P" --cut full --aspect 16:9 --out-name eve2027_full --fps 60 --tts edge --rate +6% --workers 3 --bgm-volume 0.29 --shutter-angle 180 --shutter-samples 4
python cineloom.py --script "$P" --cut short --aspect 9:16 --out-name eve2027_short --fps 60 --tts edge --rate +6% --workers 3 --bgm-volume 0.29 --shutter-angle 180 --shutter-samples 4
python -m unittest discover -s tests -v
python cineloom.py --audit-svg
```

- 241 项单测通过，含 `tests/test_growth_release.py`。32 个 SVG 通过，14 个带骨骼。39 份预设均通过完整和精简选择后的校验，部分历史长开场有预期提示。新版两次校验均无警告。
- 两画幅快照和 240px 双封面已目检。成片抽检首帧、1.8 秒第二拍、入桌、账单数字和收口。全片 FFmpeg 检测未发现可变帧间隔、持续 50 毫秒的黑场或持续 2.5 秒的冻结。两版检测峰值均约 −1.1 dB，干声起点约 35 毫秒，快门声从零开始。分幕 VAD 命中横版 33/33、竖版 16/16 个句间停顿。已抽听开场、参数、算账与片尾。
- 片中 1 万张工单的单价为假设。9000 × 0.01 + 1000 × 0.10 = 190 元，相对 1000 元节省 810 元，未计硬件、运维、误分与人工成本。模型参数依据 [DeepSeek-V3 官方模型表](https://github.com/deepseek-ai/DeepSeek-V3#3-model-downloads)，蒸馏基座见 [DeepSeek-R1 官方说明](https://github.com/deepseek-ai/DeepSeek-R1#2-model-summary)。雷达图表达任务需求，不作能力排名。

## 下一步

先由作者确认样片。获准发布后记录平台、版本、观察窗口及实际指标。选题阶段可运行 `python -m src.engine.growth check "选题" "第一句" "第二句" "第三句"`。发布后从后台取得留存 CSV，首行为 `second,retention_pct`，时间递增、留存以 0–100 表示。将同一观察窗口的实际指标保存成 JSON 对象，百分数键用 `_pct` 后缀。

```bash
python -m src.engine.growth record output/eve2027_full/growth.json --platform bilibili --variant B --window 24h --metrics "$(cat metrics.json)" --retention retention.csv
```

记录默认写入 `output/experiments.jsonl`。报告按区间下降百分点列出前五处、对应台词和区间末镜头，同平台、窗口、片名和剪辑与最近另一版本比较。若时间采样稀疏，先复看整个区间。建议固定正片先测封面，再固定封面测开场。B 站封标 ≥4 星、3 秒跳出 ≤25%、抖音 2 秒跳出 ≤35% 为观察目标。小红书一天最多一条仅为本账号实验安排。

## 既有本地交付记录（保留在本机 `output/`，不随 Git 同步，尚未上传任何平台）

1. **《2027 前夜：美国御三家强得离谱，开源凭什么还没出局？》**
   - Windows 审片目录：`D:\MindCardStudio\output\catchup_2027\审片`（1920×1080 60fps `138.91s`、`preview.mp4` 34.42 MB / `master.mp4` 83.89 MB / 双封面 / `voice_master.wav` / `master.srt` / `核查来源.md` / 四平台文案）。
   - 事实口径与剧本已在 `77b2c16` 合入 `origin/main`（`presets/v11_opensource_catchup.json`）。本轮交付使用独立新版预设。
2. **《为什么你总觉得以前的互联网更好玩？》（互联网正在失去活人感）**
   - Windows 独立 GPU（ModernGL）交付目录：`D:\MindCardStudio\output\internet_alive\`（1920×1080 60fps `04:34.77`、`preview.mp4` 39.97 MB / `film.mp4` 244.90 MB / 双封面 / 63 条对齐字幕 / 四平台文案 / `核查来源.md`）；未上传平台。
