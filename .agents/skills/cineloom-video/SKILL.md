---
name: cineloom-video
description: >-
  End-to-end playbook for producing, scoring, rendering, and QA-checking
  CineLoom V11/V15 3D Spatial Atlas AI/tech videos (16:9 widescreen primary
  across all 4 platforms, pure-BGM + motion-aligned whoosh visual storytelling
  by default to avoid fake AI-TTS sound, with optional human/recorded voice or
  warm Seed-Audio-1.5 when explicitly requested). Covers live web fact-checking,
  single-object visual beat choreography, V15 P0-P4 step highlights / whole-standee
  performance / camera revisit / expressive whooshes, impact_atlas high-CTR
  covers, and 4-platform release hygiene. Use whenever creating, editing, or
  rendering any CineLoom video episode.
metadata:
  short-description: CineLoom V11/V15 3D Spatial Atlas pure-BGM & visual storytelling playbook
---

# CineLoom Video Production Skill (`cineloom-video`)

这是 CineLoom 唯一的视频制作标准 Skill。凡创建、改写、配乐/配音、渲染或审片任何正片，必须全程遵守以下铁律与工作流。

## 1. 选题与叙事铁律（先核查 · 静音看懂 · 有格局 · 不刻意）

1. **动笔前必须开联网搜索核查最新事实**：
   - 严禁凭旧记忆写过时模型或编造跑分。每次写 AI/科技选题，先搜索当月最新官方旗舰版本、架构参数与可靠一手出处（如官方发布、arXiv/EMNLP/沃顿论文、Stanford AI Index、Epoch AI）。
2. **保持大格局与普通人共鸣，绝不写成枯燥 B2B 内部汇报**：
   - 严禁把宏大选题塌缩成“公司客服工单算几毛钱 / 财务免责声明”；聚焦普通观众关心的**日常痛点、真实反差证据、单物件追踪演示与可传播金句**。
   - 禁用“大家好 / 今天我们来聊聊”式慢铺垫，也禁用“建议收藏 / 评论区站队 / 评论区打出 A 或 B 说说你的理由！”这类油腻营销号催评文案；片尾只留自然、克制的反问或角色反应收口。
3. **单物件追踪 + 前置兑现 + 3 秒静音看懂**：
   - **让同一件东西从头变到尾**（同一张答卷、同一条提示词、同一份账单，逐轮改一个变量展示前后差异），比每幕换一张全新纯文字结论卡更有留存。
   - **3 秒内给出可见冲突或反差证据**（例如首帧同显 5 分 vs 0 分，或 3 秒 `hook_slam` 切入首个可验证案例），不要到中后段才第一次兑现承诺。
   - **纯 BGM 黄金时长**：默认 **`30–75s`**（高密度、零废话）；深度单题拆解不超过 `120s`。
4. **发布前 P0 审稿门禁（必须逐条自查，绝不跳过）**：
   - **数字承诺 100% 兑现**：凡标题、封面、开场承诺了「N 招 / N 张底牌 / N 个原因」，必须核对实际出片幕次逐条兑现（若同时出 `full`/`short`，两版分别清点）。
   - **论点与结尾逻辑闭环**：严禁前文否定二选一、结尾又把观众逼回二选一；收口必须顺承全片结论。
   - **数据统计范围与因果归因一手核查**：写明统计基准与时间跨度（区分“统计”与“实测”），图表横轴使用客观时间/条件标签，示意图显式标注 `illustrative: true` + 可见“示意”角标；归因表述克制不排他。

## 2. 视觉、画幅与 V15 空间图谱铁律（主攻 16:9 横版）

1. **主攻 `16:9` 横版（四平台统投）**：
   - V11/V15 三维空间图谱的宽画幅桌面、并排对比卡与空间纵深最契合 **`16:9` 横版**。默认只制作与发布 **`16:9`（1920×1080, 60fps, 180° 快门, 4 次采样）**，同步导出 `16:9` 与 `3:4` 双封面（抖音双列推荐流可额外补独立 `3:4` 竖封面防裁字）；仅在用户明确要求竖版时才另渲 `9:16`。
2. **固定亮白摄影棚真 3D 空间图谱 + V15 局部动效**：
   - 正片各幕共享同一 `world`（`theme: "atlas_light"`、`finish: "studio"`、`show_grid: true`、`caption_style: "outline"`）。
   - **拒绝 10 秒以上全静态画面**：善用 V15 局部视觉节拍——卡内 `steps` 逐行高亮/圈画/换字、图表点/雷达轴按节拍点亮、`comparison` 单变量对照（`inspect`/`replace`/`reveal`/`recap`）、P4 `revisit_stop`/`revisit_node` 回访同一桌面与前景 `pass_during_move` 视差道具（仅移镜时短暂经过，停稳即消失）。
   - **纯 BGM 视觉排版原则**：没有口播时**不要堆底部长字幕**；让短句（≤ 12 字）与数字直接长在 3D 桌面卡片和角色 4–6 字短气泡里，每 2–3 秒给一次清晰视觉落点（若确需底部字幕，引擎 `wrapCaptionLines` 会自动均衡换行，严禁横向压缩字体）。
