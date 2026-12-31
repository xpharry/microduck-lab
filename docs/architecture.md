# Simulation boundary

The parent Git index records two gitlinks. The full pins are

| Submodule | Commit |
| --- | --- |
| [microduck](https://github.com/pollen-robotics/microduck) | `40f02ee9a4d21d5dd97a4194ff83a688341cf137` |
| [microduck_rl](https://github.com/pollen-robotics/microduck_rl) | `5cb94acc14fdaeca0e0e2b20e076b18761db0aaf` |

The first contains the Rust robot services, policy contract and board provisioning.
No board installation or daemon is needed here. The second supplies robot MJCF,
BAM actuator models, task registration, the Python dependency lock and inference scripts.
Its editable installation exposes Microduck tasks through mjlab's entry point.

In [verify.py](../scripts/verify.py), mjlab loads the flat velocity play configuration.
Torch supplies actions on CUDA. MuJoCo Warp advances the robot and mjlab computes
observations and rewards. RSL-RL is available for PPO but the check creates no learner.

The pretrained path uses ONNX Runtime and desktop CPU MuJoCo with BAM and command
delay. This is a separate check of the exported controller. A successful CUDA
step alone says nothing about gait quality or hardware safety.
