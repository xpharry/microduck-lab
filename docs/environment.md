# Reproducing the workstation setup

Run in Bash from the lab root outside any other virtual environment. Use Git,
Python 3.12 with venv and pip, network access to GitHub and PyPI, and an
NVIDIA GPU visible to the process. Allow several GB for CUDA wheels and caches.
The reviewed host runs Ubuntu 24.04.5 x86_64, Python 3.12.3 and pip 24.0.
Neither uv nor nvcc was on PATH initially. No system toolkit install was needed.

A checkout with initialized submodules already has the sources. Once the parent
has been reviewed and committed, a fresh checkout can restore its recorded
gitlinks with `git submodule update --init --recursive`. Do not use --remote.
Compare the results with [the pins](architecture.md).

```bash
git submodule status
nvidia-smi
python3.12 -m venv .venv
.venv/bin/python -m pip config --site set global.cache-dir "$PWD/.cache/pip"
.venv/bin/python -m pip install uv==0.9.30
export UV_CACHE_DIR="$PWD/.cache/uv"
export UV_PROJECT_ENVIRONMENT="$PWD/.venv"
export UV_HTTP_TIMEOUT=600
.venv/bin/uv sync --project third_party/microduck_rl --frozen --inexact
.venv/bin/python -m pip check
.venv/bin/python -m unittest -v test_environment
.venv/bin/python scripts/verify.py
```

Start from a fresh venv for reproduction. Frozen sync consumes upstream
`uv.lock` unchanged. Inexact sync retains local pip and uv and will also keep
unrelated packages in a reused environment. The explicit target prevents uv
from making another environment inside the submodule. BAM comes from Rhoban/bam
at `7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec`.

| Component | Installed |
| --- | --- |
| Torch | 2.9.1+cu128 |
| mjlab / RSL-RL | 1.3.0 / 5.0.1 |
| MuJoCo / MuJoCo Warp | 3.10.0 / 3.8.1 |
| warp-lang / ONNX Runtime | 1.12.0 / 1.24.4 |

The RTX 3090 has 24 GiB VRAM and compute capability 8.6. Driver 620.73.04
reports CUDA support through 13.5. Torch uses CUDA 12.8 and Warp reports
toolkit 12.9. These are distinct from the driver capability. If nvidia-smi
fails inside a sandbox, check device access on the host before diagnosing
a driver fault. The smoke test requires CUDA and does not fall back to CPU.

The first run compiles kernels under `.cache/warp` and may take several minutes.
Expect a final PASS line with positive simulated time. No display, login, policy
download or training job is needed. For the upstream task list, run
`.venv/bin/list-envs`. See the [upstream quickstart](../third_party/microduck_rl/README.md)
and [agent guidance](../third_party/microduck_rl/AGENTS.md).
