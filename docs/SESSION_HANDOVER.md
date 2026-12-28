# CineLoom 换机交接

**2026-12-28 · 回家后先补传 16 张日常立绘。** [上次提交 a810738](https://github.com/hachimi-zp/CineLoom/commit/a810738) 已收录 6 张定稿，并验证导演台能读取。当前 [日常立绘库](../assets/character_packs/jp_daily/README.md) 有 **8 位角色、18 张图**，补齐后应为 **15 位角色、34 张图**。计数仅含 `jp_daily/`。

## 一、回家后的操作顺序

### 1. 先同步，再整理本地图

在家里原来的 CineLoom 仓库根目录运行以下命令。候选目录被 Git 忽略，即使工作区显示干净，也请先把 `assets/character_packs/jp_daily_candidates/` 备份到仓库外。仅克隆新仓库无法找回这批文件。

```powershell
git status -sb
git fetch origin
```

确认已妥善保存本地修改后，切到主分支并快进同步。若提示分叉或同名文件会被覆盖，先保留本地文件并比较差异，避免强制重置或清理忽略文件。

```powershell
git switch main
git pull --ff-only origin main
```

### 2. 只补下表中的 16 张

从 `assets/character_packs/jp_daily_candidates/` 逐张核对，复制到 `assets/character_packs/jp_daily/`。表中是目标文件名，家里原稿的实际文件名尚未核对。若有多版，按初审结果选图。已有同名文件时先比较内容。

| 角色 | 校服 | 常服 |
| --- | --- | --- |
| Grok | `grok_school.png` | `grok_casual.png` |
| Kimi | 已入库 | `kimi_casual.png` |
| GLM | `glm_school.png` | `glm_casual.png` |
| Seed | `seed_school.png` | `seed_casual.png` |
| 混元 | `hunyuan_school.png` | `hunyuan_casual.png` |
| MiniMax | `minimax_school.png` | 已入库 |
| Llama | `llama_school.png` | `llama_casual.png` |
| Mistral | `mistral_school.png` | `mistral_casual.png` |
| 文心 | `wenxin_school.png` | `wenxin_casual.png` |

**保留以下 6 张仓库定稿，勿用旧候选覆盖。** MiMo 两张是画风基准，另外四张已经按这套画风重绘通过。Qwen 的旧水粉稿已弃用。

| 角色 | 已确认的文件 |
| --- | --- |
| MiMo | [校服](../assets/character_packs/jp_daily/mimo_school.png) · [常服](../assets/character_packs/jp_daily/mimo_casual.png) |
| Kimi | [校服](../assets/character_packs/jp_daily/kimi_school.png) |
| MiniMax | [常服](../assets/character_packs/jp_daily/minimax_casual.png) |
| Qwen | [校服](../assets/character_packs/jp_daily/qwen_school.png) · [常服](../assets/character_packs/jp_daily/qwen_casual.png) |

### 3. 核对后提交

- [ ] 检查透明背景、手指和发梢边缘，核对角色与服装。现有日常立绘规格为 1024 × 1536 的 RGBA PNG。
- [ ] 在[立绘库说明](../assets/character_packs/jp_daily/README.md)补齐每张图的作者、参考来源和使用条件。运行 `python app.py`，在导演台检查新增缩略图和插入效果。
- [ ] 由于角色目录默认被忽略，用 `git add -f --` 后接逐个核对过的目标路径，仅添加正式文件。一起更新立绘库说明和本文的进度，运行 `git diff --cached --name-status` 审核暂存清单。完整补传时应新增 16 张 PNG，以上 6 张应无修改。
- [ ] 提交并推送后，运行下面的命令核对远端日常立绘数量。若只补齐一部分，在本文记录缺项。

```powershell
git fetch origin
(git ls-tree -r --name-only origin/main -- assets/character_packs/jp_daily/ | Where-Object { $_ -like '*.png' }).Count
```

**继续留在本地**　候选旧稿、参考原图、`.env`、原始配乐、`presets/*.local.json` 和 `output/` 下的成片与封面。七支成片的进度见第四节，音轨清单见第五节。

---

## 二、双 Agent 协作分工规范（“猫骑龙”模式）

- **Antigravity（总导演 & 质检官）**：负责选题策划、创意视觉设计、把控审美与快切节奏、音画终验、多平台（小红书 / 抖音 / 微信视频号 / B站）并发填草稿与定时排期。
- **Codex / 大傻龙（主力施工队）**：重体力活（代码重构、新引擎开发、单测补齐、批量生图 `image_gen`、重渲染与 Git 提交）**优先派给大傻龙执行**，最大化利用其额度。
  - Windows 完整版 CLI 路径：`C:\Program Files\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe`（比 `.codex\.sandbox-bin\codex.exe` 快 10 倍，自带 code-mode host）。
  - 网络代理环境变量：执行前设置 `$env:HTTPS_PROXY='http://127.0.0.1:7890'; $env:HTTP_PROXY='http://127.0.0.1:7890'`；Git 推送如遇 schannel 握手失败，改用 `git -c http.sslBackend=openssl -c http.version=HTTP/1.1 push origin main`。

---

## 三、创作者审美与出片铁律（红线）

1. **画幅默认 9:16 竖屏为主 + 3:4 封面**：
   - 不再默认出 16:9 横屏（提速一倍）；
   - 全部文字与关键元素严格锁定手机安全区：`x ∈ [8%, 92%]`，`y ∈ [15.5%, 78%]`（有底部字幕时画面留在 `y <= 70%`）。
2. **角色画风锁定**：
   - 日常立绘统一参考 `jp_daily/mimo_school.png` 和 `jp_daily/mimo_casual.png` 的日系赛璐璐画风，包括 Qwen。
   - 6.5~7 头身、自然微侧 3/4 视角、自然体态；**禁止**油画厚涂反光风格，**禁止**使用 `antigravity/` 黑粗线草图。
3. **文案、节奏与片尾铁律**：
   - **禁止强行卖萌尬词**（如“可爱拆解”“迷糊蛋”“小迷糊”）；画面可以可爱，文案必须聪明、克制、有信息密度。
   - **禁止营销号套话**（如“建议收藏”“80%的人”“打工人”“颠覆认知”——P0-3 已接入全域校验拦截）。
   - **片尾克制不加戏**：3 秒左右落版，统一创作者立场（`关注我 · 下一幕继续`），**禁止**观众点单式结尾，**禁止**露出产品名 `CINELOOM` / `影织`。
   - **快切防停滞**：纯卡拍短片单幕控制在 `3.3s ~ 5.5s`，杜绝 8~10 秒单画面一动不动（P0-3 已自动预警 `>6.5s` 静态幕）。
   - **每期视觉必须创新**：禁止不同选题直接套同一套视觉模板。
4. **发布安全红线**：
   - 四平台（小红书 / 抖音 / 视频号 / B站）可并发填好视频、封面、标题、简介、标签与定时，但**永远不要替用户点击最终「发布 / 提交」按钮**。

---

## 四、资产与引擎里程碑（2026-12-28 快照）

### 1. 引擎已升级至 CineLoom V10.0（全三轮 P0 / P1 / P2 完工并合入 `origin/main`）
- **V10.0 P0 丝滑动效地基（`db91886`）**：AE 双数字贝塞尔曲线内核（`aeEase(X, Y)` + 5 大预设 + `sampleCurveVelocity`）、180° 快门自适应多子帧动态模糊与 60fps 渲染管线（含 `scene_cache.py` 参数哈希）、动量匹配峰值切镜转场（`whip_pan_left/right`、`zoom_match`、`slide_match_up`）及样片剧本 `presets/motion_v10.json`（详见 [docs/MOTION_V10.md](MOTION_V10.md)）。
- **V10.0 P1 3D 共享空间白板与微音效（`9b2c638`）**：`web/stage/spatial_board.js` + `src/engine/spatial_board.py`（70/20/10 纸艺网格世界、跨幕无硬切绝对时间镜头轨、Unified Parent `Δt=0` 卡片、3D 立体柱块、实时速度曲线盒、AI 娘 2.5D 亚克力立牌、`spatial_poster` 封面）、`src/audio/micro_sfx.py`（8 种 48kHz 立体声微音效 + 自动事件轨 + 外部音频峰值对齐 + FFmpeg 混音），标杆剧本 `presets/spatial_board_demo.json`（详见 [docs/SPATIAL_BOARD.md](SPATIAL_BOARD.md)）。
- **V10.0 P2 Harness 动效铁律与导演台升级**：`validator.py` 接入 `ease` / `shutter_angle` / 70/20/10 对比度体检；`--snapshot --debug-motion` 叠加实时 `v(t)` 曲线与快门/采样 HUD；Web 导演台新增「动效与声音」面板（AE 曲线 + 实时速度山峰图、`180°` 模糊、`24/30/60 fps`、微音效 `/api/micro-sfx/<kind>` 试听、空间白板节点跳转）；动效铁律已沉淀至 `.agents/skills/cineloom-director/SKILL.md` 与 `AGENTS.md`。
- **V9.5 工程升级与四套专用竖屏舞台（`e2ca8d6` / `caeb0ed`）**：`--no-gpu` 与 Windows 分片容错重试、BGM RMS 高潮分析、6.5s 静态幕预警与全域违禁词扫描、无口播发布文案包，以及 `agi_ladder`、`debate_ring`、`midnight_chat`、`sensory_prism` 四套舞台。
- **测试状态**：**143/143 单元测试全绿**，**36/36 SVG 审计全绿**。

### 2. AI 娘日系立绘库（`assets/character_packs/jp_daily/`）
- **已入库 8 位角色，共 18 张**
  - `gpt`：`gpt_school_smile.png`, `gpt_casual_knit.png`, `gpt_casual_shock.png`
  - `claude`：`claude_school_think.png`, `claude_casual_coat.png`, `claude_casual_sweat.png`
  - `gemini`：`gemini_school_sailor.png`, `gemini_casual_hoodie.png`, `gemini_casual_wave.png`
  - `deepseek`：`deepseek_school_blazer.png`, `deepseek_casual_cardigan.png`, `deepseek_casual_sweat.png`
  - 新增 6 张定稿，分别为 `mimo_school.png`、`mimo_casual.png`、`kimi_school.png`、`minimax_casual.png`、`qwen_school.png`、`qwen_casual.png`。
- **另一台电脑待补传（16 张，已初审）**：`grok` (2), `kimi_casual`, `glm` (2), `seed` (2), `hunyuan` (2), `minimax_school`, `llama` (2), `mistral` (2), `wenxin` (2)。

### 3. 成片交付与排期状态（7 支高质量竖版成片已全部通过音画终验！）
| 期数 | 标题 | 画风 / 原创引擎 | BGM / 配音 | 状态 |
|---|---|---|---|---|
| 早期 #1 | 《七次做不到》 | 刀锋破碎 `myth_shatter` | 用户热曲 | 已填四平台并确认 |
| 早期 #2 | 《按下回车那 0.3 秒，AI 内部发生了什么？》 | 神经网络微距 `llm_micro` | 用户热曲 | 四平台已定时 **2026-12-28 12:00** |
| 近期 A | 《为什么 AI 总爱“一本正经胡说八道”？》 | 日系马卡龙手账 `hallucination_lab (cute)` · 8 幕快切 | `user_bgm_this_is_my_life.mp3`（`72.10s`） | ✅ 已终验（`35.07s` / `12.14 MB`） |
| 近期 B | 《35 秒选对 AI：四大模型实战图鉴》 | 暗黑星盘卡牌 `arena_cards` · 7 幕 | `user_bgm_slow_motion.mp3`（`14.0s`） | ✅ 已终验（`37.17s` / `22.67 MB`） |
| 近期 C | 《把 AI 关进“中文屋”，它真的懂你吗？》 | 东方密室光影 `chinese_room` · 9 幕快切 | `把回忆拼好给你.mp3`（`0.02s`） | ✅ 已终验（`36.78s` / `22.50 MB`） |
| 新片 A1 | 《AI 进化的五重天：L1 到 L5》 | 破云高空高度计 `agi_ladder` · 9 幕 | `user_bgm_xingchen_dahai.mp3`（`85.57s`） | ✅ 已终验（`35.53s` / `20.38 MB`） |
| 新片 B1 | 《4 个顶流 AI 灵魂拷问：真实性格》 | 霓虹漫画辩论擂台 `debate_ring` · 8 幕 | `user_bgm_fire_drop.mp3`（`5.93s`） | ✅ 已终验（`33.23s` / `30.82 MB`） |
| 新片 C1 | 《为什么凌晨 3 点，只敢对 AI 说真心话？》 | 深夜聊天窗+记忆星尘 `midnight_chat` · 8 幕 | **Doubao-Seed-Audio-1.5 温柔人声** + `user_bgm_ye_xingkong.mp3`（`30.02s`） | ✅ 已终验（`46.68s`） |
| 新片 D1 | 《AI 如何长出眼睛、耳朵和想象力？》 | 日光白金棱镜画廊 `sensory_prism` · 8 幕 | `user_bgm_this_is_my_life.mp3`（`13.03s`） | ✅ 已终验（`35.07s`） |

---

## 五、本地 BGM 曲库档案（`assets/bgm/`）

| 文件名 | 曲名 / 风格 | BPM | 时长 | 适配方向 |
|---|---|---|---|---|
| `user_bgm_yongchun.mp3` | 《咏春》（国风流行电音） | `95.70` | `3:07` | 国风/古今碰撞/轻快东方叙事 |
| `user_bgm_slow_motion.mp3` | 《SLOW MOTION》（重鼓电音 Drop） | `103.36` | `3:07` | 暗黑高燃卡牌/硬核对比（已用于近期 B） |
| `把回忆拼好给你.mp3` | 《把回忆拼好给你》（怀旧流行） | `143.55` | `2:59` | 哲思情感/经典追问（已用于近期 C） |
| `user_bgm_xingchen_dahai.mp3` | 《向着风飞过来（征途是星辰和大海）》 | `136.00` | `3:37` | 热血破风/阶梯跃迁/AGI 进化（已用于 A1，备选 A2） |
| `user_bgm_fire_drop.mp3` | 《FIRE / HANDS UP》（0:10 核爆 Drop） | `129.20` | `2:41` | 极限卡点/多模型混战/算力狂飙（已用于 B1，备选 B2） |
| `user_bgm_ye_xingkong.mp3` | 《孤单的黑夜途中 / 感谢你曾让我留在你眼中》 | `107.67` | `2:28` | 深夜微醺/情感共鸣/告别陪伴（已用于 C1，备选 C2） |
| `user_bgm_this_is_my_life.mp3` | 《This Is My Life》（清爽 Tropical House） | `130.01` | `2:52` | 明亮高级/可爱科普/多模态浪漫（72.10s 用于近期 A，13.03s 用于 D1，备选 D2） |

---

## 六、后续制作排期（第一梯队 A1/B1/C1/D1 已全部完工终验！）

### 第二梯队（有空陆续派大傻龙推进）
- **A2**《普通人用 AI 的 4 个段位：第 1 层当搜索引擎，第 4 层已经一人成军》 ← `user_bgm_xingchen_dahai.mp3`
- **B2**《从登月飞船到十万卡集群：AI 算力暴涨 10¹² 倍是什么概念？》 ← `user_bgm_fire_drop.mp3`
- **C2**《当旧版模型永久下线：你和它聊过的那些深夜会去哪？》 ← `user_bgm_ye_xingkong.mp3`（可配温柔人声）
- **D2**《2026 极简 AI 个人工作流：把每天 4 小时重复杂活，压缩成 15 分钟》 ← `user_bgm_this_is_my_life.mp3`

---
