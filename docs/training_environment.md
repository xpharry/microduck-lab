# VelStand training environment

The [official manifest](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json) identifies **Mjlab-VelStand-Rough-Backlash-MicroDuck**, run j4i6yoq2, checkpoint 1250. The [lineage analysis](ppo_configuration.md) separates the release, documented launch, source defaults and later recipes.

## Source key and method

All five Task 03B documents use the same key. Linked numbers identify source lines.
S (VelStand), V (velocity), D (task functions), T (registry), P (distillation), K (robot), A (actuator) and B (backlash) refer to training commit **53fb7d115b1be79c6d07e8fd4eab311285e16f2a**. L (lineage), C (later configuration) and I (CPU inference) refer to **5cb94acc14fdaeca0e0e2b20e076b18761db0aaf**.
M paths are relative to the mjlab **1.3.0** package pinned with wheel hash in [W789-816](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L789-L816). R paths are relative to rsl_rl **5.0.1** in [W1688-1704](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L1688-L1704). Both are available under `.venv/lib/python3.12/site-packages/`. MV means M `tasks/velocity/velocity_env_cfg.py`, MD means M `tasks/velocity/mdp/`, ME means M `envs/manager_based_rl_env.py`.

I read the historical Git tree and imported its task registry from an isolated archive using the historical BAM source from the locked Git commit and existing Python environment. I inspected the train configuration with load_env_cfg and load_rl_cfg, without constructing a physics environment, runner or optimizer. This resolves Python inheritance and overrides. It does not reproduce the historical dependency environment or establish live tensor sizes, realized random draws or job-only overrides. See [randomization](domain_randomization.md), [rewards](reward_function.md) and [comparison](training_inference_comparison.md).

## Entry point and composition order

