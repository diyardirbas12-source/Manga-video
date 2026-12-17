# Visual Effects Assets

This directory is reserved for non-destructive visual-effects assets used by video-compositing workflows.

## Intended layout

- `overlays/` — transparent RGBA energy, sparks, and light-streak elements.
- `textures/` — procedural masks, noise maps, and distortion textures.
- `blender/` — Blender compositor/node-group assets and reusable VFX scene files.
- `tracking/` — motion-tracking data and roto masks generated for a specific source clip.

## Preservation rules

- Keep source footage in `input/`; never overwrite or re-encode the original file in place.
- Render all composited results to a separate output directory.
- Do not retouch, replace, reshape, or otherwise alter the identity or appearance of people in the source footage.
- Use tracked masks and depth-aware placement for effects; do not assume a fixed screen position is a valid substitute for tracking.
- Keep effects subtle and physically integrated: match exposure, color temperature, motion blur, grain, and occlusion to the source footage.

## Current status

This is an asset-location scaffold only. No wedding-footage tracking, Blender compositor, or rendered effects have been added or run yet. The current repository's existing workflows are for manga narration and a separate stylized 3D romance render; they do not currently implement live-action wedding VFX.
