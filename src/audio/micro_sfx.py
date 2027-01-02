"""Deterministic short Foley, timed by peak rather than clip start."""
from pathlib import Path
import subprocess
import wave

import numpy as np

from ..config import SFX_DIR

RATE = 48000
DURATIONS = dict(whoosh_fast=.24, whoosh_soft=.42, card_pop=.11, ui_tick=.045,
                 shutter_snap=.08, chime_hit=.35, sub_drop=.55, riser_short=.65)
FOLEY_DURATIONS = dict(paper_slide=.22, stamp_hit=.16)
EXPLICIT_FOLEY_KINDS = set(FOLEY_DURATIONS)


def _ease_centroid_u(ease_spec) -> float:
    """Return peak-velocity fraction u in (0, 1) for AE X/Y speed curves, matching web/stage/core.js."""
    if not ease_spec:
        return 0.5
    s = str(ease_spec).strip()
    aliases = {
        "ae_snap": (100.0, 100.0),
        "ae_charge": (100.0, 33.0),
        "ae_glide": (33.0, 100.0),
        "ae_cue_out": (0.0, 100.0),
        "ae_drop_in": (100.0, 0.0),
    }
    if s in aliases:
        x_val, y_val = aliases[s]
    elif "/" in s:
        parts = s.split("/", 1)
        try:
            x_val, y_val = float(parts[0]), float(parts[1])
        except ValueError:
            return 0.5
    else:
        return 0.5
    x1 = max(0.0, min(1.0, x_val / 100.0))
    x2 = max(0.0, min(1.0, 1.0 - y_val / 100.0))

    def _bz_x(p):
        m = 1.0 - p
        return 3.0 * m * m * p * x1 + 3.0 * m * p * p * x2 + p * p * p

    def _bz_y(p):
        m = 1.0 - p
        return 3.0 * m * p * p + p * p * p

    def _eval(u):
        lo, hi = 0.0, 1.0
        for _ in range(18):
            mid = (lo + hi) * 0.5
            if _bz_x(mid) < u:
                lo = mid
            else:
                hi = mid
        return _bz_y((lo + hi) * 0.5)

    best_u, best_v = 0.5, -1.0
    du = 0.02
    for step in range(4, 46):
        u = step * du
        v = abs(_eval(min(1.0, u + du * 0.5)) - _eval(max(0.0, u - du * 0.5))) / du
        if v > best_v:
            best_v = v
            best_u = u
    return round(best_u, 4)


def _camera_move_dynamics(prev_stop, curr_stop):
    """Compute normalized motion energy and expressive whoosh kind/gain from two camera stops."""
    dx = float(curr_stop.get("cam_x") or 0.0) - float(prev_stop.get("cam_x") or 0.0)
    dy = float(curr_stop.get("cam_y") or 0.0) - float(prev_stop.get("cam_y") or 0.0)
    dz = float(curr_stop.get("zoom") or 1.0) - float(prev_stop.get("zoom") or 1.0)
    dyaw = float(curr_stop.get("yaw_deg") or 0.0) - float(prev_stop.get("yaw_deg") or 0.0)
    dtilt = float(curr_stop.get("tilt_x_deg") or 0.0) - float(prev_stop.get("tilt_x_deg") or 0.0)
    arc = abs(float(curr_stop.get("arc") or 0.0))

    pan_e = (dx * dx + dy * dy) ** 0.5 / 420.0
    zoom_e = abs(dz) / 0.45
    turn_e = (abs(dyaw) / 14.0) + (abs(dtilt) / 18.0) + (arc / 80.0)
    energy = min(1.5, pan_e * 0.55 + zoom_e * 0.35 + turn_e * 0.45)

    sfx_override = str(curr_stop.get("sfx") or "auto").strip().lower()
    if sfx_override == "none":
        return None, 0.0, round(energy, 3)

    fast = curr_stop.get("ease") in ("100/100", "ae_snap")
    if sfx_override == "soft":
        kind, gain = "whoosh_soft", 0.20
    elif sfx_override == "medium":
        kind, gain = "whoosh_soft", 0.28
    elif sfx_override == "strong":
        kind, gain = ("whoosh_fast" if fast else "whoosh_soft"), 0.35
    else:
        if energy < 0.35:
            kind, gain = "whoosh_soft", round(0.17 + energy * 0.20, 3)
        elif energy < 0.72:
            kind, gain = "whoosh_soft", round(0.24 + (energy - 0.35) * 0.19, 3)
        else:
            kind = "whoosh_fast" if fast else "whoosh_soft"
            gain = round(min(0.36, 0.31 + (energy - 0.72) * 0.09), 3)

    if "sfx_gain" in curr_stop:
        gain = min(0.36, max(0.0, float(curr_stop["sfx_gain"])))
    return kind, gain, round(energy, 3)


