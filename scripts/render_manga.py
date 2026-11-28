#!/usr/bin/env python3
"""Render PDF pages into a 1080p MP4 slideshow with FFmpeg."""
from __future__ import annotations
import argparse
import subprocess
import tempfile
from pathlib import Path
import fitz
from PIL import Image

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-dir", default="input")
    ap.add_argument("--output-dir", default="output")
    ap.add_argument("--seconds-per-page", type=float, default=5.0)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    args = ap.parse_args()
    pdfs = sorted(Path(args.input_dir).glob("*.pdf"))
    if not pdfs:
        raise SystemExit("No PDF found. Add a chapter PDF to input/.")
    outdir = Path(args.output_dir)
    outdir.mkdir(parents=True, exist_ok=True)
    for pdf in pdfs:
        with fitz.open(pdf) as doc, tempfile.TemporaryDirectory() as td:
            if len(doc) == 0:
                raise SystemExit(f"Empty PDF: {pdf.name}")
            frames = []
            for i, page in enumerate(doc):
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                raw = Path(td) / f"page_{i:05d}.png"
                pix.save(raw)
                with Image.open(raw) as source:
                    im = source.convert("RGB")
                    im.thumbnail((args.width, args.height), Image.Resampling.LANCZOS)
                    canvas = Image.new("RGB", (args.width, args.height), "black")
                    canvas.paste(im, ((args.width-im.width)//2, (args.height-im.height)//2))
                    frame = Path(td) / f"frame_{i:05d}.jpg"
                    canvas.save(frame, quality=94)
                frames.append(frame)
            manifest = Path(td) / "frames.txt"
            with manifest.open("w", encoding="utf-8") as f:
                for frame in frames:
                    f.write(f"file '{frame.as_posix()}'\n")
                    f.write(f"duration {args.seconds_per_page}\n")
                f.write(f"file '{frames[-1].as_posix()}'\n")
            target = outdir / f"{pdf.stem}_1080p.mp4"
            subprocess.run([
                "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(manifest),
                "-vf", "fps=30,format=yuv420p", "-c:v", "libx264",
                "-preset", "medium", "-crf", "20", "-movflags", "+faststart", str(target)
            ], check=True)
            print(f"Created {target} ({len(doc)} PDF pages)")
if __name__ == "__main__":
    main()
