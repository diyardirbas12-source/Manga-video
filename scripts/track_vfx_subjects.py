#!/usr/bin/env python3
"""Track user-selected people in a clip and optionally write foreground mattes.

The first-frame boxes are explicit, user-supplied regions. This avoids silently
misidentifying guests, background faces, or wedding clothing as the main people.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def clamp_box(box: tuple[float, float, float, float], width: int, height: int):
    x, y, w, h = box
    x = max(0, min(width - 2, int(round(x))))
    y = max(0, min(height - 2, int(round(y))))
    w = max(2, min(width - x, int(round(w))))
    h = max(2, min(height - y, int(round(h))))
    return [x, y, w, h]


def feature_points(gray: np.ndarray, box, limit: int = 120):
    x, y, w, h = box
    mask = np.zeros(gray.shape, dtype=np.uint8)
    mask[y:y+h, x:x+w] = 255
    pts = cv2.goodFeaturesToTrack(
        gray, maxCorners=limit, qualityLevel=0.012, minDistance=5,
        mask=mask, blockSize=7, useHarrisDetector=False
    )
    if pts is None or len(pts) < 4:
        # A regular fallback grid is still trackable in textured clothes or
        # low-contrast shots where the corner detector returns few points.
        grid = [
            [px, py]
            for py in np.linspace(y + 4, y + h - 4, 5)
            for px in np.linspace(x + 4, x + w - 4, 5)
        ]
        pts = np.asarray(grid, dtype=np.float32).reshape(-1, 1, 2)
    return pts.astype(np.float32)


def write_matte(frame: np.ndarray, box, destination: Path) -> None:
    x, y, w, h = box
    if w < 8 or h < 8:
        raise RuntimeError(f"Tracked box is too small to matte: {box}")
    # GrabCut is initialized independently per frame. It is an approximate
    # foreground matte, not a production hair-level roto solution.
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    rect = (x, y, w, h)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(frame, mask, rect, bg_model, fg_model, 2, cv2.GC_INIT_WITH_RECT)
    foreground = np.where(
        (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0
    ).astype(np.uint8)
    # Keep the matte local to its explicitly tracked region.
    bounded = np.zeros_like(foreground)
    bounded[y:y+h, x:x+w] = foreground[y:y+h, x:x+w]
    bounded = cv2.GaussianBlur(bounded, (5, 5), 1.0)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(destination), bounded):
        raise RuntimeError(f"Could not write matte: {destination}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, help="Source MP4; never modified.")
    parser.add_argument("--config", required=True, help="JSON file containing normalized first-frame boxes.")
    parser.add_argument("--output-dir", default="output/effects/tracking")
    parser.add_argument("--max-dimension", type=int, default=960)
    parser.add_argument("--matte", action="store_true", help="Create per-frame approximate GrabCut mattes.")
    parser.add_argument("--select-rois", action="store_true", help="Use OpenCV desktop UI to select initial boxes.")
    args = parser.parse_args()

    video = Path(args.video)
    config_path = Path(args.config)
    if not video.is_file() or not config_path.is_file():
        raise SystemExit("ERROR: source video or tracking config does not exist.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    subject_specs = config.get("subjects", [])
    if not subject_specs:
        raise SystemExit("ERROR: config must contain at least one subject with a name and normalized bbox.")

    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise SystemExit(f"ERROR: cannot open source video: {video}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps < 1:
        fps = 25.0
    original_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    original_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    ok, first = cap.read()
    if not ok or original_w < 2 or original_h < 2:
        cap.release()
        raise SystemExit("ERROR: source video has no readable first frame.")

    scale = min(1.0, args.max_dimension / max(original_w, original_h))
    track_w = max(2, int(round(original_w * scale)))
    track_h = max(2, int(round(original_h * scale)))
    first_small = cv2.resize(first, (track_w, track_h), interpolation=cv2.INTER_AREA)
    first_gray = cv2.cvtColor(first_small, cv2.COLOR_BGR2GRAY)

    if args.select_rois:
        try:
            for spec in subject_specs:
                roi = cv2.selectROI(
                    f"Select {spec['name']} — ENTER to confirm",
                    first_small, showCrosshair=True, fromCenter=False
                )
                cv2.destroyAllWindows()
                rx, ry, rw, rh = [int(v) for v in roi]
                if rw < 8 or rh < 8:
                    raise RuntimeError(f"No valid ROI selected for {spec['name']}.")
                spec["bbox"] = [rx / track_w, ry / track_h, rw / track_w, rh / track_h]
            config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        except cv2.error as exc:
            cap.release()
            raise SystemExit(
                "ERROR: ROI selection needs a desktop OpenCV display. "
                "On a headless runner, edit normalized boxes in the JSON file."
            ) from exc

    states = {}
    for spec in subject_specs:
        name = str(spec.get("name", "")).strip()
        bbox = spec.get("bbox")
        if not name or not isinstance(bbox, list) or len(bbox) != 4:
            raise SystemExit("ERROR: each subject needs a name and bbox [x,y,width,height].")
        x, y, w, h = [float(v) for v in bbox]
        if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1):
            raise SystemExit(f"ERROR: {name} bbox values must be normalized between 0 and 1.")
        box = clamp_box((x*track_w, y*track_h, w*track_w, h*track_h), track_w, track_h)
        states[name] = {"box": box, "points": feature_points(first_gray, box)}

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    matte_root = out / "masks"
    frames = []
    frame_index = 1

    def record_frame(image_small, original_frame, index):
        frame_data = {"frame": index, "subjects": {}}
        for name, state in states.items():
            x, y, w, h = state["box"]
            frame_data["subjects"][name] = {
                "center": [(x + w/2) / track_w, (y + h/2) / track_h],
                "size": [w / track_w, h / track_h]
            }
            if args.matte:
                matte_path = matte_root / name / f"frame_{index:06d}.png"
                try:
                    write_matte(image_small, state["box"], matte_path)
                except cv2.error as exc:
                    raise RuntimeError(f"GrabCut matte failed for {name} at frame {index}: {exc}") from exc
        frames.append(frame_data)

    record_frame(first_small, first, frame_index)
    previous_gray = first_gray
    while True:
        ok, original = cap.read()
        if not ok:
            break
        frame_index += 1
        small = cv2.resize(original, (track_w, track_h), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        for name, state in states.items():
            points = state["points"]
            next_points, status, _ = cv2.calcOpticalFlowPyrLK(
                previous_gray, gray, points, None,
                winSize=(21, 21), maxLevel=3,
                criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01)
            )
            if next_points is not None and status is not None:
                good_old = points[status.reshape(-1) == 1].reshape(-1, 2)
                good_new = next_points[status.reshape(-1) == 1].reshape(-1, 2)
            else:
                good_old = np.empty((0, 2), dtype=np.float32)
                good_new = np.empty((0, 2), dtype=np.float32)

            if len(good_new) >= 3:
                affine, inliers = cv2.estimateAffinePartial2D(
                    good_old, good_new, method=cv2.RANSAC,
                    ransacReprojThreshold=3.0, maxIters=1000,
                    confidence=0.98, refineIters=10
                )
                x, y, w, h = state["box"]
                if affine is not None:
                    center = np.asarray([x + w/2, y + h/2, 1.0], dtype=np.float64)
                    moved = affine @ center
                    scale_factor = float(np.sqrt(affine[0, 0]**2 + affine[1, 0]**2))
                    scale_factor = min(1.18, max(0.84, scale_factor))
                    new_w = w * scale_factor
                    new_h = h * scale_factor
                    state["box"] = clamp_box(
                        (moved[0] - new_w/2, moved[1] - new_h/2, new_w, new_h),
                        track_w, track_h
                    )
                else:
                    delta = good_new - good_old
                    dx, dy = np.median(delta, axis=0)
                    state["box"] = clamp_box((x + dx, y + dy, w, h), track_w, track_h)

            state["points"] = feature_points(gray, state["box"])
        record_frame(small, original, frame_index)
        previous_gray = gray
        if frame_index % 100 == 0:
            print(f"TRACKING_PROGRESS frame={frame_index}")

    cap.release()
    payload = {
        "schema_version": 1,
        "source_video": video.name,
        "width": original_w,
        "height": original_h,
        "track_width": track_w,
        "track_height": track_h,
        "fps": fps,
        "frame_count": frame_index,
        "matte_method": "grabcut-per-frame" if args.matte else None,
        "frames": frames
    }
    target = out / "tracking.json"
    target.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"TRACKING_COMPLETE frames={frame_index} subjects={len(states)} matte={args.matte}")
    print(f"TRACKING_JSON {target}")


if __name__ == "__main__":
    main()
