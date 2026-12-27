# CineLoom 跨电脑交接与项目记忆文档（Antigravity & Codex 共享）

> **最后更新**：2026-12-28 00:46（CST）
> **用途**：换电脑（如回公司电脑）打开仓库后，**Antigravity 与 Codex（大傻龙）第一时间阅读本文件**，即可完整接续当前进度、审美铁律、角色资产、BGM 曲库与排期选题，无需重复沟通背景。

---

## 一、换电脑开机同步检查（重要）

1. **拉取最新代码**：
   ```powershell
   git pull origin main
   ```
2. **注意本地未入库文件（被 `.gitignore` 保护，换电脑时需自行拷贝或重新放入）**：
   - `.env`（TTS / LLM 密钥，严禁提交到 git）
   - `assets/bgm/*.mp3`（用户提供的本地 BGM 原曲，见下方第五节清单）
   - `presets/*.local.json`（绑定了本地 `.mp3` 的正式出片脚本）
   - `output/`（已渲染的 7 支现货成片 MP4 与封面）
   - `assets/character_packs/jp_daily_candidates/`（22 张透明底候选立绘 + `@甶丶` MiMo 官方原图 `_refs/mimo/`，补绘完 6 张并过审后再正式转入 `jp_daily/` 入库）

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
   - 统一使用干净清爽的**日系赛璐璐平涂立绘**（对齐 `assets/character_packs/jp_daily/`、`pearl/`、`zipzippipe/`）；Qwen 指定采用**日系轻小说封面插画 + 精细钢笔线稿 + 淡彩水粉质感 + 低饱和赛璐璐上色**。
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

## 四、已完成资产与引擎里程碑（截至 2026-12-28 00:46）

### 1. 引擎已升级至 CineLoom V9.5+（全部推送至 `origin/main`）
- **P0 + P1 全量工程升级（`e2ca8d6`）**：`--no-gpu` 与 Windows 分片容错重试、BGM 自动 RMS 高潮 Drop 分析（`--detect-beats --target-dur`）、6.5s 静态长镜头预警与全域违禁词扫描、无口播四平台发布文案包、Web 导演台 V9.5（`/api/analyze_bgm` + 新舞台控件）、`--snapshot --scene 3,5` 1.78s 单幕快拍。
- **今晚新增 4 套全新原创视觉引擎**：
  - `web/stage/agi_ladder.js`（`agi_stage` + `agi_poster`，破云高空高度计 + 昼夜平流层跃迁）
  - `web/stage/debate_ring.js`（`debate_stage` + `debate_poster`，霓虹漫画辩论擂台 + 闪电 VS 交锋）
  - `web/stage/midnight_chat.js`（`chat_stage` + `midnight_poster`，03:00 深夜微光聊天窗 + 新建对话记忆星尘消散）
  - `web/stage/sensory_prism.js`（`prism_stage` + `prism_poster`，日光白金棱镜折射 + 五感解锁画廊 + 实时扩散去噪动画）
- **测试状态**：**126/126 单元测试全绿**，**36/36 SVG 审计全绿**（最新引擎代码提交 `caeb0ed`）。

### 2. AI 娘日系立绘库（`assets/character_packs/jp_daily/`）
- **已过审入库（4 位主力 × 3 = 12 张）**：
  - `gpt`：`gpt_school_smile.png`, `gpt_casual_knit.png`, `gpt_casual_shock.png`
  - `claude`：`claude_school_think.png`, `claude_casual_coat.png`, `claude_casual_sweat.png`
  - `gemini`：`gemini_school_sailor.png`, `gemini_casual_hoodie.png`, `gemini_casual_wave.png`
  - `deepseek`：`deepseek_school_blazer.png`, `deepseek_casual_cardigan.png`, `deepseek_casual_sweat.png`
- **其余 11 位角色候选池（`assets/character_packs/jp_daily_candidates/`，22 张透明底 PNG 已出，用户已初审并指定 6 张返工）**：
  - **已初审过关（16 张，可直接转入 `jp_daily/`）**：`grok` (2), `kimi_casual`, `glm` (2), `seed` (2), `hunyuan` (2), `minimax_school`, `llama` (2), `mistral` (2), `wenxin` (2)。
  - **待大傻龙重绘（6 张，因 12-28 00:35 撞上 Codex 4:00 AM 限额暂停，刷新后 3 分钟即可补齐）**：
    1. `kimi_school.png`（参考 `zipzippipe/kimi_stand.png`，清爽日系学生装）
    2. `minimax_casual.png`（参考 `zipzippipe/minimax_stand.png` + `minimax_school.png`，日常常服）
    3. `qwen_school.png` & `qwen_casual.png`（参考 `zipzippipe/qwen_stand.png`，**严格按用户指定画风：日系轻小说封面插画 + 精细钢笔线稿 + 淡彩水粉质感 + 低饱和赛璐璐上色**）
    4. `mimo_school.png` & `mimo_casual.png`（严格按 `HABAI182/ai-girls-atlas` 官方 `@甶丶` 原图 `jp_daily_candidates/_refs/mimo/mimo-adult-01.png` 与 `mimo-turnaround-02.png` 重绘：银白双马尾、橙黑 `mi` 元素、小兔子与黑白不对称袜）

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

## 七、明日回公司电脑的建议起手动作

1. 先 `git pull origin main`（今晚新增的四套引擎 `agi_ladder / debate_ring / midnight_chat / sensory_prism`、P0/P1 升级与 126 项单测一步拉齐）；
2. 把家里未入库的 `assets/bgm/*.mp3`、`assets/character_packs/jp_daily_candidates/` 及 `output/` 按需带过去；
3. 让刷新完额度的大傻龙补绘 6 张返工立绘（`kimi_school`、`minimax_casual`、轻小说水粉钢笔版 `qwen`×2、按 `@甶丶` 官方原图重绘 `mimo`×2），通过后将全部过审角色正式并入 `assets/character_packs/jp_daily/`；
4. 安排 **近期 A / B / C + 新片 A1 / B1 / C1 / D1**（共 **7 支现货成片**！）的四平台发布排期，并按需启动第二梯队 **A2 / B2 / C2 / D2**！
