"""Run one headless Microduck play environment with zero actions, without PPO."""
from pathlib import Path
import os
import sys

root = Path(__file__).resolve().parents[1]
if Path(sys.prefix).resolve() != root / ".venv":
    raise SystemExit("Run .venv/bin/python scripts/verify.py")
cache = root / ".cache"
for key, folder in {"XDG_CACHE_HOME": "", "WARP_CACHE_PATH": "warp",
                    "CUDA_CACHE_PATH": "cuda", "MPLCONFIGDIR": "matplotlib",
                    "HF_HOME": "hf", "TORCH_HOME": "torch"}.items():
    os.environ[key] = str(cache / folder)

import torch
import warp as wp
import mujoco_warp
import rsl_rl
import onnxruntime
import bam
import mjlab.tasks
from mjlab.envs import ManagerBasedRlEnv
from mjlab.tasks.registry import load_env_cfg
from mjlab.utils.torch import configure_torch_backends

device = "cuda:0"
configure_torch_backends()
print(torch.cuda.get_device_name(0), torch.__version__, torch.version.cuda)
wp.init()
if not wp.get_device(device).is_cuda:
    raise RuntimeError("Warp CUDA unavailable")
task = "Mjlab-Velocity-Flat-MicroDuck"
cfg = load_env_cfg(task, play=True)
cfg.scene.num_envs = 1
env = ManagerBasedRlEnv(cfg=cfg, device=device)
try:
    env.reset(seed=42)
    actions = torch.zeros(env.action_space.shape, device=device)
    start = env.sim.data.time.clone()
    for _ in range(4):
        obs, reward, terminated, truncated, _ = env.step(actions)
        for value in (obs["actor"], reward, env.sim.data.qpos):
            if not value.is_cuda or not torch.isfinite(value).all():
                raise RuntimeError("Invalid simulation tensor")
        if (terminated | truncated).any():
            raise RuntimeError("Unexpected reset")
    wp.synchronize_device(device)
    elapsed = (env.sim.data.time - start).item()
    if not elapsed > 0:
        raise RuntimeError("Simulation time did not advance")
    print(f"PASS {task}, four steps, {elapsed:.4f} s, actions {actions.shape}")
finally:
    env.close()
