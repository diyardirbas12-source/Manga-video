# Blender VFX scene

`scripts/render_vfx_overlay.py` is the authoritative Blender scene builder. It reads the per-frame subject tracks and creates the transparent effect pass.
The scene is rebuilt deterministically for every job; no pre-existing .blend project or source scene is overwritten.

Output: `output/effects/overlays/frame_000001.png` and subsequent frames.
