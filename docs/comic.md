# 从对白到四格漫画

[《三万字的结论》原稿](../stories/tea.json) 有四句台词。编排器生成[导演台剧本](../presets/tea_comic.json)，每句一个镜头，每四句自动加一页回顾。改台词优先改原稿再编排。直接在导演台编辑时请另存，避免被下一次编排覆盖。

主命令中请先写 `--comic`，后面的参数交给漫画编排器。原有 `python -m src.engine.comic` 入口继续可用。

## 先出图，再做视频

在项目根目录运行。第一条命令无需配音，生成可编辑剧本和 1080 × 1440 整页漫画。图片和视频都需要本机 Chromium。

```bash
python cineloom.py --comic stories/tea.json output/read/tea.json --page-dir output/read
python cineloom.py --script output/read/tea.json --validate
python cineloom.py --script output/read/tea.json --snapshot --aspect both --out-name tea_preview
```

复现包附带按顺序命名的四段合成对白和对齐的整轨。更换对白时在 voice/tea 里放置从 0.mp3 起连续编号的单句干声，每格一个文件。指定 --voice-dir 后自动裁掉首尾静音、统一峰值、留出反应时间，并把口型和每幕时长写进剧本。可用以下两条命令重编和渲染。

```bash
python cineloom.py --comic stories/tea.json output/read/tea.json --voice-dir voice/tea --page-dir output/read
python cineloom.py --script output/read/tea.json --audio output/read/tea.wav --aspect 9:16 --fps 30 --bgm-file none --out-name tea_episode
```

只想复现本集时，可直接指定 --script presets/tea_comic.json 和 --audio tea.wav。预设保留了音量轨，未传入声音文件时可以无声预览。

## 编排规则

| 字段 | 作用 |
| --- | --- |
| who | 发言人，可选 Claude、GPT、DeepSeek |
| line | 一至两行，建议每行不超过九个汉字，手动换行用 JSON 的反斜杠 n |
| with | 配角名数组，最多两人。单人居中，两人时发言人在右，三人时居中 |
| pose / reaction | 分别控制发言人和配角，calm 为平静，reaction 为反应。配角默认跟随发言人的状态 |
| bubble | round 对白、thought 内心、burst 爆发 |
| sfx | 画面上的拟声字，建议一至三个字 |
| seconds | 无声模式的镜头秒数。省略时根据字数估算 |

每四格的最后一幕自动增加 2.85 秒展示整页，外挂字幕在对白结束后收起。尾部不足四格时只播放单格。--page-dir 只导出完整四格。整页和封面复用同一张[图集](../assets/character_packs/tea/README.md)，替换角色需要按图集列顺序重新适配嘴部位置。

## 动作边界

[常规立绘](dialogue_stage.md) 使用独立手臂、头发、饰品和头部关节，呼吸与挥手在动作两端放缓。Q 版使用切格换姿、整体起伏和出场动作。平静图按说话者的音量开合嘴部，反应图保留画好的惊讶口型和笑容。两种模式均保留原画眼睛。样片只有合成对白，无背景音乐，拟声字没有额外音轨。
