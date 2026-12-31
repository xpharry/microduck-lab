# Engineering review — Task 01, 2026-12-30

**Pass for local headless simulation.** The [setup](docs/environment.md) was
run on the RTX 3090 workstation. The [two gitlinks](docs/architecture.md)
match clean upstream working trees. Only the gitlinks and .gitmodules are
staged. No parent commit or remote was created.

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
