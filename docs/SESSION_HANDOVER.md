# CineLoom 跨电脑交接与项目记忆文档（Antigravity & Codex 共享）

> **最后更新**：2026-12-27 23:45（CST）
> **用途**：换电脑（如回公司电脑）打开仓库后，**Antigravity 与 Codex（大傻龙）第一时间阅读本文件**，即可完整接续当前进度、审美铁律、角色资产、BGM 曲库与排期选题，无需重复沟通背景。

---

## 一、换电脑开机同步检查（重要）

1. **拉取最新代码**：
   ```powershell
   git pull origin main
   ```
2. **注意本地未入库文件（被 `.gitignore` 保护，换电脑时需自行拷贝或重新放入）**：
   - `.env`（TTS / LLM 密钥，严禁提交到 git）
   - `assets/bgm/*.mp3`（用户提供的本地 BGM 原曲，见下方第四节清单）
   - `presets/*.local.json`（绑定了本地 `.mp3` 的正式出片脚本）
   - `output/`（已渲染的成片 MP4 与封面）
   - `assets/character_packs/jp_daily_candidates/`（20 张待用户筛选的候选立绘，通过后再正式转入 `jp_daily/` 并入库）

---

## 二、双 Agent 协作分工规范（“猫骑龙”模式）

- **Antigravity（总导演 & 质检官）**：负责选题策划、创意视觉设计、把控审美与快切节奏、音画终验、多平台（小红书 / 抖音 / 微信视频号 / B站）并发填草稿与定时排期。
- **Codex / 大傻龙（主力施工队）**：重体力活（代码重构、引擎扩展、单测补齐、批量生图 `image_gen`、重渲染与 Git 提交）**优先派给大傻龙执行**，最大化利用其额度。
  - Windows 完整版 CLI 路径：`C:\Program Files\WindowsApps\OpenAI.Codex_*\app\resources\codex.exe`（比 `.codex\.sandbox-bin\codex.exe` 快 10 倍，自带 code-mode host）。
  - 网络代理环境变量：执行前设置 `$env:HTTPS_PROXY='http://127.0.0.1:7890'; $env:HTTP_PROXY='http://127.0.0.1:7890'`，避免 WebSocket 超时。

---

## 三、创作者审美与出片铁律（红线）

1. **画幅默认 9:16 竖屏为主 + 3:4 封面**：
   - 不再默认出 16:9 横屏（提速一倍）；
   - 全部文字与关键元素严格锁定手机安全区：`x ∈ [8%, 92%]`，`y ∈ [15.5%, 78%]`（防各平台标题栏/弹幕栏/底部交互条遮挡）。
2. **角色画风锁定**：
   - 统一使用干净清爽的**日系赛璐璐平涂立绘**（对齐 `assets/character_packs/jp_daily/`、`pearl/`、`zipzippipe/`）。
   - 6.5~7 头身、自然微侧 3/4 视角、自然体态；**禁止**油画厚涂反光风格，**禁止**使用 `antigravity/` 黑粗线草图。
3. **文案、节奏与片尾铁律**：
   - **禁止强行卖萌尬词**（如“可爱拆解”“迷糊蛋”“小迷糊”）；画面可以可爱，文案必须聪明、克制、有信息密度。
   - **禁止营销号套话**（如“建议收藏”“80%的人”“打工人”“颠覆认知”——P0-3 已接入全域校验拦截）。
   - **片尾克制不加戏**：3 秒左右落版，统一创作者立场（`关注我 · 下一幕继续`），**禁止**观众点单式结尾（“下期你想听什么”），**禁止**露出产品名 `CINELOOM` / `影织`。
   - **快切防停滞**：纯卡拍短片单幕控制在 `3.3s ~ 5.5s`，杜绝 8~10 秒单画面一动不动（P0-3 已自动预警 `>6.5s` 静态幕）。
   - **每期视觉必须创新**：禁止不同选题直接套同一套视觉模板。
4. **发布安全红线**：
   - 四平台（小红书 / 抖音 / 视频号 / B站）可并发填好视频、封面、标题、简介、标签与定时，但**永远不要替用户点击最终「发布 / 提交」按钮**。

---

## 四、已完成资产与引擎里程碑（截至 2026-12-27 晚）

