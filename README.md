# Manga-video

A free, open-source manga-to-video pipeline. GitHub Actions renders PDF pages and adds Arabic narration, original procedural background music, and generated impact accents.

## What is automated

1. PDF pages in `input/` are rendered into an H.264 slideshow.
2. `narration_ar.txt` is converted to Arabic speech using the free offline `espeak-ng` engine.
3. Original ambient music and impact accents are synthesized programmatically (no stock samples or music-generation API).
4. FFmpeg mixes the audio and exports an MP4 artifact.

## Build a chapter

1. Upload your chapter PDF into `input/` (not the repository root).
2. Edit `narration_ar.txt` so it accurately summarizes that chapter. The included text is only a starter narration for the first chapter; it is not automatically inferred from every uploaded PDF.
3. Open **Actions → Build Manga Video → Run workflow**, or push a change to `input/`, `scripts/`, `narration_ar.txt`, or the workflow.
4. Download the artifact named `manga-video-with-narration-music-sfx` from the completed run.

## Local run

Install Python 3.11, FFmpeg, FFprobe, and espeak-ng, then:

```bash
python -m pip install -r requirements.txt
python scripts/render_manga.py --input-dir input --output-dir output
python scripts/audio_post.py --video-dir output --text narration_ar.txt --output-dir output/final
```

## Important limitations

- The default Arabic voice is the offline eSpeak NG synthesizer. It is free and works without an API, but it sounds synthetic rather than like a human voice. It does **not** clone the uploader's voice.
- The script does not claim to understand manga panels or automatically summarize arbitrary chapters. Review and replace `narration_ar.txt` for each chapter before building.
- Music and impact sounds are generated from mathematical waveforms; no copyrighted recordings are bundled.
- GitHub Actions usage is subject to GitHub's plan quotas and artifact-retention limits. “Free” means no paid TTS/music API is required, not unlimited compute.
