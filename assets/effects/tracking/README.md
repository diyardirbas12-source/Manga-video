# Subject tracking and mattes

The VFX pass uses labelled, shot-specific tracking keyframes. Edit `subjects.example.json` before rendering.

## Keyframe format

Each entry in `shots` is the first frame of a continuous camera shot:

```json
{
  "shots": [
    {
      "start_time": 0.0,
      "subjects": {
        "bride": { "bbox": [0.42, 0.12, 0.30, 0.80] },
        "groom": { "bbox": [0.14, 0.10, 0.30, 0.82] }
      }
    },
    {
      "start_time": 12.4,
      "subjects": {
        "bride": { "bbox": [0.22, 0.36, 0.22, 0.54] },
        "groom": { "bbox": [0.40, 0.38, 0.38, 0.52] }
      }
    },
    {
      "start_time": 25.0,
      "subjects": {}
    }
  ]
}
```

The numbers above are an illustration of the format, not verified coordinates for your footage. Set the actual `start_time` and boxes for each shot. A box is `[x, y, width, height]`, normalized from 0 to 1, measured from the top-left of the full video frame.

A shot with `subjects: {}` deliberately has no person effects. Leave a person out of a shot's `subjects` map when that person is not visible. The labels are editor-supplied; the tracker does not identify bride/groom automatically.

## Tracking and protection

Within each shot, OpenCV pyramidal Lucas–Kanade optical flow follows the selected regions. Robust affine estimation allows moderate translation and scale changes. A hard-cut detector watches for scene changes. If a detected cut has no matching configured keyframe, all effects are disabled until the next configured shot. This is intentionally safer than letting a track drift onto guests or background objects.

With `--matte`, GrabCut creates approximate per-frame foreground masks. These place the energy pass behind the tracked people. The mattes are not production-grade hair/veil rotoscoping; inspect them around hair, lace, veils, hands and overlapping bodies.

The optional `--select-rois` flag provides interactive first-shot box selection on a desktop with an OpenCV display. GitHub Actions is headless, so edit the JSON keyframes there.
