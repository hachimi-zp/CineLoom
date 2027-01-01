# 黎曼猜想 · 验了十万亿个，还不算证明？

31 秒，9:16，1080 × 1920，60 fps。使用用户提供的 bxkq、h6itam《MI RESPIRAR》开头，保留八次移镜风声，无旁白。片中两位角色只作研究参与方的视觉提示，GPT 代表 OpenAI 团队。角色原设参考 ZipZipPipe，详见 [校园立绘与署名](../../assets/character_packs/jp_daily/README.md)。音乐授权情况请在公开发布前另行确认。

## 核对记录

- 开头依据[克雷数学研究所题目说明](https://www.claymath.org/millennium/riemann-hypothesis/)，前十万亿个是该页记载的数值检验范围。1859 年到 2026 年相隔 167 年。画中点位均为示意，红点偏离临界线是反事实演示。
- 第 16 秒依据 [Alpöge 的说明](https://alpo.ge/remark.pdf)和[克雷数学研究所通告](https://www.claymath.org/news/millennium-prize-problems-update-2/)，描述与 Claude 合作的证明公告及形式化验证。
- 第 20 秒的[另一份工作](https://github.com/openai/math/blob/main/lean/docs/384.md)覆盖经典黎曼猜想，未指认某一商用型号。
- 结尾区分形式化核验与人类理解，未声称已颁奖。交付前通读画面即可看见问题。增长检查中的 31 秒无口播问题提示来自纯音乐时间线。
- 快拍经人工检查，母版自动抽检无近空帧及过长静止，最终混音约 −14 LUFS。移镜音效重心依次在 3.04、7.29、9.73、13.16、16.11、19.96、23.76、27.53 秒。

## 46.25 秒白色桌面扩展版

使用 [reloj_46.json](../../presets/reloj_46.json)。在 167 年的钟面和 Claude 之间加了 15.24 秒，四次移动落点约在 16.24、20.05、23.86、27.67 秒。使用原来的角色和镜头。时间线按年份差计。

- 1900 年，希尔伯特的[第八问题](https://mathcs.clarku.edu/~djoyce/hilbert/problems.html)包含黎曼猜想。
- 1914 年，[哈代证明线上有无穷多个零点](https://arxiv.org/abs/2507.18121)。这里只讨论非平凡零点。
- 1950 年，图灵用电子计算机把连续检验范围扩展到前 1104 个零点。[Odlyzko 的回顾，第 5 页](https://www-users.cse.umn.edu/~odlyzko/doc/turing.zeta.pdf#page=5)记载了实际计算时间，计算机图形为示意。[论文](https://doi.org/10.1112/plms/s3-3.1.99)发表于 1953 年。
- 2000 年，[克雷数学研究所](https://www.claymath.org/millennium-problems/)为千禧年七大难题每题设奖 100 万美元。画面表示设立奖金，未表示已经颁奖。

从项目根目录运行。将 `RELOJ_SONG` 设为用户提供的原曲路径，成片和中间音轨均留在本地。配乐在第 29.76 秒起交叉淡化 180 毫秒，让第二段重拍落在 Claude 出场时。最后一条命令只重混配乐和转场风声，不重编码画面。

```powershell
$ff = python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
$o = "output/reloj_white"
$r = "output/reloj46_release"
New-Item -ItemType Directory -Force $o | Out-Null
& $ff -y -i $env:RELOJ_SONG -filter_complex '[0:a]aresample=48000,asplit=2[s1][s2];[s1]atrim=end=29.94,asetpts=PTS-STARTPTS[a1];[s2]atrim=start=44.998095:end=61.70,asetpts=PTS-STARTPTS[a2];[a1][a2]acrossfade=d=0.18:c1=tri:c2=tri,atrim=duration=46.25,afade=t=out:st=44.55:d=0.56[out]' -map '[out]' -c:a pcm_f32le "$o/score.wav"
python cineloom.py --script presets/reloj_46.json --aspect 9:16 --bgm-file "$pwd/$o/score.wav" --bgm-volume 0.416 --fps 60 --shutter-angle 180 --shutter-samples 4 --workers 4 --web-copy --web-copy-mb 43 --out-name reloj46_release
& $ff -y -i "$o/score.wav" -i "$r/micro_sfx.wav" -filter_complex '[0:a]volume=-9.8dB[m];[m][1:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.81:level=0:latency=1' -c:a aac -b:a 256k -t 46.25 "$o/mix.m4a"
foreach ($suffix in @('', '_web')) {
    $movie = Get-ChildItem $r -Filter "*_1080p$suffix.mp4" | Select-Object -First 1
    & $ff -y -i $movie.FullName -i "$o/mix.m4a" -map 0:v -map 1:a -c copy -movflags +faststart "$o/reloj_46$suffix.mp4"
}
```

## 31 秒原版复现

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
