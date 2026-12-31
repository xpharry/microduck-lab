# Engineering review — Task 03D

**Approved.** [Ablation results, limitations and Task 04 proposals](docs/causal_ablation.md)
cover the entire 150-trial budget. Five matched delay seeds were used per cell.

- At 0.24 m/s, 0/5 settled trials started, while both intermediate histories and established walking yielded late gait in 5/5 each.
- At 0.2425 m/s, 3/5 randomized-delay trials started. Zero and fixed four-step delays each yielded 0/5. At 0.25 all three delay settings gave 5/5.
- Synchronized observations and the historical motor approximation shortened mean latency for the same three near-transition initiators. The latter comparison includes a different preparation state and a bundle of servo changes.
- The official walking teacher started 5/5 at 0.2425 yet reached only 0.127 m/s. Both public exports match pinned Hub hashes. Run attribution relies on upstream documentation. Training causality remains open.

The 30 overlapping reference trajectories reproduced Task 03C exactly across six recorded arrays. Analysis checked all target deliveries, matched prefixes and finite recordings. No falls or unexpected active ground contacts occurred. All seven existing regression tests passed. Task 02 and 03C configurations and recordings remain unchanged. Generated data and teacher files are ignored. No training was performed.

# Engineering review — Task 03C

**Approved.** [Command response report and video gallery](docs/command_response.md)
cover 110 baseline, 145 refinement and 200 matched history trials.

- At 0.2425 m/s, two of five baseline-style starts succeeded, separated by 8.5 s in onset latency. No yaw command in the requested baseline initiated gait. The exploratory yaw extension reached five starts at 1.275 rad/s.
- All 100 trials approaching from faster motion showed late gait. None of the 50 rising ramps produced gait during the hold. At 0.30 m/s from rest, steady forward speed averaged 0.1493 m/s. The root-frame estimate agreed within 0.0001 m/s at reported precision.
- History dependence is established for these schedules. A causal mechanism and universal thresholds remain open. Yaw maintenance used an initial 1.50 rad/s command outside the historical range.

All seven regression tests passed. After an interrupted history batch the remaining 41 trials were regenerated. Analysis validated all 455 recordings against their schedules and checked finite arrays. Paired zero controls matched exactly. Independent repeats of forward 0.2425 seed 44 from rest and yaw 1.0 seed 42 descending matched every stored array. No falls or unexpected floor contacts occurred.

The four plots, eight 350-frame videos, two CSVs and raw recordings are local and ignored. Task 02 output checksums, the pinned policy digest and clean upstream submodules were verified. No training or controller changes.

# Engineering review — Task 03B

**Approved.** The official VelStand artifact maps to the v7 training
run j4i6yoq2 at model_1250.pt. Upstream describes the later official v9 release
as the same policy after a rollback. The [provenance record](docs/ppo_configuration.md)
distinguishes the documented 4,096-world warm start from the registry defaults
and subsequent yaw-remap and metal-gear recipes.

## What the audit established

- The [training task](docs/training_environment.md) uses a partial 61-value
  actor view and a privileged critic with 76 expected inputs. The widths are
  derived from source and sensor shapes. The critic was not instantiated.
- All [28 configured reward terms](docs/reward_function.md) matched the
  historical registry by name and starting weight. All 11 weight schedules
  matched their final values. Recovery incentives start after iteration 600,
  and six protection terms reach full weight after 1000.
