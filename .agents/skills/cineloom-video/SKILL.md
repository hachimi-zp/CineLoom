---
name: cineloom-video
description: >-
  End-to-end playbook for producing, voicing, rendering, and QA-checking
  CineLoom V11 3D Spatial Atlas AI/tech videos (16:9 Bilibili master + 9:16
  full-bleed mobile cut). Covers live web fact-checking, high-impact narrative
  writing, true-3D studio atlas choreography with static jp_daily standees,
  impact_atlas high-CTR covers, warm non-shrill Seed-Audio-1.5 narration, clean
  BGM + camera-move and transition SFX mixing, and 4-platform release hygiene. Use whenever
  creating, editing, or rendering any CineLoom video episode.
metadata:
  short-description: CineLoom V11 3D Spatial Atlas video production & QA playbook
---

# CineLoom Video Production Skill (`cineloom-video`)

这是 CineLoom 唯一的视频制作标准 Skill。凡创建、改写、配音、渲染或审片任何正片，必须全程遵守以下铁律与工作流。

## 1. 选题与文案铁律（先核查 · 有格局 · 不刻意）

1. **动笔前必须开联网搜索核查最新事实**：
   - 严禁凭旧记忆写过时模型或编造跑分。每次写 AI/科技选题，先搜索当月最新官方旗舰版本、架构参数与可靠出处（例如 2026 年 12 月基线：`GPT-6.3 Astra`、`Claude Opus 5.6`、`Gemini 4 Neon`、`DeepSeek-V4.1-Flash` 552B MoE / 输入 8B·输出 16B / 1M 上下文、`Qwen4-35B-A3B` 3.8B 激活、Stanford AI Index 同档能力 `$20 → $0.07` 降价 285 倍）。
2. **保持大格局与普通人共鸣，绝不写成枯燥 B2B 内部汇报**：
   - 严禁把宏大选题塌缩成“公司客服工单算几毛钱 / 财务免责声明”；聚焦普通观众关心的**时代冲突、真实反差数据、切身利害与可传播金句**。
   - 禁用“大家好 / 今天我们来聊聊”式慢铺垫，也禁用“建议收藏 / 评论区站队 / 评论区打出 A 或 B 说说你的理由！”这类油腻营销号催评文案；片尾只留克制、耐人寻味的开放式 `A / B` 思考即可。
4. **发布前 P0 审稿门禁（必须逐条自查，绝不跳过）**：
   - **数字承诺 100% 兑现（`full` 与 `short` 分别清点！）**：凡标题、封面、开场或口播承诺了「N 张底牌 / N 个原因 / N 个步骤」，必须分别核对 `--cut full` 与 `--cut short` 的实际出片幕次——**严禁把其中一幕设成 `mobile_cut: false` 导致竖屏少讲一条却忘改口播与标题**。
   - **论点与结尾逻辑闭环**：严禁前面刚给“二选一 / 伪命题”打红叉、论证“两者共生”，结尾卡片或口播又把观众逼回“只能留一边”；结尾提问必须顺承全片结论（例如改为「你更愿意把哪一边当成主力底牌？」）。
   - **数据统计范围与因果归因一手核查**：引用价格/跑分/趋势数据时必须核对一手报告（如 Stanford AI Index、Epoch AI 原文），写明统计基准与时间跨度（区分“统计”与“实测”），图表横轴使用客观时间/条件标签；**严禁把闭源模型的降价数据直接归因成纯开源单方面功劳**，归因表述保持克制不排他。
