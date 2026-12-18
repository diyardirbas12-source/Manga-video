#!/usr/bin/env python3
"""Cinematic post-production for the original 3D romance short.

Builds an original, royalty-free procedural score and foley, creates Arabic
title plates, applies a restrained film grade, editorial transitions, letterbox,
grain and vignette, then validates the final H.264/AAC master.
"""
from __future__ import annotations

import argparse
import glob
import math
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, features

FPS = 24
POSTPRODUCTION_VERSION = "cinematic-cut-v3-canva-endcard"
WIDTH, HEIGHT = 960, 540
SR = 48000
DURATION = 30.0
FINAL_DURATION = 31.90

def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)

def probe_duration(path: Path) -> float:
    return float(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip())

def probe_dimensions(path: Path) -> tuple[int, int]:
    import json
    payload = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "json", str(path)
    ], text=True)
    streams = json.loads(payload).get("streams", [])
    if not streams:
        raise RuntimeError(f"No video stream found in {path}")
    width, height = int(streams[0]["width"]), int(streams[0]["height"])
    if width < 640 or height < 360:
        raise RuntimeError(f"Unexpectedly small source dimensions: {width}x{height}")
    return width, height

def midi(n: int) -> float:
    return 440.0 * (2.0 ** ((n - 69) / 12.0))

def add_piano(left: np.ndarray, right: np.ndarray, start: float,
              seconds: float, frequency: float, amplitude: float) -> None:
    i0 = max(0, int(start * SR))
    count = min(int(seconds * SR), len(left) - i0)
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float64) / SR
    attack = 1.0 - np.exp(-t * 95.0)
    envelope = attack * np.exp(-t * 3.7)
    # A soft felt-piano-like strike: a clear fundamental, slightly detuned
    # harmonics and a quick high-frequency decay.
    tone_l = (
        np.sin(2 * np.pi * frequency * t) +
        0.28 * np.sin(2 * np.pi * frequency * 2.003 * t + 0.08) * np.exp(-t * 2.2) +
        0.085 * np.sin(2 * np.pi * frequency * 3.97 * t + 0.23) * np.exp(-t * 5.2)
    )
    tone_r = (
        np.sin(2 * np.pi * frequency * 1.0015 * t + 0.025) +
        0.25 * np.sin(2 * np.pi * frequency * 2.0 * t + 0.18) * np.exp(-t * 2.4) +
        0.075 * np.sin(2 * np.pi * frequency * 4.01 * t + 0.31) * np.exp(-t * 5.0)
    )
    left[i0:i0 + count] += amplitude * tone_l * envelope
    right[i0:i0 + count] += amplitude * tone_r * envelope

def add_thud(left: np.ndarray, right: np.ndarray, start: float,
             strength: float = 1.0, duration: float = 0.22) -> None:
    i0 = max(0, int(start * SR))
    count = min(int(duration * SR), len(left) - i0)
    if count <= 0:
        return
    t = np.arange(count, dtype=np.float64) / SR
    env = np.exp(-t * 21.0)
    body = np.sin(2 * np.pi * (68.0 - 20.0 * t) * t) * env
    click = np.sin(2 * np.pi * 1350.0 * t) * np.exp(-t * 75.0)
    hit = strength * (0.18 * body + 0.035 * click)
    left[i0:i0 + count] += hit
    right[i0:i0 + count] += hit * 0.91

def add_whoosh(left: np.ndarray, right: np.ndarray, start: float,
               strength: float = 1.0, duration: float = 0.85,
               seed: int = 0) -> None:
    i0 = max(0, int(start * SR))
    count = min(int(duration * SR), len(left) - i0)
    if count <= 0:
        return
    rng = np.random.default_rng(seed)
    t = np.arange(count, dtype=np.float64) / SR
    noise = rng.standard_normal(count)
    # Smooth the random signal enough to feel like air rather than static.
    smooth = np.convolve(noise, np.ones(97, dtype=np.float64) / 97.0, mode="same")
    rise = np.sin(np.clip(t / duration, 0, 1) * np.pi) ** 1.4
    low = np.sin(2 * np.pi * (52.0 + 26.0 * t / duration) * t)
    sweep = strength * rise * (0.13 * smooth + 0.045 * low)
    left[i0:i0 + count] += sweep
    right[i0:i0 + count] += np.roll(sweep, 620) * 0.96

