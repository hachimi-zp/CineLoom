---
name: cineloom-video
description: >-
  End-to-end playbook for producing, scoring, rendering, and QA-checking
  CineLoom V11/V15 3D Spatial Atlas AI/tech videos (native 9:16 vertical short
  form 25-50s primary for Douyin/Xiaohongshu/WeChat Channels/Bilibili Story,
  pure-BGM + motion-aligned whoosh visual storytelling by default to avoid fake
  AI-TTS sound, with optional 16:9 cut or human/recorded voice only when
  explicitly requested). Covers live web fact-checking, vertical-first single-
  object beat choreography, V15 P0-P4 step highlights / whole-standee
  performance / camera revisit / expressive whooshes, impact_atlas 3:4 high-CTR
  covers, and 4-platform release hygiene. Use whenever creating, editing, or
  rendering any CineLoom video episode.
metadata:
  short-description: CineLoom V11/V15 9:16 short pure-BGM visual storytelling playbook
---

# CineLoom Video Production Skill (`cineloom-video`)

这是 CineLoom 唯一的视频制作标准 Skill。凡创建、改写、配乐/配音、渲染或审片任何正片，必须全程遵守以下铁律与工作流。

## 1. 选题与短平快叙事铁律（先核查 · 25–50 秒 · 静音看懂）

1. **动笔前必须开联网搜索核查最新事实**：
   - 严禁凭旧记忆写过时模型或编造跑分。每次写 AI/科技选题，先搜索当月最新官方旗舰版本、架构参数与可靠一手出处（如官方发布、arXiv/EMNLP/沃顿论文、Stanford AI Index、Epoch AI）。
2. **严控片长，绝不拖沓（黄金时长 `25–45s`，硬上限 `≤ 55s`）**：
   - 竖屏信息流里超长科普完播率会断崖下跌。**每期只打透 1 个反直觉痛点或 1 个核心反转**，不贪多、不铺垫、不写成枯燥 B2B 内部汇报。
   - 禁用“大家好 / 今天我们来聊聊”式慢铺垫，也禁用“建议收藏 / 评论区站队 / 评论区打出 A 或 B”这类油腻催评文案；结尾只留一句扎心反问或角色反应，干净利落收尾。
3. **单物件追踪 + 首帧见冲突 + 3 秒静音看懂**：
   - **让同一件东西从头变到尾**（同一张答卷、同一条提示词、同一份账单，逐拍改一个变量展示前后对比），比连续换全新文字卡更容易拉满完播。
   - **前 3 秒直接把反差证据拍在脸上**（例如首帧同显 5 分 vs 0 分，或 3 秒 `hook_slam` 紧接首个可验证案例），不要到中后段才第一次兑现承诺。
4. **发布前 P0 审稿门禁（必须逐条自查，绝不跳过）**：
   - **数字承诺 100% 兑现**：凡标题、封面或开场承诺了「N 招 / N 个原因 / N 张底牌」，必须逐条核对实际出片幕次全部兑现，绝不漏项。
   - **论点与结尾逻辑闭环**：严禁前文否定二选一、结尾又把观众逼回二选一；收口必须顺承全片结论。
   - **数据统计范围与因果归因一手核查**：写明统计基准与时间跨度（区分“统计”与“实测”），图表横轴使用客观时间/条件标签，示意图显式标注 `illustrative: true` + 可见“示意”角标；归因表述克制不排他。

## 2. 视觉、原生 `9:16` 竖屏构图与 V15 空间图谱铁律

1. **默认主攻原生 `9:16` 竖屏（1080×1920, 60fps, 180° 快门, 4 次采样）**：
   - 横屏在抖音/小红书/视频号手机信息流里天然吃亏、流量极低。**默认以 `9:16` 满屏竖版作为主交付画幅**（仅在用户明确指定要投 B 站横屏长片时才额外渲染 `16:9`）。
   - **原生竖屏构图法则（严禁拿宽屏并排布局硬塞竖屏！）**：
     - 桌面节点优先采用**纵向纵深排列（上下推进 / `cam_y` 纵向漫游）**，单拍聚焦 **1 张主卡**（配合 `portrait_focus` 铺满 82%–90% 屏宽），避免把两三张宽卡左右硬挤在 1080px 宽度里导致左右被切；
     - 保持 `spatial_atlas.js` 默认满屏（`clip_vertical` 关闭，光轴 `50%` 居中），单卡文字简短大号（每行 ≤ 12 字），顶部标题 ≤ 14 字防撞右上角标签；
     - 如确需使用底部字幕，引擎 `wrapCaptionLines` 会按标点与词元自动均衡换行为 2 行（严禁横向压扁字体），但纯 BGM 模式下仍以**卡片大字 + 角色 4–6 字短气泡**为主，尽量不堆底部长字幕。