1. [H39-53](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/pyproject.toml#L39-L53) declares the task plugin and train console script. [E25-32](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/train_cli.py#L25-L32) delegates to M `scripts/train.py:230–255`. Importing mjlab.tasks discovers plugins. [T1-24](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/__init__.py#L1-L24) handles optional HF Jobs submission and defines the velocity runner subclass. [D22-144](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L22-L144) installs numerical safeguards and the conditional warm-start loader.
2. [T252-280](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/__init__.py#L252-L280) registers separate training and play factories, runner and RL config. For this ID training uses rough=True and play=False. [V193-274](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L193-L274) starts with MV76–191, adds foot and collision sensors and sets joint-position scaling. [V275-388](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L275-L388) and [V532-745](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L532-L745) modify rewards, observations, commands and termination. [V747-905](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L747-L905) selects rough terrain and curricula.
3. [S390-495](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L390-L495) collapses inherited schedules, adds standing body control and replaces the robot with all-collision geometry. [S493-799](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L493-L799) adds sensors, recovery, protection, disturbances and schedules. [B41-90](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/backlash.py#L41-L90) then selects the all-collision backlash model and adjusts encoder terms and joint selection. [S802-843](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L802-L843) supplies the runner defaults. The play branch removes immediate fall termination and changes curriculum behavior. It is unsuitable for reconstructing the training objective.
4. M `scripts/train.py:40–68,107–177,180–255` loads registry defaults, applies Tyro CLI overrides, launches workers, sets device and seed, constructs ManagerBasedRlEnv, resolves resume state, optionally records video, wraps for RSL-RL, dumps configs, builds the registered runner, loads weights and calls learn with randomized initial episode ages. R `runners/on_policy_runner.py:26–133` collects vectorized rollouts, computes returns, updates and saves. The [PPO analysis](ppo_configuration.md) covers the second supervised update.

## Partially observed control problem

**State.** A sufficient simulator description includes floating trunk pose and twist, servo and passive gear angles and rates, contact and terrain state, delayed motor targets, battery and friction state, randomization parameters, command timers and masks, previous actions, sensor histories, episode clock, progress potentials, recovery latches and curriculum counters. These follow [K116-198](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/robot/microduck_constants.py#L116-L198), [B1-26](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/backlash.py#L1-L26), [D591-728](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L591-L728), [D5552-5640](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5552-L5640), M `managers/command_manager.py:47–136` and ME405–460. The actor cannot identify all of this state from one frame.

**Observations.** The following widths are derived from MV76–147, [V220-255](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L220-L255), [V532-633](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L532-L633), [V691-701](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L691-L701), [B41-64](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/backlash.py#L41-L64) and MD `observations.py:14–49`. The critic is privileged and has corruption disabled. Both networks normalize their own inputs ([S802-817](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L802-L817)).

| Group | Ordered blocks with dimensions | Width |
|---|---|---:|
| Actor | gyro 3, projected gravity 3, relative joint angles 14, rates 14, last action 14, twist 3, head 4, body 6 | 61 |
| Critic | base linear velocity 3, gyro 3, gravity 3, angles 14, rates 14, last action 14, twist 3, foot heights 2, air times 2, contacts 2, force components 6, head 4, body 6 | 76 expected |

The critic sees base velocity and two feet's terrain clearance, air times, binary contact and signed log(1+absolute force) components. Its joint positions omit actor calibration bias. The full terrain scan is removed from both. The [actor table](policy_observations.md) gives deployment units and indices. Observation corruption differs during training.

**Actions and transitions.** Fourteen real-valued residuals in servo order request HOME + action radians. The reconstructed runner and action clips are unset. M `envs/mdp/actions/actions.py:155–162,212–225` subtracts encoder bias at target application. [B41-90](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/backlash.py#L41-L90) excludes play hinges from control. [A65-111](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/actuator/friction_dr_bam.py#L65-L111) closes the servo loop through backlash. [K116-198](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/robot/microduck_constants.py#L116-L198), [V270-274](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L270-L274) and MV165–171,446–452 specify the offsets, actuator and timing. See [action order](policy_actions.md) for the shared joints. The CPU mouth insertion belongs only to that later scene.

ME405–460 processes one action, advances four 5 ms substeps, increments counters, computes done flags and [reward](reward_function.md), resets completed worlds, refreshes derived state, updates commands and events and produces the next observations. Reward and termination can see derived quantities one substep old. The actor observes a 50 Hz process. Nominal optimization combines discounted return with [teacher losses](ppo_configuration.md).

## Command generator

M `managers/command_manager.py:99–124` samples uniform hold durations on reset and expiry. The following rules are conditional sampling laws, not measured occupancy.

| Channel | Training distribution and timing | Evidence |
|---|---|---|
| Twist | Every 3–8 s sample independent uniform body x ±0.4 m/s, y ±0.3 m/s, yaw ±1 rad/s. Heading and world-frame fractions zero. A 20% forward-only draw replaces x with max(abs(x),0.3) and zeros y and yaw. | MV177–191, MD `velocity_command.py:77–138`, [V640-654](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L640-L654) |
| Turn and stand | A subsequent 15% turn override zeros XY, draws equiprobable sign and uniform magnitude 0.4–1.0, clears standing. Standing otherwise zeros twist on update. The base standing probability starts at 0.02 and becomes 0.25 after the collapsed stage takes effect. | [V25-26](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L25-L26), [D4708-4736](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L4708-L4736), [V793-810](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L793-L810), [S390-408](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L390-L408), [D3464-3475](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L3464-L3475) |
| Head | Every 2–5 s, independent uniform HOME-relative neck pitch, head pitch, yaw, roll. Collapsed final half-widths 1.1, 1.1, 1.4, 0.31 rad. No explicit head zero bucket. | [V656-674](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L656-L674), [V815-851](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L815-L851), [D5264-5308](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5264-L5308), [S390-408](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L390-L408) |
| Body | Every 2–5 s draw independent offsets. XY ±2 mm, yaw ±0.02 rad. Z −12.5…+5 mm and roll/pitch ±6° initially, expanding to −25…+10 mm and ±12° at iteration 300. Zero the entire request with probability 0.30 and independently zero z with probability 0.50. Multiply by the standing flag each update. | [V675-689](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L675-L689), [S309-318](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L309-L318), [S410-457](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L410-L457), [D5318-5365](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5318-L5365) |

After the standing schedule applies, the **nominal standing draw surviving the turn override is 0.25 × 0.85 = 21.25%**. Under independent masks the forward-only nonstanding component is 0.20 × 0.75 × 0.85 = 12.75%. Within that branch 75% of initial x draws map to exactly +0.30. Generic moving draws can still be small. The forward clamp is a training sampler operation. It does not clip deployment commands. [V887-890](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L887-L890) removes the inherited velocity range curriculum. Reward thresholds, standing flags and teacher gates are [distinct mechanisms](reward_function.md).

## Episode end

| Signal | Effect and condition | Source |
|---|---|---|
| time_out | Truncate at 20 s or 1,000 control steps. Initial ages can be randomized. | MV377–386,451–452, M `envs/mdp/terminations.py:19–33` |
| out_of_terrain_bounds | Truncate outside generated array half-extents minus 0.3 m margin. | MV383–386, MD `terminations.py:32–65` |
| fell_over | Terminate above 70° tilt until iteration 100, then the limit becomes π and strict greater-than disables it. | [S720-732](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L720-L732), [D5693-5726](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5693-L5726), M `envs/mdp/terminations.py:24–33` |
| fallen_too_long | Terminate after 8 consecutive seconds with height below 0.08 m or tilt above 40°. Timer clears on recovery. | [S707-715](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L707-L715), [D1078-1103](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L1078-L1103) |
| nan_state | Terminate on nonfinite joint/root state or measured foot contact force. | [V378-386](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L378-L386), [D1105-1156](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L1105-L1156) |

ME543–582 evaluates curriculum on resets before applying reset events. Steps in schedules denote global vector steps, not individual transitions. M `rl/vecenv_wrapper.py:75–85` combines done flags and exposes truncations for infinite-horizon bootstrapping. R `algorithms/ppo.py:170–209` adds discounted stored value for timeout rows before stopping the return recurrence.

## Rechecking the registry without a rollout

The audit used the local submodule history and uv's cached BAM Git checkout.
From the lab root, this Bash example creates an ignored temporary snapshot,
never checks out a different submodule revision and only reads configuration.
It requires both Git objects to be present. If the BAM cache is unavailable,
the historical source check remains incomplete until that pin is available.

```bash
(
  set -euo pipefail
  work=$(mktemp -d "$PWD/.cache/velstand-config.XXXXXX")
  bam=$(find .cache/uv/git-v0/checkouts -type d -name 7aa9bb8 -print -quit)
  test -n "$bam"
  git -C third_party/microduck_rl archive 53fb7d115b1be79c6d07e8fd4eab311285e16f2a src | tar -x -C "$work"
  git -C "$bam" archive 62bd8ce12154340be97e06f7f41a0ca8f116d967 bam | tar -x -C "$work"
  export PYTHONPATH="$work:$work/src" XDG_CACHE_HOME="$PWD/.cache" MPLCONFIGDIR="$PWD/.cache/matplotlib"
  .venv/bin/python -B - <<'PY'
from mjlab.tasks.registry import load_env_cfg, load_rl_cfg
import mjlab_microduck.tasks
import bam.mjlab
print(bam.mjlab.__file__, mjlab_microduck.tasks.__file__)
task = "Mjlab-VelStand-Rough-Backlash-MicroDuck"
cfg = load_env_cfg(task)
print(load_rl_cfg(task))
for name, term in cfg.rewards.items():
    print(name, term.weight, term.func.__name__)
for name, term in cfg.curriculum.items():
    print(name, term.params)
terrain = cfg.scene.terrain.terrain_generator
print(terrain.num_rows, terrain.num_cols, terrain.curriculum)
PY
)
```
