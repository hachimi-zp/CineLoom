# V11 空间图谱的讲解动作

[显存预算样片预设](../presets/v11_memory_budget.json)把 8 幕放在同一张桌面上。每幕提供自己的镜头、字幕和动作，后面的镜头可以回到前面出现过的节点。横屏时长 48.6 秒，60 fps 共 2,916 帧。

## 预览与出片

在仓库根目录运行以下命令。配音是独立文件，不随 Git 分发。只看动画和音效时，省略最后一条命令中的 `--audio` 及文件名即可。

```sh
python cineloom.py --script presets/v11_memory_budget.json --validate --json
python cineloom.py --script presets/v11_memory_budget.json --snapshot --aspect both --debug-motion --fps 60 --shutter-angle 180
python cineloom.py --script presets/v11_memory_budget.json --audio CineLoom-V11-Memory-Voice.wav --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --bgm-file none
```

## 制作一个读卡镜头

下面的片段放在一幕的 `composition.atlas_stage`。这幕时长至少 4 秒。把相机停在卡片旁边，读数结束后再转场，观众能看见卡片落回原位。

```json
{
  "world": "demo",
  "word_marks": [{"text": "字节", "t": 1.45}],
  "nodes": [
    {"id": "fp", "kind": "model_card", "w": 580, "h": 300,
     "title": "每个参数 2 字节", "badge": "FP16", "bit_groups": 1}
  ],
  "actions": [
    {"type": "read", "target": "fp", "on_word": "字节",
     "offset": -0.55, "duration": 2.8, "ramp": 0.55}
  ]
}
```

- `t` 是幕内秒数，`at` 是幕内进度。节点、连线、时间轴、镜头和动作也可用 `on_word` 匹配幕内 `word_marks`。同词多次出现时，`occurrence` 从 1 开始，按时间先后计数。缺词会使校验失败。
- 时间戳由制作者从配音边界导入，样片使用 Edge TTS 的 WordBoundary 并校正每句的起始静音。换录音需更新词表、字幕和幕长。只有字幕时可以用 `on_line`（从 0 开始）或 `on_keyword`（按句内字符比例估算）。`offset` 用秒，可以提前起镜。
- 连续场景共享同名 `world`。动作的 `target` 必须已出场，动作须在本幕内完成。跨幕保留缩放结果。所有动作按绝对时间求值，支持乱序抽帧和分幕渲染。

| 配置 | 用途 |
|---|---|
| `read` | 卡片转正、背景逐渐虚化、停稳、回到当前机位下的原位置。任一时刻仅允许一张读卡。 |
| `explode` | 体素逐行、逐列、逐层分开再合拢。显卡沿深度方向拆成电路板、散热片和双风扇外壳。 |
| `resize` | 体素高度过渡到原始高度的 `scale` 倍，过半时替换可选的 `label`。连续缩放从上次的结果开始。 |
| `gesture` | 使用 `wave`、`nod` 或 `talk`，可选 `emotion`。Claude 风衣、GPT 校服有分层手臂、头发和嘴型。其他立绘只保留呼吸。干声驱动 30 Hz 嘴型，眼睛沿用原画。 |
| 连线 `flow` | 指定脉冲走完折线所需的秒数，允许脉冲先出发、终点稍后出现。 |
| 卡片 `bit_groups` | 将固定宽度的 16 位刻度分成 1、2、4 或 8 组。 |
| `portrait_zoom` | 手动机位在 9:16 时的缩放倍数，有 `focus_node` 的自动构图仍按内容适配。 |

`read` 和 `explode` 的 `ramp` 是单程时间，最大为总时长的一半。两端运动自动配微音效，读数停留期间没有其他运动时采用单次采样。背景虚化由前景卡片和背景画面分层合成，显卡结构为教学示意。

## 样片口径

按十进制 GB 计算。80 亿个 FP16 权重的原始数据量为 16 GB，每个数打包到 4 位后为 4 GB。实际占用还包括量化元数据、未量化的部分、工作空间等。片中的 K、V 方块仅表示随上下文增长的趋势，不能据此计算可用长度。静态预分配、滑动窗口和卸载策略都会改变显存曲线，详见 [Transformers 缓存策略](https://huggingface.co/docs/transformers/kv_cache)。

## 弧线运镜与材质

将同一 `world` 第一幕的 `finish` 设为 `studio`，即可开启纸面颗粒、压边、金属高光、显卡电路与散热细节，以及投射在桌面上的接触阴影。未设置时保留原来的 `flat` 风格。两种风格都支持以下镜头选项。

| `camera_stops` 中的字段 | 作用 |
|---|---|
| `lens` | 以画幅长边为单位的焦距系数。范围 0.85 至 3，默认 1.48。数值越小，近大远小越明显。 |
| `orbit_node` | 把目标节点在桌面上的锚点用作绕行中心。引擎按首尾构图插值锚点的屏幕位置，再反求每个子帧的相机位置。用不同的 `yaw_deg` 指定起止角度。 |
| `arc` | 沿起终点连线法向的最大偏移，以世界坐标计，范围 −2000 至 2000。取相反符号可换边。首尾位置相同时不产生偏移。和绕行组合时会主动偏离锚点轨迹。 |
| `dolly` | 镜头中段相对原缩放的倍数，范围 0.35 至 2.5。低于 1 先拉开，高于 1 先推近。首尾保持原始构图。 |

下例让相机从显卡左侧绕到右侧。将片段放到时长至少 3 秒的 `composition.atlas_stage` 中。近处的内存条处于同一个世界坐标系，按照深度排序、遮挡和虚化。移动它的 `wy` 或修改 `h` 可以控制画面被遮住的范围。

```json
{
  "world": "gpu-demo",
  "finish": "studio",
  "nodes": [
    {"id": "gpu", "kind": "gpu_prop", "wx": 445, "wy": 10, "w": 386, "h": 268, "label": "8 GB"},
    {"id": "bank", "kind": "memory_module", "present": true, "wx": 976, "wy": 607, "w": 430, "h": 285}
  ],
  "camera_stops": [
    {"cam_x": 410, "cam_y": -62, "zoom": 1.56, "tilt_x_deg": 53, "yaw_deg": -32, "lens": 1.12},
    {"t": 0.8, "duration": 1.55, "orbit_node": "gpu", "cam_x": 553, "cam_y": -35, "zoom": 1.32, "tilt_x_deg": 62, "yaw_deg": 17, "lens": 1.06, "ease": "43/53"}
  ]
}
```

镜头建议先用较小的 `arc` 试拍，再检查移动中点和读数时刻。内存条的景深是按投影深度估算的分层虚化，显卡和方块的阴影也是简化投影。出片前应检查前景轮廓是否经过人物脸部、容量标签或字幕。
