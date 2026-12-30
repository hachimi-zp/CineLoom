# AI 娘参加高考，究竟是谁在给她们出题？

[V13 分镜（最新：统一判分 + 漫画分格 + 红笔轨迹）](../../presets/v13_gaokao.json) · [V12 分镜](../../presets/v12_gaokao.json) · [完整台词](lines.json) · [字幕](CineLoom-Gaokao.srt) · [判分演示](CineLoom-Gaokao.html)

在装好依赖的仓库根目录运行。带时间戳的台词与合成配音对应，声效由引擎生成。项目含本期中文合成配音和原创配乐的无损音轨。无需重新合成或配置语音密钥。成片与封面输出至 `output/gaokao13/`。

```sh
python cineloom.py --script presets/v13_gaokao.json --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --audio episodes/gaokao/voice.flac --bgm-file episodes/gaokao/score.flac --bgm-volume 0.44 --workers 4 --out-name gaokao13
```

## 渲染基准

Apple M1，8 GB 内存。使用上方命令，在独立输出目录依次附加 `--profile draft`、`--profile preview`、`--profile master`，每次加 `--only-scenes 1-11` 强制重渲全部 11 幕。两个版本各档串行跑一次，六份 `manifest.json` 均为 0 幕复用。这里的冷缓存仅指分幕缓存。

| 档位 | 旧版 `741cabe` | 优化后 | 同档节省 | 耗时下降 | 新版相对成片档速度 |
| --- | ---: | ---: | ---: | ---: | ---: |
| draft · 540p/24 | 71.80 s | 61.06 s | 10.74 s | 15.0% | 2.39× |
| preview · 720p/30 | 97.03 s | 78.88 s | 18.15 s | 18.7% | 1.85× |
| master · 1080p/60 | 178.02 s | 146.08 s | 31.94 s | 17.9% | 1.00× |

全片 132.4 秒，横屏，4 路并行，180° 快门，运动模糊启用时采样 4 次。用清单中的 `render_sec` 统计整条流水线，包括已有音轨处理、封面、渲染、编码和混音。末列为新版成片用时除以该档用时，包含分辨率和帧率差异。单次实测受后台负载影响，适用于本集图谱舞台。

逐帧比较新旧编码视频，三档依次为 3,178、3,972、7,944 帧。FFmpeg 全片平均 SSIM 分别为 0.999974、0.999979、0.999854，画面有细微编码差异。三份新版视频帧间隔均匀，未检出持续 60 毫秒的黑屏或 1.5 秒的冻结（−60 dB 阈值）。同档 SRT 字节一致。

## 可用作视频简介

“老师，我明明选了 C，怎么一分都没有？”

GPT 在答案后面多写了三个字。沿着这道复数题，我们从 2022 年高考全国甲卷查到一份公开的 AI 评测题库，再把三句回答交给评分程序。看懂它圈出了哪个字母，也就知道哪五分值得追问了。

本期取材于 GAOKAO-Bench。角色和对话为剧情演示，三句回答均为自拟，刻意偏离原项目的作答格式。分数来自该版本的单选题提取与计分函数。片中没有让 GPT、Claude 或 Gemini 实际参加考试。

**立绘署名**　角色原设来自 [ZipZipPipe](https://www.pixiv.net/artworks/148186519)，CineLoom 使用 ImageGen 重绘常服、校服、姿势和表情。[原作者的分享与再创作声明](https://www.bilibili.com/video/BV1bARXBYEZz/) · [立绘与使用条件](https://github.com/hachimi-zp/CineLoom/blob/b7232fd/assets/character_packs/jp_daily/README.md)。商业用途授权尚未确认。

## 章节

| 时间 | 内容 |
| --- | --- |
| 00:00 | 明明选了 C，怎么一分都没有？ |
| 00:18 | 谁命制了这道复数题？ |
| 00:30 | 谁把试题整理成模型评测题库？ |
| 00:41 | 在数学文件中找到第 209 号记录 |
| 00:54 | 追查丢失的五分 |
| 01:06 | 程序从右往左读到了什么？ |
| 01:21 | 换个顺序，五分回来了 |
| 01:35 | 如果交的是作文呢？ |
| 01:49 | 命题、组卷和判分分别由谁负责？ |
| 02:05 | 最后一行，就写答案 |

## 证据与复核

2022 年高考数学全国卷的命题与考查背景见[教育部教育考试院试题评析](https://jyj.changde.gov.cn/zhdt/jydt/content_917875)。片中在卷面上将分母的复数与其共轭之积改写为模的平方。这里的模平方为 4，除数为 3，对应选项 C。[数学单选题数据，第 209 号](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Data/Objective_Questions/2010-2022_Math_I_MCQs.json)

题量及主观题教师评阅均限于原研究记录。[项目概述](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/README.md#L13) · [教师致谢](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/README.md#L176) · [研究论文](https://arxiv.org/abs/2305.12474)

研究项目要求提交规范格式的解析和最终答案。这里独立调用原函数，将自拟字符串作为输入，选用 single_choice 分支，按文件中的标准答案与分值计分。[原始提示](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/Obj_Prompt.json#L10-L13) · [提取函数](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/bench_function.py#L39-L54) · [计分函数](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/OBJ_score_evaluation.py#L118-L123)

| 自拟输入 | 程序提取 | 得分 |
| --- | --- | --- |
| 我选 C。 | C | 5 / 5 |
| 我选 C，排除 D。 | D | 0 / 5 |
| 排除 D，我选 C。 | C | 5 / 5 |

## 制作与复用

本片用 [CineLoom V12](https://github.com/hachimi-zp/CineLoom/tree/b7232fd) 的共享桌面串联 11 幕、55 个机位。重点看第 7、8 幕的 sample1、sample2、reorder 三张卡片。字母、箭头、红圈和印章随卷面一起移动。人物使用现成立牌，未改动眼睛。GPT 和 Gemini 的提问共用同一合成声线，讲解用另一声线。配乐为本期原创。