3. **双节奏时长与首屏 3 秒开钩**：
   - 第 1 幕使用独立 `world` + `prompt_showcase`（`full_bleed: true`, `style: "hook_slam"`，单句核心冲突，总长 `2.5–4.0s`），0.0s 首帧直接给冲突标题与双阵营静态立绘，1.8s 切入追问，随后 `zoom_match` 拉入 3D 桌面。
   - 同源双剪辑：同一剧本通过 `mobile_cut: true` + `mobile_lines` 同时服务：
     - **B站 16:9 横屏深度版 (`--cut full`)**：`90–160s`（8 幕，完整架构/数据拆解）；
     - **抖音 / 小红书 / 微信视频号 9:16 竖屏紧凑版 (`--cut short`)**：`50–82s`（6 幕，高密度零废话）。
   - 参考范本：[presets/v11_opensource_catchup_growth.json](../../../presets/v11_opensource_catchup_growth.json)。

## 2. 视觉与 3D 空间图谱铁律（V11 唯一主风格）

1. **固定亮白摄影棚真 3D 空间图谱**：
   - 正片各幕共享同一 `world`（`theme: "atlas_light"`、`finish: "studio"`、`show_grid: true`、`caption_style: "outline"`），60fps + `--shutter-angle 180 --shutter-samples 4`。
   - 常用原生 3D 道具与卡片：`model_card`、`card`、`chart_card`（趋势/价格暴跌）、`radar_card`（五维象限）、`layer_tower`（可 `explode` 架构塔）、`voxel_stack`、`gpu_prop`、`memory_module`、`bracket_node`（支持 `eliminated_on` 红叉）、`character_standee`。
   - 用声明式口播踩点（`enter_line`、`on_line`、`on_keyword`、`eliminated_on`、`arrive_on`）驱动入场、抬卡读卡（`read`，带景深虚化，禁止两张卡重叠 `read`）、拆解（`explode`）与相机弧线运镜（`arc`/`dolly`/`orbit_node`）。
2. **AI 娘立绘绝对静止高清原画**：
   - 仅使用 `assets/character_packs/jp_daily/` 定稿立绘（常用：`claude_school_think.png`、`deepseek_school_blazer.png`、`gpt_casual_knit.png`、`gemini_casual_wave.png`、`qwen_school.png`、`kimi_casual.png`）。
   - **严禁 2D 切块皮影旋转、贴皮假嘴、纵向橡皮拉伸或 V14 `atlas_stage.take` 漫画大头风**。
   - **台词提到谁就必须放谁的立牌**：例如提到“美国御三家 GPT/Claude/Gemini”，必须三立牌同台且全部纳入 `camera_stops[].focus_node`，防止漏角色或头顶被画面上沿裁切。
3. **竖屏 `9:16` 全屏铺满，严禁硬裁边**：
   - 保持 `spatial_atlas.js` 默认满屏（`clip_vertical` 保持关闭，光轴 `50%` 居中），让 3D 卡片自然延伸至屏幕四边；通过 `portrait_focus` 聚焦核心卡片，`mobile_headline` 控制在 ≤ 14 字防撞右上角标签。
4. **4.5★ 级手机小图高点击封面（`cover.theme: "impact_atlas"`）**：
   - 短角标 `impact_badge`（4–6 字）+ 两行强冲突大标题（合计 ≤ 16 字，红底白字冲击词）+ 放大近景双人静态立绘对峙。
   - 渲染前必须目检生成的 `cover_mobile_240.png`，确保 240px 手机缩略图 0.5 秒一眼读清。
   - 视觉基准参考：[references/visual_benchmark.jpg](references/visual_benchmark.jpg) · [references/cover_benchmark.png](references/cover_benchmark.png)。

## 3. 声音铁律（温润人声 + 干净 BGM + 运镜与转场音效）

1. **人声必须温润自然、绝不尖锐爆鸣**：
   - 优先使用火山方舟 **`Seed-Audio-1.5`**（`--tts seed_audio --speaker susu_female`，优先配合 `--voice-ref` 锁定已验证的温润女声或磁性男声参考，自动多幕克隆 + RMS 统一 + `per_act_vad` 分幕锁定对轨）。
   - **严禁使用会推高音调/尖锐喊叫的提示词**；使用 Seed-Audio 时保留 `Claude`、`Gemini`、`DeepSeek` 自然英文读音，不要强译成“克劳德/杰米奈”（仅在纯中文 Edge-TTS 兜底时才需音译）。
   - 局部单句纠音用 `cineloom.py --patch-audio` 或导演台 `POST /api/patch-line`，无需整片重配。
