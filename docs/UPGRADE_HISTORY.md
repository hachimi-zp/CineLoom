# CineLoom 升级记录与功能去向

> **整合后状态**　下文记录合并前的历史。main 已纳入 777c7ae，新增纸面 MG、无口播字幕和飞行中段审片。当前用法见 [V12 指南](DIRECTOR_V12.md)。

审阅范围为远端 main（635c452）和 feat/v12-director（777c7ae）、五个标签、所见本地分支和暂存。按 Git 可达历史去重，共 72 条记录。其中主线 68 条含两次合并，V12 独有 1 条，另有一份本地备份与一组暂存的两个对象。它们不等于 72 次功能升级。未切分支、未合并。表内日期按提交作者日期，顺序按父子关系。

## MG 动画从哪里来

- **画什么**　[信息图引擎](../web/stage/infographic_engine.js)文件头写 V6.5，首次入库在 v7.0.0（bbcb12c）。[过河预设](../presets/thought_experiment_bridge.json)第 2 幕是百人分组，第 3 幕画路线，第 4 幕做数量对比，第 5 幕展开卷轴并圈词，第 6 幕数字滚动。用 `overlays` 中的 `callout`、`scroll_card`、`big_stat`，以及 `stroke_paths`、`crowd_sim`、`compare`。
- **怎样强调**　[电影效果](../web/stage/cinema_fx.js)提供公式逐字显现、斜切分屏、放射光、体积光。[故事组件](../web/stage/story_primitives.js)有生长树、羽毛笔、波形和肖像队列。查看[黎曼片头预设](../presets/ai_girls_riemann_op.json)。
- **怎么动、何时切**　V8 有音乐卡拍与分层木偶。V10 的 P0、P1、P2 分别处理曲线与快门切镜、共享白板与声音、校验与调试。V11 把读卡、拆解和口播放进同一空间。人物分层是另一套能力，日常图的分层数量并不限制 MG 动画。
- **哪里不能直接套**　[混合舞台分派](../web/stage/hybrid_engine.js#L1230)遇到 `atlas_stage` 会提前返回。普通混合场景中已有红圈、划线、划掉等效果。要贴着 V11 透视试卷移动，需把标记绘入卡面或接入同一套坐标投影。可以先切到正面特写，用现成 MG 做批改。

## 哪些改动只在 V12

[分支说明](https://github.com/hachimi-zp/CineLoom/blob/777c7ae/docs/DIRECTOR_V12.md)与[交接记录](https://github.com/hachimi-zp/CineLoom/blob/777c7ae/docs/GEMINI_HANDOFF_V12.md)对应同一提交。导演台有静态换图、素材引用统计、按幕重渲入口、审片跳转及来源格式检查。新增五种机位运动、按词到达、七种实验室道具，合计六套主题。交接稿写明该轮偏好静态立绘，避开 Claude 风衣、GPT 校服和混元校服。注意区别功能保留与当期选角。

实测在单独导出的分支副本进行。V12 专项测试 10 项通过，桌面实验室七幕均能快照。两项待办可复现。

1. 实验室画面有七条说明，预览时间线返回零条字幕。正式导出的无口播分支也会传空列表。没有把画面文字当作已生成的 SRT。
2. 《提示词之旅》自动审片给出 41 个时点，9 段飞行内部一个都没有。本次另抽 31 帧，覆盖每段中点、结束前 0.08 秒和结束后 0.10 秒，外加四个指定时间。00:22.14 的双机已消失，但 00:22.56 到 00:22.74 的飞机从地球右侧换到左下。机房段仍会淡出。这里核验的是静帧与代码，未重渲整片。

交接文件中的分档预览、进一步的节奏改造与三维拖拽属于待办。未见独立 V13 代码分支。

## 主线完整记录


### V4.5 至 V6.0.1 · 基础渲染

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 01 | 2026-12-21 | [`2b41e9d`](https://github.com/hachimi-zp/CineLoom/commit/2b41e9d2c6828e96af6093d3846671f9f3d19cf8) | V4.5 混合舞台、配音强制对齐和网页导演台，建立剧本到视频的基本流程 |
| 02 | 2026-12-21 | [`dbfabb4`](https://github.com/hachimi-zp/CineLoom/commit/dbfabb4110a0a6b0d3a0da5ffe4f20d699d28a59) | V5.0 加入视差相机、关键词触发、竖屏、并行渲染与脚本生成 |
| 03 | 2026-12-21 | [`92395ae`](https://github.com/hachimi-zp/CineLoom/commit/92395aed5d3ea25eb0b24e3edb0bc24ae8f6cc48) | V5.1 加入导演技能、静态校验和快速快照 |
| 04 | 2026-12-22 | [`be943d0`](https://github.com/hachimi-zp/CineLoom/commit/be943d0407da751e035d597e7bc088ea2eb2d84b) | v6.0.0 引入路径运动、景深与颗粒、32 个 SVG、骨骼、缓存、批量队列和发布包 |
| 05 | 2026-12-22 | [`98523c7`](https://github.com/hachimi-zp/CineLoom/commit/98523c7fd4bc751d9aed065e59bc093ceb37454f) | v6.0.1 优化软件景深与颗粒的开销，音频统一为 48 kHz 立体声 AAC |

### V7 至 V8 · 信息图、角色与节拍

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 06 | 2026-12-24 | [`bbcb12c`](https://github.com/hachimi-zp/CineLoom/commit/bbcb12c12bc2ef7a1369ea26dd2eed4e1f588e9b) | v7.0.0 纳入代码标为 V6.5 的 MG 信息图、矢量角色和 OP 动画组件。数字、圈划、路径和对比图从这里查 |
| 07 | 2026-12-24 | [`dbe4c05`](https://github.com/hachimi-zp/CineLoom/commit/dbe4c05b66bfd56920292b357b49a38d288964d4) | v7.1.0 增加高清立绘分层工具、三视图切分与头身比例调节 |
| 08 | 2026-12-25 | [`ed94ec7`](https://github.com/hachimi-zp/CineLoom/commit/ed94ec7c2d17e1f67499d3fe7af31650f00ed6b4) | v8.0.0 增加音乐节拍编排、丝网版画组件、历史素材和仓库协作说明 |
| 09 | 2026-12-25 | [`3504a0e`](https://github.com/hachimi-zp/CineLoom/commit/3504a0e6752028d9584b56838dd049f36d03b934) | 分层插画木偶动作、版画版式与封面进入制作流程，预览与导出共用节拍 |
| 10 | 2026-12-25 | [`e358723`](https://github.com/hachimi-zp/CineLoom/commit/e358723f3256f6237da54d38008565749f0f669a) | 发布 11 张带署名角色图，调整分屏构图 |
| 11 | 2026-12-25 | [`3ba6385`](https://github.com/hachimi-zp/CineLoom/commit/3ba63853967d8b59a07f50475a152a95f9aaa622) | 增补 Claude、GPT 素材及《最后一颗明珠》分镜和六套动作绑定。与日常立绘配置分开统计 |

### 导演台、专用舞台与 V9.5

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 12 | 2026-12-26 | [`be737be`](https://github.com/hachimi-zp/CineLoom/commit/be737be080389f0d291a6abb0f7af3a0e94ae7d6) | 导演台首页改用分镜插画，用户主动选择预设 |
| 13 | 2026-12-26 | [`169e3e7`](https://github.com/hachimi-zp/CineLoom/commit/169e3e72e5d097ce3099ff91b68c3419fc3e5045) | 补充 DeepSeek、Gemini 姿势和四角色选择器 |
| 14 | 2026-12-26 | [`1426559`](https://github.com/hachimi-zp/CineLoom/commit/14265595d6df9f23c077c435dba44619a0b82ee2) | 加入十张 Claude、Gemini 旧姿势和白底处理。旧图后由 4fb2095 清理 |
| 15 | 2026-12-26 | [`06f445f`](https://github.com/hachimi-zp/CineLoom/commit/06f445f21965b6e849ee021b5535d866cf0d7422) | 增加署名的文心一言坐姿立绘 |
| 16 | 2026-12-26 | [`cc857e4`](https://github.com/hachimi-zp/CineLoom/commit/cc857e4b6e90d1eec49775c8bcecf16107937f73) | 增加赛博电影舞台、封面和单元测试 |
| 17 | 2026-12-27 | [`32ad353`](https://github.com/hachimi-zp/CineLoom/commit/32ad353ad31269186b374f793091e0afa7b4b1a0) | 补全旧版 Gemini 反应图。后由 4fb2095 清理 |
| 18 | 2026-12-27 | [`f9c7d1c`](https://github.com/hachimi-zp/CineLoom/commit/f9c7d1c5c8e24522767e83832ee9108a76d6da65) | 将赛博舞台参数、封面和校验接入导演台 |
| 19 | 2026-12-27 | [`5b1b70f`](https://github.com/hachimi-zp/CineLoom/commit/5b1b70f8d91412b825827eb0516baa5f156f8ad0) | 新增推理显微镜舞台和对应海报 |
| 20 | 2026-12-27 | [`f7026f0`](https://github.com/hachimi-zp/CineLoom/commit/f7026f0327d172138cb5f0ae517e2869e7af9837) | 新增红色裁决与谣言击碎舞台、海报和导演台支持 |
| 21 | 2026-12-27 | [`296996a`](https://github.com/hachimi-zp/CineLoom/commit/296996a0bf57ffd1b25b7790a1b0ef4d4a56eb90) | 引入常驻浏览器池、ANGLE Canvas2D 和硬件 H.264 探测，调整导演台默认画幅 |
| 22 | 2026-12-27 | [`1f341fd`](https://github.com/hachimi-zp/CineLoom/commit/1f341fdfa746488fdc2e10e01d95b7298db73a97) | 调整 AMD AMF 的 CQP 画质参数 |
| 23 | 2026-12-27 | [`4a80697`](https://github.com/hachimi-zp/CineLoom/commit/4a80697b2190cdaa5848a8581da73384d87034fd) | 修正显微镜、裁决舞台的竖屏安全区和半身构图 |
| 24 | 2026-12-27 | [`12b0f72`](https://github.com/hachimi-zp/CineLoom/commit/12b0f72fa16215dde77ce7f128120083b9bc6dce) | 推理显微镜结尾加入三人三角站位 |
| 25 | 2026-12-27 | [`05f8c0b`](https://github.com/hachimi-zp/CineLoom/commit/05f8c0b45b358710ee74a729e090b0d4d62ac603) | 移除裁决片头遮挡首帧的开门覆盖层 |
| 26 | 2026-12-27 | [`29c86ca`](https://github.com/hachimi-zp/CineLoom/commit/29c86cad3d78f7ca74bb1912fff72f75024cc26a) | 推理显微镜允许隐藏计时器，适配短开场 |
| 27 | 2026-12-27 | [`2d0401a`](https://github.com/hachimi-zp/CineLoom/commit/2d0401ade7a169447754ddd7c962b1cd14043d5a) | 增加幻觉实验室、测谎仪风格和封面 |
| 28 | 2026-12-27 | [`b6bff23`](https://github.com/hachimi-zp/CineLoom/commit/b6bff23700757b53de46221bbc2478142bf3a8c4) | 增加竞技场能力卡、雷达图与海报 |
| 29 | 2026-12-27 | [`59fe289`](https://github.com/hachimi-zp/CineLoom/commit/59fe28982c9af363ba1429d26b22f07cb076c727) | 增加中文房间思想实验舞台、封面及预设 |
| 30 | 2026-12-27 | [`4e87148`](https://github.com/hachimi-zp/CineLoom/commit/4e871487ab6ae4facbba22d70a6d0c0e4cfe6731) | V9 导演台加入姿势库和专用舞台检查器，整理提示 |
| 31 | 2026-12-27 | [`6e09719`](https://github.com/hachimi-zp/CineLoom/commit/6e09719c515e66f0b737ba934b2209bd050ff1c9) | 补充中文房间室内图和黄铜投递口场景 |
| 32 | 2026-12-27 | [`7643f12`](https://github.com/hachimi-zp/CineLoom/commit/7643f120805e1cd9b1ea631ed32c72049820e6e7) | 日常立绘接入导演台接口和选择器 |
| 33 | 2026-12-27 | [`c6d5337`](https://github.com/hachimi-zp/CineLoom/commit/c6d533761f3360608b555265f624bfcddbde2104) | 发布首批 12 张日系日常立绘与三类选题预设 |
| 34 | 2026-12-27 | [`58f6b01`](https://github.com/hachimi-zp/CineLoom/commit/58f6b0135b1fe535bd1747354487753e61177b48) | 幻觉实验室增加手账风格，提供暗角开关 |
| 35 | 2026-12-27 | [`7a3ae63`](https://github.com/hachimi-zp/CineLoom/commit/7a3ae63c4094c828d3b1d9a0d1c60d3278062c4f) | 中文房间增加符号流和聚焦卡，调整幻觉实验室文案 |
| 36 | 2026-12-27 | [`e2ca8d6`](https://github.com/hachimi-zp/CineLoom/commit/e2ca8d6d2fb3b4aad3a17fca020b86eb17497025) | V9.5 改善 Windows 渲染稳定性，完善节拍编辑与发布流程 |
| 37 | 2026-12-27 | [`277b6e9`](https://github.com/hachimi-zp/CineLoom/commit/277b6e90953a01f58b2017a6b948959203354e83) | 幻觉实验室改成八幕节奏，增加证据卡和对照卡 |

### 交接、四期样片与 V10 规划

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 38 | 2026-12-28 | [`ccbf2c4`](https://github.com/hachimi-zp/CineLoom/commit/ccbf2c4b16872593e099c5e700d54f5499919dd3) | 写入跨电脑的项目交接说明 |
| 39 | 2026-12-28 | [`d58e3cf`](https://github.com/hachimi-zp/CineLoom/commit/d58e3cf26674dc9f34956478fffb9d2495fd2b14) | 增加 AGI 升空和 AI 辩论两套竖屏舞台、封面与边界测试 |
| 40 | 2026-12-28 | [`caeb0ed`](https://github.com/hachimi-zp/CineLoom/commit/caeb0edc7f5695a52473478c6c71ea6f20e02d08) | 增加深夜聊天和感官棱镜两套竖屏舞台、封面与边界测试 |
| 41 | 2026-12-28 | [`4f4d630`](https://github.com/hachimi-zp/CineLoom/commit/4f4d630a1460d741ec8b2080bac91ef7c9fc15eb) | 交接文档记录四期成片与六张待重绘素材 |
| 42 | 2026-12-28 | [`a810738`](https://github.com/hachimi-zp/CineLoom/commit/a810738c10f4b7e42197d11949241f51951bbeb8) | 补充六张已验收的 MiMo 风格日常立绘并更新清单 |
| 43 | 2026-12-28 | [`6133f67`](https://github.com/hachimi-zp/CineLoom/commit/6133f67c28db0c423d28b4f7e8da1ae320b34291) | 把同步检查清单与已验收立绘放到交接文档开头 |
| 44 | 2026-12-28 | [`5ad7ae9`](https://github.com/hachimi-zp/CineLoom/commit/5ad7ae935750d530b14ca252585c49ad48aef7d1) | 写入 V10 动效路线图，属于规划记录 |

### V10 三轮升级与舞台合并

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 45 | 2026-12-28 | [`db91886`](https://github.com/hachimi-zp/CineLoom/commit/db91886cae3760acc5507c021fd4a31b64c70412) | V10 P0 双数字贝塞尔、快门自适应采样、峰值切镜及 60 fps 管线 |
| 46 | 2026-12-28 | [`9b2c638`](https://github.com/hachimi-zp/CineLoom/commit/9b2c63843963c3d0eb16af58739cb4d6468a2438) | V10 P1 共享透视白板、立牌、峰值对齐的微音效 |
| 47 | 2026-12-28 | [`b72446e`](https://github.com/hachimi-zp/CineLoom/commit/b72446e91463e685b273ad73a7f4a4b73c8f63f2) | V10 P2 动效校验、调试 HUD、导演台参数与测试 |
| 48 | 2026-12-28 | [`de57f65`](https://github.com/hachimi-zp/CineLoom/commit/de57f65853313e59737b7d767f68949d123509fb) | 补齐后 16 张日常立绘，合计 15 位、34 张 |
| 49 | 2026-12-28 | [`61c0257`](https://github.com/hachimi-zp/CineLoom/commit/61c0257aaa0fecbd47a0c1f4fc272d88e715bed2) | 重写 V10 README，文内版本和测试计数对应当时状态 |
| 50 | 2026-12-28 | [`4fb2095`](https://github.com/hachimi-zp/CineLoom/commit/4fb2095153cd521141ce237437d0ffd3d107f8b9) | 清理旧 Antigravity 图、旧 SVG 角色和 v4_cli。历史姿势数不能直接计入当前库存 |
| 51 | 2026-12-28 | [`ef31625`](https://github.com/hachimi-zp/CineLoom/commit/ef316258235019ed7b21cfa4cf938c792891e25c) | 整理无脸立绘至 faceless，迁移引用和署名 |
| 52 | 2026-12-28 | [`f1ebaa7`](https://github.com/hachimi-zp/CineLoom/commit/f1ebaa72178ffef1ee3fd808bc2f606ce30853c4) | 保留对话、四格、干声口型及 GLB 空间舞台、离线运行库和茶会图集 |
| 53 | 2026-12-29 | [`90c56a2`](https://github.com/hachimi-zp/CineLoom/commit/90c56a26d4e9fe536063735a6dd3041e92a25b31) | 合并对话、漫画、GLB 舞台与 V10 动效音频管线 |
| 54 | 2026-12-29 | [`c2baa94`](https://github.com/hachimi-zp/CineLoom/commit/c2baa949627e40d522341b5fd3457edcda0e6acd) | 加入 ai-motion-craft 创作技能、示例与反例 |
| 55 | 2026-12-29 | [`5b1d32b`](https://github.com/hachimi-zp/CineLoom/commit/5b1d32b647ed1024cc02137251eefb4b33cba969) | 合并远端主线，按合并提交计数 |

### 采样温度与 V11 图谱

| 序号 | 日期 | 提交 | 变更及当前去向 |
|---:|---|---|---|
| 56 | 2026-12-29 | [`f45d25a`](https://github.com/hachimi-zp/CineLoom/commit/f45d25a9cfb449d406b92b316cd61967a87440c8) | 用扭蛋机和分支叙事解释采样温度，支持跳时预览 |
| 57 | 2026-12-29 | [`6cec5bd`](https://github.com/hachimi-zp/CineLoom/commit/6cec5bdf782d4dad2a0a89c0e3a0a83b1a9646f1) | 温度 V2 优化共享机位衔接、景深与运动测试。文件树与本地备份 400cc04 相同 |
| 58 | 2026-12-29 | [`8fc87eb`](https://github.com/hachimi-zp/CineLoom/commit/8fc87ebaab0959870e2599af64ba52b67824566a) | V11 空间图谱、体素、显卡、对阵树、长片支持和温度 V3 等预设 |
| 59 | 2026-12-29 | [`db3a363`](https://github.com/hachimi-zp/CineLoom/commit/db3a36356f9fa27a7678d79ed2300763e9254054) | 增加 15 位角色的《AI 混战 1000 天》、定时字幕及立牌构图修正 |
| 60 | 2026-12-29 | [`3a0117a`](https://github.com/hachimi-zp/CineLoom/commit/3a0117a88de6c9477da889ec06c7f4bca263864c) | 深色终端片头、千问对白同步以及 Claude 与 Kimi 素材调整 |
| 61 | 2026-12-29 | [`c678b46`](https://github.com/hachimi-zp/CineLoom/commit/c678b4623c30b3c941a7888cc6948f4dbf915e94) | 增加明亮三拍片头，校正千问第二段语音时间 |
| 62 | 2026-12-29 | [`16dd436`](https://github.com/hachimi-zp/CineLoom/commit/16dd43611b9b062430613416d55f77125b03463f) | 将读卡、硬件拆解与角色动作对齐旁白，增加显存预算样片 |
| 63 | 2026-12-29 | [`aeb957e`](https://github.com/hachimi-zp/CineLoom/commit/aeb957e7efa99ef25efbe3f3faa624b8a08ea485) | 加入 V11 长片创作技能、视觉基准和反例 |
| 64 | 2026-12-29 | [`95435cf`](https://github.com/hachimi-zp/CineLoom/commit/95435cfc480ef44924ea9871540202f46024056a) | 增加按目标绕行、前景视差、摄影棚纸面与金属材质 |
| 65 | 2026-12-29 | [`1b9ae93`](https://github.com/hachimi-zp/CineLoom/commit/1b9ae93c262179c0a135fb303bdd058de6635379) | 将新材质、读卡、拆解、绕行应用到千日混战样片，更新参考图 |
| 66 | 2026-12-29 | [`f7fd38a`](https://github.com/hachimi-zp/CineLoom/commit/f7fd38a24386fe406a3eebc1344ec41602689ebb) | 依据口播秒数校准千日混战的机位、入场、淘汰和读卡拆解 |
| 67 | 2026-12-29 | [`1cc0681`](https://github.com/hachimi-zp/CineLoom/commit/1cc068117edb20f30a637ecfdf6bf1f80cdb754f) | 加入《一条提示词的环球旅行》九种道具、分镜和测试 |
| 68 | 2026-12-29 | [`635c452`](https://github.com/hachimi-zp/CineLoom/commit/635c452bd5f43f2fcb1b98e5b00fb3e2e45a1df2) | 更新千日混战的配音一致性制作约定及分镜时码。改动位于技能文档与预设 |

## 主线外的四条记录

- [`777c7ae`](https://github.com/hachimi-zp/CineLoom/commit/777c7ae4a217064da56f604a016a5457c5bc9d8f)　未并入的 V12 导演台、运镜、桌面实验室、审片工具与交接文档。
- `400cc04`　温度 V2 备份，和 6cec5bd 的 Git 文件树一致，没有额外功能。
- `004c9d5`　V10 P2 本地暂存，说明已由 b72446e 取代。
- `499a308`　上一条暂存的索引快照，不计为功能或版本。

## 复核方法

在已获取全部分支的仓库中，用 `git log --all --topo-order --reverse --name-status` 对照每次提交的改动文件，用 `git rev-list --left-right --count origin/main...origin/feat/v12-director` 检查分支差异。本地备份和暂存不会跟着克隆迁移。以上是历史截面，后续提交会改变统计。
