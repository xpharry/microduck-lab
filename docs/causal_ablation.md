# VelStand causal ablation · Task 03D

**Starting and tracking are separate problems.** At a forward command of 0.24 m/s none of five settled trials started walking. A 0.2 s lead at 0.35 m/s was sufficient for all five to step during the subsequent hold. Established walking persisted in all five, yet steady speed was only 0.120 m/s. None of the tested inference changes closed that gap.

## Design and restoration

The [predeclared matrix](../experiments/causal_ablation.json) used exactly 150 trajectories, seeds 42–46. There were 60 reference branches (four histories × three commands × five seeds) and 90 single-factor branches (six changes × three entry/command pairs × five seeds). The [runner](../scripts/causal_ablation.py) shares preparation within groups. It creates no additional rollout for verification.

All trials start with the [Task 02 setup](../scripts/infer.py#L39-L83). At t = 6 s, switch to the target for 10 s, then zero for 2 s. All other command channels stay zero. Rest holds zero until the switch. Early, later and moving replace the final 0.2, 0.5 or 4 seconds of preparation with +0.35 m/s. These histories share elapsed time and delay draws. Each produces a different state at the same command boundary.

The runner copies the complete live MuJoCo model and data, including changing damping and friction, solver state and unrefreshed derived fields. It deep-copies the policy wrapper and BAM controller with references rebound to the copied model and data, including previous action, previous torque, queued targets and NumPy generator state. The stateless ONNX session is shared. No pose-only initialization was used. The NPZ files contain trajectory measurements, not portable simulator checkpoints. Rerun the deterministic prefix to reconstruct a branch.

All **30** rest and moving reference trajectories matched Task 03C history traces exactly in qpos, qvel, actions, observations, contacts and posture. The [analysis](../scripts/analyze_ablation.py) checks identical prefixes for post-branch interventions and reconstructs all 14 delayed policy targets at every physics step from actions and seeded lags (absolute tolerance 2e−7 rad). The first synchronized observation differs only within the first six derived channels. Checks use the [pinned inference implementation](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L41-L90).

## Results

Use the [Task 03C definitions](command_response.md#measurement-protocol) for gait, falls and velocity. Three alternating single supports of at least 40 ms must begin within 1.5 s. Pre denotes detection in the 2 s before switching. Gait and late count detections in the full hold and final 2 s. Each count is out of five. Only moving had pre-gait (5/5 in every row). Its late count measures maintenance. Latency is the mean first qualifying sequence start in seconds among detections without pre-gait. Intermediate states can already be unloading a foot, so their times describe detection after switching. Missing detections are censored at 10 s.

Speed and signed error (measured minus requested) use heading displacement over the last 8 s, in m/s. Δ is the mean paired speed difference, equivalent to change in signed error. State rows compare against rest at the same target. Intervention rows compare against the matching base state. L/R are full-hold contact fractions. All calculations precede rounding.

### Entry state

| Entry | Target | Factor | Gait | Late | Latency | Speed | Error | Δ | L/R |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| rest | 0.24 | base | 0 | 0 | — | 0.0001 | -0.2399 | +0.0000 | 1.000/1.000 |
| rest | 0.2425 | base | 3 | 3 | 4.733 | 0.0470 | -0.1955 | +0.0000 | 0.852/0.847 |
| rest | 0.25 | base | 5 | 5 | 0.935 | 0.1245 | -0.1255 | +0.0000 | 0.573/0.563 |
| early | 0.24 | base | 5 | 5 | 0.100 | 0.1196 | -0.1204 | +0.1195 | 0.540/0.519 |
| early | 0.2425 | base | 5 | 5 | 0.101 | 0.1210 | -0.1215 | +0.0740 | 0.541/0.520 |
| early | 0.25 | base | 5 | 5 | 0.100 | 0.1246 | -0.1254 | +0.0001 | 0.540/0.519 |
| later | 0.24 | base | 5 | 5 | 0.010 | 0.1194 | -0.1206 | +0.1192 | 0.522/0.526 |
| later | 0.2425 | base | 5 | 5 | 0.010 | 0.1207 | -0.1218 | +0.0737 | 0.522/0.526 |
| later | 0.25 | base | 5 | 5 | 0.010 | 0.1241 | -0.1259 | -0.0004 | 0.522/0.526 |
| moving | 0.24 | base | 5 | 5 | — | 0.1199 | -0.1201 | +0.1197 | 0.527/0.520 |
| moving | 0.2425 | base | 5 | 5 | — | 0.1210 | -0.1215 | +0.0740 | 0.527/0.520 |
| moving | 0.25 | base | 5 | 5 | — | 0.1252 | -0.1248 | +0.0007 | 0.529/0.517 |

### Single-factor comparisons

| Entry | Target | Factor | Gait | Late | Latency | Speed | Error | Δ | L/R |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| rest | 0.2425 | zero | 0 | 0 | — | 0.0001 | -0.2424 | -0.0469 | 1.000/1.000 |
| rest | 0.2425 | fixed | 0 | 0 | — | 0.0001 | -0.2424 | -0.0469 | 1.000/1.000 |
| rest | 0.2425 | sync | 3 | 3 | 1.790 | 0.0687 | -0.1738 | +0.0217 | 0.767/0.764 |
| rest | 0.2425 | motor | 3 | 3 | 0.948 | 0.0718 | -0.1707 | +0.0247 | 0.744/0.738 |
| rest | 0.2425 | alpha_walking | 5 | 5 | 0.997 | 0.1272 | -0.1153 | +0.0802 | 0.565/0.576 |
| rest | 0.2425 | alpha_stand | 0 | 0 | — | 0.0001 | -0.2424 | -0.0470 | 1.000/1.000 |
| rest | 0.25 | zero | 5 | 5 | 2.154 | 0.1046 | -0.1454 | -0.0199 | 0.635/0.624 |
| rest | 0.25 | fixed | 5 | 5 | 1.095 | 0.1234 | -0.1266 | -0.0011 | 0.584/0.567 |
| rest | 0.25 | sync | 5 | 5 | 0.692 | 0.1246 | -0.1254 | +0.0001 | 0.568/0.546 |
| rest | 0.25 | motor | 5 | 5 | 0.619 | 0.1226 | -0.1274 | -0.0019 | 0.561/0.545 |
| rest | 0.25 | alpha_walking | 5 | 5 | 0.891 | 0.1304 | -0.1196 | +0.0059 | 0.569/0.561 |
| rest | 0.25 | alpha_stand | 0 | 0 | — | 0.0001 | -0.2499 | -0.1244 | 1.000/1.000 |
| moving | 0.24 | zero | 5 | 5 | — | 0.1029 | -0.1371 | -0.0170 | 0.531/0.525 |
| moving | 0.24 | fixed | 5 | 5 | — | 0.1196 | -0.1204 | -0.0003 | 0.527/0.521 |
| moving | 0.24 | sync | 5 | 5 | — | 0.1195 | -0.1205 | -0.0004 | 0.529/0.520 |
| moving | 0.24 | motor | 5 | 5 | — | 0.1179 | -0.1221 | -0.0020 | 0.529/0.517 |
| moving | 0.24 | alpha_walking | 5 | 5 | — | 0.1262 | -0.1138 | +0.0064 | 0.521/0.525 |
| moving | 0.24 | alpha_stand | 1 | 0 | — | 0.0000 | -0.2400 | -0.1199 | 0.983/0.987 |

Across all 150 trajectories the lowest base height was 0.1079 m. No fall, unexpected active ground contact, simulation warning, reset or nonfinite recording occurred. Every moving condition except alpha_stand showed gait in each of five consecutive 2 s hold bins for every seed. The standing teacher briefly met the gait criterion once after the switch and never in the final bin. Detection in every bin cannot establish uninterrupted gait.

[Per-seed measurements](../outputs/causal_ablation/trials.csv) and [group statistics](../outputs/causal_ablation/summary.csv) include sample SD, edge counts, RMSE, paired differences and eligible denominators. A paired latency change uses only seeds with two detections. The five seeds sample actuator delay only. They provide no estimate of variation across trained policies.

## Intervention boundaries and interpretation

- **Delay.** At the switch, keep the accumulated queue and replace 3–6 independently sampled 5 ms steps with zero or four steps (20 ms). Four is an interior integer lag. Both changes removed all three starts at 0.2425. At 0.25, zero delay increased mean latency from 0.935 to 2.154 s. Both changes preserved moving gait at 0.24. Randomized delay can affect initiation here. Fixed four also changes mean lag from 4.5, so the contribution of variance alone remains unresolved. Deterministic branches still inherit different seeded histories.
- **Observation timing.** Run mj_forward on a separate MjData copy each policy tick after switching. Read gyro and projected gravity from that copy, retaining the original live dynamics, joint samples and controller state. At 0.2425 the same seeds 42, 45 and 46 initiated, with mean latency reduced from 4.733 to 1.790 s. Seed 45 individually took longer. At 0.25 the steady speed change was below 0.001 m/s. Synchronization affected timing without resolving the tracking deficit.
- **Motor package.** Compare the production five metal and ten plastic motors with all XL330 M6 and a 1.75 A phase limit following the [historical reconstruction](domain_randomization.md#actuation-and-sensing). The [loader](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L93-L150) builds a different armature, friction model, current law and force bound (±0.963 versus ±1.036 Nm). This uses installed BAM with 7.4 V and sag 0.1. It approximates the historical motor package only. Those parameters cannot be isolated individually in this comparison. Rebuilding before preparation also changes the entry state. All moving preparations qualified. The same three seeds started at 0.2425 with mean latency 0.948 s. A separate effect of gearing alone or an exact replay of the historical randomized Warp plant remains unverified.
- **Policy replacement.** Swap only the ONNX session at the switch, preserving VelStand's previous action, physical state and delay queue. Feed the identical twist even to the stand expert. These are direct evaluations under a common input, outside the stand expert's usual zero-twist supervision. Walking started 5/5 at 0.2425, yet delivered only 0.127 m/s. The standing expert returned to double support. These comparisons measure actor substitution at inference. They cannot identify the effect of behavior cloning during learning.

## Teacher provenance

The [pinned upstream lineage](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L45-L48) names walking run 441tzs6d at 3750 and standing run 69u48n8l at 9750. Both corresponding ONNX files are [public at the tested revision](https://huggingface.co/pollen-robotics/microduck-policies/tree/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc). The SHA-256 values in the experiment configuration match the [Hub LFS objects](https://huggingface.co/api/models/pollen-robotics/microduck-policies/tree/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc). Both expose float32 obs [1,61] and actions [1,14] and identical metadata to VelStand including joint order, offsets and scale.

The [manifest](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json) lacks teacher training records and each embedded run_path is None. Export identity and the upstream attribution are established. Independent verification against original training checkpoint bytes remains unavailable. No other checkpoints were substituted.

## Hypothesis inventory and Task 04 recommendations

1. **Supported in simulation.** Closed-loop entry state affects subsequent stepping under matched commands. The intermediate results narrow the required preparation to at most 0.2 s in this setup. They do not separate momentum, joint posture, prior action and motor memory.
2. **Partial explanations.** Delay, timing and motor package affect initiation or latency. No single tested change explains why steady forward speed during walking is near half the command. The walking teacher shares substantial undertracking. A learned velocity calibration or imitation effect remains plausible. Yaw was outside this experiment.
3. **Training baseline.** Freeze the current CPU evaluation and report start, maintenance and conditional moving speed separately. Before training, archive the resolved historical recipe, simulator and BAM revisions, environment settings, actor normalization, teacher hashes and checkpoint lineage. Record any unavailable warm-start, critic or optimizer state. Label a reconstruction explicitly. Use the unmodified reconstructed PPO plus BC recipe as the first comparator and log root-frame reward velocities alongside heading estimates.
4. **Controlled retraining required.** With matched initialization and multiple training seeds, isolate walk-anchor supervision, then command sampling near rest, then reward trade-offs in separate comparisons. Preserve the stand teacher and other settings during the anchor comparison. Evaluate the same held-out entry histories and both axes. No training-time cause follows from these 150 inference trials.

## Reproduction

Use the [lab environment](environment.md) and pinned VelStand weights. Run from the project root. The fetch step downloads only absent teacher files into ignored .cache and verifies both. The runner skips existing archives. Use a fresh output directory for independent reproduction in a separately budgeted run. Analysis alone requires no new trajectories. Keep the Task 03C archives available for exact comparisons.

```bash
.venv/bin/python scripts/causal_ablation.py --fetch
OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/causal_ablation.py --workers 8
.venv/bin/python scripts/analyze_ablation.py
```
