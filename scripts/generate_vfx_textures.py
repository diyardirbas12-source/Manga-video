#!/usr/bin/env python3
"""Generate deterministic grayscale maps used by the Blender VFX materials."""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="assets/effects/textures")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    size = 512
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    nx = (x - (size - 1) / 2) / (size / 2)
    ny = (y - (size - 1) / 2) / (size / 2)
    radius = np.sqrt(nx * nx + ny * ny)
    glow = np.clip(np.exp(-radius * 4.8) * (1.0 - np.clip(radius, 0, 1)) ** 1.2, 0, 1)
    glow = (glow * 255).astype(np.uint8)
    if not cv2.imwrite(str(out / "radial_glow.png"), glow):
        raise RuntimeError("Could not write radial_glow.png")

    # Fixed seed makes CI renders reproducible. Multi-scale noise avoids
    # a flat procedural texture while retaining a soft cinematic appearance.
    rng = np.random.default_rng(20261217)
    coarse = rng.integers(0, 256, (32, 32), dtype=np.uint8)
    medium = rng.integers(0, 256, (128, 128), dtype=np.uint8)
    fine = rng.integers(0, 256, (size, size), dtype=np.uint8)
    noise = (
        0.48 * cv2.resize(coarse, (size, size), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        + 0.34 * cv2.resize(medium, (size, size), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        + 0.18 * fine.astype(np.float32)
    )
    # Soft diagonal streaks provide a non-uniform energy breakup.
    streaks = (np.sin((x * 0.075 + y * 0.035) + np.sin(y * 0.018) * 2.0) + 1.0) * 18.0
    noise = np.clip(noise * 0.82 + streaks, 0, 255).astype(np.uint8)
    noise = cv2.GaussianBlur(noise, (5, 5), 1.15)
    if not cv2.imwrite(str(out / "energy_noise.png"), noise):
        raise RuntimeError("Could not write energy_noise.png")

    print("VFX_TEXTURES_CREATED", out.resolve())


if __name__ == "__main__":
    main()
