# 同一句提示词，为什么答案会变？

57 秒，12 幕。Claude 和 Gemini 出现在片头和片尾，猫、狗、鸟是这次用代码绘制的三个候选项。竖版沿纵轴排列温度表和概率条，横版在同一张桌面上做推近和拉远。

## 复现样片

在项目根目录运行。将复现包中的 `temperature.wav` 放在项目根目录，或用 `--audio` 指向它。干声为 48 kHz 单声道，由 Edge TTS 的 zh-CN-XiaoxiaoNeural 按 +7% 语速分句合成后对齐。只想看动效时可省略 `--audio temperature.wav`，仍会保留动作音效。项目不跟踪生成的音视频文件。

```sh
python cineloom.py --script presets/temperature.json --validate --json
python cineloom.py --script presets/temperature.json --snapshot --aspect both --debug-motion --fps 60 --shutter-angle 180
python cineloom.py --script presets/temperature.json --audio temperature.wav --bgm-file none --aspect both --fps 60 --shutter-angle 180 --shutter-samples 4 --workers 4
```

每幕 `composition.temperature_stage.layout` 选镜头，`captions` 放一至两句旁白，`beat` 是本幕第二句开始的秒数，同时驱动动作和字幕切换。单句镜头全程显示同一句。若更换旁白，请同步调整各幕时长、切句点和 `sfx_events`。字幕有两种时间口径，渲染器导出的是逐幕连续字幕，复现包里另附按干声起止切分的 SRT。

## 第二版运镜

本版沿用第一版的 57 秒旁白。横版用六个章节标记交代进度，竖版为字幕留出下方空间。两种画幅共用下列动作时间。

| 片内时间 | 镜头与动作 |
| --- | --- |
| 00:00–00:04 | 提示词上移，Claude、Gemini 错开入场，两张答案牌沿中轴翻面。 |
| 00:11.60–00:16.95 | 先排出三行候选，依次显示概率。 |
| 00:16.39–00:17.99 | 镜头后退、俯视桌面，概率表让位给抽奖机。十颗球按六、三、一分批出现。 |
| 00:20.88–00:23.21 | 狗球离开托盘，背景虚化。结果收回后，抽奖机折下，温度表在同一位置立起。 |
| 00:27.70–00:38.55 | 温度和三项概率同步计算，旁白读数时突出目标行。 |
| 00:38.55–00:48.05 | 狗回到句尾，镜头拉远，猫和狗各自接出下文。 |

跨幕轨迹由 `web/stage/temperature.js` 中的 `travels` 和 `camera()` 控制。两次交接均以相邻幕边界为零点，同一条曲线在边界两侧连续取样。这两处应保留 `transition: "none"`，再套整屏转场会遮掉镜头移动。舞台按当前子帧重建景深，支持多进程乱序渲染。

## 示例边界

以一个汉字恰好对应一个词元为例，假设采样时只有三个候选，初始概率为 0.6、0.3、0.1，不使用 top-k、top-p 或重复惩罚。温度 T 为正时，先把分数除以 T，再用 softmax 转换成概率。已知 T = 1 时的概率 p，就可以用 `p_i^(1/T) / sum_j(p_j^(1/T))` 计算新概率。图表显示值保留一位小数，独立四舍五入后总和可能相差 0.1 个百分点。

- T = 0.5 时，猫的概率约为 78.3%。
- T = 2 时，鸟的概率约为 19.3%。
- 最后一例假设模型把 7 × 8 的错误答案 54 排在正确答案 56 之前。降温会强化这个错误排序下的首选项。这里的概率为教学假设，不是对任何模型的测评。

技术依据见 [Transformers 的温度采样说明](https://huggingface.co/docs/transformers/en/internal/generation_utils#transformers.TemperatureLogitsWarper)。构图参考[粉猫FAster 的 AI 绘图简史 04](https://www.bilibili.com/video/BV16tx566EwW/) 中的时间轴转场、立起的卡片和前景特写。片中没有引入原视频画面、音轨或字幕。
