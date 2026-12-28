# V10 空间白板与微音效

[一秒钟里的节奏](../presets/spatial_board_demo.json) 用 8 幕、32 秒演示节点漫游。Claude 和 Gemini 来自[日常立绘库](../assets/character_packs/jp_daily/README.md)，沿用原署名及许可。样片保留原画眼睛，使用合成微音效，无口播和背景音乐。

```sh
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --validate
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --snapshot --aspect both --fps 60 --out-name board_check
.venv/bin/python cineloom.py --script presets/spatial_board_demo.json --aspect 16:9 --fps 60 --shutter-angle 180 --bgm-file none --out-name board_demo
```

## 镜头

在相邻分幕的 `composition.spatial_board` 中使用相同的 `world` 名称（默认 `default`）。每个节点只需定义一次，后面的分幕用 ID 引用。离开该舞台或改变世界名会开始新的一组镜头。整组镜头共用一条按绝对时间求值的轨道，可随机访问或分幕并行渲染。

- 单个镜头用 `focus_node` 填写节点 ID 或 ID 数组，自动按画幅取景。可改用 `cam_x`、`cam_y`、`zoom`、`tilt_x_deg`、`yaw_deg`。跟焦时 zoom 为自动取景比例的倍数。竖屏会限制放大倍率，并将节点绘制区限制在手机安全区内。自由机位可能裁掉画外节点。
- 幕内多镜头用 `camera_stops`。首个机位直接定位，后续每个机位用 `t` 指定本幕起始后的秒数，或用 `at` 指定本幕进度，`duration` 为移动秒数，默认 0.95。时间段不可重叠。默认缓动为 `80/80`。分幕之间关闭额外的叠化转场。
- `isolate: true` 让焦点以外的节点随相机移动淡出。拉远时将全部要展示的 ID 加入目标列表。
- 可用 `paper_studio` 或 `slate_lab` 作为 `theme`，通过 `colors` 覆盖 paper、grid、ink、accent、warn。标题、页码和底栏分别为 `headline`、`number`、`caption`。封面用 `cover.theme = spatial_poster`，传入 title、subtitle 和两位带 src、title 的 cast 成员。

## 节点

`nodes` 中每项以 `id` 唯一标识。中心为 `wx, wy`，宽高为 `w, h`。入场用幕内秒数 `t` 或进度 `at`。节点与子元素共用一次局部变换。连线在 `edges` 中声明 `from`、`to` 和入场时间。

| kind | 内容 |
| --- | --- |
| card | title、tag、items，可加 motion_ease 演示往返运动 |
| timeline_node | 带章节标识的节点，沿横向或纵向布置并连线 |
| bar_3d | values、labels，数值显示为倍数 |
| character_standee | src 为 assets 下的透明立绘，title 为底座标签 |
| curve_plot | ease 决定位移曲线、数值速度和滑块 |

## 微音效

默认在甩镜、推近切镜、斜切、相机移动和节点入场时自动触发。用 `--no-micro-sfx` 或剧本顶层 `micro_sfx: false` 关闭。音效独立生成在输出目录的 `micro_sfx.wav`，混入人声和配乐之后统一限幅。

剧本顶层、分幕或 composition 均可写 `sfx_events`。例如：

```json
[
  {"t": 0.8, "type": "ui_tick", "gain": 0.45},
  {"at": 0.6, "type": "riser_short"},
  {"on_keyword": "落地", "type": "chime_hit", "offset": 0.03}
]
```

顶层时间相对全片，分幕时间相对本幕。关键词沿用字幕时间轴估算。内置 whoosh_fast、whoosh_soft、card_pop、ui_tick、shutter_snap、chime_hit、sub_drop、riser_short。也可把 type 写成 assets/sfx 下的本地 WAV 或 MP3 文件名。每段最多读取前 10 秒，按短时能量峰值对齐，超出影片边界的部分会被裁去。
