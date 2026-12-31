# CineLoom 当前交接 · Gemini 接手 V15 P3-A 和 P4

2026-12-31 · V15.0.0 · [功能与参数](FEATURES.md) · [六部作品深度拆解](BILIBILI_SIX_FILMS_REVIEW.md) · [高考篇素材与复现](../episodes/gaokao/README.md) · [视频制作技能](../.agents/skills/cineloom-video/SKILL.md)

> **换电脑继续 P3-B**　直接读下方 [P3-B 换机交接](#p3b-handoff)，先确认 Gemini 的代码是否已同步，再开始补图。更新交接时保留这节并填写进度。

## 本轮授权与分工

**Gemini / Antigravity 现在可以直接开发 V15 P3-A，验收后继续 P4。P3-B 留给 Codex 在额度恢复后制作。** 先读 [AGENTS.md](../AGENTS.md) 和上方功能清单，核对本地改动后同步最新 main。以下为待开发任务，P0–P2 已交付。保留原预设作为对照，新增能力按需启用。此轮不生图、不改原画、不调用付费 TTS、不续做整期、不发布。

### P3-A · 现有立绘的表演与双人对话

目标是在静音时也能看懂谁提出疑问、谁在解释、谁对结果作出反应。优先服务亮白三维图谱桌面，沿用 V11 主风格。V14 全屏漫画分镜继续冻结。

1. 给 `character_standee` 增加可复用的短动作。支持入退场、轻倾、回弹、说话强调和短促呼吸。以底座为锚点，整张等比移动，停稳后归位。眼睛、嘴、手臂保持原画，不切块、不拉伸、不持续晃动。检查 `drawStandee` 现有正弦浮动，避免叠加。默认旧镜头保持原效果。
2. 支持说话者与听者切换、双人正反打、反应镜头。气泡、汗滴、惊讶线、问号附着于角色的空间位置，随镜头投影并避开面部、字幕、答案和分数。用 Claude 与 GPT 现有立绘做独立双人测试夹具，验证换人不越轴、连续台词不抢焦点。高考主样片沿用单人 Claude。
3. 按角色 ID 和相对时间编排，复用 `on_line`、`on_keyword`、`t`。动作数据和角色图片路径分开，同一动作可换人复用。预留可选姿态名，缺少素材时回退当前整图，列出缺口交给 Codex。处理非法目标、重叠事件与越界时间。

入口包括 [图谱编译器](../src/engine/spatial_atlas.py) 的 `_compile_actions`、[图谱舞台](../web/stage/spatial_atlas.js) 的 `objectAt / drawStandee / probe / holdKey`、[原画库](../assets/character_packs/jp_daily/)。已有 `gesture` 和 `rigged` 路径，新增整图动作应独立于旧分层口型。动作依赖绝对时间，验证乱序取帧、静帧复用与快门子帧一致。

### P4 · 空间叙事与声音设计

1. 让主镜头从人物和双卷全景推向第二行，换序期间稳住机位，结束时回到开场的同一张桌子。复用 `cameraAt`、`makeProjector` 和 [跨幕道具](../src/engine/atlas_direction.py)。支持按节点回访机位、近景遮挡和前后景视差。近景物件只在移镜时短暂经过，影子跟随落点。检查遮挡顺序、切镜断跳和同一物件突然消失再出现。
2. 在 [运镜声采集](../src/audio/micro_sfx.py) 和 [导出清单](../src/engine/pipeline.py) 上扩展可选的声音强弱控制。轻推用弱风声，明显转向再加强，读题和猜答案时留白。声音峰值对齐运动重心。保留 `transitions_only` 的幕内与跨幕风声、2.2 秒去重、0.36 增益上限和保留或合并原因。去旁白、换 BGM 也必须保留风声。若做纸张或盖章拟音，单独显式启用，默认关闭，不混入纯风声模式。

### 样片和验收

从 [P0–P2 分镜](../presets/v15_gaokao_20s.json) 复制出建议文件 `presets/v15_gaokao_performance_20s.json`，沿用原干声、配乐与判分数据。以下为原工程时间锚点，动作和镜头通过剧本声明，禁止在引擎中写死本集时间或角色名。

| 时间 | 画面与验收重点 |
| --- | --- |
| 0–3.18 秒 | 首帧同时可见 5 分和 0 分。Claude 听到“怎么一分都没有”才做一次反应，不能提前提示 D。 |
| 3.18–7.46 秒 | 先给观众读题时间，再移向第二份答案。立牌退到视线之外时，反应符号一起离开。 |
| 7.46–11.67 秒 | 光标由右向左圈 D。保持评测限定和分数可读，避免气泡、前景擦过文字。 |
| 11.67–16.20 秒 | 只换语序，14.38 秒开始重扫，圈 C 后离散盖 5 分。不要出现中间分数。 |
| 16.20–20 秒 | 回到首镜，17.19 秒保留原答案的对照与下一个问题。用人物反应结束，不加片尾。 |

在虚拟环境中从仓库根目录执行。以下命令使用建议的新预设名。

```sh
python -m unittest discover -s tests -v
python cineloom.py --audit-svg
python episodes/gaokao/opening.py
python cineloom.py --script presets/v15_gaokao_performance_20s.json --validate
python cineloom.py --script presets/v15_gaokao_performance_20s.json --growth-check
python cineloom.py --script presets/v15_gaokao_performance_20s.json --snapshot --aspect both --out-name gaokao15_performance_stills
python cineloom.py --script presets/v15_gaokao_performance_20s.json --audio output/gaokao15-voice.wav --bgm-file episodes/gaokao/score.flac --bgm-volume 0.36 --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --workers 3 --web-copy --out-name gaokao15_performance
```

- 补动作复用、无姿态回退、双人切换、回访机位、遮挡与音效去重测试。回归 [原版判分与运镜声测试](../tests/test_v15_explainer.py)，旧版输出和新样片分目录保存。
- 先用 `--profile draft` 检查节奏，再看 16:9 母片 20 秒、1200 帧。静音看前三秒，完整听一遍对白和风声，复查 `growth.json`、`manifest.json`、`micro_sfx.wav` 及字幕安全区。9:16 仅检查快照。
- P3-A 与 P4 分开提交，更新本文件和 [功能清单](FEATURES.md)。回填提交号、测试结果、样片路径、已知问题和待补姿态。成片与中间文件留本地。

<a id="p3b-handoff"></a>
### P3-B 换机交接 · Codex 负责 Claude 与 GPT 新立绘

**接手状态**　用户将 P3-A、P4 交给 Gemini，P3-B 留给额度恢复后的 Codex。交接基线为 `d400da7`，包含 P0–P2 和 Gemini 的任务说明。当时远端还没有 P3-A / P4 实现，P3-B 尚未生图。下次按最新 Git 记录更新状态，勿把上文的建议文件名当成已交付接口。

#### 换机前和换机后

1. **旧电脑的 Gemini 工作区**　执行下方 Git 检查。若有本地提交，请记录分支和提交号。待用户同意推送代码后再同步对应分支；也可在旧机仓库运行 `git bundle create ../CineLoom-transfer.bundle HEAD`，私下带到新机。bundle 只包含提交历史，未提交的改动、被忽略的新图和成片需要单独保留。保留旧工作区直到确认新机可用。
2. **新电脑**　首次使用 `git clone https://github.com/hachimi-zp/CineLoom.git` 后进入 `CineLoom`。已有仓库先检查工作区，干净且位于 main 时用 `git pull --ff-only origin main`。若使用 bundle，在新机仓库执行 `git bundle verify ../CineLoom-transfer.bundle` 和 `git fetch ../CineLoom-transfer.bundle HEAD:refs/heads/gemini-transfer`，对比提交后再选择开发基线，保留双方改动。
3. **查缺口**　读最新 [功能清单](FEATURES.md)、本文件的 Gemini 回填记录及实际样片预设。找出姿态字段、资源加载方式、缺图回退和提交号。如果只看到 P0–P2，可先按下表整理参考和审静帧，等 Gemini 的实现同步后再接接口。不要重复开发 P3-A 或 P4。
4. **恢复环境**　按 [README](../README.md) 重建虚拟环境，安装 Python 依赖、Chrome / Edge / Chromium 和用于测试的 Node.js。无需复制旧机虚拟环境、缓存或密钥。下列检查在仓库根目录执行。旧机检查前四行，新机还要执行其余命令。

```sh
git status -sb
git fetch origin
git log --oneline origin/main..HEAD
git log -6 --oneline --all
git ls-tree -r --name-only origin/main -- assets/character_packs/jp_daily episodes/gaokao
python cineloom.py --script presets/v15_gaokao_20s.json --validate
python episodes/gaokao/opening.py
python cineloom.py --script presets/v15_gaokao_20s.json --snapshot --aspect 16:9 --out-name gaokao15_restore
```

[高考篇复现说明](../episodes/gaokao/README.md)中的 `voice.flac`、`score.flac` 和剪辑脚本已入库，基线能离线重建。Git 不包含 `output/` 里的 MP4、快照和未选用草图。需要原始审片文件时单独迁移。

#### 美术基准和进度表

[日常立绘库与署名](../assets/character_packs/jp_daily/README.md) 在交接时有 34 张 PNG。以下六张为已入库参考，文件名相对 `assets/character_packs/jp_daily/`。表中候选仅供选稿，结合实际缺口，每人规划约 6–8 个常用姿态，已有的优先复用。

| 角色 | 造型主参考 | 其他已入库参考 | 首轮候选 | P3-B 进度 |
| --- | --- | --- | --- | --- |
| Claude | [校服捧书](../assets/character_packs/jp_daily/claude_school_think.png) | `claude_casual_coat.png`、`claude_casual_sweat.png` | 拿零分卷申诉、举手、释然 | 未开始 |
| GPT | [校服讲解](../assets/character_packs/jp_daily/gpt_school_smile.png) | `gpt_casual_knit.png`、`gpt_casual_shock.png` | 指向答卷、解释、得意 | 未开始 |

- **第一步**　核对 Gemini 列出的姿态缺口，打开主参考，各做一张最有用的静帧交作者确认。先保持校服、脸型、眼睛画法、发饰和画面比例一致。Claude 的书保持正常宽高，注意握持与遮挡。眼睛保持原画，不做程序化眨眼、眼球移动、贴嘴或肢体拉伸。
- **确认后**　再按反馈补齐整图，沿用 1024 × 1536 RGBA 透明 PNG。按现有角色、服装、姿态命名，保留原图。检查白底与深底边缘、手指道具、透明边距、站位和切姿时头身比例。沿用 Gemini 真实接口验证缺图回退、静帧、换姿和 20 秒样片。保留运镜声。
- **续接记录**　每批都在本节补充角色、姿态名、相对路径、作者确认状态、未解决问题和下一张。记录对应代码与资产提交号，区分仅本机、已提交和已推送。同步更新立绘库的署名及使用条件。
- **特别注意**　`.gitignore` 忽略 `assets/character_packs/` 新文件。已跟踪的参考图能随仓库拉取，新图即使在本机能渲染也可能没进 Git。经确认可入库后，逐张 `git add -f -- 具体文件路径`，核对暂存清单与署名，禁止整目录强加。推送后用 `git fetch origin` 和 `git ls-tree -r --name-only origin/main -- assets/character_packs/jp_daily` 核对每个新文件；若使用其他分支，改查实际远端分支。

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
