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
