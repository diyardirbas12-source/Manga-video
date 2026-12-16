# Manga-video

A free, open-source manga-video pipeline. It accepts either an existing MP4 video or PDF manga pages, then adds Arabic narration, original procedural background music, and generated impact accents.

## Build from an existing video (MP4)

1. Upload one MP4 file into `input/` (the workflow uses the first MP4 it finds).
2. Review and edit `narration_ar.txt` so it matches the video.
3. Open **Actions → Build Manga Video → Run workflow**. Uploading or pushing a file under `input/` also triggers the workflow.
4. When the run completes successfully, download the artifact named `manga-video-with-narration-music-sfx`.

When an MP4 exists in `input/`, the workflow copies it into the processing folder and skips PDF rendering.

## Build from PDF pages

1. Upload a chapter PDF into `input/`.
2. Edit `narration_ar.txt` for that chapter.
3. Run **Actions → Build Manga Video**. The workflow renders the PDF pages into a slideshow, then adds audio.

## Audio and limitations

- Arabic speech is generated offline using eSpeak NG. It is synthetic and does **not** clone the uploader's voice.
- The narration is supplied by `narration_ar.txt`; the pipeline does not automatically understand the video or summarize arbitrary manga chapters. Review the text before each build.
- Music and impact sounds are synthesized from mathematical waveforms; no copyrighted recordings are bundled.
- GitHub Actions usage is subject to plan quotas and artifact-retention limits. No paid TTS/music API is required, but compute is not unlimited.

## Local run

Install Python 3.11, FFmpeg, FFprobe, and eSpeak NG, then:

```bash
python -m pip install -r requirements.txt
mkdir -p output
cp input/your-video.mp4 output/
python scripts/audio_post.py --video-dir output --text narration_ar.txt --output-dir output/final
```


## Create a human-character 3D romantic short

A separate Blender-based scene generator creates a 30-second rainy-street romance with two human-shaped 3D characters, cinematic lighting, a rose, and an H.264 MP4 output.

1. Open **Actions → Render cinematic human 3D romance → Run workflow**.
2. Set `render_mode` to **full** and choose **720p** or **1080p** under `render_quality`.
3. For a quick visual check, keep `render_mode` on **preview**; this renders the key story frames only.
4. Download the `cinematic-human-romance` artifact after the full render and final-master validation succeed.

The renderer uses rigged human GLB characters, a textured rose prop, CC0 city-building assets, animated rain, and Blender/FFmpeg on GitHub Actions. The result is a stylized 3D animation, not live-action or photorealistic scanned footage. The workflow supports a 960×540 visual preflight and selectable 720p or 1080p full renders; the finalizer preserves the source resolution and scales the Arabic title graphics accordingly. GitHub Actions availability and quotas apply.


The human 3D romance render workflow can also be started by updating this repository on the main branch.
