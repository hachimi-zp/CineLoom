# 日系清透平涂 · 学生装与常服

CineLoom 使用内置 ImageGen 参照角色原设重绘，补绘五官和表情，更换服装、姿势与道具。每张均为 1024 × 1536 的 RGBA 透明 PNG。下表每行的署名与使用条件适用于该行列出的所有图片。

| 角色及本地参考 | 校服 | 常服一 | 常服二 | 署名与使用条件 |
| --- | --- | --- | --- | --- |
| [GPT](../faceless/pearl/gpt_stand.png) | [敞开针织开衫微笑讲解](gpt_school_smile.png) | [针织开衫比 V](gpt_casual_knit.png) | [薰衣草灰针织衫吃惊](gpt_casual_shock.png) | ZipZipPipe · 分享与再创作声明 |
| [Claude](../faceless/pearl/claude_stand.png) | [捧书思考](claude_school_think.png) | [风衣挥手](claude_casual_coat.png) | [毛衣苦笑](claude_casual_sweat.png) | ZipZipPipe · 分享与再创作声明 |
| [Gemini](../faceless/zipzippipe/gemini_stand.png) | [水手服眨眼](gemini_school_sailor.png) | [卫衣托腮](gemini_casual_hoodie.png) | [开衫挥手](gemini_casual_wave.png) | ZipZipPipe · 分享与再创作声明 |
| [DeepSeek](../faceless/zipzippipe/deepseek_neutral.png) | [西装捧书](deepseek_school_blazer.png) | [开衫看笔记](deepseek_casual_cardigan.png) | [卫衣摊手](deepseek_casual_sweat.png) | 上善无形（角色原型）、ZipZipPipe（女仆造型设计） · CC BY-NC-SA 4.0 |
| [MiMo](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/mimo/README.md) | [兔子书包比 V](mimo_school.png) | [橙色外套抱兔子](mimo_casual.png) | — | 甶丶 · CC BY-NC（未注明版本） |
| [Kimi](../faceless/zipzippipe/kimi_stand.png) | [水手服扶耳机](kimi_school.png) | [日常常服](kimi_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [MiniMax](../faceless/zipzippipe/minimax_stand.png) | [学院校服](minimax_school.png) | [棒球服比心](minimax_casual.png) | — | ZipZipPipe · 署名、非商业使用 |
| [Qwen](../faceless/zipzippipe/qwen_stand.png) | [扶帽捧书](qwen_school.png) | [开衫持扇](qwen_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [Grok](../faceless/zipzippipe/grok_stand.png) | [学院校服](grok_school.png) | [日常常服](grok_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [GLM](../faceless/zipzippipe/glm_stand.png) | [学院校服](glm_school.png) | [日常常服](glm_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [Seed](../faceless/zipzippipe/seed_stand.png) | [学院校服](seed_school.png) | [日常常服](seed_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [Hunyuan](../faceless/zipzippipe/hunyuan_stand.png) | [学院校服](hunyuan_school.png) | [日常常服](hunyuan_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [Llama](../faceless/zipzippipe/llama_stand.png) | [学院校服](llama_school.png) | [日常常服](llama_casual.png) | — | ZipZipPipe · 署名、非商业使用 |
| [Mistral](../faceless/zipzippipe/mistral_stand.png) | [学院校服](mistral_school.png) | [日常常服](mistral_casual.png) | — | ZipZipPipe · 分享与再创作声明 |
| [文心一言 / ERNIE](../faceless/wenxin/seated.png) | [学院校服（坐姿）](wenxin_school.png) | [日常常服（坐姿）](wenxin_casual.png) | — | ZipZipPipe · 署名、非商业使用 |

## 校园篇补图与修色

拉取仓库后，用浏览器打开同目录的 [index.html](index.html) 查看 43 张立绘，筛选角色或对比 Gemini 修色前后的效果。可从 [poses.json](poses.json) 复制对应角色的动作映射，填入立牌节点的 `poses`。另附[绘制提示词](prompts.md)。

本批按上表各角色的来源和使用条件，新增 40 张动作图，另对 3 张旧 Gemini 图做生成式虹膜修色。以画面为准，左玫粉、右金黄。

- GPT · [举指讲解](gpt_school_explain.png)
- Claude · [摊手追问](claude_school_puzzled.png)
- Claude · [零分申诉](claude_school_grieved.png)
- Gemini · [举起相机](gemini_school_camera.png)
- Gemini · [突然炸毛](gemini_school_panic.png)
- DeepSeek · [盛饭](deepseek_school_rice.png)
- DeepSeek · [抱臂质疑](deepseek_school_rebuttal.png)
- Qwen · [请喝奶茶](qwen_school_milktea.png)
- Qwen · [核对小票](qwen_school_budget.png)
- GLM · [困得揉眼](glm_school_nap.png)
- GLM · [睡醒答题](glm_school_awake.png)
- Grok · [大小姐下午茶](grok_school_tea.png)
- Grok · [这事交给我](grok_school_challenge.png)
- 混元 · [暖手热饮](hunyuan_school_warmth.png)
- Kimi · [摇滚时刻](kimi_school_music.png)
- Llama · [羊驼手作](llama_school_knit.png)
- MiMo · [兔子机器人](mimo_school_robot.png)
- MiniMax · [开拍打板](minimax_school_director.png)
- Mistral · [扶帽致意](mistral_school_salute.png)
- Seed · [社团演唱](seed_school_sing.png)
- 文心一言 · [花园小憩](wenxin_school_garden.png)
- Gemini · [校服眨眼 · 修色](gemini_school_sailor.png)
- Gemini · [开衫挥手 · 修色](gemini_casual_wave.png)
- Gemini · [连帽衫托脸 · 修色](gemini_casual_hoodie.png)

### 第二批校服动作

- Claude · [满分得意](claude_school_smug.png)
- GPT · [推镜得意](gpt_school_smug.png)
- Claude · [指向卷面](claude_school_point.png)
- GPT · [读书存疑](gpt_school_puzzled.png)
- Claude · [捂嘴惊讶](claude_school_shock.png)
- GPT · [惊讶后仰](gpt_school_shock.png)
- Claude · [主动举手](claude_school_raise_hand.png)
- GPT · [举手提问](gpt_school_raise_hand.png)
- GPT · [抱书委屈](gpt_school_grieved.png)

### 第三批校服动作

- Gemini · [灵感来了](gemini_school_idea.png)
- Gemini · [合掌认错](gemini_school_apology.png)
- DeepSeek · [认真推演](deepseek_school_think.png)
- DeepSeek · [还想添饭](deepseek_school_seconds.png)
- Qwen · [地图看反了](qwen_school_lost.png)
- Qwen · [便当做好啦](qwen_school_lunch.png)
- GLM · [图书馆嘘声](glm_school_quiet.png)
- GLM · [闹钟突袭](glm_school_alarm.png)
- Grok · [掩扇偷笑](grok_school_fan.png)
- Grok · [将军了](grok_school_checkmate.png)

## 来源与使用声明

本目录插画不适用项目代码的 MIT 许可。来源依据 [Pearl 署名说明](../faceless/pearl/README.md)、[ZipZipPipe 图库说明](../faceless/zipzippipe/README.md) 和 [AI Girls Atlas 逐图记录](https://github.com/HABAI182/ai-girls-atlas/blob/main/THIRD_PARTY_NOTICES.md)。

- 首批四个角色的造型均参考 [ZipZipPipe 原作（Pixiv 148186519）](https://www.pixiv.net/artworks/148186519)。[GPT](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/gpt/README.md)、[Claude](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/claude/README.md) 与 [Gemini](https://github.com/HABAI182/ai-girls-atlas/blob/main/assets/zipzippipe/gemini/normal-zipzippipe-pixiv-148186519-p04.jpg) 依照 [ZipZipPipe 的分享与再创作声明](https://www.bilibili.com/video/BV1bARXBYEZz/) 保留署名与来源，商业使用授权尚未确认。
- DeepSeek 原型由上善无形创作，[女仆造型](https://github.com/HABAI182/ai-girls-atlas/blob/main/assets/zipzippipe/deepseek/normal-zipzippipe-pixiv-148186519-p00.jpg) 由 ZipZipPipe 设计。依照[原型作者声明](https://www.bilibili.com/video/BV1tE9XBbErS/)，本包 DeepSeek 改编图沿用 [知识共享 署名－非商业性使用－相同方式共享 4.0 国际许可协议（CC BY-NC-SA 4.0）](https://creativecommons.org/licenses/by-nc-sa/4.0/)。使用时请保留两位作者署名、来源及许可链接，注明所做修改，仅限非商业使用，分享改编作品须采用相同许可。
- 画风以项目中的 MiMo 校服及常服为参考，MiMo 角色设计参考甶丶的[原作](https://www.bilibili.com/opus/1242097128919007239)与[图鉴立绘、三视图](https://github.com/HABAI182/ai-girls-atlas/blob/main/characters/mimo/README.md)，沿用 [CC BY-NC](https://github.com/lmy414/ai-girl-stickers/issues/35)，署名、非商业使用，版本未注明。
- Kimi、Qwen、Grok、GLM、Seed、Mistral 参考 ZipZipPipe 的[角色设计（Pixiv 148186519）](https://www.pixiv.net/artworks/148186519)，Hunyuan 参考 ZipZipPipe [Pixiv 150718881](https://www.pixiv.net/artworks/150718881)，依据[作者声明](https://www.bilibili.com/video/BV1bARXBYEZz/)分享与再创作，商业用途未确认。
- MiniMax、Llama 参考 ZipZipPipe [同系列设计（Pixiv 148186519）](https://www.pixiv.net/artworks/148186519)，遵循署名、非商业使用声明（[MiniMax 声明](https://github.com/SelinLee/ai-moe-atlas/blob/018bc3ca6c8d946006dacfc0bca7bf65a6dff4d6/public/collected/zipzippipe-minimax/evidence/source-statement-1.json) · [Llama 声明](https://github.com/SelinLee/ai-moe-atlas/blob/018bc3ca6c8d946006dacfc0bca7bf65a6dff4d6/public/collected/zipzippipe-llama/evidence/source-statement-1.json)）。
- 文心一言 / ERNIE 参考 ZipZipPipe [《AI 娘化》第 12 张](https://www.pixiv.net/artworks/148186519)与 [图鉴说明](../faceless/wenxin/README.md)，保留署名及来源，仅供非商业使用。

<details>
<summary>ImageGen 生成提示词汇总</summary>

参考图仅作角色与画风依据。为同一角色全新绘制一张日常校园番立绘，替换原服装并补全精致自然的日系动画五官。1024x1536 2:3 竖幅真透明RGBA，单人居中，从头到大腿中段，身体下接画底，头顶和左右各留至少6%透明空间，发尾在腰胯旁完整收卷，头饰耳朵手指全部入画。严格匹配原图轻盈纤细同色系彩线和大块简洁发束，清透低中饱和哑光赛璐璐平涂，一层清晰硬边二分阴影，平涂眼眸极小白点。禁止厚涂、油亮高光、空气刷、粗黑线、复杂礼服、光晕、漂浮特效、文字、背景、地面投影。

淡紫白长卷发、弯呆毛、一对小白龙角带淡紫环纹、尖耳、发侧白紫绳结流苏、背后清晰可见一对收拢的淡紫小龙翼，温柔淡紫眸

- `gpt_school_smile.png`　雪白长发、弯呆毛、分节白龙角与白色盘结流苏，小巧银白龙翼收在身后。雾灰蓝麻花针织开衫自然敞开，内搭合身白色长袖衬衫，配深藏青丝带蝴蝶结与金边百褶裙。向左前方侧身，银紫双眸微垂，含笑摊掌讲解，另一手自然垂在裙侧。
- `gpt_casual_knit.png`　冰银白长发自然垂落，发梢轻弯，分节白龙角与左侧白色盘结流苏。敞穿奶白针织开衫，内搭纯白圆领衫，配雾蓝百褶裙，浅银紫眼眸微垂，放松微笑，单手在肩旁轻比 V。
- `gpt_casual_shock.png`　雪白长发、弯呆毛、分节白龙角与白色盘结流苏。浅薰衣草灰宽松针织衫露出白色小圆领，衣摆自然垂在灰蓝百褶裙上。向右微侧身，头颈略向前倾，一手轻贴锁骨，另一手抬至下巴旁，银紫双眸睁大，嘴微张。

暖橘色飘逸长卷发、发侧橙白小雏菊蝴蝶结发饰，暖琥珀眼眸

- `claude_school_think.png`　奶油白衬衫、深焦糖棕针织背心、学院领结与格纹裙，戴轻巧细框眼镜，双手捧素雅纸质书认真思考
- `claude_casual_coat.png`　经典浅驼色简约风衣配米白高领针织衫，温暖从容微笑、单手轻挥打招呼
- `claude_casual_sweat.png`　暖杏色宽松针织毛衣配浅棕裙，局促无奈笑、脸微红带一颗小日漫汗滴，单手食指轻挠脸侧

蓝紫到粉紫渐变蓬松长卷发、呆毛与双侧小发髻、浅粉内耳蓝紫猫耳一对、四芒星发饰、星空蓝紫眸

- `gemini_school_sailor.png`　藏青蓝白水手服校服、浅紫领巾、小星星胸针、藏青百褶裙，元气俏皮眨一只眼并单手比剪刀手
- `gemini_casual_hoodie.png`　淡紫灰连帽卫衣配浅色帆布斜挎包带，双眸好奇睁大、双手轻托下巴，惊讶可爱
- `gemini_casual_wave.png`　浅紫与米白拼接短款针织开衫配白T恤和浅蓝裙，灿烂元气微笑、单手自然挥手

深海蓝到浅冰蓝渐变长卷发、弯呆毛、白色蕾丝发箍、两侧深蓝白底鲸鱼耳鳍与小蓝蝴蝶结、蓝宝石眸

- `deepseek_school_blazer.png`　深海蓝学院西装外套、白衬衫、冰蓝领结与小鲸鱼徽章、深蓝百褶裙，自信微笑、双手捧书端庄优等生
- `deepseek_casual_cardigan.png`　藏蓝宽松针织开衫配白衬衫，戴简约细框眼镜，低头专注看手中的纸质笔记本，另一手持笔推演
- `deepseek_casual_sweat.png`　清爽海蓝白学院风套头卫衣，害羞红脸、尴尬微笑耸肩双手摊开掌心向上，脸旁一颗小日漫汗滴

</details>
