# AI 娘参加高考，究竟是谁在给她们出题？

[V13 完整分镜（统一判分、漫画分格、红笔轨迹）](../../presets/v13_gaokao.json) · [V12 分镜](../../presets/v12_gaokao.json) · [完整台词](lines.json) · [字幕](CineLoom-Gaokao.srt) · [判分演示](CineLoom-Gaokao.html)

## V15 开头 20 秒

[实验分镜](../../presets/v15_gaokao_20s.json) · [旁白剪辑表](opening.py) · [V14 漫画版复现](../../tools/render_gaokao_open.py)

在仓库根目录激活虚拟环境后执行以下命令。旁白取自本目录 voice.flac，配乐沿用 score.flac，全程无需 TTS 密钥。快速预览可在渲染命令后追加 `--profile draft`。

```sh
python episodes/gaokao/opening.py
python cineloom.py --script presets/v15_gaokao_20s.json --growth-check
python cineloom.py --script presets/v15_gaokao_20s.json --snapshot --aspect both --out-name v15_final_stills
python cineloom.py --script presets/v15_gaokao_20s.json --audio output/gaokao15-voice.wav --bgm-file episodes/gaokao/score.flac --bgm-volume 0.36 --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --workers 3 --web-copy --out-name gaokao15_final
```

演示范围限于 [GAOKAO-Bench 该版本单选提取逻辑](https://github.com/OpenLMLab/GAOKAO-Bench/blob/6dbb24f8d8439041e5431c4c184a582182a6ce9c/Bench/bench_function.py#L39-L54)。回答由作者自拟，第二份故意把排除项放到末尾。程序从右往左找大写 A 至 D，标准答案为 C，命中计 5 分。不能据此推断真实模型的成绩或现实高考阅卷方法。

## V13 完整视频

在装好依赖的仓库根目录运行。带时间戳的台词与合成配音对应，声效由引擎生成。项目含本期中文合成配音和原创配乐的无损音轨。无需重新合成或配置语音密钥。成片与封面输出至 `output/gaokao13/`。

```sh
python cineloom.py --script presets/v13_gaokao.json --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 --audio episodes/gaokao/voice.flac --bgm-file episodes/gaokao/score.flac --bgm-volume 0.44 --workers 4 --out-name gaokao13
```

## 渲染基准

### P0–P2 图谱导出

Apple M1，8 GB 内存。高考篇全长 132.4 秒，横屏，4 路并行，同一份配音、配乐，180° 快门。沿用上一轮 `b6a183d` 的实测基线。最终代码按草稿、预览、成片顺序各完整导出一次，三份清单均为 11 幕重渲、零缓存命中。各档单次计时受设备和后台负载影响。

| 档位 | `b6a183d` | 本轮 | 耗时下降 | 总帧数 | 静帧复用 | 平均 SSIM | 文件大小变化（MiB） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| draft · 540p/24 | 61.06 s | 33.59 s | 45.0% | 3,178 | 18 | 0.984529 | 28.1 → 31.5 |
| preview · 720p/30 | 78.88 s | 57.43 s | 27.2% | 3,972 | 22 | 0.991792 | 46.0 → 43.2 |
| master · 1080p/60 | 146.08 s | 96.16 s | 34.2% | 7,944 | 52 | 0.993753 | 135.1 → 171.1 |

上方命令分别加 `--profile draft`、`--profile preview`、`--profile master`，并加 `--only-scenes 1-11` 强制重渲。使用独立输出目录，设置 `CINELOOM_RENDER_STATS=1` 查看复用及采样统计。对比 `manifest.json` 中的 `render_sec`，计时包括音频处理、封面生成、画面渲染、编码及混音。本次固定并发便于同档对比，自动并发按导出开始时的系统负载另行决定。

旧版运动模糊固定 4 次采样。新版使用 2–4 次自适应采样，漫画分格进出场和切镜保留 4 次。草稿直接在 540p 画布绘制。三档均使用 WebCodecs 直编 AVC，FFmpeg 封装和混音。静帧复用仍输出对应的每个时间戳。这里测量的是组合效果。

FFmpeg 对比全部 15,094 帧。两版的绘制密度、快门采样、色彩标记与编码器有差异，SSIM 仅反映画面相似度。三档新版视频帧间隔均匀，未检出持续 60 毫秒的黑屏或 1.5 秒的冻结（−60 dB 阈值）。同档 SRT 字节一致。

调试时还跑过两组三档全片。高码率直编版分别为 56.02、58.50、99.54 秒，成片约 236 MiB。降低目标码率并剔除漫画遮挡后的版本分别为 39.86、52.61、89.35 秒。逐帧对比发现约 98.9 秒处分格退场拖影变化较明显，随后为分格进出场恢复完整采样。上表只使用修正后的连续三次导出结果。各次测试配置和后台负载不同，无法据此确定单项优化的贡献。

### 上轮记录

Apple M1，8 GB 内存。使用上方命令，在独立输出目录依次附加 `--profile draft`、`--profile preview`、`--profile master`，每次加 `--only-scenes 1-11` 强制重渲全部 11 幕。两个版本各档串行跑一次，六份 `manifest.json` 均为 0 幕复用。这里的冷缓存仅指分幕缓存。

| 档位 | 旧版 `741cabe` | `b6a183d` | 同档节省 | 耗时下降 | 新版相对成片档速度 |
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