def synthesize(kind):
    dur = DURATIONS[kind] if kind in DURATIONS else FOLEY_DURATIONS[kind]
    t = np.arange(round(RATE * dur)) / RATE
    u = t / dur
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
    elif kind == "paper_slide":
        smooth = np.convolve(noise, np.hanning(11), mode="same")
        hi_diff = np.diff(smooth, prepend=smooth[0]) * 3.8
        y = (0.35 * smooth + 0.65 * hi_diff) * (np.sin(np.pi * u) ** 1.6) * np.exp(-3.2 * t)
    elif kind == "stamp_hit":
        body = np.sin(tau * (165 * t - 260 * t * t)) * np.exp(-26 * t)
        click = noise * np.exp(-95 * t)
        y = 0.72 * body + 0.28 * click
    else:
        y = (np.sin(tau*(130*t+580*t*t))+.2*noise)*u**3
    y *= np.minimum(1, t/.003)*np.minimum(1, (t[-1]-t)/.012)
    y *= .48 / np.max(np.abs(y))
    return np.column_stack((y, .94*y)).astype(np.float32)


def load_clip(name, root=SFX_DIR):
    if name in DURATIONS or name in FOLEY_DURATIONS:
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


def _filter_transitions_only(events, min_gap_sec=2.2, audit=None, *, explicit_foley=False, silence_windows=()):
    """Keep smooth transition/camera whooshes spaced at least min_gap_sec apart, honoring silence windows."""
    allowed = {"whoosh_fast", "whoosh_soft"}
    kept = []
    last_whoosh_idx = None
    last_whoosh_rec = None
    norm = []
    for item in events:
        if len(item) == 3:
            t, kind, gain = item
            meta = {}
        else:
            t, kind, gain, meta = item
        norm.append((float(t), kind, float(gain), dict(meta or {})))

    for t, kind, gain, meta in sorted(norm, key=lambda x: (x[0], -x[2])):
        record = dict(at=t, sound=kind, gain=gain, reason="not_transition")
        if meta:
            for mk in ("source", "motion_energy", "centroid_u"):
                if mk in meta:
                    record[mk] = meta[mk]
        if audit is not None:
            audit.append(record)

        is_explicit_foley = bool((explicit_foley or meta.get("ink_foley")) and meta.get("explicit")
                                 and kind in EXPLICIT_FOLEY_KINDS)
        if kind not in allowed and not is_explicit_foley:
            continue

        if not meta.get("explicit") and silence_windows:
            hit_win = next((w for w in silence_windows if w["start"] <= t <= w["end"]), None)
            if hit_win is not None:
                record.update(reason="silence_window", window_reason=hit_win.get("reason", "silence_window"))
                continue

        capped = min(float(gain), 0.36)
        if is_explicit_foley:
            record.update(reason="kept_explicit_foley", output_gain=capped)
            kept.append((t, kind, capped))
            continue

        if last_whoosh_idx is not None and (t - kept[last_whoosh_idx][0]) < min_gap_sec:
            if capped > kept[last_whoosh_idx][2]:
                if last_whoosh_rec is not None:
                    last_whoosh_rec.update(reason="replaced_by_louder", merged_at=t)
                kept.pop(last_whoosh_idx)
            else:
                record.update(reason="within_gap", merged_at=kept[last_whoosh_idx][0])
                continue
        record.update(reason="kept", output_gain=capped)
        last_whoosh_rec = record
        last_whoosh_idx = len(kept)
        kept.append((t, kind, capped))
    return kept


