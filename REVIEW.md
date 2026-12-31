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
