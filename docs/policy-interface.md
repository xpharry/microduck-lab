# VelStand inference contract

The [official manifest](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json)
assigns the walk slot to [velstand.onnx](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/velstand.onnx).
The Hub response confirmed revision `9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc`.
SHA-256 was `ce894d30b3343036d499bfac1102bdaa58d59a21c1b58401ecb70fb6a2f63e0a`.
The [runner](../scripts/infer.py) checks the digest on every invocation and
checks the Hub commit before installing a missing file. It records ORT metadata,
transmission addresses and limits in `outputs/velstand/interface.json`.

## Observations

ONNX Runtime reads **obs** float32 [1, 61] and returns **actions** float32 [1, 14].
The graph includes normalization (Sub, Div), four Gemm and three Elu nodes.
Feed the raw upstream observation once. The legacy 51-element docstring describes
a different command mode. These zero-based half-open ranges follow the executable
[get_observations](../third_party/microduck_rl/scripts/infer_policy.py#L754)
and [_update_command](../third_party/microduck_rl/scripts/infer_policy.py#L559)
with projected gravity and the unified command enabled.

| Slice | Contents in order |
| --- | --- |
| 0:3 | IMU angular velocity x, y, z in rad/s |
| 3:6 | World unit down vector rotated into trunk coordinates |
| 6:20 | Measured joint angle minus default in rad |
| 20:34 | Joint velocity in rad/s |
| 34:48 | Previous raw output, initially zero |
| 48:51 | Forward and left velocity in m/s, yaw rate in rad/s |
| 51:55 | Neck pitch, head pitch, head yaw, head roll offsets in rad |
| 55:61 | Body x, y, z in m and roll, pitch, yaw in rad |

Head and body commands remain zero. No mouth observation is appended.
Joint observations and previous actions use the output order below.

## Action and actuator order

[PolicyInference](../third_party/microduck_rl/scripts/infer_policy.py#L444)
uses the model actuator names and the ONNX output width to exclude the mouth.
It resolves each transmitted joint through actuator_trnid and looks up its
qpos and dof addresses. The runner checked the resulting order against ONNX
joint_names, BAM names and transmitted joint names. On this scene the free
root occupies qpos 0–6 and qvel 0–5. For actuator i the verified addresses
are 7+i and 6+i respectively. The table uses the precise upstream
[reference pose](../third_party/microduck_rl/scripts/infer_policy.py#L174).
ONNX metadata rounds those offsets to three decimal places.

| Output | Actuator | Joint | Default rad |
| ---: | ---: | --- | ---: |
| 0 | 0 | left_hip_yaw | 0 |
| 1 | 1 | left_hip_roll | -0.0873 |
| 2 | 2 | left_hip_pitch | -0.4579 |
| 3 | 3 | left_knee | -0.0049 |
| 4 | 4 | left_ankle | 0.4530 |
| 5 | 5 | neck_pitch | 0.3491 |
| 6 | 6 | head_pitch | 0.3491 |
| 7 | 7 | head_yaw | 0 |
| 8 | 8 | head_roll | 0 |
| — | 9 | mouth | 0 reference, held at -0.0872664626 |
| 9 | 10 | right_hip_yaw | 0 |
| 10 | 11 | right_hip_roll | 0.0873 |
| 11 | 12 | right_hip_pitch | 0.4579 |
| 12 | 13 | right_knee | 0.0049 |
| 13 | 14 | right_ankle | -0.4530 |

[apply_action and full_targets](../third_party/microduck_rl/scripts/infer_policy.py#L982)
compute target radians = default + 1.0 × output, then insert the separate
mouth target. No output clip appears in the graph or this action path.
set_mouth clamps to [-0.0872664626, 0.5235987756] rad. The pinned CLI selects
the closed endpoint. Targets are position requests. BAM clamps PWM and writes
motor torques to ctrl. The [BAM scene builder](../third_party/microduck_rl/scripts/infer_policy.py#L93)
disables ctrl clipping and sets actuator force bounds of ±1.035914 N·m.

## Timing and state

The [upstream loop](../third_party/microduck_rl/scripts/infer_policy.py#L1940)
updates BAM each 0.005 s and holds each network command across four physics
steps (0.020 s, 50 Hz). Seed 42 controls the upstream delay queue, which draws
3–6 steps of lag per physics step. No extra policy delay is enabled. BAM M6
uses the default mixed gears, firmware gain 200, 7.4 V, sag 0.1 V/N·m and
6 V minimum. The controller starts at rest at (0, 0, 0.125) m, identity wxyz
quaternion, reference joints and closed mouth. Each trial builds a fresh scene.

Each NPZ contains 401 boundary samples of time, qpos, qvel and roll/pitch/unwrapped
yaw in radians. The 400 intervals store obs, action, requested 15-joint target
before BAM delay, command and measured velocity. Velocity uses consecutive
world XY differences rotated into the heading at interval start and the
unwrapped yaw difference, divided by 0.020 s. The 1,600 physics samples of
contacts flag active floor constraints for left foot, right foot and any
other geom. They indicate contact presence, not force. Rendering uses the same
scene geometry and saved states with no physics stepping.
