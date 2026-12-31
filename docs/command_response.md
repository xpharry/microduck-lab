# VelStand command response · Task 03C

**The same command can sustain steps that it rarely initiates.** After walking at 0.35 m/s, all five seeds still stepped in the last two seconds at 0.20 m/s. From rest none started at 0.20. Turning showed the same dependence on history, with an important qualification. The initial turn used 1.50 rad/s, beyond the ±1 rad/s [historical command range](training_environment.md).

## Step commands from rest

Each row summarizes five delay seeds. Speeds are heading-frame means ± sample SD across trials, including trials without steps. RMSE is the mean of the five within-trial RMSEs. The two windows cover the whole 10 s command and its last 8 s. Latency averages only observed starts. Units follow the command axis.

| Forward m/s | Starts | Latency s | Full | Steady | RMSE full / steady |
|---:|---:|---:|---:|---:|---:|
| 0.2400 | 0/5 | — | 0.0012 ± <0.0001 | 0.0001 ± <0.0001 | 0.2389 / 0.2399 |
| 0.2425 | 2/5 | 5.395 | 0.0230 ± 0.0471 | 0.0252 ± 0.0539 | 0.2209 / 0.2178 |
| 0.2450 | 5/5 | 2.737 | 0.0890 ± 0.0130 | 0.1067 ± 0.0099 | 0.1651 / 0.1448 |
| 0.2500 | 5/5 | 0.730 | 0.1155 ± 0.0006 | 0.1245 ± 0.0006 | 0.1391 / 0.1271 |
| 0.3000 | 5/5 | 0.369 | 0.1434 ± 0.0004 | 0.1493 ± 0.0005 | 0.1598 / 0.1522 |
| 0.4000 | 5/5 | 0.156 | 0.1959 ± 0.0008 | 0.1990 ± 0.0012 | 0.2061 / 0.2021 |

The baseline bracket was 0.225–0.25 m/s. Adding interior points every 0.0025 m/s found no starts through 0.24, mixed starts at 0.2425 and five starts at each tested level from 0.245 up. At 0.2425 seed 44 started at 1.145 s and seed 42 at 9.645 s. A shorter observation would miss the second start. The steady window can include delayed initiation.

| Yaw rad/s | Starts | Latency s | Full | Steady | RMSE full / steady |
|---:|---:|---:|---:|---:|---:|
| 1.000 | 0/5 | — | 0.0142 ± 0.0001 | 0.0019 ± 0.0001 | 0.9879 / 0.9981 |
| 1.225 | 1/5 | 0.580 | 0.1401 ± 0.2709 | 0.1301 ± 0.2872 | 1.1044 / 1.1121 |
| 1.250 | 3/5 | 0.517 | 0.3908 ± 0.3389 | 0.3911 ± 0.3554 | 0.9091 / 0.9086 |
| 1.275 | 5/5 | 0.520 | 0.6578 ± 0.0135 | 0.6691 ± 0.0083 | 0.6999 / 0.6893 |
| 1.500 | 5/5 | 0.224 | 0.8309 ± 0.0090 | 0.8395 ± 0.0085 | 0.7635 / 0.7554 |

No tested yaw command through 1.00 rad/s initiated gait. Task 02 demonstrated turning at 1.50, so the exploratory extension runs from 1.025 to 1.50 in 0.025 increments. No starts occurred through 1.20. Every level from 1.275 up produced five starts. All extension points exceed the historical range.

[Forward response and initiation](../outputs/command_sweep/forward_response.png) · [Yaw response and initiation](../outputs/command_sweep/yaw_response.png) · [Foot contacts](../outputs/command_sweep/contacts.png)

## Matched histories

All targets start at t = 6 s after 2 s standing and 4 s preparation. Rest adds 4 s standing. Moving applies 0.35 m/s or 1.50 rad/s for 4 s. Up holds zero for 2 s then ramps linearly to target over 2 s. Down holds the high command for 2 s then ramps to target over 2 s. Ramps use 100 policy intervals. In every moving and down trial gait was detected both during the first 2 s of preparation and during the last 2 s. Hold and recovery durations match baseline.

| Target | Steady speed, rest / moving / up / down | Seeds stepping in final 2 s, same order |
|---|---|---|
| 0.20 m/s | 0.000 / 0.101 / 0.000 / 0.101 | 0 / 5 / 0 / 5 |
| 0.2425 m/s | 0.047 / 0.121 / 0.000 / 0.120 | 3 / 5 / 0 / 5 |
| 0.25 m/s | 0.125 / 0.125 / 0.000 / 0.125 | 5 / 5 / 0 / 5 |
| 0.80 rad/s | 0.003 / 0.377 / 0.002 / 0.380 | 0 / 5 / 0 / 5 |
| 1.00 rad/s | 0.002 / 0.497 / 0.005 / 0.499 | 0 / 5 / 0 / 5 |
| 1.275 rad/s | 0.669 / 0.677 / 0.002 / 0.678 | 5 / 5 / 0 / 5 |

Across all ten targets, 50/50 moving and 50/50 down trials showed late gait. None of the 50 up trials showed gait during the hold. The longer rest also changed marginal counts at 0.2425 m/s and 1.25 rad/s to 3/5 and 4/5. Extra standing advances the delay sequence and changes the state at command onset. Compare histories within the matched block. [All history targets](../outputs/command_sweep/history.png) are equally spaced on the plot.

