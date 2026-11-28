#!/usr/bin/env python3
"""Create Arabic narration, original procedural ambience/SFX, and mux them into manga MP4s.

Requires ffmpeg, ffprobe and espeak-ng. No cloud API, paid service, or downloaded music.
The narration text must be reviewed by a human; this script does not pretend OCR is a
reliable manga summarizer.
"""
from __future__ import annotations
import argparse, math, random, shutil, subprocess, tempfile, wave
from pathlib import Path
import struct

def run(cmd):
    subprocess.run(cmd, check=True)

def duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip()
    return float(out)

def synth_ambience(path: Path, seconds: float, sr: int = 24000):
    """Original low-volume cinematic drone with a slow pulse; no sampled material."""
    total = max(1, int(seconds * sr))
    rng = random.Random(731)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        chunk = 4096
        for start in range(0, total, chunk):
            frames = []
            for n in range(start, min(start + chunk, total)):
                t = n / sr
                pulse = 0.72 + 0.28 * math.sin(2 * math.pi * 0.075 * t)
                fade = min(1.0, t / 2.0, max(0.0, (seconds - t) / 2.0))
                base = (0.12 * math.sin(2*math.pi*55*t) +
                        0.075 * math.sin(2*math.pi*82.41*t) +
                        0.035 * math.sin(2*math.pi*110*t) +
                        0.012 * math.sin(2*math.pi*(220 + 2*math.sin(t))*t))
                v = int(max(-1, min(1, base * pulse * fade * 0.48)) * 32767)
                frames.extend((v, int(v * 0.94)))
            w.writeframes(struct.pack("<" + "h"*len(frames), *frames))

def synth_impacts(path: Path, seconds: float, sr: int = 24000):
    """Quiet procedural impact accents at scene intervals."""
    total = max(1, int(seconds * sr))
    rng = random.Random(99)
    events = [min(seconds-0.2, 1.0 + i * max(8.0, seconds/7)) for i in range(7)]
    events = [e for e in events if e > 0]
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        data = []
        for n in range(total):
            t = n / sr
            value = 0.0
            for event in events:
                x = t - event
                if 0 <= x < 0.65:
                    env = math.exp(-8*x)
                    value += env * (0.55*math.sin(2*math.pi*(78-35*x)*x) +
                                    0.12*(rng.random()*2-1))
            data.append(int(max(-1,min(1,value*0.25))*32767))
        w.writeframes(struct.pack("<"+"h"*len(data), *data))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--video-dir", default="output")
    p.add_argument("--text", default="narration_ar.txt")
    p.add_argument("--output-dir", default="output/final")
    p.add_argument("--voice-speed", type=int, default=125)
    a = p.parse_args()
    for tool in ("ffmpeg", "ffprobe", "espeak-ng"):
        if not shutil.which(tool):
            raise SystemExit(f"Missing dependency: {tool}")
    text = Path(a.text).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("Narration file is empty.")
    videos = sorted(Path(a.video_dir).glob("*.mp4"))
    if not videos:
        raise SystemExit(f"No MP4 files found in {a.video_dir}; render the PDF first.")
    outdir = Path(a.output_dir); outdir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="manga_audio_") as td:
        td = Path(td)
        voice = td / "narration.wav"
        run(["espeak-ng", "-v", "ar", "-s", str(a.voice_speed), "-a", "190", "-p", "48", "-g", "5", "-w", str(voice), text])
        for video in videos:
            length = duration(video)
            music = td / "ambience.wav"; sfx = td / "impacts.wav"
            synth_ambience(music, length); synth_impacts(sfx, length)
            target = outdir / f"{video.stem}_with_audio.mp4"
            # Narration is centered and clear; ambience and impact accents stay subtle.
            run(["ffmpeg","-hide_banner","-loglevel","error","-y",
                 "-i",str(video),"-i",str(voice),"-i",str(music),"-i",str(sfx),
                 "-filter_complex",
                 "[1:a]aresample=48000,highpass=f=100,lowpass=f=7800,"
                 "equalizer=f=2500:t=q:w=1:g=3,"
                 "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=5,"
                 "loudnorm=I=-16:TP=-1.5:LRA=7,asplit=2[vsc][vmix];"
                 "[2:a]volume=0.045,aresample=48000[m0];"
                 "[m0][vsc]sidechaincompress=threshold=0.025:ratio=8:attack=20:release=500[md];"
                 "[3:a]volume=0.07,aresample=48000[s];"
                 "[vmix][md][s]amix=inputs=3:duration=longest:dropout_transition=2,"
                 "alimiter=limit=0.95[a]",
                 "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac",
                 "-b:a","192k","-movflags","+faststart","-t",f"{length:.3f}",str(target)])
            if not target.exists() or target.stat().st_size == 0:
                raise RuntimeError(f"Failed to create {target}")
            print(f"Created {target} ({target.stat().st_size} bytes)")
if __name__ == "__main__":
    main()
