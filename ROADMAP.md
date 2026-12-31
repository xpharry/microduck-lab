# Experiment sequence

## Task 01

Prepare the pinned simulation environment and review the [results](REVIEW.md).

## Task 02 proposal — rehearse the shipped gait

Use the [official policy manifest](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json).
The default walk slot is `velstand.onnx`, which also stands at zero command.
The set also contains alpha_walking, alpha_stand, alpha_ground_pick, alpha_sitstand,
ball_kick_left, ball_kick_right, roller, roller_crouch and roller_stand_up ONNX files.

After Task 01 review, use a desktop terminal with OpenGL access. From the lab root
run the following in Bash. The digest comes from the pinned Hub LFS metadata.

```bash
(
  set -eu
  root="$PWD"
  mkdir -p models
  rev=9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc
  url=https://huggingface.co/pollen-robotics/microduck-policies/resolve/$rev
  curl -fsSL "$url/velstand.onnx" -o models/velstand.onnx
  echo 'ce894d30b3343036d499bfac1102bdaa58d59a21c1b58401ecb70fb6a2f63e0a  models/velstand.onnx' | sha256sum -c -
  cd third_party/microduck_rl
  "$root/.venv/bin/python" scripts/infer_policy.py --walking "$root/models/velstand.onnx" --new-cmd-obs
)
```

The working directory resolves the relative scene XML. Keep default BAM and delay.
Expect 61 observations and 14 actions at 50 Hz. The additional mouth joint holds
its default angle. Observe five seconds at rest, press Up in the terminal to walk,
then Space to stop. Repeat with A or E to turn and Space to stop. Close the viewer.
Record the revision, commands, stability, falls and any errors in ignored
`outputs/`. Pass if it stands, moves on command and returns to rest without falling.
Stop on shape errors or instability. Do not deploy to hardware.

For a future training checkpoint, mjlab's `play <TASK_ID> --wandb-run-path <entity/project/run_id>`
is the viewer entry point. Use the upstream export script to bake in normalization
before ONNX rehearsal. The shipped ONNX requires no training checkpoint.