**Interpretation.** This is evidence for history dependence over ten seconds. A step change may perturb balance enough to start alternating support while a slow ramp permits a stable stance. That hypothesis remains untested. The data establish neither an exact switching threshold nor a unique internal mechanism. Five delay seeds give empirical frequencies only. Late gait does not guarantee uninterrupted stepping. The lower maintenance boundary, negative commands, different ramp durations and transfer to hardware remain open.

## Measurement protocol

The [configuration](../experiments/command_sweep.json) fixes seeds 42–46 and the following criteria, set before baseline. The [recorder](../scripts/command_sweep.py) uses Task 02 setup, policy and [control path](control_pipeline.md) with a fresh simulation per trial. Baseline has 11 levels per axis including paired zero controls, 110 trials. Refinement adds 145 and history adds 200. Each baseline or fine trial stands 2 s, holds 10 s and recovers 2 s. Only the specified twist channel varies. The recorder checks the observed command, zero pose channels and previous action.

- At 200 Hz count active floor constraints for each foot collision geom. Other floor contact is unexpected. Self-contact is outside this measure. Gait begins at the first of three consecutive qualifying single-support bouts alternating sides, each ≥40 ms, first to third start ≤1.5 s. Ignore shorter bouts. A fall requires base height <0.08 m or tilt from upright >40° for ≥100 ms. Across 455 complete records there were zero falls, unexpected floor contacts, simulation warnings, resets or nonfinite values.
- [Trial metrics](../outputs/command_sweep/trials.csv) and [condition summaries](../outputs/command_sweep/summary.csv) have full and steady rows. Windows are half-open. Detection runs separately within each window. Only full-window latency from rest measures initiation. Elsewhere latency measures time to the first qualifying support sequence within the window. Missing events are right-censored and recorded as NaN. See latency_n for the denominator. SD requires at least two observations. Symmetric SD bars can extend below zero.
- pre_gait and late_gait cover the last 2 s before and within the hold respectively. Contact fractions measure time in contact. Edge counts include touchdown and release, comparing each sample to the preceding sample. Maintenance requires qualifying gait both before the hold and in its final 2 s. Other contact duration is in seconds. Height is in metres. Peak absolute roll and pitch use radians at 50 Hz. Raw action RMS and successive difference RMS pool all 14 dimensions and ticks, including the first change from the preceding tick.
- Archives store state at 20 ms boundaries, observations and actions per interval, active contacts and post-step posture per 5 ms. For vx, vy and wz, bias is measured minus requested. Heading estimates rotate XY displacement into the initial heading of each interval and difference unwrapped yaw, dividing by 0.020 s.
- For the [historical tracking terms](reward_function.md), reconstruct instantaneous root velocity from MuJoCo derived fields at the fourth step before a forward refresh. Use angular velocity ω and linear velocity at the subtree COM plus ω × (root position − subtree COM), rotating both into the full root frame. See mjlab 1.3.0 entity/data.py lines 20–31, 245–261 and 453–465. This samples the last dynamics evaluation, about 15 ms into the interval. Body z angular velocity differs from Euler yaw rate. The paired RMS gap includes timing, averaging and frame effects.

At 0.30 m/s steady heading and root means were 0.1493 and 0.1494 m/s, biases −0.1507 and −0.1506, RMSEs 0.1522 and 0.1520, paired RMS gap 0.0020. At 1.50 rad/s the corresponding means were 0.8395 and 0.8313, biases −0.6605 and −0.6687, RMSEs 0.7554 and 0.7679, gap 0.0457. Both measurements show substantial undertracking.

## Replay and reproduction

From the project root with the [lab environment](environment.md) and Task 02 weights installed, run the following. Analysis can be repeated independently from saved NPZ files. Only the final command needs EGL.

```bash
export OPENBLAS_NUM_THREADS=1
.venv/bin/python scripts/command_sweep.py baseline --workers 6
.venv/bin/python scripts/command_sweep.py fine --workers 8
.venv/bin/python scripts/command_sweep.py history --workers 8
.venv/bin/python scripts/analyze_sweep.py
MUJOCO_GL=egl .venv/bin/python scripts/analyze_sweep.py --videos
```

All media and data links resolve locally under ignored outputs/command_sweep. Videos replay saved poses at 25 fps. AVG shows the trailing heading estimate over up to 0.5 s. Lit markers indicate foot contact.

| Axis | Below | Mixed, steps | Mixed, no steps | Above |
|---|---|---|---|---|
| Forward | [0.24](../outputs/command_sweep/fine_forward_0.2400_rest_42.mp4) | [0.2425 seed 44](../outputs/command_sweep/fine_forward_0.2425_rest_44.mp4) | [seed 43](../outputs/command_sweep/fine_forward_0.2425_rest_43.mp4) | [0.30](../outputs/command_sweep/baseline_forward_0.3000_rest_42.mp4) |
| Yaw | [1.00](../outputs/command_sweep/baseline_yaw_1.0000_rest_42.mp4) | [1.25 seed 42](../outputs/command_sweep/fine_yaw_1.2500_rest_42.mp4) | [seed 43](../outputs/command_sweep/fine_yaw_1.2500_rest_43.mp4) | [1.50](../outputs/command_sweep/fine_yaw_1.5000_rest_42.mp4) |
