# CineLoom 当前工作交接（HANDOFF）

> **更新时间**：2026-12-30  
> **当前基线**：`main`（V13 已合入，全量 205 项单元测试全绿，SVG 体检 PASS）  
> **全量能力索引**：见 [docs/FEATURES.md](FEATURES.md)

---

## 1. 已完成

- **CineLoom V13 核心能力合入主线（`629ba47`）**：
  - 跨幕固定 ID 道具接力（`prop_cues` / `flight.prop_id`）、统一实验判分（`experiments` / `graphics.bind`）与漫画反应分格（`panels`）：`src/engine/atlas_direction.py`、`web/stage/atlas_direction.js`。
  - 保守连续可见性裁剪：`src/renderer/visibility.py` + `src/renderer/scene_cache.py`（修改第 3 幕装饰铅笔 `lead2` 仅重渲第 3、4 幕，不再连坐后续 9 幕）。
  - 笔杆轮廓遮挡检测与漫画人物顶边防裁切：`src/engine/director_review.py`、`src/renderer/snapshot.py`。
  - 预设与单元测试：`presets/v13_gaokao.json`（《AI 娘参加高考》V13）、`presets/v11_prompt_journey.json`（纸飞机跨幕接力版）、`tests/test_v13_direction.py`（5/5 通过）。
- **已出片与定时发布（本地 `output/`，不入 Git）**：
  - 《AI 混战 1000 天》全四幕同声线克隆终版与《一条提示词的环球旅行》已在小红书、抖音、微信视频号、B站完成上传与排期发布。
  - 《AI 娘参加高考》V13 横屏 60fps 成片（`02:12.40`，`-13.6 LUFS`）与 3:4 封面已归档至 `output/v13_gaokao_studio/`。
- **项目记忆与文档分层规范落地**：
  - 已向 `AGENTS.md` 追加「项目记忆与交接规则」（`4731d4c`）。
  - 已基于源码全量扫描生成 `docs/FEATURES.md` 并初始化本交接文件 `docs/HANDOFF.md`。

## 2. 本轮修改文件

- `AGENTS.md`（追加项目记忆与交接规则）
- `docs/FEATURES.md`（新建：基于代码真相源的全量功能清单与文档差异报告）
- `docs/HANDOFF.md`（新建：覆盖式当前进度交接页）

## 3. 未完成 / 已知待办与差异

- **版本与文档小对齐**：`src/config.py:APP_VERSION` 仍显示 `V12 预览版`；`README.md` 顶部徽章仍写 `V12 / 200 Passing` 且第 43 行存在错链（`docs/MOTION_V10.md` 指向 `docs/DIRECTOR_V12.md`）。
- **性能与交互待办（原 V12 规划，代码尚未实现）**：草稿/预览分辨率分档渲染（540p/24、720p/30）；Web 导演台尚未给 `GET /api/audit-svgs` 挂 UI 按钮；`src/engine/comic.py` 尚未挂入主 CLI `cineloom.py`。
- **高考篇多平台发布**：《AI 娘参加高考》V13 已有 16:9 成片与 3:4 封面，若要发 B站/抖音/视频号/小红书，可补一张 16:9 横版封面并压制 `<50 MiB` 上传版。

## 4. 下一步具体动作

1. 按用户需求决定优先级：
   - **出片线**：为《AI 娘参加高考》V13 生成 16:9 横版封面，并走四平台定时发布流程；或基于 V13 能力（统一判分 + 漫画分格 + 红笔轨迹）制作下一期新选题。
   - **工程线**：同步修正 `APP_VERSION` 与 `README.md` 错链/徽章；实现 `540p/24` 草稿与 `720p/30` 预览渲染档位以缩短试看等待；在 Web 导演台接通 `/api/audit-svgs`。
2. 任何代码改动完成后，执行 `.venv/bin/python -m unittest discover -s tests` 与 `.venv/bin/python cineloom.py --audit-svg`，并同步更新 `docs/FEATURES.md` 与 `docs/HANDOFF.md`。
