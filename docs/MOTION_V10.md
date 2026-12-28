# V10 第一轮动效

用同一个五幕剧本对比快门。两条命令分别输出 10 秒、60fps 的竖屏片，封面和视频留在本地。

```bash
.venv/bin/python cineloom.py --script presets/motion_v10.json --snapshot --aspect both --fps 60 --shutter-angle 180
.venv/bin/python cineloom.py --script presets/motion_v10.json --aspect 9:16 --fps 60 --shutter-angle 0 --bgm-file none --out-name motion-sharp
.venv/bin/python cineloom.py --script presets/motion_v10.json --aspect 9:16 --fps 60 --shutter-angle 180 --shutter-samples 5 --bgm-file none --out-name motion-blur
```

## 观察位置

| 时间 | 60fps 帧号（从 0 计） | 画面 |
| --- | ---: | --- |
| 1 秒 | 60 | 横移卡片在 `100/100` 中点达到速度峰值，比较边缘拖影 |
| 2 秒 | 120 | `whip_pan_left` 向左甩镜 |
| 4 秒 | 240 | `whip_pan_right` 向右甩镜 |
| 6 秒 | 360 | `zoom_match` 推近硬切，第一帧应只含新卡片 |
| 8 秒 | 480 | `slide_match_up` 上推接力 |

## 用到自己的剧本

- 帧率可选 24、30、60，默认 30。快门角度可选 0–360°，曝光时长为 `角度 / 360 / fps` 秒。180° 在 60fps 下曝光约 8.33 毫秒。
- 默认只在动量转场窗口自动使用 180°。显式指定 0° 可关闭所有模糊。剧本顶层可设 `shutter_angle`、`shutter_samples`（3–8，默认 5），命令行优先。静止帧只画一次。自定义舞台需要持续采样时，设置正快门角度并在剧本或分幕上设 `force_blur: true`。
- 在**后一幕**写 `transition`。动量转场在切点两侧各使用 0.22 秒，短幕缩至相邻两幕较短时长的一半。甩镜和上推共享移动边界，推近在 1.38 倍切入下一幕的 0.78 倍，快门采样不跨越该硬切。
- 相机、路径、关键帧和运动分别使用 `camera.ease`、`path.ease`、`keyframes[].ease`、`motion.ease`。资产入退场可写 `enter_ease` 和 `exit_ease`。普通转场用分幕字段 `transition_ease`。
- 曲线可写 `85/100` 等双数字、`cubic-bezier(.85,0,0,1)` 或具名预设。对应关系为 `ae_snap`（100/100）、`ae_charge`（100/33）、`ae_glide`（33/100）、`ae_cue_out`（0/100）、`ae_drop_in`（100/0）。
- 浏览器调试可调用 `window.__renderShutterAt(t, frameIdx, shutterAngle, samples)`，读取 `window.__lastShutterSamples` 检查实际采样数。字幕与 HUD 只在帧中心更新。
