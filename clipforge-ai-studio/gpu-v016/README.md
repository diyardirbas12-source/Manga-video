# ClipForge AI Studio 0.16.0 — Shared GPU Composite Pipeline

## What is integrated

- A single shared WebGL 1 renderer handles the final composite-frame pass and supported transitions. It uploads the completed V1/V2/V3/effects canvas, renders the final pass on the GPU, then copies the completed GPU canvas back into the existing capture canvas.
- Preview and browser-based export use the same GPU pass after layers and transitions have been composed. This avoids separate preview/export render behavior.
- The GPU transition adapter reuses the shared renderer instead of creating another independent WebGL context. It accelerates crossfade, directional wipes, diagonal, iris/circle-open and dip-to-black/white transitions; other transitions remain on the existing Canvas 2D renderer.
- GPU-guided 5×5 mask refinement, final composite frames and supported transitions now reuse the same browser WebGL context and texture pool. Android LiteRT GPU/CPU inference remains a separate native model runtime.
- A user-facing GPU toggle allows the feature to be disabled without changing the existing project or editor settings.

## Fallback contract

The existing Canvas 2D compositor and native Media3 export path are not replaced. The GPU pass is only used by the browser/Canvas compositing path. Native Media3 simple-cut exports continue as before.

If WebGL is missing, shader compilation/linking fails, the context is lost, a GPU command reports an error, the user turns GPU off, or memory pressure becomes critical, the GPU renderer disables itself and the current frame remains on the original Canvas path. The GPU canvas is copied back only after a successful pass. Oversized frames beyond the device texture/pixel limits bypass GPU without disabling it. The default shader grade is neutral (no exposure, contrast, saturation, vignette or grain change), so enabling the GPU pass does not intentionally alter source colors.

## Resource limits

The former separate WebGL context for mask refinement has been replaced by a small adapter to the shared renderer; the mask shader preserves its alpha output and converts the letterbox rectangle from top-origin to GL texture coordinates. The shared renderer caps output at the device-reported maximum texture size and 3,145,728 pixels per pass. Larger exports use the existing Canvas/native route. Texture storage is reused for consecutive frames of the same dimensions. The renderer measures a conservative per-pass round trip (texture upload + GPU draw + completion wait), not a pure hardware GPU timer. If it exceeds 44 ms on five consecutive passes, GPU is disabled before copying the fifth output and the original Canvas frame remains intact. GPU objects are released on critical memory pressure and page teardown.

## Validation

The WebGL tests check frame rendering, texture reuse, shared mask refinement/context reuse, shared transition rendering, no-WebGL fallback, shader/draw-error fallback, oversized-frame bypass, manual disable/re-enable, resource release and automatic disable after five consecutive slow passes without overwriting the final failing frame. The application validation script checks the GPU assets, script ordering, user controls and offline service-worker cache. These tests use a mock WebGL context; they do not prove real shader output, device FPS, temperature, battery drain or visual quality on the Infinix HOT 60i.

## Required physical-device checks

Use the same media and export settings for GPU ON and OFF. Test 720p and 1080p 30 fps clips, short and long edits, hair/motion blur/low light/occlusion, 1/3/5 layers, transitions, seek/scrub, pause/resume and 5/15/30-minute sessions. Record median and P95 render time, dropped frames, crashes/ANRs, memory, thermal status, battery temperature and export time. Stop GPU testing if Android reports severe thermal pressure. Treat GPU mode as optional until those measurements pass. Do not compare battery temperature with SoC temperature.
