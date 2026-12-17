# Procedural VFX textures

`scripts/generate_vfx_textures.py` creates deterministic, reusable texture maps here at render time:
- `energy_noise.png`: animated-looking breakup for emissive energy materials.
- `radial_glow.png`: soft radial opacity mask for glow falloff.

The PNGs are generated artifacts and need not be committed. Blender loads these maps when building the overlay scene.
