# Manga-video

A GitHub Actions workflow that converts chapter PDF pages into an MP4 slideshow.

## Add your chapter

1. Open the repository's `input/` folder.
2. Upload the chapter PDF there. The PDF must be inside `input/`, not at the repository root.
3. Open **Actions → Build Manga Video → Run workflow** (or push the PDF to `main`).
4. Open the completed workflow run and download the `manga-video-mp4` artifact.

## Output

- MP4, H.264 video, 1920×1080, 30 fps.
- Five seconds per PDF page.
- Original page proportions are preserved; pages are centered on a black 16:9 canvas.
- Artifacts are retained by GitHub Actions for 14 days.

## Local run

Install FFmpeg, then:

```bash
python -m pip install -r requirements.txt
python scripts/render_manga.py --input-dir input --output-dir output
```

This pipeline creates a page-by-page slideshow. It does not yet add narration, subtitles, panel animation, or AI-generated scene transitions.