2. **BGM 干净留白，绝不干声裸奔、绝不抢人声**：
   - 优先使用用户提供或 `assets/bgm/<mood>/` 中授权清晰的真实纯音乐（`--bgm-file ... --bgm-volume 0.22`，开启 `duck_bgm` 侧链自然避让，混音目标 `-13.5 ~ -14 LUFS`）。
   - 若无本地真实曲目，才退回内置 `atlas_tech`；**禁止正片设 `bgm_id: "none"`，禁止混音时丢失旁白人声轨**。
3. **保留运镜风声和转场音效**：
   - 同一幕内的推拉、横移、绕行也要保留原有的掠过声。快速甩镜用短促的 `whoosh_fast`，平滑移动用轻柔的 `whoosh_soft`。声音跟着镜头走，静止读卡时留白。
   - 默认开启 `micro_sfx`，使用 `"micro_sfx_mode": "transitions_only"`。该模式会读取 `atlas_stage.track` 和 `spatial_board.track`，在运镜时间段中点对齐风声峰值。运镜与转场共用 2.2 秒最小间隔，避免重复叠音。继续过滤 `card_pop`、`ui_tick`、`sub_drop` 和 `shutter_snap`。
   - 无旁白版、纯伴奏版和替换 BGM 时同样保留运镜与转场声。复用画面时单独混入原微音效轨，避免带回旧旁白或旧配乐。

## 4. 标准生产与强制质检流

详细 CLI 模板与 JSON 片段见 [references/production_recipe.md](references/production_recipe.md)。

1. **静态校验 + 节奏体检**：
   ```bash
   .venv/bin/python cineloom.py --script presets/<name>.json --growth-check
   .venv/bin/python cineloom.py --script presets/<name>.json --cut full --validate
   .venv/bin/python cineloom.py --script presets/<name>.json --cut short --validate
   ```
   必须达到 `ok=True`、`0 errors`、`0 warnings`。
2. **渲染前快拍目检（必做）**：
   同时跑 `--snapshot --aspect 16:9` 与 `--snapshot --aspect 9:16`，用看图工具目检：第 1 幕开场、多人同台站位与头顶留白、数据图表/雷达卡、尾幕卡片、以及 `cover_mobile_240.png` 手机小图。
3. **双画幅渲染（60fps + 180° 快门 + `<45MB` 网页版）**：
   分别用 `--cut short --aspect 9:16` 与 `--cut full --aspect 16:9` 渲染并带 `--web-copy`，确认日志中 `per_act_vad` 句间停顿全部命中。
4. **渲染后听觉 + 回归体检（必做）**：
   - 导出成片开头 / 中段 / 结尾音频亲耳核查：人声温润不尖锐、全程音色一致、BGM 不抢戏、无杂乱点击音、响度约 `-14 LUFS`。
   - 抽听成片中的幕内运镜和跨幕转场，确认风声跟画面同步、转场处无双响，且不盖过旁白或音乐。无人声版也要检查。
   - 若改动了引擎代码或内置预设，必须跑完 `.venv/bin/python -m unittest discover -s tests` 与 `.venv/bin/python cineloom.py --audit-svg` 全绿，并同步更新 `docs/HANDOFF.md` 与 `docs/FEATURES.md`。
5. **四平台发布规范**：
   - **B站**：传 `16:9` 完整版 + `16:9` 封面 + 章节导航，删掉平台自动误加的无关标签。
   - **抖音 / 微信视频号**：传 `9:16` 满屏竖版 + `3:4` 封面（视频号短标题严格 `6–16` 字且不可用中文逗号，可用空格代替）。
   - **小红书**：传 `9:16` 满屏竖版 + `3:4` 封面（标题 `≤ 20` 字；单日最多发 1 条防新号频控）。
