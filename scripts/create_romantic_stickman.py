#!/usr/bin/env python3
"""Render a short original romantic stick-figure animation to MP4."""
from __future__ import annotations

import argparse
import math
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DURATION = 1280, 720, 24, 30


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def heart(draw: ImageDraw.ImageDraw, x: float, y: float, size: int, color: str) -> None:
    r = size // 2
    draw.ellipse((x-r, y-r, x, y), fill=color)
    draw.ellipse((x, y-r, x+r, y), fill=color)
    draw.polygon([(x-r, y-r//3), (x+r, y-r//3), (x, y+size)], fill=color)


def stick_person(draw: ImageDraw.ImageDraw, x: float, ground: float, scale: float,
                 color: str, female: bool = False, arm_angle: float = 0.0,
                 walking: float = 0.0, flower: bool = False) -> None:
    s = scale
    head_y = ground - 190*s
    head_r = 29*s
    width = max(4, int(8*s))
    phase = walking * math.tau
    stride = math.sin(phase) * 27*s
    lift_a = max(0.0, math.cos(phase)) * 13*s
    lift_b = max(0.0, -math.cos(phase)) * 13*s
    bob = abs(math.sin(phase*2)) * 3*s if walking else 0
    head_y -= bob
    # Head, neck and torso
    draw.ellipse((x-head_r, head_y-head_r, x+head_r, head_y+head_r),
                 outline=color, width=width)
    draw.line((x, head_y+head_r, x, ground-125*s), fill=color, width=width)
    if female:
        draw.arc((x-32*s, head_y-36*s, x+34*s, head_y+30*s),
                 190, 350, fill=color, width=max(3, int(5*s)))
        draw.polygon([(x, ground-132*s), (x-35*s, ground-48*s),
                      (x+35*s, ground-48*s)], outline=color)
    else:
        draw.line((x-18*s, head_y-22*s, x-4*s, head_y-25*s),
                  fill=color, width=max(2, int(3*s)))
    shoulder_y = ground - 120*s
    hip_y = ground - 48*s
    # Opposing arm swing gives the walk a readable gait.
    swing = math.sin(phase) * 22*s if walking else 0
    arm_open = 24*s * math.sin(arm_angle)
    left_hand = (x-43*s-arm_open-swing, shoulder_y+35*s+12*s*math.cos(phase))
    right_hand = (x+43*s+arm_open+swing, shoulder_y+35*s-12*s*math.cos(phase))
    draw.line((x, shoulder_y, *left_hand), fill=color, width=width)
    draw.line((x, shoulder_y, *right_hand), fill=color, width=width)
    for hx, hy in (left_hand, right_hand):
        draw.ellipse((hx-5*s, hy-5*s, hx+5*s, hy+5*s), fill=color)
    if flower:
        fx, fy = right_hand[0]+8*s, right_hand[1]-5*s
        draw.line((fx, fy, fx+2*s, fy+24*s), fill="#368b55", width=max(2, int(3*s)))
        draw.ellipse((fx-7*s, fy-8*s, fx+7*s, fy+6*s), fill="#f2b84b")
        for a in range(0, 360, 90):
            px = fx + math.cos(math.radians(a))*8*s
            py = fy + math.sin(math.radians(a))*8*s
            draw.ellipse((px-5*s, py-5*s, px+5*s, py+5*s), fill="#f08ca5")
    # Two-segment legs with knees and alternating foot lift.
    hip_x, knee_y = x, ground-48*s
    for direction, foot_x, lift in ((-1, x-20*s+stride, lift_a),
                                    (1, x+20*s-stride, lift_b)):
        knee_x = lerp(hip_x, foot_x, .48) + direction*9*s
        knee_y = ground-25*s-lift*.35
        ankle_x, ankle_y = foot_x, ground-lift
        draw.line((hip_x, ground-48*s, knee_x, knee_y), fill=color, width=width)
        draw.line((knee_x, knee_y, ankle_x, ankle_y), fill=color, width=width)
        draw.line((ankle_x, ankle_y, ankle_x+direction*19*s, ankle_y), fill=color, width=width)


def background(t: float) -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    # Warm daylight transitions into a rose-gold sunset. Draw one horizontal
    # scanline at a time instead of using a slow per-pixel Python loop.
    u = ease((t-16)/14)
    top_a, bot_a = (111, 174, 218), (235, 218, 188)
    top_b, bot_b = (48, 47, 94), (240, 132, 112)
    for y in range(H):
        v = y/(H-1)
        c1 = tuple(int(lerp(top_a[i], bot_a[i], v)) for i in range(3))
        c2 = tuple(int(lerp(top_b[i], bot_b[i], v)) for i in range(3))
        c = tuple(int(lerp(c1[i], c2[i], u)) for i in range(3))
        d.line((0, y, W, y), fill=c)
    d = ImageDraw.Draw(img, "RGBA")
    sun_y = int(210 + 80*u)
    d.ellipse((W-280, sun_y-70, W-140, sun_y+70), fill=(255, 222, 164, 220))
    # Distant hills and a simple park foreground.
    d.polygon([(0, 470), (180, 390), (360, 470), (560, 400),
               (780, 470), (1000, 385), (1280, 470), (1280, 720), (0, 720)],
              fill=(66, 116, 100, 255))
    d.rectangle((0, 555, W, H), fill=(39, 91, 77, 255))
    # A park tree on the left.
    d.line((150, 560, 170, 300), fill=(73, 55, 47, 255), width=22)
    for ox, oy, r in [(130,300,65),(190,280,75),(165,235,62)]:
        d.ellipse((ox-r, oy-r, ox+r, oy+r), fill=(45, 105, 78, 255))
    # Path
    d.polygon([(470,720),(810,720),(700,545),(610,545)], fill=(185, 157, 127, 170))
    return img


def make_frame(t: float) -> Image.Image:
    img = background(t)
    d = ImageDraw.Draw(img)
    # Opening: two strangers approach. Middle: flower exchange. Ending: together.
    meet = ease(t/9)
    exchange = ease((t-10)/6)
    together = ease((t-20)/5)
    left_x = lerp(350, 560, meet)
    right_x = lerp(930, 720, meet)
    if t >= 20:
        left_x = lerp(560, 605, together)
        right_x = lerp(720, 675, together)
    ground = 570
    if t < 10:
        stick_person(d, left_x, ground, 1.15, "#161923", female=False,
                     walking=t*1.05)
        stick_person(d, right_x, ground, 1.15, "#fff8f1", female=True,
                     walking=t/2.5)
    elif t < 20:
        stick_person(d, 560, ground, 1.15, "#161923", female=False,
                     arm_angle=exchange, flower=True)
        stick_person(d, 720, ground, 1.15, "#fff8f1", female=True,
                     arm_angle=exchange)
        if exchange > .4:
            heart(d, 640, 280-int(12*math.sin(t*2)), 26, "#ef6b86")
    else:
        stick_person(d, left_x, ground, 1.15, "#161923", female=False,
                     arm_angle=.55, walking=t*0.9)
        stick_person(d, right_x, ground, 1.15, "#fff8f1", female=True,
                     arm_angle=.55, walking=t/2)
        # Their hands meet.
        d.line((left_x+45, 430, right_x-45, 430), fill="#161923", width=9)
    # Floating hearts during the emotional beats.
    if t > 7:
        for i in range(5):
            hx = 470 + i*82 + 10*math.sin(t*1.7+i)
            hy = 250 + (i*47) % 140 - 18*math.sin(t*2+i)
            heart(d, hx, hy, 15, "#f08ca5")
    # Title card at the end.
    if t > 26:
        alpha = int(220*ease((t-26)/2))
        overlay = Image.new("RGBA", (W,H), (0,0,0,0))
        od = ImageDraw.Draw(overlay)
        od.rounded_rectangle((330, 75, 950, 165), radius=24,
                             fill=(24, 25, 44, alpha))
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 36)
        except OSError:
            font = ImageFont.load_default()
        od.text((640, 120), "A LITTLE LOVE STORY", anchor="mm",
                font=font, fill=(255,245,240,alpha))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    return img


def make_music(path: Path) -> None:
    # Original gentle instrumental bed, synthesized locally (no external recordings).
    rate = 22050
    notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23]
    samples = bytearray()
    total = DURATION * rate
    for n in range(total):
        sec = n/rate
        beat = int(sec/0.75) % len(notes)
        local = (sec % 0.75)/0.75
        env = min(1.0, local*12, (1-local)*8)
        f = notes[beat]
        val = (math.sin(2*math.pi*f*sec) +
               .35*math.sin(2*math.pi*f*2*sec)) * env * .12
        val *= min(1.0, sec/1.5, (DURATION-sec)/2)
        samples.extend(int(max(-1,min(1,val))*32767).to_bytes(2,"little",signed=True))
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(samples)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", default="output/romantic-stickman.mp4")
    ap.add_argument("--width", type=int, default=W)
    ap.add_argument("--height", type=int, default=H)
    args = ap.parse_args()
    if shutil.which("ffmpeg") is None:
        raise SystemExit("FFmpeg is required.")
    if args.width < 320 or args.height < 180:
        raise SystemExit("Output dimensions must be at least 320x180.")
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="romantic_stickman_") as tmp:
        tmpdir = Path(tmp)
        frames = tmpdir / "frames"
        frames.mkdir()
        for i in range(DURATION*FPS):
            t = i/FPS
            frame = make_frame(t).resize((args.width,args.height), Image.Resampling.LANCZOS)
            frame.save(frames/f"frame_{i:05d}.jpg", quality=88)
        music = tmpdir/"music.wav"
        make_music(music)
        command = [
            "ffmpeg","-hide_banner","-loglevel","error","-y",
            "-framerate",str(FPS),"-i",str(frames/"frame_%05d.jpg"),
            "-i",str(music),"-c:v","libx264","-preset","veryfast",
            "-crf","20","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k",
            "-shortest","-movflags","+faststart",str(out)
        ]
        subprocess.run(command,check=True)
    if not out.is_file() or out.stat().st_size < 10000:
        raise SystemExit("Video output was not created correctly.")
    print(f"Created {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
