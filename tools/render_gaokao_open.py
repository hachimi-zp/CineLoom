"""Rebuild the 20 s V14 opening from the clean voice and score."""
from pathlib import Path
import subprocess
import sys
import tempfile

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as folder:
        dry = Path(folder) / "intro.flac"
        score = Path(folder) / "score.flac"
        for name, dest, end in [("voice", dry, 18.45), ("score", score, 20)]:
            audio = f"atrim=end={end},afade=t=out:st={end-.35}:d=0.35,apad=whole_dur=20"
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i",
                            f"episodes/gaokao/{name}.flac", "-af", audio, "-t", "20", str(dest)],
                           cwd=ROOT, check=True)
        subprocess.run([sys.executable, "cineloom.py", "--script", "presets/v14_gaokao_open.json",
                        "--aspect", "16:9", "--fps", "60", "--shutter-angle", "180", "--shutter-samples", "4",
                        "--audio", str(dry), "--bgm-file", str(score), "--bgm-volume", "0.40",
                        "--out-name", "gaokao14", *sys.argv[1:]], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
