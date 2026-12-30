# CineLoom 当前工作交接 · 今晚任务交接（2027 前夜版改稿重渲）

2026-12-30 · `main` · **V14.0.0** · [全量功能清单](FEATURES.md) · [V11 主风格规范](../.agents/skills/v11-spatial-atlas-doc/SKILL.md)

> **🎯 默认主风格铁律（最高优先级 · 严禁违背）**
>
> - **唯一正片主风格**：**V11 极简 3D 空间图谱科普纪录片风**（亮白 Apple/瑞士摄影棚网格桌面 + 真 3D 针孔透视漫游/拆解/抬卡读卡 + 极简描边字幕 + 16:9 60fps），详见 `.agents/skills/v11-spatial-atlas-doc/SKILL.md`。
> - **AI 娘角色定位**：**纯净静态高清 2.5D 立牌**，严禁 2D 切块皮影旋转、贴皮矢量假嘴、纵向橡皮拉伸或身体摇晃。
> - **V14 漫画模式**：`atlas_stage.take` 仅保留代码与测试，**禁止用于正片，不启动 V14 P3/P4**。

---

## 1. 今晚待办任务（交接给 Codex 直接执行）

### 任务目标：将 `presets/v11_opensource_catchup.json` 升级为 2026 年底真实格局版并重渲全套产物

> **背景**：原版 `presets/v11_opensource_catchup.json` 未做 2026 年底最新事实核查，仍使用 `GPT-4` / `DeepSeek-V3` 及“开源全面追平甚至反超闭源”的过时口径，已被用户叫停上传。请按以下 **2026-12-30 联网核实后的真实格局** 改稿并重渲（**完成后等用户审片确认，切勿擅自发布到社交平台**）。

### 必改事实、文案与视觉清单

1. **核心主题与标题**：
   - 正片标题改为：**《2027 前夜：美国御三家强得离谱，开源凭什么还没出局？》**
   - 封面（`cover`）：`title` 改为 `"2027 前夜\n御三家强得离谱"`，`subtitle` 改为 `"开源凭什么还没出局？从分层路由看懂 AI 真实格局"`，`cast` 保持 `claude_school_think.png`（CLAUDE）× `deepseek_school_blazer.png`（DEEPSEEK）。
2. **正面承认 2026 年底真实代差（严禁写“开源全面追平/反超闭源”）**：
   - **美国闭源御三家最新旗舰**：OpenAI **GPT-6 系列**（如 GPT-6.3 Astra）、Anthropic **Claude 5 系列**（如 Claude Opus 5.6 / Fable 5.2）、Google **Gemini 4 系列**（如 Gemini 4 Neon）。
   - **真实差距点**：靠巨额后训练强化学习（Post-training RL）算力与长程对齐，御三家在 **极限科学推理（如高阶数学/科研难题）、复杂多文件代码工程（SWE-bench Verified 仍领先约 9–10 分）和长程自主 Agent 稳定性** 上把天花板顶得极高、依然明显强于开源。
3. **讲清开源阵营（DeepSeek / 千问 Qwen / Llama / Kimi 等）为什么不但没出局、反而不可替代**：
   - 底牌一：**稀疏 MoE + 高效注意力**，把每次推理激活参数与显存门槛压到极致；
   - 底牌二：**成本暴跌 95% 击穿价格地板**，让高频批量任务与长程调用真正用得起（同时倒逼御三家降价和推轻量版）；
   - 底牌三：**蒸馏小模型 + 本地/私有化部署**，数据不出内网、零延迟可微调，加上全球开源四层飞轮（权重 / 量化 / vLLM·SGLang 推理引擎 / 社区微调）按周迭代。
4. **修正第 7 幕 `radar_card` 与 `bracket_node`、第 8 幕结论**：
   - `radar_card` 五维数值必须如实呈现分化：**闭源御三家**在「极限推理 (97) / 复杂工程 (96) / 原生多模态 (95)」大幅领先，**开源阵营**在「性价比 (98) / 隐私可控 (97)」大幅领先、在常规推理与代码处于紧咬的第一追赶梯队（约 82–87）；
   - `bracket_node` 不再写“闭源永远领先被划红叉”，改为体现旧二元思维破产（如 `“二选一”旧思路` 被划红叉），引出 2027 真实行业共识 —— **「分层路由（Routing）」：极限难题与复杂 Agent 交给御三家，高频批量与隐私数据交给开源**。