def make_original_score(path: Path, seconds: float = DURATION) -> None:
    total = int(seconds * SR)
    left = np.zeros(total, dtype=np.float64)
    right = np.zeros(total, dtype=np.float64)
    rng = np.random.default_rng(20261216)

    # D minor add9 -> B-flat major7 -> F add9 -> C sus2.
    # The score starts intimate, opens at the offer, thins at rejection,
    # then resolves without a triumphant cadence.
    progressions = [
        [midi(50), midi(57), midi(62), midi(64), midi(65)],
        [midi(46), midi(53), midi(57), midi(62), midi(65)],
        [midi(41), midi(48), midi(53), midi(55), midi(60)],
        [midi(48), midi(55), midi(60), midi(62), midi(67)],
    ]
    pattern = [0, 2, 3, 4, 3, 2, 1, 2]
    for bar, chord in enumerate(progressions):
        start = bar * 7.5
        count = int(7.5 * SR)
        i0 = int(start * SR)
        t = np.arange(count, dtype=np.float64) / SR
        fade_in = np.clip(t / 1.0, 0.0, 1.0)
        fade_out = np.clip((7.5 - t) / 1.3, 0.0, 1.0)
        pad_env = np.minimum(fade_in, fade_out) ** 0.7
        pad_l = np.zeros(count, dtype=np.float64)
        pad_r = np.zeros(count, dtype=np.float64)
        for k, frequency in enumerate(chord[:4]):
            phase = 0.09 * k
            pad_l += np.sin(2 * np.pi * frequency * t + phase)
            pad_l += 0.18 * np.sin(2 * np.pi * frequency * 2.0 * t + phase)
            pad_r += np.sin(2 * np.pi * frequency * 1.001 * t + phase + 0.04)
            pad_r += 0.16 * np.sin(2 * np.pi * frequency * 2.0 * t + phase + 0.1)
        pad_gain = (0.012 if bar != 2 else 0.009)
        left[i0:i0 + count] += pad_l * pad_env * pad_gain
        right[i0:i0 + count] += pad_r * pad_env * pad_gain

        # Gentle eighth-note piano arpeggio with space between each strike.
        for step in range(20):
            note_index = pattern[step % len(pattern)]
            note_start = start + step * 0.375
            amp = 0.105 if bar != 2 else 0.075
            add_piano(left, right, note_start, 0.84, chord[note_index], amp)

    # A sparse upper-register motif enters after the refusal; no vocals or
    # sampled melody are used.
    melody = [
        (15.5, 74, 0.052), (16.25, 72, 0.048), (17.1, 69, 0.045),
        (18.2, 67, 0.043), (20.1, 65, 0.040), (22.0, 62, 0.038),
        (24.0, 69, 0.043), (25.3, 65, 0.039), (26.4, 62, 0.036),
    ]
    for start, note, amp in melody:
        add_piano(left, right, start, 1.15, midi(note), amp)

    # Rain bed: narrow, gentle high-frequency texture, not broadband hiss.
    rain = rng.standard_normal(total)
    rain_hp = rain - 0.91 * np.roll(rain, 1)
    rain_hp[:1] = 0.0
    rain_env = np.ones(total, dtype=np.float64)
    rain_env[:int(1.0 * SR)] *= np.linspace(0.0, 1.0, int(1.0 * SR))
    rain_env[-int(2.0 * SR):] *= np.linspace(1.0, 0.0, int(2.0 * SR))
    rain_bed = rain_hp * rain_env * 0.009
    left += rain_bed
    right += np.roll(rain_bed, 1450) * 0.95

    # Footsteps are placed to the approach and the final walk-away only.
    for index, when in enumerate(np.arange(0.75, 4.65, 0.62)):
        add_thud(left, right, float(when), 0.64 if index % 2 == 0 else 0.52)
    for index, when in enumerate(np.arange(23.55, 28.15, 0.66)):
        add_thud(left, right, float(when), 0.68 if index % 2 == 0 else 0.55)

    # Subtle edit swells, two distant heart-like low pulses at the refusal,
    # and a final soft impact as the rose is left behind.
    for i, when in enumerate((7.25, 12.25, 18.5, 21.15)):
        add_whoosh(left, right, when, 0.75 if i != 2 else 0.55, 0.72, 80 + i)
    add_thud(left, right, 15.55, 0.62, 0.32)
    add_thud(left, right, 15.92, 0.48, 0.32)
    add_thud(left, right, 20.95, 0.72, 0.28)

    # Gentle master fades, peak ceiling and stereo width.
    fade_in = np.clip(np.arange(total) / (SR * 1.25), 0.0, 1.0)
    fade_out = np.clip((seconds - np.arange(total) / SR) / 2.2, 0.0, 1.0)
    envelope = np.minimum(fade_in, fade_out)
    left *= envelope
    right *= envelope
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-8)
    gain = min(1.0, 0.82 / peak)
    stereo = np.stack((left * gain, right * gain), axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(SR)
        out.writeframes(pcm.tobytes())

def find_arabic_font() -> str:
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    found = glob.glob("/usr/share/fonts/**/*Arabic*.ttf", recursive=True)
    if found:
        return found[0]
    raise RuntimeError("No Arabic-capable font found; install fonts-noto-core.")

def draw_title_plate(path: Path, title: str, subtitle: str, closing: bool = False) -> None:
    scale = HEIGHT / 540.0
    px = lambda value: int(round(value * scale))
    image = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image, "RGBA")
    # Low-opacity lower-third panel and fine brass rules: the image remains
    # visible, while the text gets consistent contrast on every shot.
    y0, y1 = ((px(285), px(488)) if not closing else (px(190), px(440)))
    for y in range(y0, y1):
        alpha = int(8 + 68 * math.sin(math.pi * (y - y0) / (y1 - y0)))
        draw.line((px(90), y, WIDTH - px(90), y), fill=(2, 7, 13, alpha))
    gold = (207, 169, 105, 235)
    draw.line((px(300), y0 + px(18), WIDTH - px(300), y0 + px(18)), fill=gold, width=max(1, px(2)))
    draw.line((px(340), y1 - px(17), WIDTH - px(340), y1 - px(17)), fill=(207, 169, 105, 150), width=max(1, px(1)))

    font_path = find_arabic_font()
    if not features.check_feature("raqm"):
        raise RuntimeError("Pillow RAQM is required for correctly shaped Arabic title text.")
    title_font = ImageFont.truetype(font_path, px(54 if not closing else 48))
    sub_font = ImageFont.truetype(font_path, px(24))
    small_font = ImageFont.truetype(font_path, px(18))
    center_y = (y0 + y1) // 2
    draw.text((WIDTH // 2, center_y - px(10)), title, font=title_font,
              fill=(248, 242, 229, 255), anchor="mm",
              direction="rtl", language="ar",
              stroke_width=max(1, px(1)), stroke_fill=(0, 0, 0, 120))
    draw.text((WIDTH // 2, center_y + px(52)), subtitle, font=sub_font,
              fill=(218, 198, 161, 245), anchor="mm",
              direction="rtl", language="ar")
    draw.text((WIDTH // 2, y0 - px(3) if not closing else y0 - px(12)),
              "A SHORT FILM" if not closing else "THE LAST ROSE",
              font=small_font, fill=(225, 222, 214, 215), anchor="mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)

def draw_closing_card(path: Path) -> None:
    """Render a full-frame closing slate matching the Canva title-card direction."""
    width, height = 1280, 720
    yy, xx = np.mgrid[0:height, 0:width]
    blend = xx / max(1, width - 1)
    radial = np.exp(-(((xx - 930) / 520) ** 2 + ((yy - 360) / 420) ** 2))
    base = np.zeros((height, width, 3), dtype=np.uint8)
    base[:, :, 0] = np.clip(5 + 9 * blend + 25 * radial, 0, 255)
    base[:, :, 1] = np.clip(11 + 16 * blend + 38 * radial, 0, 255)
    base[:, :, 2] = np.clip(19 + 27 * blend + 50 * radial, 0, 255)
    image = Image.fromarray(base, "RGB").convert("RGBA")
    draw = ImageDraw.Draw(image, "RGBA")
    for x in range(-120, width + 160, 74):
        draw.line((x, 0, x - 115, height), fill=(171, 203, 218, 24), width=2)
    draw.rectangle((26, 26, width - 26, height - 26), outline=(216, 187, 144, 78), width=2)
    draw.line((285, 420, 230, 620), fill=(75, 118, 83, 255), width=11)
    draw.polygon([(266, 495), (177, 456), (184, 520)], fill=(61, 105, 72, 255))
    draw.polygon([(255, 530), (345, 486), (335, 545)], fill=(75, 126, 80, 255))
    draw.ellipse((160, 225, 355, 420), fill=(143, 34, 45, 255))
    draw.ellipse((183, 247, 339, 402), fill=(185, 48, 57, 255))
    draw.ellipse((206, 266, 320, 382), fill=(220, 73, 75, 255))
    draw.arc((217, 276, 311, 370), 25, 300, fill=(246, 135, 120, 255), width=9)
    draw.arc((177, 240, 344, 414), 205, 345, fill=(239, 106, 101, 220), width=7)
    font_path = find_arabic_font()
    if not features.check_feature("raqm"):
        raise RuntimeError("Pillow RAQM is required for correctly shaped Arabic title text.")
    title_font = ImageFont.truetype(font_path, 82)
    sub_font = ImageFont.truetype(font_path, 29)
    small_font = ImageFont.truetype(font_path, 18)
    draw.text((850, 255), "حكاية قصيرة", font=small_font, fill=(197, 158, 111, 240), anchor="mm", direction="rtl", language="ar")
    draw.line((620, 310, 1080, 310), fill=(197, 158, 111, 170), width=2)
    draw.text((850, 390), "وردة في المطر", font=title_font, fill=(248, 242, 229, 255), anchor="mm", direction="rtl", language="ar", stroke_width=1, stroke_fill=(0, 0, 0, 120))
    draw.text((850, 475), "قصة عن الحب والصمت والرحيل", font=sub_font, fill=(207, 198, 184, 255), anchor="mm", direction="rtl", language="ar")
    draw.text((850, 570), "A STORY TOLD IN SILENCE", font=small_font, fill=(143, 154, 164, 235), anchor="mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)

def finalize(source: Path, destination: Path) -> None:
    global WIDTH, HEIGHT
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing required program: {tool}")
    if not source.exists() or source.stat().st_size < 500_000:
        raise RuntimeError(f"Base render is missing or unexpectedly small: {source}")
    WIDTH, HEIGHT = probe_dimensions(source)
    print("SOURCE_MASTER_DIMENSIONS", f"{WIDTH}x{HEIGHT}")
    base_duration = probe_duration(source)
    if base_duration < 29.5:
        raise RuntimeError(f"Base render is too short: {base_duration:.2f}s")

    work = destination.parent
    work.mkdir(parents=True, exist_ok=True)
    score = work / "original_cinematic_score.wav"
    opening = work / "opening_title.png"
    ending = work / "closing_title.png"
    preview = work / "final-preview.jpg"
    closing_card = work / "canva-inspired-closing-card.png"

    make_original_score(score)
    draw_title_plate(opening, "وردة في المطر", "قصة عن الحب والصمت والرحيل")
    draw_title_plate(ending, "بعض الوداع لا يحتاج إلى كلمات", "تبقى الوردة شاهدةً على ما لم يُقَل", closing=True)
    draw_closing_card(closing_card)

    # Camera edit cuts are at 7.5, 12.5, 18.75 and 21.25 seconds.
    # Four gentle transitions add rhythm without obscuring the performances.
    filters = (
        "[0:v]split=5[s0][s1][s2][s3][s4];"
        "[s0]trim=start=0:duration=7.5,setpts=PTS-STARTPTS,fps=24,scale=960:540,setsar=1,format=yuv420p[v0];"
        "[s1]trim=start=7.5:duration=5,setpts=PTS-STARTPTS,fps=24,scale=960:540,setsar=1,format=yuv420p[v1];"
        "[s2]trim=start=12.5:duration=6.25,setpts=PTS-STARTPTS,fps=24,scale=960:540,setsar=1,format=yuv420p[v2];"
        "[s3]trim=start=18.75:duration=2.5,setpts=PTS-STARTPTS,fps=24,scale=960:540,setsar=1,format=yuv420p[v3];"
        "[s4]trim=start=21.25:duration=8.75,setpts=PTS-STARTPTS,fps=24,scale=960:540,setsar=1,format=yuv420p[v4];"
        "[v0][v1]xfade=transition=fadeblack:duration=0.25:offset=7.25[x1];"
        "[x1][v2]xfade=transition=smoothleft:duration=0.25:offset=12.0[x2];"
        "[x2][v3]xfade=transition=dissolve:duration=0.25:offset=18.0[x3];"
        "[x3][v4]xfade=transition=fade:duration=0.35:offset=20.15[x4];"
        "[x4]eq=contrast=1.10:brightness=0.012:saturation=1.10,"
        "colorbalance=rs=-0.025:gs=0:bs=0.045:rm=0.018:gm=0:bm=-0.012:rh=0.018:gh=0.008:bh=-0.025,"
        "unsharp=5:5:0.35:3:3:0.0,vignette=PI/5.4,noise=alls=3:allf=t+u,"
        "drawbox=x=0:y=0:w=iw:h=ih*0.128:color=black:t=fill,"
        "drawbox=x=0:y=ih*0.872:w=iw:h=ih*0.128:color=black:t=fill[graded];"
        "[2:v]format=rgba,fade=t=in:st=0.85:d=0.65:alpha=1,"
        "fade=t=out:st=4.0:d=0.65:alpha=1[op];"
        "[3:v]format=rgba,fade=t=in:st=26.35:d=0.75:alpha=1,"
        "fade=t=out:st=28.1:d=0.55:alpha=1[cl];"
        "[graded][op]overlay=0:0:enable='between(t,0.85,4.8)'[v1];"
        "[v1][cl]overlay=0:0:enable='gte(t,26.35)'[vpre];"
        "[vpre]tpad=stop_mode=clone:stop_duration=3[extended];"
        "[4:v]scale={WIDTH}:{HEIGHT},format=rgba,fade=t=in:st=0:d=0.55:alpha=1,fade=t=out:st=2.45:d=0.45:alpha=1[card];"
        "[extended][card]overlay=0:0:enable='gte(t,28.9)'[vout];"
        "[1:a]afade=t=in:st=0:d=1.2,afade=t=out:st=26.5:d=2.4,"
        "loudnorm=I=-16:TP=-1.5:LRA=9,apad=pad_dur=3,atrim=duration=31.9[aout]"
    )
    filters = filters.replace("scale=960:540", f"scale={WIDTH}:{HEIGHT}")
    filters = filters.replace("scale={WIDTH}:{HEIGHT}", f"scale={WIDTH}:{HEIGHT}")
    filters = filters.replace("[2:v]format=rgba", f"[2:v]scale={WIDTH}:{HEIGHT},format=rgba")
    filters = filters.replace("[3:v]format=rgba", f"[3:v]scale={WIDTH}:{HEIGHT},format=rgba")
    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(source),
        "-i", str(score),
        "-loop", "1", "-framerate", "24", "-i", str(opening),
        "-loop", "1", "-framerate", "24", "-i", str(ending),
        "-loop", "1", "-framerate", "24", "-i", str(closing_card),
        "-filter_complex", filters,
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{FINAL_DURATION:.2f}",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(destination)
    ])
    if not destination.exists() or destination.stat().st_size < 700_000:
        raise RuntimeError("Final cinematic MP4 is missing or unexpectedly small.")

    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration,size:stream=codec_name,codec_type,width,height,r_frame_rate,sample_rate,channels",
        "-of", "json", str(destination)
    ], text=True)
    import json
    parsed = json.loads(info)
    final_duration = float(parsed["format"]["duration"])
    streams = parsed.get("streams", [])
    if final_duration < 28.0:
        raise RuntimeError(f"Final video duration is too short: {final_duration:.2f}s")
    if not any(s.get("codec_type") == "audio" and s.get("codec_name") == "aac" for s in streams):
        raise RuntimeError("Final master has no AAC soundtrack.")
    if not any(s.get("codec_type") == "video" and s.get("codec_name") == "h264" for s in streams):
        raise RuntimeError("Final master has no H.264 video stream.")

    run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(destination),
        "-vf", "select='eq(n,36)+eq(n,182)+eq(n,330)+eq(n,500)+eq(n,630)',scale=576:324,tile=3x2",
        "-frames:v", "1", str(preview)
    ])
    if not preview.exists() or preview.stat().st_size < 12_000:
        raise RuntimeError("Final preview storyboard could not be generated.")
    print("FINAL_MASTER_PROBE", info)
    print("CINEMATIC_POSTPRODUCTION_COMPLETE", destination, destination.stat().st_size,
          "bytes", f"{final_duration:.2f}s", "with original stereo score and foley")

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="output/romantic-human-3d.mp4")
    parser.add_argument("--output", default="output/romantic-human-3d-final.mp4")
    args = parser.parse_args()
    finalize(Path(args.input), Path(args.output))

if __name__ == "__main__":
    main()
