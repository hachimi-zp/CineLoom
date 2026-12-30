# 给 Gemini（Antigravity）的 V12 交接与 V13 待办

> 归档说明：以下为合并前记录。V12 已合入 main，下文 P0-1 和 P0-2 已处理。请从 [当前指南](DIRECTOR_V12.md) 开始。

2026-12-29 交接，供 12 月 30 日接手。代码和本文在同一个分支 `feat/v12-director`，基于 `635c452`。**明天先用《桌面实验室》复现空字幕文件，再补纸飞机飞行过程的审片。** 两项都可以离线做，无需调用配音或生图服务。

## 从哪里开始

本机直接打开 `D:\MindCardStudio-v12`。这个工作区有独立的 `output/`，通过目录联接共用主工作区的 `.venv`。`D:\MindCardStudio` 是较早的主工作区，两个目录的代码版本不同。旧交接里的主分支同步步骤和竖屏默认值不适用于这轮工作。

在 V12 工作区先检查分支和本地改动。若该分支已在别的 worktree 打开，沿用那个目录。在另一台电脑的独立克隆中可用 `git fetch origin` 和 `git switch --track origin/feat/v12-director` 首次检出，再按仓库说明安装依赖。

```powershell
git status -sb
git worktree list
git log -1 --oneline
$py = ".\.venv\Scripts\python.exe"
& $py -m unittest discover -s tests -p test_director_v12.py -v
& $py cineloom.py --script presets/v12_lab.json --validate --json
```

本机运行 `启动工作台.bat`，在「打开已有剧本」里选择样片。若主工作区已占用 5188，当前终端设 `$env:PORT='5189'` 后运行 `& $py app.py`。功能与分镜字段见 [V12 导演台使用说明](DIRECTOR_V12.md)。

## 本轮创作约定

- 创作者明确取消动态立绘。沿用静态图，只在点名角色或缺少合适示意素材时登场。保留已有引擎兼容能力，后续精力放在镜头和道具上。
- 这轮样片以 16:9、1920×1080、60 fps、180° 快门、4 次采样为基准。偏好无连线斜向跨桌移动，关键名词出现时画面已落稳。保留原片内容和时长，片尾立牌下写与本集有关的短句。
- 沿用已选角色范围。Claude 避开风衣版，GPT 只用常服两张，混元用常服。已验收的 A1、B1、C1、D1 横版保留原样，C1 无口播。旧四片在原 Codex 工作区的 `outputs/横屏彩蛋版/`，同目录有 `GEMINI_HANDOFF.md`。下方命令都使用新的输出名。

## 已交付和验收边界

| 分镜 | 本机可看 | 关键检查 |
| --- | --- | --- |
| [桌面实验室](../presets/v12_lab.json) | `output/v12_lab/一张桌子上的_AI_实验室_16x9_1080p.mp4` | 已完整渲染 22.05 秒、1,323 帧，含微音效，无口播和配乐。七组道具展示分词、上下文、多模态、蒸馏、推理、幻觉和智能体 |
| [AI 混战 1000 天](../presets/v11_ai_1000days_epic.json) | `output/check_v11_ai_1000days_epic/` | 第五幕显卡拆解，第七幕六次点名。Seed 在 104.04 秒落稳，104.27 秒应清晰。榜单已标趋势示意，发布前仍需核实数据与旁白 |
| [一条提示词的环球旅行](../presets/v11_prompt_journey.json) | `output/check_v11_prompt_journey/` | 跨桌跟拍 → 分成词块 → 夜景信封 →「月亮替我抱你」。46.32 秒跨幕和 47.24 秒卡片上各只应看到一架飞机 |

两支长片只复查了分镜和关键帧，尚未按新版完整渲染和终审音轨。实验室的审片报告在 `output/check_v12_lab/review.json`。以上媒体、报告、密钥和本地音源均不随 Git 同步。

- 已测 194 项单元测试、32 个 SVG 全部通过。三份横屏报告分别覆盖 14、29、41 个审片点，自动提醒为零。下方列出的漏检仍能复现。
- 新增的五种运镜、关键词落点、六套桌面主题、静态立绘替换、素材使用记录、审片跳转和浏览器截图回退已接入。导演台可指定重渲幕号，三幕短测改第三幕后复用了前两幕。改舞台 JS 或 CSS 会使原帧缓存失效。

## 明天的建议顺序

### P0-1　修复无口播字幕导出

`v12_lab.json` 有 7 条 `atlas_stage.caption`，画面可见，本机同名 SRT 却是 0 字节。[时间轴](../src/engine/timeline.py) 的 `build_preview_timeline` 和 `build_voice_and_timeline` 在 silent 路径返回空字幕列表。[画布](../web/stage/spatial_atlas.js) 会回退到静态文案，[发布包](../src/engine/exporter.py) 只收时间轴字幕。

先写失败测试，再让预览、正式导出和审片共用一套字幕规则。保留显式 `timed_captions` 的起止和空隙，纯静态字幕按幕起止补齐。避免与已有语音字幕重复。验收时应得到 7 条顺序正确、无重叠的字幕，首条从 0 秒开始，末条在 22.05 秒结束。真正无字幕的项目不应报告成功导出了空文件。

### P0-2　把高速运动纳入审片

[审片取帧](../src/engine/director_review.py) 优先选停稳、读卡和拆解画面。环球旅行有 9 段 `follow`，当前 41 个点中没有一个位于跟拍区间内部。上次两架飞机同时出现的问题靠人工抽帧才发现，已在 [journey.js](../web/stage/journey.js) 修正。

每段跟拍至少补一个中段点，另查交接前后数帧。保留已有落稳帧并去重。验收要求覆盖 9/9 段，检查主体出画、重影和重复飞机。命令行 [快拍](../src/renderer/snapshot.py) 才有投影遮挡估算，网页只做分镜检查。来源校验仅检查网址和日期格式。

### P0-3　缩短预览等待，保留正片质量

本机三路并行冷渲染耗时 306.58 秒，片长 22.05 秒。先在 [视频渲染器](../src/renderer/video.py) 分开记录浏览器绘制、截图传输、编码和合并耗时，再决定优化位置。建议增加 540p/24 草稿、720p/30 预览，保留 1080p/60 正片。对同一分镜记录冷渲染与改一幕后重渲的时间、命中幕号和实际输出尺寸，核对字幕与构图。不同档位隔离缓存。

### P1　做出镜头节奏差异

实验室七幕都在幕内 0.87 秒开始 1.85 秒的环绕，22.05 秒中约 17.6 秒在移镜。先做三幕对照版。分词给字块特写，书架侧移跟抽书，机械臂固定镜头等抓取完成。对照原版检查阅读时间和关键动作，保留手动机位。再尝试接触阴影、惯性回弹、纸张与机械音效。三维拖拽和时间轴编辑排在后面。

## 复查命令

以下 PowerShell 命令在仓库根目录执行。`--scene` 和 `--only-scenes` 使用从 1 开始的幕号，报告里的 `scene_index` 从 0 开始。

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py cineloom.py --script presets/v11_prompt_journey.json --review --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --out-name v13_journey_review
& $py cineloom.py --script presets/v12_lab.json --aspect 16:9 --fps 60 --workers 3 --shutter-angle 180 --shutter-samples 4 --bgm-file none --out-name v13_lab_check
Get-ChildItem output/v13_lab_check/*.srt | Select-Object Name,Length
& $py -m unittest discover -s tests -v
& $py cineloom.py --audit-svg
```

交回时附上样片路径、字幕条数、跟拍覆盖数、耗时和未解决问题。至少保留一份 V12 原样对照，方便创作者判断升级效果。
