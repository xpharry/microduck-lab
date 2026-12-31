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

## Task 03B — training analysis, approved

- [Training environment](docs/training_environment.md) traces the registered historical task, observations, transitions, command mixture and episode boundaries.
- [Reward inventory](docs/reward_function.md) records all 28 terms and their schedules.
- [Domain randomization](docs/domain_randomization.md) distinguishes persistent variation, reset events and feedback delays.
- [PPO and provenance](docs/ppo_configuration.md) separates the v7 checkpoint, its documented launch and later defaults.
- [Training versus inference](docs/training_inference_comparison.md) extends the Task 03A discrepancies and ranks questions for follow-up.

## Task 03C — approved

[Command response](docs/command_response.md) covers 455 trials. Forward starts
varied across seeds around 0.2425 m/s. No yaw step through 1 rad/s initiated
gait from rest. Faster motion followed by lower commands sustained stepping
at targets where starting failed. Rising ramps also differed from step inputs.

Open questions include the lower maintenance boundary, sensitivity to preparation
and ramp duration, and the cause of undertracking. Yaw preparation exceeded the
historical command range. The [training and inference discrepancies](docs/training_inference_comparison.md)
and proposed actuator and backlash comparisons remain unresolved.

## Task 03D — approved

[150 paired trajectories](docs/causal_ablation.md) reproduced the forward
entry-state effect. Changing command delay affected marginal starts. Earlier
starts with synchronized observations or the historical motor approximation
still left substantial steady error. Both official teacher exports were evaluated.
Independent verification against original training checkpoint bytes remains open.

## Task 04 — recommended baseline, pending review

Preserve the [evaluation and training controls](docs/causal_ablation.md#hypothesis-inventory-and-task-04-recommendations).
Start with a versioned reconstruction of the historical PPO and teacher pipeline.
Separate training interventions on supervision, command sampling and reward design.