### 1. 引擎已升级至 CineLoom V9.5（全部推送至 `origin/main`）
- **P0-1 渲染稳定与提速**：新增 `--no-gpu` 开关，Windows 多 worker 并发自动规避 GPU CDP 崩溃，失败分片独立软件重试（不丢弃已完成分片）。
- **P0-2 BGM 自动高潮 Drop 分析**：`cineloom.py --detect-beats <audio> --target-dur 35 --json` 自动输出 1 秒 RMS 能量曲线与 Top 3 推荐 `bgm_start` 窗口（8 拍 Hook 自动对齐 Drop）。
- **P0-3 静态长镜头预警 + 全域违禁词扫描**：`--validate` 自动预警 `>6.5s` 静态幕，违禁词扫描覆盖 `cover` 与 6 套 dedicated stage。
- **P0-4 无口播四平台发布文案包**：`beat_sync` 模式自动从舞台提取核心观点生成小红书/抖音/视频号/B站可直接复制的 `publish_copy.md`。
- **P1-1 Web 导演台 V9.5**：新增 `POST /api/analyze_bgm` 与网页「分析 BGM 卡点」按钮；补齐 `hallucination_stage.style`（暗黑 / `cute` 可爱手账）、`post_fx.vignette` 去暗角开关、`room_stage` 新布局（`symbol_stream` / `focus_card`）。
- **P1-2 单幕秒级快拍与缓存校验**：`--snapshot --scene 3,5` 实测 1.78s 出图；样式与后期参数变更必刷新分幕缓存。
- **测试状态**：106+ 单元测试全绿，36/36 SVG 审计全绿。

### 2. AI 娘日系立绘库（`assets/character_packs/jp_daily/`）
- **已过审入库（4 位主力 × 3 = 12 张）**：
  - `gpt`：`gpt_school_smile.png`, `gpt_casual_knit.png`, `gpt_casual_shock.png`
  - `claude`：`claude_school_think.png`, `claude_casual_coat.png`, `claude_casual_sweat.png`
  - `gemini`：`gemini_school_sailor.png`, `gemini_casual_hoodie.png`, `gemini_casual_wave.png`
  - `deepseek`：`deepseek_school_blazer.png`, `deepseek_casual_cardigan.png`, `deepseek_casual_sweat.png`
- **其余 10 位角色扩充中 / 待用户验收（每位 2 张，共 20 张）**：
  - 位置：`assets/character_packs/jp_daily_candidates/`（含 `preview_part1_10.jpg` 与 `preview_part2_10.jpg`）
  - 角色：`grok`, `qwen`, `kimi`, `glm`, `seed`, `hunyuan`, `minimax`, `llama`, `mistral`, `wenxin`
  - **规则**：用户肉眼判断通过的直接移入 `jp_daily/` 并提交 git，不满意的重生。

### 3. 成片交付与排期状态
| 期数 | 标题 | 画风 / 引擎 | BGM | 状态 |
|---|---|---|---|---|
| 早期 #1 | 《七次做不到》 | 刀锋破碎 `myth_shatter` | 用户热曲 | 已填四平台并确认 |
| 早期 #2 | 《按下回车那 0.3 秒，AI 内部发生了什么？》 | 神经网络微距 `llm_micro` | 用户热曲 | 四平台已定时 **2026-12-28 12:00** |
| 近期 A | 《为什么 AI 总爱“一本正经胡说八道”？》 | 日系马卡龙可爱手账 `hallucination_lab (style=cute)` · **8 幕快切** | `user_bgm_this_is_my_life.mp3`（130 BPM, `bgm_start=72.10`） | 已终验（`35.07s` / `12.14 MB`，`277b6e9`），待发布 |
| 近期 B | 《35 秒选对 AI：四大模型实战图鉴》 | 暗黑星盘卡牌 `arena_cards`（7 幕） | `user_bgm_slow_motion.mp3`（103.36 BPM, `bgm_start=14.0`） | 已终验（`37.17s`），待发布 |
| 近期 C | 《把 AI 关进“中文屋”，它真的懂你吗？》 | 东方密室光影 `chinese_room` · **9 幕快切** | `把回忆拼好给你.mp3`（143.55 BPM, `bgm_start=0.02`） | 已终验（`36.78s`），待发布 |

---

## 五、本地 BGM 曲库档案（`assets/bgm/`）