- [Teacher supervision](docs/ppo_configuration.md#second-update-after-ppo)
  is an additional actor update after PPO. The walk anchor is distinct from
  the warm-start parent. Upstream reports weak yaw in that anchor.
- The [sampling rules](docs/training_environment.md#command-generator)
  concentrate forward-only draws at +0.30 m/s. Generic draws still cover
  smaller speeds. This is a training distribution effect, separate from a
  runtime command threshold.
- The [randomization audit](docs/domain_randomization.md) found a 5×5
  generator in the reconstructed registry despite a 10×20 declaration.
  It also identified a default 1.75 A phase-current limit in historical BAM.
  The original job's realized terrain and actuator state remain unverified.

## Limits and next decision

The analysis used archived source, configuration imports, pinned package code
and existing results. The original job YAML, optimizer state and sampled
trajectories were unavailable to this audit. Source settings alone cannot
attribute the measured tracking deficit to training, actuator physics or
feedback timing. The [Task 03C proposals](docs/training_inference_comparison.md#task-03c-proposals-only)
describe comparisons that could distinguish these explanations.

All seven regression tests passed, including the existing standing replay.
No training, command sweep, policy modification or upstream edit
was performed for Task 03B. The earlier reviews remain below.

# Engineering review — Task 03A

**Approved.** The [observation trace](docs/policy_observations.md)
accounts for all 61 inputs, including the affine normalization embedded in
the pinned model. The [action trace](docs/policy_actions.md) maps all 14
outputs to named hinges and distinguishes independent mouth control from
policy feedback. The [closed-loop analysis](docs/control_pipeline.md)
links the inference commit, the manifest's training commit and BAM source.

## Findings

- [Single-session selection](docs/control_pipeline.md#command-processing)
  leaves a tiny nonzero twist intact. The optional two-network threshold
  cannot explain the accepted single-network behavior.
- [Timing](docs/control_pipeline.md#one-control-interval) has two distinct
  effects. Derived IMU and trunk data in the tested loop lag integrated
  coordinates by one 5 ms step. The controller independently selects targets
  aged 15–30 ms. The previous-action input reflects the last inference.
- [Motor control](docs/control_pipeline.md#from-angle-error-to-torque) uses
  firmware proportional gain, supply-limited PWM and back-EMF. The XML
  position gains do not run in this BAM path.
- [The training comparison](docs/control_pipeline.md#training-source-versus-inference)
  identifies backlash, noise, delay, motor and command distribution differences.
  The 1.50 rad/s turn exceeds the documented training range. Neither this
  observation nor the source comparison establishes a cause for weak tracking.

## Verification and scope

Five [offline tests](test_velstand.py) passed with the accepted weights.
They check synthetic slot order, ONNX graph and previous output, transmission
indices and limits, seeded lag and computed torques, and 400 real policy calls
over the original eight-second stand. Synthetic targets were never stepped.
Run from the lab root with `.venv/bin/python -m unittest -v test_velstand`.
No upstream changes, weight or gain edits, training, or command sweep.
The Task 02 results below remain the accepted baseline.

# Engineering review — Task 02

**VelStand stood, walked and turned in CPU MuJoCo. Tracking was incomplete.**
All five runs used the same official policy, production mixed-gear BAM settings,
flat scene and delay seed 42. Each started with one second at rest, held a
constant command for six seconds and returned to zero for the final second.
No training or hardware control was involved.

## Results

Measured means cover [1, 7) seconds including command onset. Velocities use
heading coordinates. Displacements use the fixed world frame. Yaw is unwrapped.
The plots show all eight seconds. No performance cutoff was imposed.

| Video | Command | Mean forward m/s | Mean lateral m/s | Mean yaw rad/s | World ΔX m | Δyaw rad | Plot |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [Stand](outputs/velstand/stand.mp4) | zero | −0.000001 | 0.00011 | 0.00054 | −0.00001 | 0.00322 | [Plot](outputs/velstand/stand_tracking.png) |
| [Forward](outputs/velstand/forward.mp4) | 0.30 m/s | 0.13929 | −0.00008 | −0.02419 | 0.82048 | −0.14517 | [Plot](outputs/velstand/forward_tracking.png) |
| [Turn](outputs/velstand/turn.mp4) | 1.50 rad/s | 0.02790 | 0.00605 | 0.84492 | −0.01615 | 5.06952 | [Plot](outputs/velstand/turn_tracking.png) |
| [Forward, low](outputs/velstand/forward_low.mp4) | 0.20 m/s | 0.00131 | 0.00023 | −0.00279 | 0.00787 | −0.01671 | [Plot](outputs/velstand/forward_low_tracking.png) |
| [Turn, low](outputs/velstand/turn_low.mp4) | 0.80 rad/s | 0.00017 | 0.00030 | 0.01413 | 0.00094 | 0.08478 | [Plot](outputs/velstand/turn_low_tracking.png) |

The two lower commands were tested first. Both feet remained in contact for
the entire command window. Raising the inputs to the upstream keyboard maxima
produced alternating contacts. Left/right contact fractions were 56.3%/54.3%
walking and 53.7%/54.2% turning. Forward tracking RMSE was 0.16489 m/s and
turn rate RMSE was 0.75797 rad/s in the higher-command runs. The walking trial
drifted −0.06876 m laterally in world coordinates. A separate exploratory run
with upstream plastic gears also showed little response at the lower inputs.
The table uses only the default mixed gears. One seed and two magnitudes per
axis cannot establish a command threshold or explain the response.

## Integrity and limitations

- No falls observed. Across the five runs, base height spanned 0.11241–0.12500 m.
  Peak absolute roll and pitch were 0.09942 and 0.05656 rad. No non-foot geom
  made active floor contact. These are observations, without a fall classifier.
- No unexpected clock resets, MuJoCo warnings or non-finite values occurred.
  The runner aborts on those events. The evaluator verifies the command schedule,
  sample spacing and previous-action feedback.
- A separate fresh download verified the pinned Hub revision and SHA-256.
  A second execution produced exactly equal arrays for all five trajectories
  on this workstation. Cross-platform bitwise reproducibility is untested.
- Headless NVIDIA EGL on the RTX 3090 produced five 960×544 MP4s. FFmpeg
  counted 200 frames and 8.0 seconds per video. The replay uses saved poses,
  with no policy queries or physics integration during rendering.
- [Metrics CSV](outputs/velstand/metrics.csv) includes command-window means,
  RMSE, final-second means, whole-run extrema and contact summaries.
  [Interface documentation](docs/policy-interface.md) describes the state arrays,
  mouth handling, motor limits and timing. The [configuration](experiments/velstand.json)
  and [instructions](README.md) reproduce the experiment.

First Duck Motion v0.1.0 was accepted with tracking error and weak low-command
response recorded as open issues. Outputs and model files remain local.

## Task 01, 2026-12-30

**Pass for local headless simulation.** The [setup](docs/environment.md) was
run on the RTX 3090 workstation. The [two gitlinks](docs/architecture.md)
match clean upstream working trees. At the initial review only the gitlinks and .gitmodules were
staged. The approved baseline was later committed as fd4f1b6.

| Check | Evidence |
| --- | --- |
| Environment | Both isolation tests passed. Frozen uv installation succeeded and pip check reported no broken requirements. |
| GPU | Host nvidia-smi, Torch and Warp identified the RTX 3090. Warp compiled MuJoCo kernels on cuda:0. |
| Physics | Mjlab-Velocity-Flat-MicroDuck, one play environment, seed 42, zero actions of shape (1, 15), four steps, 0.0800 simulated seconds. Finite actor observations, rewards and qpos on CUDA with no termination or truncation. |
| Scope | No PPO, hardware operation, changes to robot-lab, system CUDA or driver changes, or policy inference. |

The test exercises the upstream play environment directly to bound the run
without optimization or a viewer. Local console output is in ignored
`.cache/verify.log`. This short check does not establish long-run stability,
training throughput or viewer compatibility.

## Findings for review

- The restricted sandbox could not access the driver. The host succeeded.
- mjlab warns that joint expressions also match seven sites. The smoke test
  uses the upstream 15 joint actuators. No site actuators were added.
- Warp warns that warp.context.runtime is deprecated. Retest on future upgrades.
- The official VelStand export uses the older 61-input, 14-output contract.
  The pinned inference script handles the mouth separately. Confirm that path
  and gait behavior in [Task 02](ROADMAP.md) before drawing conclusions about
  policy compatibility. Only the Hub manifest and file metadata were inspected.
