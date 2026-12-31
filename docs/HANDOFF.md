# CineLoom 当前交接 · V15 P0–P2 高考篇开场审片

2026-12-31 · V15.0.0 · [功能与参数](FEATURES.md) · [六部作品深度拆解](BILIBILI_SIX_FILMS_REVIEW.md) · [高考篇素材与复现](../episodes/gaokao/README.md) · [视频制作技能](../.agents/skills/cineloom-video/SKILL.md)

## 当前状态

- 深度拆解报告及配套文件已推送到 GitHub 的 `main`，提交 `9f4dc45`。V15 P0–P2 实现和样片工程已推送至 GitHub 的 `main`，提交 [3448d8b](https://github.com/hachimi-zp/CineLoom/commit/3448d8b)。母片、快照和导出包均留在本机。
- **等待作者确认 20 秒横版。P3 和 P4 未开始。** 暂不续做全片，不发布。保留单桌、整张静态 Claude 立绘和描边字幕。继续使用 `transitions_only` 保留运镜及跨幕转场风声，换配乐或去旁白也要保留。
- [V15 分镜](../presets/v15_gaokao_20s.json) 的母片在 `output/gaokao15_final/`，同目录提供网页副本、SRT、双封面、240 px 封面检验、干声、运镜声轨和导出清单。横竖快照在 `output/v15_final_stills/`。竖版仅做了构图快照检查。
- 横版实测 1920×1080，60 fps，180° 快门，4 次采样，20.00 秒共 1200 帧。AAC 48 kHz 立体声，综合响度 −13.7 LUFS，真峰值 −2.4 dBTP。3 路导出耗时 30.21 秒。运镜风声在 3.615、6.650、16.780 秒。首帧呈现分差，时间轴未报空档。母片按 10 fps 抽检未报近空或长静止段。
- [V14 漫画版](../tools/render_gaokao_open.py) 和 V15 都取自高考篇原声，时长与综合响度一致。旧版先给角色反应，新版先给两份答卷，后者提前剪入了原片中段的判分实验。旁白顺序、字幕和画风均有变化，不能据此单独判断哪个因素提高留存。

## 本轮改动

| 阶段 | 改动与文件 |
| --- | --- |
| P0 | `src/engine/spatial_atlas.py` 将快速片头可见期延长到实际幕尾并处理下一幕入场。`atlas_review.py`、`growth.py`、`pipeline.py` 与 `cineloom.py` 增加主体空档、承诺兑现、图表标注检查和母片复核。导出清单写入版本与脚本摘要。 |
| P1 | `src/engine/atlas_steps.py` 与 `web/stage/spatial_atlas.js` 实现按词、行和时间触发卡内更新、数字插值、折线点与雷达轴联动。乱序取帧、快门采样和静帧缓存共用步骤时间。`src/audio/micro_sfx.py` 记录保留和合并理由。 |
| P2 | `src/engine/atlas_direction.py` 继承同一规则与量表。比较卡依次扫描、换序、重判、回顾。离散得分只显示合法分值。`episodes/gaokao/opening.py` 从无损干声剪出 20 秒，无需外部 API。 |

[《专家》预设](../presets/v11_stop_persona_myth.json) 现于片头后首张卡展示“给加班族写晚餐广告”的改写，雷达图注明作者示意并按台词点亮。已检查分镜与快照，未重做该期完整视频。旧的 `output/persona_myth_full/`、`output/persona_myth_short/` 与 `output/eve2027_final_*/` 保留历史版本，不能替代当前工程的导出。

## 验收和下一步

按[离线复现说明](../episodes/gaokao/README.md)生成。长短版分别用 `--cut full --validate`、`--cut short --validate` 校验。新增回归覆盖位于 `tests/test_v15_explainer.py`。

```sh
python -m unittest discover -s tests -v
python cineloom.py --audit-svg
```

- 测试通过 252 项，SVG 通过 32 项。5.102 秒片头压力样例在 3.50、4.00、4.23、5.10 秒仍有标题，5.12、5.30 秒能看见新卡片。画面检查为启发式提示，需配合人工审片。
- 审片时先静音看 3 秒，确认能读出矛盾。约 13 秒换序完成，先猜结果再看盖章。片尾检查能否分清自拟输入、程序提取和现实阅卷。单选规则仅对应 [GAOKAO-Bench 指定版本](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/bench_function.py#L39-L54)。
- 等待作者反馈。确认后再排 P3 人物表演和 P4 空间叙事、声音设计。没有真实平台留存数据，暂不作效果判断。

## 已发布的《专家》与复盘

据远端交接提交 [890b65a](https://github.com/hachimi-zp/CineLoom/commit/890b65a)，2026-12-31 17:02–17:09 已将《别再喊AI当专家！披件白大褂不涨智商，3招让它秒变靠谱》16:9 横版发布至 B 站、抖音、小红书和微信视频号，抖音另有 3:4、4:3 双封面。下一步按 24 小时窗口复盘分平台播放、完播与互动。请使用[发布时仓库预设](https://github.com/hachimi-zp/CineLoom/blob/890b65a/presets/v11_stop_persona_myth.json)和当时实际导出的 growth.json 核对时间，勿把已发布成绩记到本轮未发布的 V15 预设。

选题阶段可运行 `python -m src.engine.growth check "选题" "第一句" "第二句" "第三句"`。发布后从后台取得留存 CSV，首行为 `second,retention_pct`，时间递增、留存以 0–100 表示。将同一观察窗口的实际指标保存成 JSON 对象，百分数键用 `_pct` 后缀。

```bash
python -m src.engine.growth record output/persona_myth_full/growth.json --platform bilibili --variant B --window 24h --metrics "$(cat metrics.json)" --retention retention.csv
```

记录默认写入 `output/experiments.jsonl`。报告按区间下降百分点列出前五处、对应台词和区间末镜头，同平台、窗口、片名和剪辑与最近另一版本比较。若时间采样稀疏，先复看整个区间。建议固定正片先测封面，再固定封面测开场。B 站封标 ≥4 星、3 秒跳出 ≤25%、抖音 2 秒跳出 ≤35% 为观察目标。小红书一天最多一条仅为本账号实验安排。

## 既有本地交付记录（保留在本机 `output/`，不随 Git 同步，尚未上传任何平台）

1. **《2027 前夜：美国御三家强得离谱，开源凭什么还没出局？》**
   - Windows 审片目录：`D:\MindCardStudio\output\catchup_2027\审片`（1920×1080 60fps `138.91s`、`preview.mp4` 34.42 MB / `master.mp4` 83.89 MB / 双封面 / `voice_master.wav` / `master.srt` / `核查来源.md` / 四平台文案）。
   - 事实口径与剧本已在 `77b2c16` 合入 `origin/main`（`presets/v11_opensource_catchup.json`）。本轮交付使用独立新版预设。
2. **《为什么你总觉得以前的互联网更好玩？》（互联网正在失去活人感）**
   - Windows 独立 GPU（ModernGL）交付目录：`D:\MindCardStudio\output\internet_alive`（1920×1080 60fps `04:34.77`、`preview.mp4` 39.97 MB / `film.mp4` 244.90 MB / 双封面 / 63 条对齐字幕 / 四平台文案 / `核查来源.md`）；未上传平台。
