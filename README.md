# Manga-video

A free, open-source manga-video pipeline. It accepts an existing MP4 video or PDF manga pages, then adds Arabic narration, original procedural background music, and generated impact accents.

## Existing workflows

The manga narration and separate stylized 3D romance workflows remain independent. They do not modify the live-action source clip.

## Live-action wedding VFX pipeline

A non-destructive workflow connects all four folders under `assets/effects/`:

1. **tracking/** — shot-by-shot, user-labelled bounding boxes. OpenCV Lucas–Kanade optical flow follows each selected person between keyframes. A scene-cut detector disables effects after an unconfigured cut rather than guessing new positions. Optional GrabCut mattes are generated per frame.
2. **textures/** — `scripts/generate_vfx_textures.py` creates reproducible radial-glow and energy-noise maps.
3. **blender/** — `scripts/render_vfx_overlay.py` builds an editable Blender scene and renders transparent RGBA overlays with emissive gold aura rings, electric arcs and animated particles.
4. **overlays/** — transparent Blender frames are composited behind foreground mattes by `scripts/composite_vfx.py`. The original source audio and metadata are carried into a separate H.264 MP4.

### Production requirements

The exact wedding source clip referenced in the conversation is `89487.mp4` (37.57 seconds, 1280×720, 25 fps). It is not present in this repository's `input/` directory. The existing `input/83334.mp4` is a different clip and must never be substituted.

Before starting the production workflow:

- Upload the exact `89487.mp4` to `input/89487.mp4` on this branch.
- Create a production tracking JSON file, for example `assets/effects/tracking/subjects.production.json`.
- For every shot receiving effects, add a verified normalized bounding box for the bride and/or groom at that shot's first frame. Use `start_time` in seconds. Use an empty `subjects` object for shots where effects should be disabled.
- Do not use `subjects.example.json` for production. The workflow explicitly rejects it.

The example JSON is only a format illustration. Its bounding boxes have not been measured against the actual wedding footage. Labels are supplied by the editor; the tracker does not identify the bride or groom automatically. A local desktop run can use `--select-rois` for first-shot ROI selection, but additional shot keyframes still need review.

### Safety and quality gates

- The source MP4 is never overwritten; all output goes under `output/`.
- The tracker writes mattes at the original video resolution. The compositor refuses to run when mattes are missing, unreadable or dimensionally inconsistent.
- If a cut has no configured keyframe, the tracker disables effects until the next configured shot. It does not carry a stale track onto guests or background scenery.
- GrabCut mattes are approximate and must be visually reviewed, especially around hair, lace, veils, hands and overlapping people. They are not equivalent to hand-refined roto.
- The Blender scene and the final MP4 are uploaded as the `wedding-vfx-master` workflow artifact after the render succeeds.
- No final wedding render has yet been generated or visually approved. A successful code check is not proof of a clean final composite. GitHub Actions availability and quotas apply.

### Run it

Open **Actions → Render wedding visual effects → Run workflow** on branch `feature/wedding-vfx-assets`. Provide the exact source path and the production tracking JSON path. Download the `wedding-vfx-master` artifact only after the workflow completes successfully, then inspect the preview and full-resolution MP4 before delivery.