def collect_events(scenes, subtitles=(), project=None, audit=None):
    from ..engine.timeline import _resolve_trigger_time
    events = []
    project = project or {}
    mode = str(project.get("micro_sfx_mode") or "full").strip().lower()
    transitions_only = mode in ("transitions_only", "transitions", "transition")
    proj_dynamics = bool(project.get("sfx_dynamics", False))
    explicit_foley = bool(project.get("explicit_foley", False))
    silence_windows = []
    for sw in project.get("sfx_silence_windows", []) or []:
        if isinstance(sw, dict) and "start" in sw and "end" in sw:
            silence_windows.append(dict(start=float(sw["start"]), end=float(sw["end"]), reason=str(sw.get("reason") or "silence_window")))

    def add(t, kind, gain=.48, meta=None):
        events.append((float(t), kind, float(gain), meta or {}))

    def explicit(items, start, end, subs):
        for item in items:
            t = start+float(item["t"]) if "t" in item else _resolve_trigger_time(item, start, end, subs)
            add(t, item["type"], item.get("gain", .7), {"explicit": True, "source": "explicit"})

    if scenes:
        explicit(project.get("sfx_events", []), 0, scenes[-1].end_sec, subtitles)
    for sc in scenes:
        a, b = sc.start_sec, sc.end_sec
        comp = sc.composition or {}
        kind = sc.transition or sc.params.get("transition") or project.get("default_transition")
        if sc.index and kind in ("whip_pan_left", "whip_pan_right", "slide_match_up", "zoom_match", "diagonal_slash"):
            add(a, "shutter_snap" if kind in ("zoom_match", "diagonal_slash") else "whoosh_fast", .48, {"source": "scene_transition"})
        elif transitions_only and sc.index > 0:
            add(a, "whoosh_soft", .32, {"source": "scene_transition"})
        board = comp.get("spatial_board") or {}
        if not transitions_only:
            for n in board.get("nodes", []):
                if a <= n["enter"] < b:
                    add(n["enter"], "ui_tick" if n["kind"] == "timeline_node" else "card_pop")
        for k in board.get("track", []):
            if a <= k["start"] < b and k["end"] > k["start"]:
                fast = k["ease"] in ("100/100", "ae_snap")
                add((k["start"] + k["end"])/2, "whoosh_fast" if fast else "whoosh_soft", .34, {"source": "board_camera"})
        atlas = comp.get("atlas_stage") or {}
        if atlas.get("explicit_foley"):
            explicit_foley = True
        raw_scenes = project.get("scenes", [])
        raw_scene = raw_scenes[sc.index] if sc.index < len(raw_scenes) else {}
        if any(src.get("explicit_foley") is True for src in (project, raw_scene, sc.params, comp, atlas)):
            for node in atlas.get("nodes", []):
                for mark in node.get("ink_marks", []):
                    if mark.get("sfx") == "paper_slide" and a <= mark["start"] < b:
                        add(mark["start"], mark["sfx"], mark["sfx_gain"],
                            {"explicit": True, "ink_foley": True, "source": "ink_marks"})
        for sw in atlas.get("sfx_silence_windows", []) or []:
            if isinstance(sw, dict) and "start" in sw and "end" in sw:
                silence_windows.append(dict(start=float(sw["start"]), end=float(sw["end"]), reason=str(sw.get("reason") or "silence_window")))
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
        use_dynamics = proj_dynamics or bool(atlas.get("sfx_dynamics", False))
        track = atlas.get("track", [])
        for idx, k in enumerate(track):
            if a <= k["start"] < b and k["end"] > k["start"]:
                prev_stop = track[idx - 1] if idx > 0 else k
                stop_has_override = ("sfx" in k or "sfx_gain" in k)
                if use_dynamics or stop_has_override:
                    dyn_kind, dyn_gain, energy = _camera_move_dynamics(prev_stop, k)
                    cu = _ease_centroid_u(k.get("ease"))
                    peak_t = k["start"] + (k["end"] - k["start"]) * cu
                    if dyn_kind is None:
                        if audit is not None:
                            audit.append(dict(at=peak_t, sound="whoosh_soft", gain=0.0, reason="stop_muted", source="atlas_camera", motion_energy=energy, centroid_u=cu))
                        continue
                    add(peak_t, dyn_kind, dyn_gain, {"source": "atlas_camera", "motion_energy": energy, "centroid_u": cu})
                else:
                    fast = k.get("ease") in ("100/100", "ae_snap")
                    add((k["start"] + k["end"])/2, "whoosh_fast" if fast else "whoosh_soft", .36, {"source": "atlas_camera"})
        for source in (sc.params, comp):
            explicit(source.get("sfx_events", []), a, b, [s for s in subtitles if s.scene_index == sc.index])
    if transitions_only:
        return _filter_transitions_only(events, audit=audit, explicit_foley=explicit_foley, silence_windows=silence_windows)
    if audit is not None:
        audit.extend(dict(at=t, sound=k, gain=g, reason="kept", output_gain=g) for t, k, g, _ in sorted(events, key=lambda x: (x[0], -x[2])))
    return [(t, k, g) for t, k, g, _ in sorted(events, key=lambda x: (x[0], -x[2]))]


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