2. **固定亮白摄影棚真 3D 空间图谱 + V15 局部动效**：
   - 正片各幕共享同一 `world`（`theme: "atlas_light"`、`finish: "studio"`、`show_grid: true`、`caption_style: "outline"`）。
   - **拒绝超过 4–6 秒的全静态画面**：善用 V15 局部视觉节拍——卡内 `steps` 逐行高亮/圈画/换字、图表点/雷达轴按节拍点亮、`comparison` 单变量对照（`inspect`/`replace`/`reveal`/`recap`）、P4 `revisit_stop`/`revisit_node` 回访同一桌面与前景 `pass_during_move` 视差道具（仅移镜时短暂经过，停稳即消失）。
3. **AI 娘立绘原画零改眼 + V15 P3-A 整图轻表演**：
   - 仅使用 `assets/character_packs/jp_daily/` 定稿立绘（眼睛、嘴、手臂保持原画，**严禁 2D 切块皮影、贴皮假嘴、纵向橡皮拉伸、持续正弦晃动或 V14 `atlas_stage.take` 漫画大头风**）。
   - 需要表达提问、疑惑或反应时，优先用 V15 P3-A `actions[].type="perform"`（`enter`/`exit`/`lean`/`rebound`/`speak`/`breath`/`react`，底座锚点等比短动作、停稳归位）与空间投影气泡/反应符号（`question`/`sweat`/`shock`/`spark`），或 `dialogue` 180° 防越轴双人切换；缺姿自动回退原整图并记录 `missing_poses`。
4. **4.5★ 级手机小图高点击 `3:4` 封面（`cover.theme: "impact_atlas"`）**：
   - 短角标 `impact_badge`（4–6 字）+ 两行强冲突大标题（合计 ≤ 14–16 字，红底白字冲击词）+ 放大近景静态立绘。
   - 渲染前必须目检生成的 `cover_mobile_240.png`，确保 240px 手机缩略图 0.5 秒一眼读清。
   - 视觉基准参考：[references/visual_benchmark.jpg](references/visual_benchmark.jpg) · [references/cover_benchmark.png](references/cover_benchmark.png)。

## 3. 声音铁律（默认纯 BGM + 重心对齐运镜风声 · 告别假 TTS）

1. **默认采用「纯 BGM + 运镜与转场风声」（无 AI TTS 人声）**：
   - **除非用户明确要求加配音，或提供了真人录制/已有离线原声干声（如 `episodes/gaokao/voice.flac`），否则不再默认调用 AI TTS**——彻底摆脱合成腔带来的“营销号感”，靠强律动音乐 + 视觉卡点留住人。
   - **纯 BGM 节奏制作规范**：
     - 优先选用用户提供或 `assets/bgm/<mood>/` 中高质感、有清晰律动的真实纯音乐（可先用 `--detect-beats` 检测 BPM/鼓点，配合 `audio_mode: "beat_sync"` 或精确 `duration_sec` 让推镜、圈画、翻卡、盖章踩在鼓点上）。
     - 无旁白时无需人声闪避，BGM 音量可设为 **`0.45–0.58`**（最终成片综合响度仍控制在 `-13.5 ~ -14 LUFS`、峰值 ≤ `-1.5 dBFS`），严禁无声裸奔（禁止 `bgm_id: "none"`）。