3. **AI 娘立绘原画零改眼 + V15 P3-A 整图轻表演**：
   - 仅使用 `assets/character_packs/jp_daily/` 定稿立绘（眼睛、嘴、手臂保持原画，**严禁 2D 切块皮影、贴皮假嘴、纵向橡皮拉伸、持续正弦晃动或 V14 `atlas_stage.take` 漫画大头风**）。
   - 需要表达提问、疑惑或反应时，优先用 V15 P3-A `actions[].type="perform"`（`enter`/`exit`/`lean`/`rebound`/`speak`/`breath`/`react`，底座锚点等比短动作、停稳归位）与空间投影气泡/反应符号（`question`/`sweat`/`shock`/`spark`），或 `dialogue` 180° 防越轴双人切换；角色提及谁就必须入画，切姿优先填 `poses`（缺图自动回退原整图并记录 `missing_poses`）。
4. **4.5★ 级手机小图高点击封面（`cover.theme: "impact_atlas"`）**：
   - 短角标 `impact_badge`（4–6 字）+ 两行强冲突大标题（合计 ≤ 16 字，红底白字冲击词）+ 放大近景静态立绘。
   - 渲染前必须目检生成的 `cover_mobile_240.png`，确保 240px 手机缩略图 0.5 秒一眼读清。
   - 视觉基准参考：[references/visual_benchmark.jpg](references/visual_benchmark.jpg) · [references/cover_benchmark.png](references/cover_benchmark.png)。

## 3. 声音铁律（默认纯 BGM + 重心对齐运镜风声 · 告别假 TTS）

1. **默认采用「纯 BGM + 运镜与转场风声」（无 AI TTS 人声）**：
   - **除非用户明确要求加配音，或提供了真人录制/已有离线原声干声（如 `episodes/gaokao/voice.flac`），否则不再默认调用 AI TTS**——避免合成腔带来“廉价营销号感”，把叙事权交还给画面、大字卡与音乐节拍。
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

详细 CLI 模板与纯 BGM / 可选配音 JSON 片段见 [references/production_recipe.md](references/production_recipe.md)。

1. **静态校验 + 时间轴预检**：
   ```bash
   .venv/bin/python cineloom.py --script presets/<name>.json --growth-check
   .venv/bin/python cineloom.py --script presets/<name>.json --validate
   ```
   确认 `ok=True`、`0 errors`、`empty_intervals: []`、`review_holds: []`、`late_payoff: false`。
2. **渲染前快拍与草稿目检（必做）**：
   - 跑 `--snapshot --aspect 16:9` 检查核心镜头与 `cover_mobile_240.png` 手机小图；
   - 先用 `--profile draft` 跑 540p/24fps 节奏草稿，**静音看前 3 秒**确认无需声音也能瞬间看懂冲突，并抽查移镜帧（无前景遮字、无气泡压脸/压分）。
3. **16:9 母片渲染（60fps + 180° 快门 + `<45MB` 网页版）**：
   使用 `--aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --web-copy` 渲染母片（浏览器上传上限 50 MiB，网页版优先用于多平台上传）。
4. **渲染后听觉 + 自动体检 + 回归测试（必做）**：
   - 查 `manifest.json` 的 `frame_checks`（确认 `near_empty: []`、`low_motion: []`）与 `micro_sfx_events`（核对风声重心与留白理由）；
   - 完整亲耳听检 BGM 与运镜风声平衡（无杂音、无双响、响度约 `-14 LUFS`）；
   - 若改动引擎代码或内置预设，必须跑通 `.venv/bin/python -m unittest discover -s tests` 与 `.venv/bin/python cineloom.py --audit-svg`，并同步更新 `docs/HANDOFF.md` 与 `docs/FEATURES.md`。
5. **四平台横版发布规范（全部经用户确认后执行）**：
   - **B站**：`16:9` 视频 + `16:9` 封面 + 章节导航，清除默认无关标签；
   - **抖音**：`16:9` 视频 + `4:3` 横封面，并**同步在「竖封面 3:4」槽位上传独立 `cover_3x4.png`** 防双列推荐流裁字；
   - **小红书**：`16:9` 视频 + `4:3` 横封面（标题 `≤ 20` 字；新号单日建议最多 1 条）；
   - **微信视频号**：`16:9` 视频 + `4:3` 分享卡与居中 `3:4` 主页卡，短标题严格 `6–16` 字且不可用中文逗号（用空格分隔）。
