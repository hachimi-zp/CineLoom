# CineLoom 当前工作交接

2026-12-30 · main · V13.0.0 · [功能清单](FEATURES.md) · [导出示例](../README.md#2-先看草稿再导出成片)

## 已完成

- 主线保留 V13 的跨幕道具、统一判分、漫画分格、遮挡审片与缓存裁剪。高考篇的[工程和两条无损音轨](../episodes/gaokao/README.md)可直接复现。成片在本地输出目录。
- 版本已统一。用 `python cineloom.py --version` 或导演台 `/api/meta` 查看。README 的 V10 动效规范链接已复核。
- 视频单片和批量均可指定 `--profile draft`（540p/24）、`preview`（720p/30）或默认 `master`（1080p，沿用选择的帧率）。Web 导演台从导出面板选择。预览和草稿目录分别带后缀，按实际尺寸、帧率隔离缓存。实时编辑、审片快拍和封面尺寸保持原样。
- 剪影库已提供只读「全库 SVG 体检」。主 CLI 已接通[四格漫画](comic.md)，保留独立模块入口。

## 修改范围

- 版本与命令行涉及 `src/config.py`、`pyproject.toml`、`cineloom.py`、`启动工作台.bat` 和 `src/engine/comic.py`。
- 导演台与导出涉及 `app.py`、`web/index.html`、`src/engine/{pipeline,batch}.py`、`src/renderer/{video,scene_cache}.py`。
- 回归用例在 `tests/test_export_profiles.py`。已同步 README、功能清单、漫画指南和旧交接页入口。

## 验收与限制

- 210 项 unittest 通过，32 个 SVG 通过，其中 14 个含分层骨骼。用 `stories/tea.json` 导出剧本和整页 PNG。
- 用 6 秒 `v12_card_graphics.json` 实际导出三档横竖屏共 6 个视频，核对了解码尺寸、帧率、时长和相同时间的构图。成片档此次选 30 fps。
- 本机两路并行、每档同时输出两个画幅，三次用时分别约 26、29、29 秒。短片的启动和封面生成等固定开销占比较大。该结果仅供参考，未对长片加速幅度作结论。

## 待办与下一步

上轮交接页列出的工程任务已完成，无阻塞。后续可在同一负载下对高考篇做冷缓存耗时对比。完整三维拖拽和时间轴编辑属于远期规划。

发布线独立保留。前次交接记录《AI 混战 1000 天》和《一条提示词的环球旅行》已排期，本轮未核查发布平台。高考篇如需发布，可另做 16:9 封面及小于 50 MiB 的上传版。本轮未发片。
