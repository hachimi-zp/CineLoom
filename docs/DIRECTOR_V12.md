# CineLoom V12 预览版

## 在导演台里使用

启动本地工作台后，从「打开已有剧本」选择《一张桌子上的 AI 实验室》《一条提示词的环球旅行》或《AI 混战 1000 天》。选择一幕，在「动效与声音」中调整桌面光影、镜头、运镜和落点。改动作用于当前打开的分镜，导出剧本即可保存。

- 「审片与素材清单」列出时间点、字幕风险和图片引用。选中一项即可跳到对应镜头。图片次数按分镜里的引用计算，同一幕的卡片缩略图和人物立牌分别计数。
- 「角色动作库」中可筛选角色，在有立牌的幕里选择替换对象，点击缩略图替换静态立绘。若本幕卡片也引用旧图，会一并更新。跨角色替换后需要核对标题与文案。
- 「仅重渲本幕」把幕号写入导出区。点击导出后重渲指定幕，同时补齐缺少或已失效的缓存。跨幕出现的物体仍会使依赖它的后续幕重渲。引擎代码有改动时会使旧帧缓存失效。

## 摄影机

在 `composition.atlas_stage.camera_stops` 中用 `move` 选择运动。默认 `glide`。第一机位只确定初始构图。

| move | 行为 |
| --- | --- |
| sweep | 沿弧线掠过，允许显式设置 arc 和 dolly |
| rebound | 临近终点时越过少许再回稳 |
| dive | 中段拉远，末段回到目标景别 |
| orbit | 绕 orbit_node 旋转，保留起止取景 |
| follow | 与该幕的 flight 同时起止。半程锁住纸飞机，flight.trail 设为 false 可隐藏尾迹 |

例如先建立机位，再把镜头结束时间锁到包含 Seed 的字幕起点。幕内时间单位为秒。

```json
{
  "timed_captions": [{"text":"字节 Seed","start":2.5,"end":4}],
  "camera_stops": [
    {"t":0,"cam_x":0,"cam_y":0},
    {"arrive_on":"Seed","duration":0.8,"cam_x":1200,"cam_y":420,"move":"sweep"}
  ]
}
```

该镜头在 1.7 秒出发，2.5 秒到达。关键词重复时可指定从 1 开始的 `occurrence`。逐词对齐用 `"arrive_on":{"on_word":"Seed","occurrence":1}`，需要本幕提供对应的 `word_marks`。没有音频时均使用已有时间轴，无法判断录音的实际起音。前一镜头结束太晚时会缩短移动时间，无可用时段则校验报错。

## 道具和主题

`presets/v12_lab.json` 展示七种道具。复制一个 `lab_prop` 到目标幕的 `nodes`，给出唯一 id 和位置。GPU 和内存条沿用原有 `gpu_prop`、`memory_module`。

```json
{"id":"demo","kind":"lab_prop","prop":"tokens","wx":0,"wy":0,"w":640,"h":360,"duration":2.5,"words":["月","亮","替","我","抱","你"]}
```

可选 `tokens` 分词、`library` 上下文书架、`multimodal` 多模态、`distill` 蒸馏、`reasoning` 推理树、`puzzle` 幻觉拼图和 `agent` 机械臂。分词示意支持 1 至 6 个词，每个词最多两字。旅程道具的 `tokens` 和 `letter` 可设 `paper_story`，让纸飞机散成词块，最后折成信封并展开。

桌面主题有 `atlas_light`、`paper_studio`、`slate_lab`、`engineering`、`blueprint` 和 `night_desk`。同一 world 默认继承首幕主题，单幕可覆盖。

## 渲染和审片

在仓库根目录用虚拟环境执行以下命令。

```powershell
.\.venv\Scripts\python.exe cineloom.py --script presets/v11_ai_1000days_epic.json --review --scene 5,7 --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --out-name review_epic
.\.venv\Scripts\python.exe cineloom.py --script presets/v12_lab.json --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --bgm-file none --out-name lab
```

`--review` 生成多张关键帧和 `review.json`，`--snapshot` 仍按每幕固定进度取单帧。幕号筛选使用 1 起始编号，报告的 scene_index 从 0 开始。时间点取自编译后的轨迹、读卡和拆解动作。命令行渲染时额外根据立体道具和立牌的投影估算字幕遮挡，需人工看图确认。它不会逐帧扫描整片。

字幕检查包含重叠、短于 0.55 秒、疑似超宽和阅读速度偏快。榜单及带 price、parameters、score 或 requires_source 的节点应填写 source 网址和 as_of 日期。示意图设 illustrative 为 true，榜单隐藏名次与分值。检查只判断字段格式，不核实事实。自由文本中的数字需要人工核对。

浏览器自动发现会试拍临时 PNG，失败后继续尝试其他浏览器。设置 CINELOOM_BROWSER 时始终尊重手动选择。
