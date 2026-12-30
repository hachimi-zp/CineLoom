"""Compile short dialogue scripts into editable, seekable CineLoom scenes."""
import argparse
import json
import math
from pathlib import Path
import wave

import numpy as np

from src.audio.aligner import decode_mono_pcm
from src.audio.lip_sync import mouth_levels

ATLAS = "character_packs/tea/tea.png"
NAMES = ("Claude", "GPT", "DeepSeek")
HOLD = 2.85


def _member(name, pose):
    if name not in NAMES or pose not in ("calm", "reaction"):
        raise ValueError(f"角色或表情无效 {name} / {pose}")
    return dict(name=name, src=ATLAS, slot=NAMES.index(name), pose=pose)


def compile_story(story, voice_dir=None):
    if not isinstance(story, dict):
        raise ValueError("剧本应为 JSON 对象")
    title, panels = story.get("title"), story.get("panels")
    if not isinstance(title, str) or not title.strip() or not isinstance(panels, list) or not panels:
        raise ValueError("需要 title 和非空 panels 数组")
    scenes, audio = [], []
    for i, panel in enumerate(panels):
        line = panel.get("line", "") if isinstance(panel, dict) else ""
        if not isinstance(line, str) or not line.strip() or len(line.split("\n")) > 2:
            raise ValueError(f"第 {i+1} 格需要一至两行台词")
        who, others = panel.get("who"), panel.get("with", [])
        if not isinstance(others, list) or len(others) > 2 or any(n not in NAMES for n in others):
            raise ValueError("with 需要零至两名配角")
        names = others[:1] + [who] + others[1:]
        pose = panel.get("pose", "calm")
        cast = [_member(name, pose if name == who else panel.get("reaction", pose)) for name in names]
        if len(set(names)) != len(names):
            raise ValueError("同一格不能重复出场")
        stage = dict(layout="comic", title=title, cast=cast, speaker=names.index(who), line=line,
                     step=i+1, sfx=panel.get("sfx", ""), bubble=panel.get("bubble", "round"))
        hold = HOLD if (i+1) % 4 == 0 else 0
        if hold:
            stage["recap"] = hold
        if i == len(panels)-1:
            stage["footer"] = "关注我 · 下一幕继续"
        if voice_dir:
            pcm = decode_mono_pcm(Path(voice_dir) / f"{i}.mp3", 24000)
            active = np.flatnonzero(np.abs(pcm) > .005)
            if not len(active):
                raise ValueError(f"第 {i+1} 格配音为空")
            pcm = pcm[max(0,active[0]-720):active[-1]+1440]
            pcm = pcm*.82/max(.01, np.max(np.abs(pcm)))
            pcm = np.pad(pcm, (9600 if pose == "reaction" else 4800, 14400))
            pcm = np.pad(pcm, (0, (-len(pcm)) % 800))
            stage["levels"] = mouth_levels(pcm)
            duration = len(pcm)/24000
            audio.append(np.pad(pcm, (0, round(hold*24000))))
        else:
            duration = float(panel.get("seconds", max(2.3, len(line)/4.5+.5)))
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError("seconds 必须为正数")
        scenes.append(dict(scene_id="hybrid", chapter=f"{i+1} · {who}", duration_sec=round(duration+hold,6),
                           composition=dict(dialogue_stage=stage)))
    project = dict(title=title, audio_mode="dialogue", bgm_id="none", default_transition="none",
                   post_fx=dict(grain=0,vignette=False), hud=dict(minimal=True), scenes=scenes,
                   cover=dict(theme="comic_poster", title=title, cast=[_member("DeepSeek","reaction")]))
    return project, np.concatenate(audio) if audio else None


def export_pages(project, directory):
    """Use the same page layout as the player, without time or audio dependencies."""
    from .cover_builder import build_vertical_cover_html
    from .timeline import build_preview_timeline
    from ..renderer.browser import render_html_to_png
    _, scenes, _ = build_preview_timeline(project)
    outputs = []
    for scene in scenes:
        board = scene.composition["dialogue_stage"]
        if board.get("page"):
            cover = dict(project["cover"], panels=board["page"])
            html = build_vertical_cover_html({"cover": cover})
            path = directory / f"page-{len(outputs)+1:02d}.png"
            outputs.append(render_html_to_png(html, path, 1080, 1440))
    return outputs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--voice-dir", type=Path)
    parser.add_argument("--page-dir", type=Path, help="每四格输出一张 3:4 漫画页")
    args = parser.parse_args(argv)
    project, audio = compile_story(json.loads(args.story.read_text(encoding="utf8")), args.voice_dir)
    from .validator import validate_project
    errors = validate_project(project).errors
    if errors:
        parser.error(str(errors))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(project, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    if args.page_dir:
        for path in export_pages(project, args.page_dir):
            print(path)
    if audio is not None:
        with wave.open(str(args.output.with_suffix(".wav")), "wb") as f:
            f.setparams((1,2,24000,0,"NONE",""))
            f.writeframes((audio*32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
