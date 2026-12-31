# VelStand observation semantics

Scope is the [Task 02 runner](../scripts/infer.py#L39-L75) with the
[pinned ONNX][net] and [official inference code][I]. References I and T
identify different revisions. I is the executable inference path. T is the
training source identified by the [release manifest][manifest]. For the
training framework, M denotes installed mjlab 1.3.0, pinned by [T's lock][lock].
Paths beginning with M are relative to its Python package.

## From MuJoCo to the network

[Initialization][init] resolves the gyro, trunk and transmitted joint addresses.
[The getters and concatenation][obs] read the existing data, assemble a float32
vector, and [infer][infer] adds a batch axis and runs ONNX Runtime. The 51-value
docstring describes the older three-command variant. Here the 13 commands
replace those three. The mouth contributes no channel. No measured linear
velocity, absolute position, contact flag or gait clock appears in this input.

Indices are zero-based and inclusive. **N** means the value entering ONNX
undergoes the elementwise normalization defined below. Joint blocks share the
[output order](policy_actions.md). The physical frame of a request comes from
its training objective. The CPU packer itself just copies command scalars.

| Indices | Dim | Meaning, in order | Units | Frame or reference | Transform | Source variable | Evidence |
|---|---:|---|---|---|---|---|---|
| 0–2 | 3 | Angular velocity x,y,z | rad/s | IMU axes aligned with trunk | raw → N | sensordata at imu_ang_vel | [I][obs], [gyro][gyro], [site][site] |
| 3–5 | 3 | Down direction x,y,z | unitless | trunk | inverse rotate unit world −Z → N | xquat[trunk_base_id] | [I][gravity] |
| 6–19 | 14 | Encoder displacement | rad | local hinges relative to HOME | q − HOME → N | qpos[joint_qpos_indices] | [I][obs], [addresses][init] |
| 20–33 | 14 | Joint rates | rad/s | local hinges | raw → N | qvel[joint_qvel_indices] | [I][obs] |
| 34–47 | 14 | Previous network output | network units | policy axes | raw → N | last_action | [I][infer], [initial zeros][zero] |
| 48–49 | 2 | Forward, lateral requests | m/s | root x,y | raw → N | vel_cmd[0:2] | [I][cmd], [T][twist], M rewards 28–64 |
| 50 | 1 | Turn rate request | rad/s | root z | raw → N | vel_cmd[2] | [I][cmd], M rewards 47–64 |
| 51–54 | 4 | Neck pitch, head pitch, head yaw, head roll | rad | joint offsets from HOME | raw → N | head_offset | [I][cmd], [T][head] |
| 55–56 | 2 | Trunk x,y offsets | m | from feet centroid, heading axes | raw → N | body_cmd[0:2] | [I][cmd], [T][pose] |
| 57 | 1 | Trunk height offset | m | terrain origin Z relative to 0.116 m nominal | raw → N | body_cmd[2] | [T nominal][nom], [T][pose] |
| 58–59 | 2 | Trunk roll, pitch | rad | world-referenced Euler angles | raw → N | body_cmd[3:5] | [I][cmd], [T][pose] |
| 60 | 1 | Trunk yaw offset | rad | relative to circular mean of foot-site yaws | raw → N | body_cmd[5] | [I][cmd], [T][pose] |

M rewards refers to `tasks/velocity/mdp/rewards.py`. [T's body reward][reward]
weights only z, roll and pitch. The x, y and yaw definitions describe available
slots, not demonstrated controllability. The accepted runs kept all ten pose
channels at zero. Gravity uses orientation, not the alternate normalized
accelerometer branch. The previous action is the last inference result even
when the actuator still follows an older target.

## Normalization

The [exporter][export] includes the actor normalizer. In [this file][net],
SHA-256 `ce894d30b3343036d499bfac1102bdaa58d59a21c1b58401ecb70fb6a2f63e0a`,
the first nodes compute N(x) = (x − obs_normalizer._mean) / onnx::Div_24.
No second normalization or inferred epsilon is needed. The twist means are
approximately (0.0411363, −0.00005949, −0.00002602) and divisors
(0.2076971, 0.1352055, 0.5119763). A physical zero command generally becomes
nonzero after centering. This affine transform contains no deadband.

Print every index, mean and actual divisor offline from the lab root.

```bash
.venv/bin/python - <<'PY'
import onnx
g = onnx.load("models/velstand.onnx").graph
a = {v.name: onnx.numpy_helper.to_array(v).ravel() for v in g.initializer}
for i, pair in enumerate(zip(a[g.node[0].input[1]], a[g.node[1].input[1]], strict=True)):
    print(i, *pair)
PY
```

See [command processing and training differences](control_pipeline.md).

[I]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py
[init]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L409-L502
[zero]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L502
[gravity]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L710-L739
[obs]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L734-L782
[infer]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L957-L968
[cmd]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L559-L593
[gyro]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/robot_groundcontact.xml#L63-L67
[site]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/robot_groundcontact.xml#L152-L153
[twist]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L640-L654
[head]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L656-L701
[pose]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5742-L5808
[nom]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L309-L315
[reward]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L446-L457
[export]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/export.py#L253-L261
[net]: https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/velstand.onnx
[manifest]: https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json
[lock]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L789-L793
