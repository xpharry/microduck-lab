# VelStand action semantics

The [pinned network][net] emits **actions**, float32 [1,14]. Its joint_names
and action_scale metadata agree with [the runtime selection][mapping] and
[HOME constants][home]. The metadata rounds HOME to three decimals. The
table uses the executable offsets. The [scene][scene] includes the
[hinge definitions][hinges] and [actuator declarations][acts] below.

For each output i, the requested position is HOME + 1.0 × action[i] radians.
There is **no action or target clipping** for these 14 channels in the ONNX
graph or [unified apply_action path][apply]. Limits below are physical MJCF
joint constraints in degrees for readability. They do not bound the network
output. Positive adds angle about each hinge's own local +Z axis. Local frames
differ across links. Never infer a mirrored sign from a left/right name.

| Output | Actuator | Joint | Motion | rad/unit | HOME rad | Joint range ° |
|---:|---:|---|---|---:|---:|---:|
| 0 | 0 | left_hip_yaw | left thigh yaw | 1 | 0 | −25…30 |
| 1 | 1 | left_hip_roll | left thigh roll | 1 | −0.0873 | −22…22 |
| 2 | 2 | left_hip_pitch | left thigh pitch | 1 | −0.4579 | −90…90 |
| 3 | 3 | left_knee | left knee bend | 1 | −0.0049 | −90…90 |
| 4 | 4 | left_ankle | left foot pitch | 1 | 0.4530 | −90…90 |
| 5 | 5 | neck_pitch | neck pitch | 1 | 0.3491 | −90…60 |
| 6 | 6 | head_pitch | head pitch | 1 | 0.3491 | −90…90 |
| 7 | 7 | head_yaw | head turn | 1 | 0 | −170…170 |
| 8 | 8 | head_roll | head tilt | 1 | 0 | −25…25 |
| 9 | 10 | right_hip_yaw | right thigh yaw | 1 | 0 | −30…25 |
| 10 | 11 | right_hip_roll | right thigh roll | 1 | 0.0873 | −22…22 |
| 11 | 12 | right_hip_pitch | right thigh pitch | 1 | 0.4579 | −90…90 |
| 12 | 13 | right_knee | right knee bend | 1 | 0.0049 | −90…90 |
| 13 | 14 | right_ankle | right foot pitch | 1 | −0.4530 | −90…90 |

[The runtime][mapping] sees one extra actuator named mouth, excludes it and
follows actuator_trnid to jnt_qposadr and jnt_dofadr. On this model actuator
j addresses qpos[7+j] and qvel[6+j]. [full_targets][apply] inserts the mouth
at actuator 9. Its independent set_mouth command clips to −5…30° and the
[CLI default][mouth] is closed (−0.0872664626 rad). The generic mouth HOME
of zero is distinct from this commanded initial state. A zero network output
therefore requests the table's HOME with mouth closed. It does not guarantee
zero torque or stationary joints.

The [offline checks](../test_velstand.py) compare metadata, transmitted names,
addresses, limits and a synthetic target beyond yaw travel without stepping it.
For torque saturation, see [the actuator path](control_pipeline.md).

[net]: https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/velstand.onnx
[mapping]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L444-L489
[home]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L174-L200
[apply]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L982-L1031
[mouth]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1345-L1348
[scene]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/scene.xml#L1-L5
[hinges]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/robot_groundcontact.xml#L157-L545
[acts]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/robot_groundcontact.xml#L624-L639
