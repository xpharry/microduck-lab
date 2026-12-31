# Experiment sequence

## Task 01

Prepare the pinned simulation environment and review the [results](REVIEW.md).

## Task 02 — First Duck Motion v0.1.0 accepted

Ran the pinned official VelStand walk slot from the
[policy set](https://huggingface.co/pollen-robotics/microduck-policies/tree/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc).
Use the [replay instructions](README.md) for headless runs. The equivalent
interactive entry point after downloading the model is

```bash
root="$PWD"
cd third_party/microduck_rl
"$root/.venv/bin/python" scripts/infer_policy.py --walking "$root/models/velstand.onnx" --new-cmd-obs
```

Use Up to walk, A/E to turn and Space to stop in the terminal. The interactive
delay is unseeded. See [results](REVIEW.md) for the repeatable commands and
the observed weak response to smaller inputs.

## Open command tracking issues

Mean forward speed was 0.1393 m/s at 0.30 m/s commanded. Mean yaw rate was
0.8449 rad/s at 1.50 rad/s commanded. At 0.20 m/s and 0.80 rad/s both feet
remained planted throughout the command window. These findings remain open
and were accepted for v0.1.0.

How does gait initiation depend on command magnitude, onset and delay seed?
A controlled sweep could separate these effects. No sweep or training is scheduled.

## Task 03A — observation and action semantics, approved

The [observation table](docs/policy_observations.md), [joint map](docs/policy_actions.md)
and [control trace](docs/control_pipeline.md) document the accepted CPU path.
The [offline tests](test_velstand.py) cover the interface, torque calculation
and both loop rates. The single-session packer passes small twists through.
The 1.50 rad/s demonstration lies above the training recipe's ±1.0 rad/s
yaw range. The low-command response and tracking errors remain unexplained.
All [training and inference differences](docs/control_pipeline.md#training-source-versus-inference)
remain open for investigation. Their effects on tracking have not been isolated.
