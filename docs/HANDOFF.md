# CineLoom 当前交接 · V15 P3-A 与 P4 已推送至 main（换机后由 Codex 接手 P3-B）

2026-12-31 · V15.0.0 · [功能与参数](FEATURES.md) · [六部作品深度拆解](BILIBILI_SIX_FILMS_REVIEW.md) · [高考篇素材与复现](../episodes/gaokao/README.md) · [视频制作技能](../.agents/skills/cineloom-video/SKILL.md)

> **换电脑继续 P3-B**　直接读下方 [P3-B 换机交接](#p3b-handoff)。P3-A（`867c379`）与 P4（`44492b8`）代码、测试与 20 秒高考表演版预设已全部推送至 `origin/main`；P3-B 尚未生图，回家拉取 `main` 后可直接开始。
> **新片纯 BGM 竖屏企划**：[《不管时钟怎么说》9:16 纯 BGM 卡点企划](CONCEPT_RELOJ_9x16_BGM.md)（已完成 BGM 节拍/Drop 测绘、A/B/C 三套选题与 31 秒逐拍分镜，供换机后确认并直接落地）。

## 当前状态与已推送提交记录

Gemini / Antigravity 已在同步 `1ed665c` 后的 `main` 上分阶段完成 **V15 P3-A** 与 **V15 P4** 开发、全量回归测试（259/259 PASS、SVG 32/32 PASS）与 20 秒高考篇横版样片验收，并已全部推送至 `origin/main`（未发布任何视频）。**P3-B 原画姿态补齐留给 Codex 换机后接手**。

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

## 已知边界与待补姿态清单（交由 Codex 接手 P3-B）

### 已知边界 / 注意事项
1. 空间投影气泡与反应符号通过候选四方位 + 与面部/卡片/字幕安全区最小重叠面积自动避让；在极窄 9:16 竖屏特写下若卡片几乎占满全屏，气泡会优先压向角色外上方，建议长台词仍走底部字幕、气泡保持 ≤6 字短词。
2. 前景 `pass_during_move` 道具依赖世界坐标投影加视差系数，需结合镜头 `zoom`/`cam_y` 做快拍或草稿目检确认进出屏幕边缘位置（避免在静止画面遮挡文字）。
3. `presets/v15_gaokao_performance_20s.json` 中 `explicit_foley` 默认关闭（纯风声模式）；如需纸张滑过或盖章拟音，可在剧本显式设置 `"explicit_foley": true` 并写明 `sfx_events`。

### P3-B 待补姿态缺口（供 Codex 额度恢复后核对与制图）

引擎已在 `growth.json` 的 `atlas_review.missing_poses` 自动记下本轮样片触发的 2 处校服姿态缺口（当前已优雅回退为 `claude_school_think.png`），连同后续双人对话常用需求汇总如下（现有库中 Claude 仅 1 张校服图 `claude_school_think.png` + 2 张常服图；GPT 仅 1 张校服图 `gpt_school_smile.png` + 2 张常服图）：

| 角色 | 已有校服资产（勿重绘） | 本轮样片实测缺口（优先） | 建议 Codex P3-B 补齐的校服姿态（各 6–7 张） |
| --- | --- | --- | --- |
| **Claude** | `claude_school_think.png` | `school_grieved`（2.26s 委屈申诉零分）、`school_puzzled`（17.95s 疑惑追问谁出的题） | `school_grieved`（委屈/申诉）、`school_puzzled`（疑惑）、`school_shock`（震惊）、`school_smug`（得意/松口气）、`school_point`（指向卷面）、`school_raise_hand`（举手提问） |
| **GPT** | `gpt_school_smile.png` | 双人测试夹具实测缺口：`school_explain`（讲解） | `school_explain`（讲解/指向）、`school_puzzled`（疑惑）、`school_shock`（震惊，现有 `gpt_casual_shock.png` 为常服）、`school_grieved`（委屈）、`school_smug`（得意）、`school_raise_hand`（举手） |

Codex 接手 P3-B 补图并审过静帧后，只需把新图路径填入节点 `poses: { "school_grieved": "...", "school_puzzled": "..." }` 即可零代码改动直接生效。

## 下一步建议

<a id="p3b-handoff"></a>
### P3-B 换机交接与美术基准（供新电脑 Codex 直接续接）

[日常立绘库与署名](../assets/character_packs/jp_daily/README.md) 基准为 34 张 1024 × 1536 RGBA 透明 PNG（`.gitignore` 忽略 `assets/character_packs/` 新文件，新图确认后须逐张 `git add -f -- 具体文件路径` 并用 `git ls-tree -r --name-only origin/main -- assets/character_packs/jp_daily` 复核）。

- **美术与比例标准**：保持校服、脸型、眼睛画法、发饰和头身比例与主参考（`claude_school_think.png` / `gpt_school_smile.png`）一致；1024 × 1536 RGBA 透明 PNG，检查白底与深底边缘、手指道具与透明边距，眼睛保持原画不做程序化改眼或拉伸。
- **新电脑同步与基线复现**：
```sh
git pull --ff-only origin main
python -m unittest discover -s tests
python episodes/gaokao/opening.py
python cineloom.py --script presets/v15_gaokao_performance_20s.json --growth-check
```
- **当前进度**：P3-A（`867c379`）与 P4（`44492b8`）已全部推送至 `origin/main`；P3-B 尚未生图，等待回家换电脑后由 Codex 按上方缺口表补齐校服姿态并填入 `poses` 复测。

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
