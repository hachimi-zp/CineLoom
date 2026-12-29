"""Deterministic short Foley transients on the absolute spatial timeline."""
from pathlib import Path
import wave

import numpy as np

from .aligner import decode_mono_pcm

RATE = 48000


def events(space, scenes):
    points = set()

    def add(t, kind):
        points.add((round(t*RATE), kind))

    for a, b in zip(space["keys"], space["keys"][1:]):
        if abs(a["x"]-b["x"])+abs(a["z"]-b["z"]) > 250 or abs(a["zoom"]-b["zoom"]) > .3:
            add(a["t"] + (b["t"]-a["t"])*.29, "sweep")
    for n in space["nodes"]:
        if n["kind"] == "model":
            add(n["open"], "sweep")
            add(n["close"]+.81, "impact")
        else:
            start, gap = {"portraits": (.25,.32), "cards": (.26,.15), "tree": (.4,.115), "bars": (.74,.19)}[n["kind"]]
            for i in range(len(n["items"])):
                add(n["at"]+start+i*gap, "tap" if n["kind"] != "bars" else "impact")
    for scene in scenes:
        title = ((scene.composition or {}).get("space_stage") or {}).get("title", "")
        for i in range(0,len(title),2):
            add(scene.start_sec+.045*i, "key")
    return sorted(points)


def foley(kind, seed):
    rng = np.random.default_rng(seed)
    duration = {"sweep": .63, "tap": .095, "key": .041, "impact": .17}[kind]
    t = np.arange(round(duration*RATE))/RATE
    noise = rng.standard_normal(len(t))
    if kind == "sweep":
        air = np.convolve(noise, np.hanning(65)/12, "same")
        return .31*air*np.sin(np.pi*t/duration)**3
    if kind == "impact":
        body = np.sin(2*np.pi*(218*t-330*t*t))
        return .47*(body+.12*noise)*np.exp(-31*t)*np.minimum(t*500,1)
    # Mechanical key clicks and softer panel taps use different decay times.
    click = np.diff(noise, prepend=0) if kind == "key" else np.convolve(noise, np.ones(9)/4,"same")
    return .12*click*np.exp(-8*t/duration)*np.minimum(t*3200,1)


def add_foley(mix, space, scenes):
    """Add the spatial cues to an existing mono or stereo timeline."""
    cfg = space["sound"]
    for pos, kind in events(space, scenes):
        if 0 <= pos < len(mix):
            fx = foley(kind, pos)[:len(mix)-pos]
            mix[pos:pos+len(fx)] += cfg.get("gain", 1)*(fx[:, None] if mix.ndim == 2 else fx)


def motion_track(space, bundle, directory: Path):
    cfg = (space or {}).get("sound", {})
    if not cfg.get("enabled") or not cfg.get("gain", 1):
        return bundle.voice_audio
    mix = np.zeros(round(RATE*bundle.total_dur))
    if bundle.voice_audio:
        speech = decode_mono_pcm(bundle.voice_audio, RATE)[:len(mix)]
        mix[:len(speech)] = speech
    add_foley(mix, space, bundle.timed_scenes)
    mix *= .94/max(.94, np.max(np.abs(mix)))
    path = directory / "motion.wav"
    with wave.open(str(path), "wb") as f:
        f.setparams((1,2,RATE,0,"NONE",""))
        f.writeframes((mix*32767).astype("<i2").tobytes())
    return path
