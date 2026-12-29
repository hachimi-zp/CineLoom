# V11 Spatial Atlas Production Recipe

Reference template derived directly from the verified flagship preset `presets/v11_ai_1000days_epic.json` (commit `c678b46`).

---

## 1. Bright 3-Beat `kinetic_trilogy` Opener (Scene 1 JSON)

```json
{
  "chapter": "奇点降临",
  "scene_id": "hybrid",
  "duration_sec": 12.36,
  "transition": "none",
  "composition": {
    "atlas_stage": {
      "world": "intro_singularity",
      "theme": "atlas_light",
      "show_grid": false,
      "caption_style": "outline",
      "timed_captions": [
        {"start": 0.5, "end": 4.97, "text": "2022 年底，一个极简的黑色对话框悄然上线。"},
        {"start": 4.97, "end": 8.329, "text": "谁也没想到，这一句简单的提问，"},
        {"start": 8.329, "end": 12.32, "text": "会把人类拖进算力史上最疯狂的一千天。"}
      ],
      "tilt_x_deg": 0,
      "yaw_deg": 0,
      "zoom": 1.0,
      "focus_node": ["singularity_prompt"],
      "nodes": [
        {
          "id": "singularity_prompt",
          "kind": "prompt_showcase",
          "full_bleed": true,
          "style": "kinetic_trilogy",
          "date_tag": "2022.11.30  ·  HELLO, WORLD",
          "prompt": "Hello, World — 写一首关于未来的诗",
          "beat1_end": 4.95,
          "beat2_end": 8.33,
          "total_dur": 12.36,
          "hero_title": "AI 混战 1000 天",
          "hero_subtitle": "15 个顶流模型如何改写算力史",
          "wx": 0, "wy": 0, "w": 1460, "h": 820, "at": 0.0
        }
      ]
    }
  },
  "sfx_events": [
    {"t": 0.30, "type": "whoosh_soft", "gain": 0.42},
    {"t": 1.30, "type": "ui_tick", "gain": 0.28},
    {"t": 2.30, "type": "ui_tick", "gain": 0.28},
    {"t": 3.90, "type": "shutter_snap", "gain": 0.50},
    {"t": 4.95, "type": "whoosh_soft", "gain": 0.48},
    {"t": 5.55, "type": "ui_tick", "gain": 0.26},
    {"t": 6.10, "type": "ui_tick", "gain": 0.26},
    {"t": 8.33, "type": "whoosh_soft", "gain": 0.52},
    {"t": 9.75, "type": "shutter_snap", "gain": 0.45}
  ]
}
```

Optional custom cards for Beat 2: pass `wave_models: [{"name": "...", "tag": "...", "color": "#...", "x": -0.34, "y": -0.25}, ...]`.

---

## 2. Approved Cover & Character Outfit Tokens

```json
"cover": {
  "theme": "spatial_poster",
  "title": "AI 混战 1000 天",
  "subtitle": "15 个顶流模型如何改写算力史",
  "cast": [
    {"title": "CLAUDE", "src": "character_packs/jp_daily/claude_school_think.png"},
    {"title": "DEEPSEEK", "src": "character_packs/jp_daily/deepseek_school_blazer.png"}
  ]
}
```

Verified preferred variants in `assets/character_packs/jp_daily/`:
- Claude: `claude_school_think.png` (glasses + knitted vest + book)
- Kimi: `kimi_casual.png` (navy prism hoodie + cream skirt)
- DeepSeek: `deepseek_school_blazer.png`
- GPT: `gpt_school_smile.png`
- Gemini: `gemini_casual_wave.png`
- Qwen: `qwen_school.png`

---

## 3. `Doubao-Seed-Audio-1.5` Voice Cloning (`reference_audio`)

When fixing a single act (e.g., changing `"Qwen"` → `"千问"`) without shifting voice timbre across acts:

```python
import base64, os, subprocess, requests, imageio_ffmpeg
from pathlib import Path
from src.config import reload_env

reload_env()
ff = imageio_ffmpeg.get_ffmpeg_exe()
subprocess.run([ff, "-y", "-i", "act1.wav", "-t", "10", "-b:a", "128k", "_ref_10s.mp3"], check=True)
data_url = f"data:audio/mp3;base64,{base64.b64encode(Path('_ref_10s.mp3').read_bytes()).decode('ascii')}"

resp = requests.post(
    f"{os.getenv('ARK_BASE_URL', 'https://ark.cn-beijing.volces.com/api/v3').rstrip('/')}/contents/generations",
    headers={"Authorization": f"Bearer {os.getenv('ARK_API_KEY', '').strip()}", "Content-Type": "application/json"},
    json={
        "model": os.getenv("ARK_AUDIO_MODEL", "doubao-seed-audio-1-5-261128").strip(),
        "content": [
            {
                "type": "text",
                "text": "严格保持参考音频的同一女声音色、温柔知性语调和略快利落的纪录片旁白语速"
                        "（干净录音棚纯人声、自然呼吸感、绝不要背景音乐），流畅朗读：“" + act_text + "”",
            },
            {"type": "audio_url", "role": "reference_audio", "audio_url": {"url": data_url}},
        ],
    },
    timeout=180,
)
resp.raise_for_status()
audio_url = resp.json()["content"]["audios"][0]["url"]
Path("act2.mp3").write_bytes(requests.get(audio_url, timeout=90).content)
```

Then normalize RMS to `act1.wav`, run `align_lines_to_audio(flat_lines, act2_wav, dur, align_mode="vad")`, stitch acts with `0.42s` gaps + `1.65s` tail, rebuild BGM synced to the exact act boundaries, and update `duration_sec` + `timed_captions`.

---

## 4. Production Render & Verification Commands

```bash
# 1. Static validation (must be 0 errors, 0 warnings)
.venv/bin/python cineloom.py --script presets/v11_ai_1000days_epic.json --validate --json

# 2. Fast visual self-check (16:9 keyframes + 3:4 cover)
.venv/bin/python cineloom.py --script presets/v11_ai_1000days_epic.json --snapshot --aspect 16:9 --out-name _snap_v11

# 3. Master 16:9 60fps 180° shutter render
.venv/bin/python cineloom.py \
  --script presets/v11_ai_1000days_epic.json \
  --audio /path/to/narration.wav \
  --bgm-file /path/to/bgm.wav \
  --bgm-volume 0.24 \
  --aspect 16:9 --fps 60 --shutter-angle 180 --shutter-samples 4 \
  --out-name v11_ai_1000days_epic_studio

# 4. Regression tests + SVG audit
.venv/bin/python -m unittest tests/test_spatial_atlas.py tests/test_skill_and_validator.py
.venv/bin/python cineloom.py --audit-svg
```