2. **必须保留运镜风声和转场音效（无人声版尤甚！）**：
   - 默认开启 `micro_sfx: true`、`micro_sfx_mode: "transitions_only"` 与 **`sfx_dynamics: true`**：
     - 同一幕内的推拉、横移、绕行与跨幕转场均保留风声，按缓动速度曲线重心对齐峰值；轻推用弱风声（`~0.18–0.22`），大转向/拉回全景再加强（`≤ 0.36`）；
     - 读题、猜答案或静帧细读区间用 `sfx_silence_windows` 主动留白；
     - 共用 2.2 秒最小间隔去重，持续过滤 `card_pop`/`ui_tick`/`sub_drop`/`shutter_snap` 等杂乱碎音；
     - 如需纸张滑过或盖章拟音，仅在剧本显式设 `explicit_foley: true` + `sfx_events`（`paper_slide`/`stamp_hit`）时才启用，默认关闭不混入纯风声模式。
   - **无人声版、纯伴奏版和替换 BGM 时绝不能加 `--no-micro-sfx`**；换配乐重混时必须保留同一时间线的 `micro_sfx.wav`。
3. **可选配音模式（仅当用户明确要求人声时）**：
   - 优先使用用户实录干声或项目归档无损干声（`--audio ...`）。
   - 若用户明确指定使用 TTS，才启用温润 `Seed-Audio-1.5`（`--tts seed_audio --speaker susu_female --voice-ref output/voice_auditions/A_susu_ref_clean.wav`），BGM 降至 `0.22` 并开启 `duck_bgm` 侧链避让，严禁尖锐爆鸣提示词，保留自然英文品牌读音。

## 4. 标准生产与强制质检流

详细 CLI 模板与原生 `9:16` 纯 BGM JSON 片段见 [references/production_recipe.md](references/production_recipe.md)。

1. **静态校验 + 时间轴预检**：
   ```bash
   .venv/bin/python cineloom.py --script presets/<name>.json --growth-check
   .venv/bin/python cineloom.py --script presets/<name>.json --validate
   ```
   确认 `ok=True`、`0 errors`、`empty_intervals: []`、`review_holds: []`、`late_payoff: false`，全片时长落在 **`25–50s`** 黄金区。
2. **渲染前 `9:16` 快拍与草稿目检（必做）**：
   - 跑 `--snapshot --aspect 9:16` 目检每幕卡片居中铺满、文字不贴边裁切、立绘不被压头，以及 `cover_mobile_240.png` 手机小图清晰度；
   - 先用 `--profile draft --aspect 9:16` 跑 540p/24fps 节奏草稿，**静音看前 3 秒**确认无需声音也能瞬间看懂冲突，并抽查移镜帧（无前景遮字、无气泡压脸/压分）。
3. **9:16 母片渲染（60fps + 180° 快门 + `<45MB` 网页版）**：
   使用 `--aspect 9:16 --fps 60 --shutter-angle 180 --shutter-samples 4 --web-copy` 渲染母片（浏览器上传上限 50 MiB，网页版优先用于多平台上传）。
4. **渲染后听觉 + 自动体检 + 回归测试（必做）**：
   - 查 `manifest.json` 的 `frame_checks`（确认 `near_empty: []`、`low_motion: []`）与 `micro_sfx_events`（核对风声重心与留白理由）；
   - 完整亲耳听检 BGM 与运镜风声平衡（无杂音、无双响、响度约 `-14 LUFS`）；
   - 若改动引擎代码或内置预设，必须跑通 `.venv/bin/python -m unittest discover -s tests` 与 `.venv/bin/python cineloom.py --audit-svg`，并同步更新 `docs/HANDOFF.md` 与 `docs/FEATURES.md`。
5. **四平台竖版发布规范（全部经用户确认后执行）**：
   - **抖音**：`9:16` 竖版视频 + `3:4` 封面（`cover_3x4.png`），标题 ≤ 30 字；
   - **小红书**：`9:16` 竖版视频 + `3:4` 封面（标题 `≤ 20` 字；新号单日建议最多 1 条）；
   - **微信视频号**：`9:16` 竖版视频 + `3:4` 主页卡封面，短标题严格 `6–16` 字且不可用中文逗号（用空格分隔）；
   - **B站**：`9:16` 竖屏投稿（Story 竖屏流）+ 清晰封面，清除默认无关标签（若用户特意要求双投 B 站横屏再另渲 `16:9`）。