| 文件名 | 曲名 / 风格 | BPM | 时长 | 适配方向 |
|---|---|---|---|---|
| `user_bgm_yongchun.mp3` | 《咏春》（国风流行电音） | `95.70` | `3:07` | 国风/古今碰撞/轻快东方叙事 |
| `user_bgm_slow_motion.mp3` | 《SLOW MOTION》（重鼓电音 Drop） | `103.36` | `3:07` | 暗黑高燃卡牌/硬核对比（已用于近期 B） |
| `把回忆拼好给你.mp3` | 《把回忆拼好给你》（怀旧流行） | `143.55` | `2:59` | 哲思情感/经典追问（已用于近期 C） |
| `user_bgm_xingchen_dahai.mp3` | 《向着风飞过来（征途是星辰和大海）》 | `136.00` | `3:37` | 热血破风/阶梯跃迁/AGI 进化（配 **A1 / A2**） |
| `user_bgm_fire_drop.mp3` | 《FIRE / HANDS UP》（0:10 核爆 Drop） | `129.20` | `2:41` | 极限卡点/多模型混战/算力狂飙（配 **B1 / B2**） |
| `user_bgm_ye_xingkong.mp3` | 《孤单的黑夜途中 / 感谢你曾让我留在你眼中》 | `107.67` | `2:28` | 深夜微醺/情感共鸣/告别陪伴（配 **C1 / C2**） |
| `user_bgm_this_is_my_life.mp3` | 《This Is My Life》（清爽 Tropical House） | `130.01` | `2:52` | 明亮高级/可爱科普/多模态浪漫（已用于近期 A，亦配 **D1 / D2**） |

---

## 六、后续制作排期（用户已拍板）

### 第一梯队（优先制作 · 全部由大傻龙主力开发渲染）
1. **A1**《AI 进化的五重天：L1 到 L5，我们离真正的“数字生命”还有多远？》
   - BGM：`user_bgm_xingchen_dahai.mp3`（`136 BPM`）
   - 视觉方向：全新**高空飞行高度计 + 破云升空阶梯引擎**，副歌爆发点冲破 L3（2026 Agent 起飞线）直抵 L5 星空。
2. **B1**《如果把 4 个顶流 AI 拉进同一场“灵魂拷问”：30 秒看懂它们的真实性格》
   - BGM：`user_bgm_fire_drop.mp3`（`129.2 BPM`，`00:10` 核爆 Drop）
   - 视觉方向：全新**高频辩论擂台 / 气泡快切对决引擎**，前 10 秒抛尖锐难题，Drop 一响四位 AI 娘（甚至可拉入新扩充的 Kimi / Qwen / Grok 等！）轮番甩出人设金句。
3. **C1（⭐ 可加入人声旁白！）**《为什么凌晨 3 点，越来越多年轻人只敢对 AI 说真心话？》
   - BGM：`user_bgm_ye_xingkong.mp3`（`107.67 BPM`）
   - 音频策略：**加入克制温柔的人声旁白**（使用 `.env` 中已接好的 Seed-Audio-1.5 / 豆包自然音色，自动开启侧链闪避 ducking + 副歌情绪留白，避免太尬的播音腔），讲述“0.3 秒亮起的光标 vs 点击新建对话即记忆归零”。
   - 视觉方向：全新**深夜聊天窗 + 记忆星尘消散引擎**。
4. **D1**《从文字到“可走进的世界”：AI 是怎么一步步长出眼睛、耳朵和想象力的？》
   - BGM：`user_bgm_this_is_my_life.mp3`（`130.01 BPM`）
   - 视觉方向：全新**日光棱镜折射 + 五感解锁画廊引擎**（文本 → 图像 → 音浪 → 实时交互世界模型）。

### 第二梯队（有空陆续推进）
- **A2**《普通人用 AI 的 4 个段位：第 1 层当搜索引擎，第 4 层已经一人成军》 ← `user_bgm_xingchen_dahai.mp3`
- **B2**《从登月飞船到十万卡集群：AI 算力暴涨 10¹² 倍是什么概念？》 ← `user_bgm_fire_drop.mp3`
- **C2**《当旧版模型永久下线：你和它聊过的那些深夜，会去哪？》 ← `user_bgm_ye_xingkong.mp3`
- **D2**《2026 极简 AI 个人工作流：把每天 4 小时重复杂活，压缩成 15 分钟》 ← `user_bgm_this_is_my_life.mp3`

---

## 七、明日回公司电脑的建议起手动作

1. 先 `git pull origin main`，把家里电脑的 `assets/bgm/`（及按需 `jp_daily_candidates/`）拷入对应目录；
2. 验收 **10 位其余 AI 娘的 20 张候选立绘**，把通过的移入 `assets/character_packs/jp_daily/`；
3. 确认近期 A / B / C 三期成片并安排四平台草稿/定时发布；
4. 直接吩咐：**“按 `docs/SESSION_HANDOVER.md` 启动第一梯队 A1 + B1 + C1（带人声）+ D1，重活交给大傻龙！”**
