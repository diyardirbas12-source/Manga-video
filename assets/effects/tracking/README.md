# Subject tracking and mattes

The VFX pass requires a first-frame bounding box for each person to identify. Edit `subjects.example.json` and set a normalized `bbox` for each person:

`[x, y, width, height]`, with values from 0 to 1, measured from the top-left corner.

The tracker uses OpenCV pyramidal Lucas-Kanade optical flow to follow those regions and can create per-frame GrabCut mattes. The labels are user-defined: the tracker does not infer who is the bride or groom. Review the tracking JSON and mattes before rendering a final master.

The example boxes are placeholders, not coordinates for a particular video.
