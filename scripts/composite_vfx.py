#!/usr/bin/env python3
"""Composite a transparent Blender effects pass behind tracked foreground people."""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, help="Original source MP4; never overwritten.")
    parser.add_argument("--overlays-dir", default="output/effects/overlays")
    parser.add_argument("--masks-dir", default="output/effects/tracking/masks")
    parser.add_argument("--output", default="output/wedding-vfx-final.mp4")
    parser.add_argument("--no-mattes", action="store_true")
    args = parser.parse_args()

    source, overlays, masks_root = Path(args.video), Path(args.overlays_dir), Path(args.masks_dir)
    destination = Path(args.output)
    if not source.is_file():
        raise SystemExit(f"Source video not found: {source}")
    if not overlays.is_dir():
        raise SystemExit(f"VFX overlay directory not found: {overlays}")
    if not args.no_mattes and not masks_root.is_dir():
        raise SystemExit("Foreground mattes are required; refusing to place effects over people.")

    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise SystemExit(f"Cannot open source video: {source}")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if width < 2 or height < 2:
        cap.release()
        raise SystemExit("Source video has invalid dimensions.")

    destination.parent.mkdir(parents=True, exist_ok=True)
    silent = destination.with_name(destination.stem + ".silent.mp4")
    writer = cv2.VideoWriter(str(silent), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width,height))
    if not writer.isOpened():
        cap.release()
        raise SystemExit("OpenCV could not initialize the temporary video writer.")

    frame_index = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frame_index += 1
            overlay_path = overlays/f"frame_{frame_index:06d}.png"
            if not overlay_path.is_file():
                raise RuntimeError(f"Missing Blender overlay frame: {overlay_path}")
            overlay = cv2.imread(str(overlay_path), cv2.IMREAD_UNCHANGED)
            if overlay is None or overlay.ndim != 3 or overlay.shape[2] != 4:
                raise RuntimeError(f"Overlay must be an RGBA PNG: {overlay_path}")
            if overlay.shape[:2] != (height,width):
                overlay = cv2.resize(overlay,(width,height),interpolation=cv2.INTER_LINEAR)

            alpha = overlay[:,:,3].astype(np.float32)/255.0
            if not args.no_mattes:
                actor_dirs = [p for p in masks_root.iterdir() if p.is_dir()]
                if not actor_dirs:
                    raise RuntimeError("No per-person matte folders found; refusing unsafe composite.")
                foreground = np.zeros((height,width),dtype=np.uint8)
                found_matte = False
                for actor_dir in actor_dirs:
                    matte_path = actor_dir/f"frame_{frame_index:06d}.png"
                    if matte_path.is_file():
                        matte = cv2.imread(str(matte_path),cv2.IMREAD_GRAYSCALE)
                        if matte is None:
                            raise RuntimeError(f"Unreadable foreground matte: {matte_path}")
                        if matte.shape != (height,width):
                            raise RuntimeError(f"Matte dimensions do not match source video: {matte_path}")
                        foreground = cv2.max(foreground,matte)
                        found_matte = True
                # A non-transparent effect frame without a corresponding matte
                # is unsafe: fail rather than paint over the bride/groom.
                if float(alpha.max()) > 0.001 and not found_matte:
                    raise RuntimeError(f"Active VFX frame {frame_index} has no foreground matte.")
                alpha *= (1.0-foreground.astype(np.float32)/255.0)

            effect = overlay[:,:,:3].astype(np.float32)
            base = frame.astype(np.float32)
            result = np.clip(effect*alpha[:,:,None]+base*(1.0-alpha[:,:,None]),0,255).astype(np.uint8)
            writer.write(result)
            if frame_index % 100 == 0:
                print(f"COMPOSITE_PROGRESS frame={frame_index}/{count or '?'}")
    finally:
        writer.release()
        cap.release()

    if frame_index == 0:
        raise RuntimeError("The source video decoded zero frames.")
    if count > 0 and abs(frame_index-count)>2:
        raise RuntimeError(f"Decoded frame count changed: expected {count}, received {frame_index}.")

    command = [
        "ffmpeg","-hide_banner","-loglevel","error","-y",
        "-i",str(silent),"-i",str(source),
        "-map","0:v:0","-map","1:a:0?",
        "-c:v","libx264","-preset","slow","-crf","18",
        "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
        "-shortest","-movflags","+faststart","-map_metadata","1",
        str(destination)
    ]
    try:
        subprocess.run(command,check=True)
    finally:
        silent.unlink(missing_ok=True)
    if not destination.is_file() or destination.stat().st_size<100_000:
        raise RuntimeError("Final video was not created or is unexpectedly small.")
    print(f"WEDDING_VFX_MASTER_CREATED {destination} frames={frame_index} fps={fps:.3f}")


if __name__ == "__main__":
    main()
