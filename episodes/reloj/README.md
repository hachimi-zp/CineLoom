# 黎曼猜想 · 验了十万亿个，还不算证明？

31 秒，9:16，1080 × 1920，60 fps。使用用户提供的 bxkq、h6itam《MI RESPIRAR》开头，保留八次移镜风声，无旁白。片中两位角色只作研究参与方的视觉提示，GPT 代表 OpenAI 团队。角色原设参考 ZipZipPipe，详见 [校园立绘与署名](../../assets/character_packs/jp_daily/README.md)。音乐授权情况请在公开发布前另行确认。

## 核对记录

- 开头依据[克雷数学研究所题目说明](https://www.claymath.org/millennium/riemann-hypothesis/)，前十万亿个是该页记载的数值检验范围。1859 年到 2026 年相隔 167 年。画中点位均为示意，红点偏离临界线是反事实演示。
- 第 16 秒依据 [Alpöge 的说明](https://alpo.ge/remark.pdf)和[克雷数学研究所通告](https://www.claymath.org/news/millennium-prize-problems-update-2/)，描述与 Claude 合作的证明公告及形式化验证。
- 第 20 秒的[另一份工作](https://github.com/openai/math/blob/main/lean/docs/384.md)覆盖经典黎曼猜想，未指认某一商用型号。
- 结尾区分形式化核验与人类理解，未声称已颁奖。交付前通读画面即可看见问题。增长检查中的 31 秒无口播问题提示来自纯音乐时间线。
- 快拍经人工检查，母版自动抽检无近空帧及过长静止，最终混音约 −14 LUFS。移镜音效重心依次在 3.04、7.29、9.73、13.16、16.11、19.96、23.76、27.53 秒。

## 从项目根目录复现

```powershell
python cineloom.py --script presets/reloj_31.json --validate
python cineloom.py --script presets/reloj_31.json --growth-check
python cineloom.py --script presets/reloj_31.json --aspect 9:16 --snapshot --review --out-name reloj_frames
python cineloom.py --script presets/reloj_31.json --aspect 9:16 --bgm-file "$env:USERPROFILE/Downloads/bxkq,h6itam - MI RESPIRAR.mp3" --bgm-volume 0.416 --fps 60 --shutter-angle 180 --shutter-samples 4 --workers 4 --web-copy --web-copy-mb 44 --out-name reloj_release
```

交付版在上述两支 MP4 基础上进行音频收尾，避免切入下一段主歌。分别将输入和输出路径代入以下命令，使用 FFmpeg 或虚拟环境中 imageio_ffmpeg 提供的程序。

```sh
ffmpeg -i input.mp4 -map 0:v:0 -map 0:a:0 -c:v copy -c:a aac -b:a 256k -af "volume=-1.55dB,afade=t=out:st=29.24:d=0.61" -movflags +faststart output.mp4
```
