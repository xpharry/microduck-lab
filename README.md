# Microduck Lab

[Forward walking](outputs/velstand/forward.mp4) · [Turning](outputs/velstand/turn.mp4) · [Standing](outputs/velstand/stand.mp4) · [Measurements](outputs/velstand/metrics.csv)

## Reproduce the VelStand experiment

Follow the [environment setup](docs/environment.md) first. Run from the lab root
with curl and Git available. A missing model downloads from the pinned public
Hub revision. An existing file with the wrong digest stops the run.

```bash
.venv/bin/python scripts/infer.py
.venv/bin/python scripts/evaluate.py
MUJOCO_GL=egl .venv/bin/python scripts/render.py
```

The first command runs CPU MuJoCo and ONNX Runtime without a display. The next
two independently read the saved states. Rendering uses EGL, DejaVu Sans fonts
and the imageio-ffmpeg binary from the locked environment. Use a GPU-visible
shell for accelerated rendering. Add `--preview` to render PNGs only.

The links above resolve locally after generation. Repeating the commands replaces
the same scenario files in ignored `outputs/velstand/`. Each scenario produces
an NPZ trajectory, tracking plot, PNG at 3.60 s and eight-second H.264 MP4 at
25 fps. The camera follows XY with fixed azimuth. Green L/R dots show foot
contact. X is world displacement from the initial pose and yaw is unwrapped.

See the [experiment configuration](experiments/velstand.json), [policy interface](docs/policy-interface.md),
[review](REVIEW.md), [architecture and pins](docs/architecture.md) and [roadmap](ROADMAP.md).
The independent Task 01 CUDA smoke check remains `.venv/bin/python scripts/verify.py`.
