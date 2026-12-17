#!/usr/bin/env python3
"""Track user-labelled people shot by shot and optionally write foreground mattes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def clamp_box(box, width: int, height: int):
    x, y, w, h = box
    x = max(0, min(width - 2, int(round(x))))
    y = max(0, min(height - 2, int(round(y))))
    w = max(2, min(width - x, int(round(w))))
    h = max(2, min(height - y, int(round(h))))
    return [x, y, w, h]


def feature_points(gray, box, limit: int = 120):
    x, y, w, h = box
    mask = np.zeros(gray.shape, dtype=np.uint8)
    mask[y:y+h, x:x+w] = 255
    pts = cv2.goodFeaturesToTrack(
        gray, maxCorners=limit, qualityLevel=0.012, minDistance=5,
        mask=mask, blockSize=7, useHarrisDetector=False
    )
    if pts is None or len(pts) < 4:
        grid = [
            [px, py]
            for py in np.linspace(y + 4, y + h - 4, 5)
            for px in np.linspace(x + 4, x + w - 4, 5)
        ]
        pts = np.asarray(grid, dtype=np.float32).reshape(-1, 1, 2)
    return pts.astype(np.float32)


def normalized_box(spec, track_w, track_h, name):
    raw = spec.get("bbox") if isinstance(spec, dict) else spec
    if not isinstance(raw, list) or len(raw) != 4:
        raise ValueError(f"{name} must have bbox [x,y,width,height].")
    x, y, w, h = [float(v) for v in raw]
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1):
        raise ValueError(f"{name} bbox values must be normalized between 0 and 1.")
    return clamp_box((x*track_w, y*track_h, w*track_w, h*track_h), track_w, track_h)


def write_matte(frame, box, destination: Path) -> None:
    x, y, w, h = box
    if w < 8 or h < 8:
        raise RuntimeError(f"Tracked box is too small to matte: {box}")
    mask = np.zeros(frame.shape[:2], dtype=np.uint8)
    bg_model = np.zeros((1, 65), np.float64)
    fg_model = np.zeros((1, 65), np.float64)
    cv2.grabCut(frame, mask, (x, y, w, h), bg_model, fg_model, 2, cv2.GC_INIT_WITH_RECT)
    foreground = np.where(
        (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0
    ).astype(np.uint8)
    bounded = np.zeros_like(foreground)
    bounded[y:y+h, x:x+w] = foreground[y:y+h, x:x+w]
    bounded = cv2.GaussianBlur(bounded, (5, 5), 1.0)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(destination), bounded):
        raise RuntimeError(f"Could not write matte: {destination}")


def scene_histogram(gray):
    hist = cv2.calcHist([gray], [0], None, [32], [0, 256])
    return cv2.normalize(hist, hist).flatten()


def read_shots(config):
    shots = config.get("shots")
    if shots is None:
        legacy = config.get("subjects", [])
        subjects = {
            item["name"]: {"bbox": item["bbox"]}
            for item in legacy
            if isinstance(item, dict) and item.get("name") and item.get("bbox")
        }
        shots = [{"start_time": 0.0, "subjects": subjects}]
    if not shots:
        raise ValueError("Config must contain at least one shot.")
    shots = sorted(shots, key=lambda item: float(item.get("start_time", 0)))
    if float(shots[0].get("start_time", -1)) != 0.0:
        raise ValueError("The first shot must start at 0.0 seconds.")
    for shot in shots:
        shot["start_time"] = float(shot["start_time"])
        if shot["start_time"] < 0:
            raise ValueError("Shot start_time cannot be negative.")
        if not isinstance(shot.get("subjects", {}), dict):
            raise ValueError("Each shot's subjects must be an object keyed by person label.")
    return shots


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", required=True, help="Source MP4; never modified.")
    parser.add_argument("--config", required=True, help="Shot keyframes with normalized first-frame boxes.")
    parser.add_argument("--output-dir", default="output/effects/tracking")
    parser.add_argument("--max-dimension", type=int, default=960)
    parser.add_argument("--matte", action="store_true", help="Create per-frame approximate GrabCut mattes.")
    parser.add_argument("--select-rois", action="store_true", help="Desktop UI: choose boxes for the first shot.")
    args = parser.parse_args()

    video = Path(args.video)
    config_path = Path(args.config)
    if not video.is_file() or not config_path.is_file():
        raise SystemExit("ERROR: source video or tracking config does not exist.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    try:
        shots = read_shots(config)
    except (ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"ERROR: invalid tracking config: {exc}") from exc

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

    all_names = sorted({name for shot in shots for name in shot.get("subjects", {})})
    if not all_names:
        raise SystemExit("ERROR: add at least one labelled person and bbox to the first shot.")

    if args.select_rois:
        try:
            for name, spec in shots[0].get("subjects", {}).items():
                if spec is None:
                    continue
                roi = cv2.selectROI(
                    f"Select {name} — ENTER to confirm",
                    first_small, showCrosshair=True, fromCenter=False
                )
                cv2.destroyAllWindows()
                rx, ry, rw, rh = [int(v) for v in roi]
                if rw < 8 or rh < 8:
                    raise RuntimeError(f"No valid ROI selected for {name}.")
                shots[0]["subjects"][name] = {
                    "bbox": [rx / track_w, ry / track_h, rw / track_w, rh / track_h]
                }
            config["shots"] = shots
            config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        except cv2.error as exc:
            cap.release()
            raise SystemExit(
                "ERROR: ROI selection needs a desktop OpenCV display. "
                "On a headless runner, edit normalized boxes in the JSON file."
            ) from exc

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    matte_root = out / "masks"
    states = {name: {"box": None, "points": None, "active": False} for name in all_names}
    shot_index = -1
    frames = []
    cut_events = []
    frame_index = 1

    def activate_shot(index, gray):
        nonlocal shot_index
        shot = shots[index]
        for state in states.values():
            state.update(box=None, points=None, active=False)
        for name, spec in shot.get("subjects", {}).items():
            if spec is None:
                continue
            box = normalized_box(spec, track_w, track_h, name)
            states[name] = {
                "box": box,
                "points": feature_points(gray, box),
                "active": True
            }
        shot_index = index
        print(f"SHOT_TRACKING_RESET shot={index+1} start={shot['start_time']:.3f}s active={sum(s['active'] for s in states.values())}")

    activate_shot(0, first_gray)
    next_shot = 1
    previous_gray = first_gray
    previous_hist = scene_histogram(first_gray)

    def record_frame(image_small, index):
        frame_data = {"frame": index, "subjects": {}}
        for name, state in states.items():
            if not state["active"]:
                continue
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

    record_frame(first_small, frame_index)
    while True:
        ok, original = cap.read()
        if not ok:
            break
        frame_index += 1
        timestamp = (frame_index - 1) / fps
        small = cv2.resize(original, (track_w, track_h), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

        # A shot keyframe deliberately resets both the person ROI and its optical-flow features.
        while next_shot < len(shots) and shots[next_shot]["start_time"] <= timestamp:
            activate_shot(next_shot, gray)
            next_shot += 1

        current_hist = scene_histogram(gray)
        cut_score = float(cv2.compareHist(previous_hist, current_hist, cv2.HISTCMP_BHATTACHARYYA))
        if cut_score > 0.52:
            planned_cut = any(
                abs(timestamp - shot["start_time"]) <= 0.85
                for shot in shots[1:]
            )
            if not planned_cut:
                for state in states.values():
                    state.update(box=None, points=None, active=False)
                cut_events.append({"frame": frame_index, "time": round(timestamp, 3), "score": round(cut_score, 4)})
                print(f"UNMAPPED_SCENE_CUT time={timestamp:.3f}s; effects disabled until next configured shot keyframe")

        for name, state in states.items():
            if not state["active"]:
                continue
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
                affine, _ = cv2.estimateAffinePartial2D(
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
                    new_w, new_h = w * scale_factor, h * scale_factor
                    state["box"] = clamp_box(
                        (moved[0] - new_w/2, moved[1] - new_h/2, new_w, new_h),
                        track_w, track_h
                    )
                else:
                    dx, dy = np.median(good_new - good_old, axis=0)
                    state["box"] = clamp_box((x + dx, y + dy, w, h), track_w, track_h)
            state["points"] = feature_points(gray, state["box"])

        record_frame(small, frame_index)
        previous_gray = gray
        previous_hist = current_hist
        if frame_index % 100 == 0:
            print(f"TRACKING_PROGRESS frame={frame_index}")

    cap.release()
    payload = {
        "schema_version": 2,
        "source_video": video.name,
        "width": original_w,
        "height": original_h,
        "track_width": track_w,
        "track_height": track_h,
        "fps": fps,
        "frame_count": frame_index,
        "shot_keyframes": [
            {"start_time": s["start_time"], "subjects": sorted(s.get("subjects", {}).keys())}
            for s in shots
        ],
        "unmapped_scene_cuts": cut_events,
        "matte_method": "grabcut-per-frame" if args.matte else None,
        "frames": frames
    }
    target = out / "tracking.json"
    target.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"TRACKING_COMPLETE frames={frame_index} subjects={len(all_names)} unmapped_cuts={len(cut_events)} matte={args.matte}")
    print(f"TRACKING_JSON {target}")


if __name__ == "__main__":
    main()
