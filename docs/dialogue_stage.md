# Claude 对话样板

[六幕剧本](../presets/claude_dialogue.json) 用 Claude 的日常外套立绘和 GPT 的校服立绘示范单人讲解、双人接话和数据演示。两人使用项目已有的透明 PNG。图层轮廓、支点和嘴部坐标保存在 [portrait_motion.js](../web/stage/portrait_motion.js)。

## 预览和导出

在项目根目录运行。复现包中的 claude-dialogue.wav 是这六幕已经排好时间的双人干声。没有配音文件时，可省略 --audio 参数，用预存口型做无声预览。

```bash
python cineloom.py --script presets/claude_dialogue.json --validate
python cineloom.py --script presets/claude_dialogue.json --snapshot --aspect both --out-name dialogue_review
python cineloom.py --script presets/claude_dialogue.json --audio claude-dialogue.wav --bgm-file none --aspect 9:16 --fps 30 --out-name claude_sample
```

在导演台打开预设，选中一幕，在「角色对话」里调整布局、台词、角色和配色。切换单人和双人布局时，同步调整 cast 数量与 speaker。横屏会把数据与台词放在左侧。

## 复用一幕

复制下面的对象到 scenes 数组。项目使用 audio_mode 为 dialogue 的定时模式，按 duration_sec 切镜。每幕只安排一个人说话，换人时另起一幕。字幕按幕写入 SRT，画面中的气泡直接显示 line。

```json
{
  "scene_id": "hybrid",
  "chapter": "提问",
  "duration_sec": 3.5,
  "composition": {
    "dialogue_stage": {
      "layout": "duet",
      "title": "换个角度看",
      "sub": "先看起点",
      "cast": [
        {"name": "Claude", "src": "character_packs/jp_daily/claude_casual_coat.png"},
        {"name": "GPT", "src": "character_packs/jp_daily/gpt_school_smile.png", "reaction": "smile"}
      ],
      "speaker": 0,
      "line": "两次的一半，\n说的是同一个数吗？",
      "gesture": "wave",
      "cues": [{"at": 0, "emotion": "smile"}, {"at": 0.5, "emotion": "curious"}],
      "theme": "peach",
      "wipe": true
    }
  }
}
```

- speaker 从 0 开始。gesture 可选 wave 或 nod。emotion 可选 smile、curious、surprised、talk。留空时根据标点和关键词推断。cues 按 at 从 0 到 1 排序，每个时间点覆盖这一幕的默认设置。
- levels 是每秒 30 个 0 至 100 的口型开合值。命令行提供新干声后，渲染器会重新计算。直接编辑 JSON 换台词时删掉旧 levels。缺少音轨和 levels 时用节奏模拟。该模式没有音素识别和多人声分离，配音文件需与各幕对齐。
- 目前只有上述两张图适配唇动和肢体动作。眼睛保留原画，只随头部整体移动，不重绘、不眨眼、不切换视线。新立绘默认只有呼吸。换服装或姿势要按原图重新标出轮廓、遮挡补色、嘴部和支点。不要把同一套坐标套在不同图上。

## 漫画组件

[dialogue.js](../web/stage/dialogue.js) 中的 CineDialogue.kit 提供气泡、文字、面板、情绪符号、闪光和数据演示。theme 可选 peach 或 lilac。zoom 控制推进比例，默认 0.042。wipe 在入场时使用约 0.21 秒的划屏。建议每幕最多两行台词，每行约 14 个汉字。

| layout | 用途 | 数据 |
| --- | --- | --- |
| portrait | 单人特写 | 一位角色，sub 为副标题 |
| duet | 双人对话 | 两位角色，speaker 指定发言人 |
| chart | 柱形比较 | values 为 2 至 5 个非负数 |
| experiment | 分割演示 | values 为起始值、剩余值，起始值大于零，剩余值不能更大，unit 为单位 |
| timeline | 数值变化 | values 为 2 至 5 个非负数 |

封面使用 dialogue_poster 和 cast 的第一张原图。发布前检查双画幅关键帧及最后一幕页脚。
