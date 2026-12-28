# Claude 和 GPT · 角色与动作

在导演台中选择下表的预设即可预览。剧本保留拍点和镜头时长，默认关闭配乐。可自行加载有权使用的音轨，重新检测拍点会替换已有时间标记。

| 预设 | 内容 |
| --- | --- |
| [最后一颗明珠 · 分层动画](../../../presets/last_pearl_motion.json) | 16 幕完整版，包含下表的六种动作 |
| [明珠 · 角色动作短版](../../../presets/pearl_motion_study.json) | 5 幕动作示例，末幕为双人分屏 |
| [最后一颗明珠 · 星夜剪影](../../../presets/last_pearl_print.json) | 同一故事的整图版本，便于对比分层效果 |
| [角色库 · Claude 和 GPT](../../../presets/pearl_pose_library.json) | 站立、思考、讲解六张静态立绘的横竖屏构图 |

| 角色 | 静态立绘 | 已绑定的插画与动作 |
| --- | --- | --- |
| Claude | [站立](claude_stand.png) · [思考](claude_think.png) · [讲解](claude_point.png) | [捧珠](orb.png) `offer` · [阅读](book_wide.png) `read` |
| GPT | [站立](gpt_stand.png) · [思考](gpt_think.png) · [讲解](gpt_point.png) | [伸手](reach.png) `reach` · [摘果和举果](apple.png) `pick` / `victory` · [展示](present.png) `present` |

动作的蒙版、关节和道具位置保存在剧本的 `composition.assets[].puppet` 中。复用时连同对应的 `src` 一起复制。更换姿势后需重新对齐蒙版和关节。

## 署名与使用说明

[Claude](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/claude/README.md) 和 [GPT](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/gpt/README.md) 的角色造型参考 [ZipZipPipe 的社区设计](https://www.pixiv.net/artworks/148186519)。CineLoom 使用 ImageGen 结合参考视频的镜头构图重绘，简化面部与光影，调整姿势和道具。

本目录全部插画不适用项目代码的 MIT 许可。[AI Girls Atlas 的逐图记录](https://github.com/HABAI182/ai-girls-atlas/blob/main/THIRD_PARTY_NOTICES.md) 引用[作者的分享与再创作声明](https://www.bilibili.com/video/BV1bARXBYEZz/)。使用时请保留署名和来源，商业使用授权尚未确认。
