# VelStand closed loop

This trace applies to [First Duck Motion](../scripts/infer.py#L39-L105)
and its [settings](../experiments/velstand.json). I denotes the [pinned CPU
implementation][I]. T denotes the [training revision][task] named by the
[official manifest][H] for run j4i6yoq2, checkpoint 1250. B denotes the
[BAM revision in the inference lock][B]. M paths below are relative to
`.venv/lib/python3.12/site-packages/mjlab/`, version 1.3.0 in [T's lock][L].
The references describe source defaults. We have no run-time override log
for the training job.

## Command processing

[set_vel_cmd][switch] casts the three requested velocities to float32,
checks session selection, then [rebuilds the command][pack]. With only
VelStand loaded as walking, session selection returns immediately. Zero and
small nonzero twists reach the same network. There is no explicit deadband,
norm clipping, ramp, rescaling or yaw remap in this path before the [embedded
normalizer](policy_observations.md). The offline test passes a synthetic
sub-0.05 vector through the packer without stepping it.

- With both walking and standing networks, [the selector][switch] compares
  the Euclidean norm of the mixed-unit twist with [0.05 by default][cli].
  At or below the threshold it selects standing, whose twist slots remain zero.
  Active ground pick, sit, slope or other behaviors suppress this selector.
  [The command builder][pack] can replace twist with phase, a posture flag or
  zeros. Those modes were absent here.
- [The non-roller viewer][bounds] assigns extrema rather than clamping arbitrary
  direct inputs. [Arrows and Space][keys] select ±0.30 m/s forward, ±0.20 m/s
  lateral or zero. [A/E][turn] select ±1.50 rad/s. Head mode clips increments
  to [±1.4 rad][head]. [Body adjustments][body] clip to [±20 mm XY, ±30 mm Z
  and ±30°][caps]. In unified mode the [packer][pack] copies pose requests
  directly. [Legacy additive head offsets][apply] are disabled.
- The Task 02 program [calls the setter directly](../scripts/infer.py#L81-L90).
  It never invokes the keyboard handler. The weak response in the [accepted
  runs](../REVIEW.md) therefore cannot be attributed to that two-session
  threshold. The mechanism behind the response remains unresolved.

## One control interval

1. At policy tick k, [get_observations and infer][read] assemble the
   [61 inputs](policy_observations.md), evaluate the [ONNX actor][net] and
   immediately [store the raw result][actor] for tick k+1.
2. [apply_action][apply] creates [15 position requests](policy_actions.md)
   from 14 outputs and the fixed mouth target. It writes the delay queue's
   command. The optional additional [policy delay][delayopt] is off.
3. [Four physics steps][loop] follow per [policy tick][tick]. Each step
   [enqueues the same request and independently draws an integer lag][delay]
   uniformly from 3 through 6. At step n the delivered target is the queued
   request from n−lag. History begins filled with [HOME and mouth][reset].
   Request age is 15–30 ms. Independent draws can repeat or skip history
   entries. This is not a fixed one-policy-tick delay.
4. BAM recomputes torque and friction from the delivered target and current
   state **every 5 ms**. MuJoCo advances once. Policy requests are held for
   20 ms, while delivered targets and torques may change within that interval.
   Thus 1/0.005 = 200 Hz physics and 200/4 = 50 Hz policy in simulation time.
   The [offline test](../test_velstand.py) observed 400 inference calls and
   1,600 steps over eight simulated seconds.
5. **Measured CPU sampling detail.** The [loop][loop] ends with mj_step.
   [The getters][read] read sensordata and xquat alongside qpos and qvel.
   In the tested MuJoCo 3.10.0 scene, gyro and xquat immediately after a
   step matched the pre-step angular rate and orientation. Joint coordinates
   and rates were already integrated. Consequently after startup the former
   describe the preceding 5 ms boundary. [Initial mj_forward][reset] populates
   derived fields before the first call. This finding is specific to the
   tested loop and distinct from the actuator lag.

## From angle error to torque

[The original XML][xml] declares position gains kp 0.55, kv 0, ctrl bounds
±10 and force bounds ±0.96. These belong to the alternative XML path.
[I rebuilds the actuators as motors][build] with gear 1, zero initial damping
and friction loss, disabled ctrl limits and a common force bound.
The compiled model has fixed gain 1, no bias and no activation dynamics.
[B installs reflected armature][arm] and updates the solver's passive terms.
The active controller has firmware **P gain 200**. There is no explicit
derivative gain or derivative of target. A velocity term arises from motor
back-EMF. ONNX stiffness/damping metadata does not configure this path.

For each step the [controller][update] uses q and q̇ from the transmitted
hinges. The following equations follow [the XL330 supply limiter][pwm],
[firmware conversion][gain] and [DC motor law][dc]. All operations except
the shared voltage sum are per joint.

1. V = max(6.0, 7.4 − 0.1 Σ|τ_previous|) volts using the previous computed
   motor torques, initially zero. This precedes the MuJoCo force limit.
2. Raw duty = (delayed target − q) × 200 × 0.0028773775022263564.
   Define e = kt × q̇ and s = √(e² + 4 V R I_limit).
3. Clamp duty to [(e−s)/(2V), (e+s)/(2V)], then to [−1,1].
   Applied motor voltage is V × duty. [The optional extra phase-current cap][params]
   is off. The per-model supply limit remains active.
4. τ = kt × (V × duty − e) / R in N·m goes to data.ctrl.
   [I's force limit][build] is ±max(7.4 × kt / R) across models, approximately
   ±1.035914 N·m on **every** actuator. The test compares actuator_force
   against bounded ctrl. This is actuator contribution, not net joint torque.
5. [B estimates external load][update] from bias and constraint terms with
   existing friction removed. [M6 friction][friction] updates the directional,
   load- and speed-dependent friction budget and viscous damping. MuJoCo's
   [stiff friction constraints][params], contacts and joint limits also
   influence motion. The next observation closes the loop.

| [Motor selection][params] | Effective kt | R | Armature | Supply bound |
|---|---:|---:|---:|---:|
| [Metal XL330-M288-T][mg], both hip pitches, both knees, neck pitch | 0.353307 | 2.523832 | 0.00166011 | 1 A |
| [Plastic XL330][pg], remaining ten including mouth | 0.366013 | 2.811392 | 0.00180774 | [1e6 A sentinel][vector] |

These are fitted simulation constants. The lab did not measure hardware.

## Training source versus inference

| Aspect | Training evidence | CPU rehearsal |
|---|---|---|
| Task | [T registers Rough Backlash with all collisions][task] and [inherits velocity][base]. | [Flat ground-contact scene][scene], no backlash hinges, additional mouth. |
| Actor | M `tasks/velocity/velocity_env_cfg.py:76–111` defines the base order. [T removes linear velocity and height scan][sensors], [appends pose commands][commands] and uses [a normalized actor with Gaussian training distribution][dist]. | [ONNX graph][net] has Sub, Div, three Gemm/Elu pairs and final Gemm. Deterministic output, no sampling. |
| IMU | [T][sensors] uses projected gravity, simulated mounting error, gyro/gravity uniform noise ±0.03/±0.01 and 0–1 observation-step delays updated every 64 steps. | [I][read] reads gyro and rotates gravity directly without these added perturbations. |
| Encoders | [T's backlash observations][encoder] sum servo and play hinge, subtract HOME or default velocity. [Actor bias, position/velocity noise ±0.001/±0.25 and one-step velocity lag][sensors] apply in the recipe. | Direct hinge coordinates minus HOME and direct rates. No synthetic bias or observation queue. |
| Previous action | M `envs/mdp/observations.py:80–84` returns the action manager's action. | [I][actor] feeds back the network output before delay. No evidence the two always see identical values under training wrapper overrides. |
| Action | [Scale 1][scale], [same HOME][home]. M `tasks/velocity/velocity_env_cfg.py:165–171` enables default offsets. M `envs/mdp/actions/actions.py:155–162,212–225` optionally clips processed actions if configured and subtracts encoder bias. | [I][apply] has no bias subtraction or output clamp. No explicit training target clip found in this task configuration. |
| Dynamics | [T][home] uses XL330 M6, gain 200, lag 3–6, voltage 6.5–8.2 V and sag gain 0–0.2 with [older BAM][old]. [Backlash servo feedback][servo] includes play. M `tasks/velocity/velocity_env_cfg.py:446–451` sets 5 ms × 4. | Same nominal rates, gain and lag range. [Mixed motors][params], fixed nominal supply and sag gain with seeded delay. |
| Twist | [T ranges][commands] are ±0.4, ±0.3 m/s and ±1.0 rad/s. M `tasks/velocity/velocity_env_cfg.py:177–190` and `tasks/velocity/mdp/velocity_command.py:77–99,136–138` include a forward-only sampling branch with minimum 0.3 m/s and standing zeros. [T's turn bucket][bucket] draws magnitude 0.4–1.0 rad/s. | Direct requests. The accepted **1.50 rad/s exceeds the recipe range**. Training sampling rules are not runtime deadbands. |
| Body request | [T gates body pose on standing][gate]. | [I][pack] copies body_cmd even with a nonzero twist. Task 02 held it zero throughout. |
| Tracking metric | M `tasks/velocity/mdp/rewards.py:28–64` compares root-frame velocities and also penalizes off-axis motion. | [Task 02](../scripts/infer.py#L106-L120) uses heading-frame position differences and unwrapped yaw differences. Those metrics need not equal body-frame instantaneous velocities during tilt. |

**Open questions.** The manifest identifies source and checkpoint, not every
runtime flag or the realized command distribution. Training sampling, actuator
differences and observation timing are possible contributors to tracking error.
No causal attribution follows from these static comparisons or the single
standing regression. No training or command sweep was run.

## Offline verification

From the lab root with the [Task 02 environment and weights](../README.md)
already present, run `.venv/bin/python -m unittest -v test_velstand`.
The tests check the existing digest, use temporary state files, exercise
synthetic vectors without driving them, and replay only the standing scenario.

[I]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py
[H]: https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json
[net]: https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/velstand.onnx
[B]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/uv.lock#L106
[L]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L789-L793
[switch]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L613-L639
[cli]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1331-L1334
[pack]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L559-L593
[bounds]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1524-L1531
[keys]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1657-L1713
[turn]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1743-L1759
[head]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L529-L540
[body]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L697-L708
[caps]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L159-L163
[apply]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L982-L1031
[read]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L734-L782
[actor]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L957-L968
[delayopt]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1400-L1413
[loop]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1940-L1949
[tick]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1599-L1602
[delay]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L70-L91
[reset]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1532-L1554
[xml]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/robot_groundcontact.xml#L43-L51
[build]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L108-L156
[params]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L34-L68
[arm]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/mujoco.py#L55-L72
[update]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/mujoco.py#L100-L173
[pwm]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/dynamixel/actuator.py#L110-L156
[gain]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/dynamixel/actuator.py#L78-L100
[dc]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/actuator.py#L271-L292
[friction]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/model.py#L114-L199
[mg]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/params/xl330m288t-MG/m6.json
[pg]: https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/params/xl330/m6.json
[vector]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/bam_servos.py#L28-L105
[task]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/__init__.py#L259-L278
[base]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L474-L495
[scene]: https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck/scene.xml#L1-L5
[sensors]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L532-L633
[commands]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L640-L701
[dist]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L802-L812
[encoder]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L6514-L6548
[scale]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L270-L274
[home]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/robot/microduck_constants.py#L116-L176
[old]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L106
[servo]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/actuator/friction_dr_bam.py#L65-L80
[bucket]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L4708-L4736
[gate]: https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L5318-L5349