5. **保持画面干净无溢出 & 口播读音准确**：
   - 替换旧卡片文字（`GPT-4`→`GPT-6 系列`、`Claude`→`Claude 5 系列`、`Gemini`→`Gemini 4 系列`、`DeepSeek-V3/R1`→`DeepSeek 开源系列`、`Qwen`→`千问 Qwen 开源全家桶`），确保卡片文字简短不溢出边框、立牌与卡片/标签零遮挡；
   - `pronunciation` 词典同步覆盖新出现的英文型号（如 `"GPT-6": "G P T 6"`, `"Qwen": "千问"`, `"MoE": "M o E"`, `"API": "A P I"`, `"Agent": "Agent"`），必要时微调长句拆短（每句 18–26 字最利于字幕和对齐）。

### 一键渲染与验收命令（直接复用已内置全套引擎能力，勿重造轮子）

```bash
# 1) 静态校验（必须 0 errors 0 warnings）
.venv/bin/python cineloom.py --script presets/v11_opensource_catchup.json --validate --json

# 2) 渲染前快拍 8 幕与双封面自检构图
.venv/bin/python cineloom.py --script presets/v11_opensource_catchup.json --snapshot --aspect 16:9 --out-name _snap_ep1

# 3) 一键全流程出片（4 幕自动首幕音色克隆 + per_act_vad 零飘移对齐 + 112 BPM 四乐章 BGM + 3:4 & 16:9 双封面 + <45MB 网页版 + 保留 voice_master.wav）
.venv/bin/python cineloom.py \
  --script presets/v11_opensource_catchup.json \
  --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 \
  --tts seed_audio --speaker susu_female --align vad \
  --bgm-file atlas_tech --bgm-volume 0.24 \
  --web-copy --web-copy-mb 45 --workers 4 \
  --out-name v11_opensource_catchup

# 4) 回归测试 + SVG 体检
.venv/bin/python -m unittest discover -s tests -p "test_*.py"
.venv/bin/python cineloom.py --audit-svg
```

### 交付验收门禁
- 成片 `output/v11_opensource_catchup/` 下完整输出：1080p60 母版、`<45 MiB` 网页轻量版（`*_web.mp4`）、`cover_3x4.png` + `cover_16x9.png` 双封面、`voice_master.wav`、`.srt` 与四平台 `publish_copy.md`；
- 抽帧确认 8 幕与双封面零遮挡、零文字溢出；确认 `per_act_vad` 4 幕锚定与 `.srt` 时间轴同步无飘移；
- 全仓库单测全绿（231+ 项）+ 32/32 SVG PASS；同步更新本文件后停下等待用户审片（**用户原计划明天 2026-12-31 12:00 四平台定时发布，审片通过后再执行上传**）。

---

## 2. 本日已完成并推送的底座升级（均已在 `main`）

- **风格铁律锁定 & 关闭立绘乱动**（`fe260a0`）：`AGENTS.md` 锁定 V11 3D 空间图谱主风格；`portrait_motion.js` / `takes.js` 改为纯静态高清原画直绘。
- **P0–P2 全套 7 项产品升级**（`42c6f9c`、`238e167`）：
  - `src/audio/tts.py` + `src/config.py`：长片多幕自动首幕 `reference_audio` 音色克隆 + 主动 RMS 统一 + 品牌纠音词典 + 单句补录（`--patch-audio` / `POST /api/patch-line`）；
  - `src/engine/spatial_atlas.py`：声明式口播踩点（`on_line` / `on_keyword` / `enter_on` / `eliminated_on` / `flow_on` / `arrive_on` 兼容普通 `lines` 对齐字幕）；
  - `src/engine/generator.py`：默认 `mode="v11_atlas"` 一键生 V11 空间图谱剧本；
  - `src/engine/cover_builder.py` + `src/engine/exporter.py` + `src/engine/pipeline.py`：自动输出 `3:4 + 16:9` 双封面、`--web-copy` 轻量版、四平台文案包与 `voice_master.wav` 留档；
  - `web/stage/spatial_atlas.js` + `src/audio/atlas_bgm.py`：3 套亮白三拍开场变体（`versus_clash` / `timeline_pulse` / `question_flip`）、3 种原生 3D 道具（`chart_card` / `radar_card` / `layer_tower`）与 112 BPM 四乐章 `atlas_tech` BGM；
  - `src/engine/stage_builder.py` + `app.py` + `web/index.html`：按需打包舞台 JS + Web 导演台双封面预览/单幕局部补录/V11 生剧本模式。
- **音画同步根因彻底修复**（`abc45e1`）：`SynthesisResult.act_spans` + `align_acts_to_audio` 分幕锁定全局 DP-VAD + `_spoken_units` 中英混排音节计重，已实测 23/23 句零飘移；全仓 **231/231 单测全绿 + 32/32 SVG PASS**。
