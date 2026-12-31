"""Deterministic short Foley, timed by peak rather than clip start."""
from pathlib import Path
import subprocess
import wave

import numpy as np

from ..config import SFX_DIR

RATE = 48000
DURATIONS = dict(whoosh_fast=.24, whoosh_soft=.42, card_pop=.11, ui_tick=.045,
                 shutter_snap=.08, chime_hit=.35, sub_drop=.55, riser_short=.65)


def synthesize(kind):
    t = np.arange(round(RATE * DURATIONS[kind])) / RATE
    u = t / DURATIONS[kind]
    rng = np.random.default_rng(81)
    noise = np.convolve(rng.normal(size=len(t)), np.hanning(21), mode="same")
    tau = 2*np.pi
    if kind.startswith("whoosh"):
        smooth = np.convolve(noise, np.hanning(55 if kind == "whoosh_soft" else 22), mode="same")
        y = smooth * np.sin(np.pi*u)**3
    elif kind == "card_pop":
        y = np.sin(tau*(510*t-1500*t*t)) * np.exp(-39*t)
    elif kind == "ui_tick":
        y = (np.sin(tau*1450*t)+.23*noise)*np.exp(-139*t)
    elif kind == "shutter_snap":
        y = noise*(np.exp(-112*t)+.72*np.exp(-220*abs(t-.031)))
    elif kind == "chime_hit":
        y = (np.sin(tau*830*t)+.23*np.sin(tau*1664*t))*np.exp(-10*t)
    elif kind == "sub_drop":
        y = np.sin(tau*(110*t-74*t*t))*np.exp(-7*t)
    else:
        y = (np.sin(tau*(130*t+580*t*t))+.2*noise)*u**3
    y *= np.minimum(1, t/.003)*np.minimum(1, (t[-1]-t)/.012)
    y *= .48 / np.max(np.abs(y))
    return np.column_stack((y, .94*y)).astype(np.float32)


def load_clip(name, root=SFX_DIR):
    if name in DURATIONS:
        return synthesize(name)
    import imageio_ffmpeg
    path = Path(root) / name
    if (path.name != name or path.is_symlink() or not path.is_file()
            or path.suffix.lower() not in (".wav", ".mp3")):
        raise ValueError(f"无效的本地音效 {name}")
    raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin",
                                   "-i", str(path), "-t", "10", "-ar", str(RATE), "-ac", "2",
                                   "-f", "f32le", "-"], timeout=30)
    clip = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    if not len(clip) or not np.isfinite(clip).all():
        raise ValueError(f"音效数据异常 {name}")
    return clip * (.48 / max(1e-6, float(np.max(np.abs(clip)))))


def align_sfx_peak(clip, seconds):
    """Index for placing the clip; negative offsets trim preroll at frame zero."""
    energy = np.sum(clip.astype(float)**2, axis=1)
    peak = np.argmax(np.convolve(energy, np.ones(min(96, len(energy))), mode="same"))
    return round(seconds * RATE) - int(peak)


def _filter_transitions_only(events, min_gap_sec=2.2, audit=None):
    """Keep only smooth transition whooshes spaced at least min_gap_sec apart."""
    allowed = {"whoosh_fast", "whoosh_soft"}
    kept = []
    last = None
    for t, kind, gain in sorted(events, key=lambda x: (x[0], -x[2])):
        record = dict(at=t, sound=kind, gain=gain, reason="not_transition")
        if audit is not None:
            audit.append(record)
        if kind not in allowed:
            continue
        capped = min(float(gain), 0.36)
        if kept and (t - kept[-1][0]) < min_gap_sec:
            if capped > kept[-1][2]:
                last.update(reason="replaced_by_louder", merged_at=t)
                kept.pop()
            else:
                record.update(reason="within_gap", merged_at=kept[-1][0])
                continue
        record.update(reason="kept", output_gain=capped)
        last = record
        kept.append((t, kind, capped))
    return kept


