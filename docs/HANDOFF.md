# CineLoom 当前工作交接 · 风格铁律已锁定（主线回归 V11 3D 空间图谱科普风）

2026-12-30 · `main` · **V14.0.0** · [全量功能清单](FEATURES.md) · [V11 主风格规范](../.agents/skills/v11-spatial-atlas-doc/SKILL.md)

> **🎯 默认主风格铁律（用户已拍板，最高优先级）**
>
> - **唯一正片主风格**：以已发布的 **《AI 混战 1000 天》**（`presets/v11_ai_1000days_epic.json`）和 **《一条提示词的环球旅行》**（`presets/v11_prompt_journey.json`）为基准——**亮白 Apple/瑞士摄影棚网格桌面 + 真 3D 针孔透视空间图谱漫游/拆解/抬卡读卡 + 极简描边字幕 + 16:9 60fps**。
> - **AI 娘角色定位**：空间桌面上的**纯净静态高清 2.5D 立牌**（优先使用 `claude_school_think.png`、`kimi_casual.png` 等定稿立绘），**严禁再做 2D 切块皮影旋转、贴皮矢量假嘴、纵向橡皮拉伸或身体摇晃微动**。
> - **V14 漫画分格模式处理原则**：`atlas_stage.take`（2D 平面漫画大头对话风）不符合用户预期，仅作为可选副模式保留代码与测试，**禁止用于默认正片，不启动 V14 P3/P4 二次元漫画表演扩展**。

## 1. 本轮已完成

- **锁定默认视频风格铁律**：已在根目录 `AGENTS.md` 顶部、`docs/HANDOFF.md` 与 `docs/FEATURES.md` 明确写入上述主风格基准与禁止项，避免后续任何 AI 助手（Codex / Antigravity 等）再跑偏到 2D 漫画大头贴脸或皮影切块方向。
- **彻底关闭角色立绘切块、假嘴与身体动作**：
  - `web/stage/portrait_motion.js`：`CinePortrait.draw()` 改为直接绘制完整高清原画 PNG（零切块、零假嘴、零呼吸变形与头/发/手旋转），`state()` 姿态通道全归零（保留 `profiles` 构图锚点兼容）。
  - `web/stage/takes.js`：`CineTakes.pose()` 保留 24 动作元数据接口，全部角色姿态通道（`open`/`lift`/`head`/`hand`/`other`/`hair`/`fringe`/`pendant`/`hem`/`dx`/`lean`）归零，去掉分格内持续左右飘移。
- **回归测试与体检**：`tests/test_v14_takes.py` 更新为静态全零断言；全仓库 **222/222 单元测试通过** + **32/32 SVG 体检 PASS**；并已重渲静态版 20 秒样片至本地 `output/gaokao14/` 抽帧核验。

## 2. 本轮修改文件

- 修改：`AGENTS.md`、`web/stage/portrait_motion.js`、`web/stage/takes.js`、`tests/test_v14_takes.py`、`docs/FEATURES.md`、`docs/HANDOFF.md`
- 未改动：`presets/v14_gaokao_open.json`、`presets/v13_gaokao.json`、`episodes/gaokao/*.flac`

## 3. 未完成 / 阻塞点

- 无阻塞；当前仓库主线、测试与文档均已收敛同步。

## 4. 下一步具体动作（等用户指定选题或优化点后执行）

1. 所有新正片制作一律遵循 `.agents/skills/v11-spatial-atlas-doc/SKILL.md`（V11 3D 空间图谱科普纪录片风 + 静态 2.5D 立牌 + 首幕 `reference_audio` 全程音色克隆）。
2. 若做引擎能力升级，优先增强 **3D 空间图谱（`spatial_atlas.js` / `atlas_direction.js`）** 的 3D 道具表现力、摄影棚镜头质感与自动化排版，不再向 2D 漫画表演或立绘切块动效投入开发。
