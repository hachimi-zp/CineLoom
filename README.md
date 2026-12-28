# CineLoom · 影织

[换机交接与立绘同步清单](docs/SESSION_HANDOVER.md)

CineLoom 是一款本地 2.5D 动画工具。用一份 JSON 剧本编排插画、剪影、运镜、字幕和声音，导出 16:9 横屏视频、9:16 竖屏视频和 3:4 封面。可以在浏览器中预览和编辑，也可以用命令行批量渲染。

![CineLoom 动画示例](docs/preview/demo_reel.gif)

## 空间信息图

[V11 使用说明](docs/space.md) · [GPU 示例](presets/space_gpu.json)

在同一张画布上编排透视运镜、翻转卡片、流程图、柱图与本地 GLB 模型。动作音效跟随时间线，支持离线渲染和横竖屏。

## 快速开始

准备 Python 3.10 或更高版本，并安装 Chrome、Edge 或 Chromium。渲染使用 `imageio-ffmpeg` 提供的 FFmpeg。

```bash
git clone https://github.com/hachimi-zp/CineLoom.git
cd CineLoom
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Windows PowerShell 中将 `python3` 换成 `python`，激活环境时使用 `.\.venv\Scripts\Activate.ps1`。安装后也可以通过 `启动工作台.bat` 或 `./start_studio.sh` 打开导演台。

### 预览和导出

以[《苏轼·定风波》](presets/sushi_dingfengbo_hybrid.json)为例，先校验剧本，再生成两种画幅的关键帧。确认构图后运行最后一条命令，结果保存在 `output/` 下。

```bash
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --validate
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --snapshot --aspect both
python cineloom.py --script presets/sushi_dingfengbo_hybrid.json --aspect both
```

| 横屏 | 竖屏 | 封面 |
| --- | --- | --- |
| <img src="docs/preview/07_hybrid_bamboo_rain.jpg" width="440" alt="沙湖骤雨"> | <img src="docs/preview/09_vertical_9x16_rain.jpg" width="140" alt="竖屏雨景"> | <img src="docs/preview/06_hybrid_sushi_cover.jpg" width="186" alt="定风波封面"> |

旁白可使用外部录音或在线语音服务。需要本地 Whisper 对齐时运行 `python -m pip install -r requirements-align.txt`。外部服务的配置见 [.env.example](.env.example)。

## 角色立绘

仓库提供 **13 位角色、22 张透明插画**。角色设计参考 ZipZipPipe，DeepSeek 原型来自上善无形。

- [四格漫画小剧场](docs/comic.md) 将[对白原稿](stories/tea.json)编排成三人对话、整页漫画和可编辑视频。内含[三位角色的六张 Q 版差分与署名](assets/character_packs/tea/README.md)。
- [Claude 对话样板](docs/dialogue_stage.md) 用六幕短片示范分层动作、双人对白、配音驱动口型和漫画图表。可直接预览[剧本](presets/claude_dialogue.json)，导出有声视频时需指定干声。
- [Claude 和 GPT](assets/character_packs/pearl/README.md) 共 11 张插画。[《最后一颗明珠》分层动画版](presets/last_pearl_motion.json) 包含 6 种动作的图层和关节配置，保留剪辑拍点，不含配乐。
- [其余 11 位角色](assets/character_packs/zipzippipe/README.md) 各有一张静态全身立绘，尚未绑定动作。

| DeepSeek | Gemini | Grok | GLM |
| --- | --- | --- | --- |
| ![DeepSeek](assets/character_packs/zipzippipe/deepseek_stand.png) | ![Gemini](assets/character_packs/zipzippipe/gemini_stand.png) | ![Grok](assets/character_packs/zipzippipe/grok_stand.png) | ![GLM](assets/character_packs/zipzippipe/glm_stand.png) |

在 `hybrid` 场景的 `composition.assets` 数组中加入以下条目即可放置角色。图片路径相对于 `assets/`。

```json
{"src": "character_packs/zipzippipe/deepseek_stand.png", "rig": false, "tint": "original", "x": 960, "y": 1040, "height": 960}
```

## 分层动画与拍点剪辑

在本地导演台选择「按拍切镜」，上传配乐后点击「检测并应用拍点」，再为每一幕设置拍数。点击「音画同步试听」检查节奏。若已有手工校准的拍点，请先保存剧本副本，重新检测或手动调整 BPM 会替换原时间标记。

- **剪辑**　`beat_times` 按秒记录严格递增的拍点，`beats` 决定每幕跨几拍。首拍前的引子计入第一幕，最后一个标记之后按 BPM 延伸。没有拍点列表时可用固定 BPM 或 `duration_sec`。
- **构图**　`composition.print_stage.layout` 可选片头 `title`、远景 `orchard`、手部特写 `macro`、举果近景 `victory` 和双人分屏 `split`。分屏依次读取两张角色图，其他布局读取第一张。封面可设置 `cover.theme` 为 `print_stage`，再用 `cover.hero_asset` 指定本地图片。
- **横屏分屏**　可在 `composition.print_stage` 下用 `right_x` 和 `right_label_x` 调整右侧角色和名字的水平位置。数值为画面宽度的比例，默认分别为 `0.70` 和 `0.87`。
- **竖屏**　全幅背景可用 `background_image.vertical.focus_x` 指定焦点，0 对应最左端，1 对应最右端。用 `editorial_quote.vertical` 单独设置竖屏字幕换行、字号和暗底高度。可参考[内置《最后一颗明珠》](presets/last_pearl_v80_beat_sync.json)。
- **缓存**　同名替换角色包、背景、羽毛笔或群像后，渲染器按文件内容更新对应分幕缓存。

### 复用动作

| 使用场景 | 可以沿用 | 需要调整 |
| --- | --- | --- |
| 同一张人物图，换文案、配乐或视频 | 复制原幕的 `composition`，包括 `assets[].puppet` | 改标题、引文和拍数。若只换景别，保留人物资产，修改布局 |
| 同一姿势，换动作 | 保留蒙版、关节和道具锚点 | 改 `puppet.action`，检查动作需要的图层是否齐全 |
| 换角色、姿势或裁图 | 沿用动作曲线和图层命名 | 按新原图重标轮廓、关节、遮挡补色和道具位置 |

在「导入 / 查看 JSON」中编辑剧本。把透明角色图放到 `assets/character_packs/` 下，`src` 使用相对 `assets/` 的路径。跨电脑复用时同时复制剧本和它引用的素材。自定义剧本可保存为 `presets/*.local.json`，默认不纳入 Git。

[动作引擎](web/stage/puppet.js)提供 `offer` 捧起、`reach` 伸手、`pick` 摘取、`victory` 举起、`present` 展示、`read` 阅读六种动作。手臂等主要动作按分幕进度播放，延长镜头会放慢动作。发丝、衣摆和翼膜按整片时间运动。动作能驱动已有图层，无法从单张图片自动推断新姿势或补画被挡住的部分。

**最小示例**　以下剧本使用仓库自带的羽毛笔演示如何让一个图层绕支点转动。保存到 `presets/pen.local.json`，无需另备角色图或音轨。

```json
{
  "title": "羽毛笔动作测试",
  "audio_mode": "silent",
  "hud": {"minimal": true},
  "scenes": [{
    "scene_id": "hybrid",
    "duration_sec": 3,
    "composition": {
      "print_stage": {"layout": "title", "title": "落笔之前"},
      "assets": [{
        "src": "editorial/quill_pen.png",
        "rig": false,
        "puppet": {
          "action": "read",
          "width": 600,
          "layers": [{
            "id": "hand",
            "box": [0, 0, 600, 669],
            "path": "M0 0 H600 V669 H0 Z",
            "pivot": [160, 560]
          }],
          "front": ["hand"],
          "prop": [24, 642]
        }
      }]
    }
  }]
}
```

```bash
python cineloom.py --script presets/pen.local.json --validate
python cineloom.py --script presets/pen.local.json --aspect 16:9 --bgm-file none --out-name pen
```

示例里的 `hand` 是动作控制的图层名。换成人物时，沿手臂外轮廓画 `path`，把 `pivot` 放在肘部，把 `prop` 放在手中道具的发光点。所有坐标都以原图左上角为原点，按 `width` 等比换算，`box` 依次为左、上、宽、高。

多图层角色按从前到后的顺序填写 `layers`。可用 `erase` 指定从底图挖去的轮廓，用 `fill` 补齐遮挡处，再把图层名分配到 `back` 或 `front`。例如耳坠层的 `parent` 可设为 `head`，让它随头部转动。移除 `puppet` 即可回到整张插画。

---

## 命令行与批量处理

```bash
# 查看素材并检查 SVG
python cineloom.py --list-assets --json
python cineloom.py --audit-svg

# 修改剧本后重新渲染指定分幕
python cineloom.py --script presets/einstein_1905_miracle.json --only-scenes 3,4

# 给多份剧本应用同一套栏目设置
python cineloom.py --batch presets/einstein_1905_miracle.json presets/vangogh_starry_night.json --series-kit docs/series_kit.example.json

# 检测本地音频拍点
python cineloom.py --detect-beats music.mp3 --json

# 将三视图转换为角色骨骼包
python cineloom.py --rig-sheet views.png --pack-char mychar --rig-mode hd
```

使用 `python cineloom.py --help` 查看所有参数。分幕渲染可用 `--workers` 设置并行数，`--no-cache` 跳过缓存。自定义场景、运镜和音效请参考[剧本语法](docs/scene_dsl.md)。支持 Agent Skills 的客户端可使用 [cineloom-director](.agents/skills/cineloom-director/SKILL.md)。

## 测试

```bash
python -m unittest discover -s tests -v
```

## 许可

项目代码采用 [MIT 许可](LICENSE)。角色立绘的使用和再分发请遵循各自的署名与许可说明（[Claude 和 GPT](assets/character_packs/pearl/README.md)、[其他角色](assets/character_packs/zipzippipe/README.md)），部分素材仅限非商业用途。