def collect_events(scenes, subtitles=(), project=None, audit=None):
    from ..engine.timeline import _resolve_trigger_time
    events = []
    project = project or {}
    mode = str(project.get("micro_sfx_mode") or "full").strip().lower()
    transitions_only = mode in ("transitions_only", "transitions", "transition")

    def add(t, kind, gain=.48):
        events.append((float(t), kind, float(gain)))

    def explicit(items, start, end, subs):
        for item in items:
            t = start+float(item["t"]) if "t" in item else _resolve_trigger_time(item, start, end, subs)
            add(t, item["type"], item.get("gain", .7))

    if scenes:
        explicit(project.get("sfx_events", []), 0, scenes[-1].end_sec, subtitles)
    for sc in scenes:
        a, b = sc.start_sec, sc.end_sec
        comp = sc.composition or {}
        kind = sc.transition or sc.params.get("transition") or project.get("default_transition")
        if sc.index and kind in ("whip_pan_left", "whip_pan_right", "slide_match_up", "zoom_match", "diagonal_slash"):
            add(a, "shutter_snap" if kind in ("zoom_match", "diagonal_slash") else "whoosh_fast")
        elif transitions_only and sc.index > 0:
            add(a, "whoosh_soft", .32)
        board = comp.get("spatial_board") or {}
        if not transitions_only:
            for n in board.get("nodes", []):
                if a <= n["enter"] < b:
                    add(n["enter"], "ui_tick" if n["kind"] == "timeline_node" else "card_pop")
        for k in board.get("track", []):
            if a <= k["start"] < b and k["end"] > k["start"]:
                fast = k["ease"] in ("100/100", "ae_snap")
                add((k["start"] + k["end"])/2, "whoosh_fast" if fast else "whoosh_soft", .34)
        atlas = comp.get("atlas_stage") or {}
        if not transitions_only:
            for n in atlas.get("nodes", []):
                if a <= n["enter"] < b:
                    if n.get("fast_hook") and n["kind"] == "prompt_showcase":
                        add(n["enter"], "shutter_snap", .67)
                        continue
                    sfx_kind = "sub_drop" if n["kind"] in ("voxel_stack", "gpu_prop") else (
                        "ui_tick" if n["kind"] == "bracket_node" else "card_pop"
                    )
                    add(n["enter"], sfx_kind, .42 if sfx_kind == "sub_drop" else .52)
                elim_t = n.get("eliminated_abs")
                if elim_t is not None and a <= elim_t < b:
                    add(elim_t, "shutter_snap", .44)
            for action in atlas.get("motion", []):
                if a <= action["start"] < b:
                    if action["type"] in ("read", "explode"):
                        add(action["start"] + action["ramp"] / 2, "whoosh_soft", .28)
                        add(action["end"] - action["ramp"] / 2, "whoosh_soft", .23)
                        add(action["start"] + action["ramp"], "ui_tick", .29)
                    elif action["type"] == "resize":
                        add((action["start"] + action["end"]) / 2, "shutter_snap", .28)
        for k in atlas.get("track", []):
            if a <= k["start"] < b and k["end"] > k["start"]:
                fast = k.get("ease") in ("100/100", "ae_snap")
                add((k["start"] + k["end"])/2, "whoosh_fast" if fast else "whoosh_soft", .36)
        for source in (sc.params, comp):
            explicit(source.get("sfx_events", []), a, b, [s for s in subtitles if s.scene_index == sc.index])
    if transitions_only:
        return _filter_transitions_only(events, audit=audit)
    if audit is not None:
        audit.extend(dict(at=t, sound=k, gain=g, reason="kept", output_gain=g) for t,k,g in sorted(events))
    return sorted(events)


def project_effects(project, bundle, directory, enabled=True, audit=None):
    """Keep the dry voice separate for lip sync, ducking and voice processing."""
    if not enabled or not project.get("micro_sfx", True):
        return None
    space = project.get("space") or {}
    sound = space.get("sound", {})
    spatial = sound.get("enabled") and sound.get("gain", 1)
    events = collect_events(bundle.timed_scenes, bundle.subtitles, project, audit=audit)
    if not events and not spatial:
        return None
    return render_track(events, bundle.total_dur, directory / "micro_sfx.wav",
                        space=space if spatial else None, scenes=bundle.timed_scenes)


def render_track(events, duration, path, root=SFX_DIR, *, space=None, scenes=()):
    track = np.zeros((round(duration*RATE), 2), np.float32)
    if space:
        from .motion_fx import add_foley
        add_foley(track, space, scenes)
    clips = {}
    for t, name, gain in events:
        if name not in clips:
            clips[name] = load_clip(name, root)
        clip = clips[name]
        offset = align_sfx_peak(clip, t)
        left, right = max(0, offset), min(len(track), offset+len(clip))
        if right > left:
            track[left:right] += clip[left-offset:right-offset]*gain
    track *= .88 / max(.88, float(np.max(np.abs(track))))
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", ""))
        out.writeframes((track*32767).astype("<i2").tobytes())
    return path
