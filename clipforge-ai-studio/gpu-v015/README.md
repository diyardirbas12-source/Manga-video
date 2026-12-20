# ClipForge GPU 0.15.0

## Integrated WebView GPU mask refinement

The 0.15.0 build wires `web/gpu-mask-refinement.js` into `native-segmentation-bridge.js` and loads it before the editor application. The bridge captures the same decoded video frame at the requested output dimensions (maximum 960 px per side), while LiteRT continues to infer a 256×256 person mask. A WebGL 1 fragment shader performs a 5×5 joint-bilateral upsampling pass, using the full-resolution frame luminance as edge guidance and the mask's letterbox rectangle for exact coordinate mapping. The refined alpha canvas is then consumed by the existing person compositing path.

If WebGL initialization, context creation or rendering fails, the bridge uses the existing Canvas 2D resize/feather path. The GPU resources are released by the existing memory-trim hook. A single-frame guard prevents a later frame from overwriting the guide image while a native inference request is pending.

This is edge-guided upsampling, not a new segmentation model. It can align the existing confidence mask more closely with visible image boundaries; it cannot reconstruct hair, fingers, occluded limbs or semantic regions that the 256×256 model did not detect. The 5×5 filter is spatial and does not replace temporal tracking or scene-cut handling. There are no physical-device GPU timing or quality measurements yet.

## GPU transitions

The existing WebGL transition layer accelerates its supported crossfades, wipes, iris and dip transitions. It retains the Canvas 2D implementation as a fallback. Effects not listed in `gpu-transitions.js` continue through the existing renderer.

## Standalone Android GLES prototype

`src/main/java/com/clipforge/gpu/GpuCompositor.java` remains a standalone GLES 3 prototype in this repository only. It is not copied into the 0.15.0 APK and is not part of the production mask path. Do not describe it as an integrated Android native compositor.

## Automated checks

The build checks JavaScript syntax, runs the app's complete Node unit-test suite, validates Android release metadata/XML, runs Kotlin unit tests and lint, assembles debug and optimized APKs, verifies package IDs/signatures, and archives the exact source used for the build. The WebGL tests use a deterministic mock context to test initialization/draw/fallback plumbing; they do not prove shader output quality or GPU speed on physical hardware.

## Infinix HOT 60i device test plan

Record the exact model, OS/build and GPU/driver. Record physical RAM separately from virtual RAM. Use the same APK, clips and settings; record battery level, ambient temperature, charging state, brightness, refresh rate and network state. Start unplugged at 60–80% battery after cooling to a stable baseline. Run each case at least three times with cooldown to within 2°C of initial battery temperature. Do not defeat thermal protection. Battery temperature is not SoC temperature; thermal sensors may be restricted.

Test 720p and 1080p 30 fps clips, 10 s and 60 s; 24/30 fps preview; fine hair, motion blur, low light, fast cuts and occlusion; 1, 3 and 5 layers; masked effects and transitions; seek/scrub, pause/resume, background/foreground, low-memory and export cancellation. Include 480p fallback. Run 5, 15 and 30 minute loops and 1/5/10 minute exports where supported. Compare GPU on/off on the same input. Record mask edge halos, temporal flicker, dropped frames, crashes, ANRs, PSS, thermal status, battery drain and export wall time.

Proposed acceptance gates (not measured results): 720p preview p95 frame time ≤33.3 ms and <5% dropped frames; no crash/ANR/OOM in a 30-minute loop; no sustained severe thermal status; export A/V drift <100 ms; no visible mask regression against baseline. If gates fail, disable GPU refinement on that device or reduce preview resolution/mask cadence while retaining the software fallback. Use Perfetto frame timelines for Surface/WebGL rendering. Measure GPU time only with a supported disjoint timer query; otherwise report it as unavailable and separate CPU submission time from GPU time.

Run the diagnostics sampler with Android platform-tools and authorized USB debugging:
```bash
python3 tools/benchmark.py --package <actual.application.id> --seconds 300 --out run01
```
The script samples diagnostics; it does not automate the editing scenario or measure GPU time. Inspect missing fields and errors; never treat blanks as zero. Keep personal data out of shared logs and use media without private content.
