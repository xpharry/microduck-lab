# From the training task to the accepted CPU demonstration

This extends [Task 03A](control_pipeline.md#training-source-versus-inference).
Use the [source key](training_environment.md#source-key-and-method) and
[provenance record](ppo_configuration.md). The historical column describes the
reconstructed recipe, not a recovered run dump. The CPU column describes
[the accepted runner](../scripts/infer.py) and [fixed commands](../experiments/velstand.json).
No new locomotion runs were performed.

## Verified differences and unresolved effects

| Aspect | v7 training source | Task 02 deployment rehearsal | Why it matters |
|---|---|---|---|
| Geometry | Rough, all collisions and serial backlash on 14 servos ([T252-280](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/__init__.py#L252-L280), [B1-25](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/backlash.py#L1-L25)) | Flat ground-contact model, fixed mouth, no play hinges ([I444-489](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L444-L489), [I1001-1031](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1001-L1031)) | Mass distribution, play and contact paths differ together. A scene swap alone cannot isolate one cause. |
| Motors | XL330 M6, 1.75 A phase limit in historical model constructor, random battery and sag. [Evidence](domain_randomization.md#actuation-and-sensing) | Five metal-gear and ten plastic servos, model-specific supply-current limit, 7.4 V and sag 0.1 ([I34-68](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L34-L68), [torque trace](control_pipeline.md#from-angle-error-to-torque)) | Phase and supply current are different quantities. Comparing the two numbers directly cannot establish torque loss. |
| Feedback | Encoder bias and play, sensor noise and lag, fixed mounting error, randomized friction/armature ([V452-513](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L452-L513), [V557-633](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L557-L633), [D6514-6548](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L6514-L6548)) | Direct coordinates and IMU, measured one-substep derived-state lag ([I734-782](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L734-L782), [offline test](../test_velstand.py)) | ME443–457 refreshes derived state before observation. The CPU loop ends with mj_step. Explicit training delay and CPU sensor age are different mechanisms. |
| Timing and action | 50 Hz position residuals, 200 Hz physics, 3–6 substep target lag ([K163-175](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/robot/microduck_constants.py#L163-L175), MV446–452), biased targets, stochastic rollout actions | Same nominal rates and delay bounds, seed 42, fixed normalizer and deterministic ONNX output ([I70-91](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L70-L91), [I957-1031](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L957-L1031), [I1940-1949](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L1940-L1949)) | Matching rates do not guarantee matched delayed histories. The [actor](policy_observations.md) sees the last requested action. |
| Data distribution | Repeated command changes, forward and turn overrides, pose commands, prone resets and pushes ([generator](training_environment.md#command-generator), [reset schedule](domain_randomization.md#initial-state-curriculum)) | One settled start, a single six-second command and one second at zero, head/body zero | The state at command onset may differ from a moving training state. The 1.50 rad/s trial is outside the ±1.0 training range. |
| Objective | PPO plus separate teacher updates, privileged critic and [28 reward terms](reward_function.md) | Actor only. [Evaluation](../scripts/infer.py#L106-L120) uses heading-frame displacement and unwrapped yaw differences. | Body-frame velocity error, transient response and a six-second mean are distinct estimands. [L284-294](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L284-L294) also reports only upright worlds after two seconds. |

## Why current defaults cannot identify this checkpoint

[L11-32](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L11-L32) and [L47-55](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L47-L55) describe the v7 reissue, rollback and subsequent experiments.
Current [C379-419](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L379-L419), [C643-663](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L643-L663) and [C1020-1035](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L1020-L1035) enable anchor yaw remapping, a
fine yaw reward (weight 2, σ 0.35) and a 20% turn bucket with minimum fraction
0.2. [L269-280](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L269-L280) describes remapping the **teacher** input. The v7 anchor
[P185-225](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/distill.py#L185-L225)
receives unmodified observations, with 15% turn selection and minimum magnitude
0.4 ([V25-26](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L25-L26), [D4708-4736](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L4708-L4736)). Current [C458-481](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L458-L481) also distinguishes disabled wide
spawns and masked teaching from enabled random joint spawns. Historical
[S680-691](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L680-L691) and [D4578-4590](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L4578-L4590) leave joint_random_prob at zero. The later
[65-input mouth layout](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L701-L714)
and [mixed gears](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/src/mjlab_microduck/robot/microduck_constants.py#L169-L200)
are further reasons to prefer the archived configuration. The lineage note
about matching an older recipe with flags off is historical context, not a
guarantee of parity after later changes.

## Low-command hypotheses

The [accepted data](../REVIEW.md#results) show both feet planted throughout
the 0.20 m/s and 0.80 rad/s trials. At 0.30 m/s and 1.50 rad/s the feet
alternated. One seed and two magnitudes cannot locate a threshold. [I613-639](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/scripts/infer_policy.py#L613-L639)
and the [packing test](../test_velstand.py) rule out the optional dual-network
switch for these single-session trials. Both lower commands exceed the 0.01
gait gate ([V310-355](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L310-L355)). None of the following is a causal finding.

1. **Yaw imitation.** [L269-271](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L269-L271) reports weak turn-in-place behavior in the walk anchor. [L284-294](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L284-L294) reports v7 at approximately +0.08/−0.03 for ±0.6 rad/s and +0.47/−0.35 for ±1.0 in place. Upright BC explicitly matches that teacher ([P185-247](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/distill.py#L185-L247)). This is a stronger lead for yaw than for translation. Turning while walking may be easier.
2. **Start versus sustain.** The [sampling mixture](training_environment.md#command-generator) puts a point mass at +0.30 in the forward-only component. The generic sampler still covers lower speeds. Starting from a motionless double stance at +0.20 may be less represented than continuing an existing gait.
3. **Reward trade-off.** From MD `rewards.py:27–65` and [V342-345](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velocity_env_cfg.py#L342-L345), ignoring all other terms, the rate gain from stationary to exact tracking is 2(1−exp(−x²/0.1)) for pure forward motion. At 0.20 and 0.30 it is about 0.659 and 1.187. For yaw 0.80 it is 2(1−exp(−0.8²/0.5)) ≈ 1.444. These are upper improvements for those components only, before dt. Smoothing, sway, posture and slip can offset gains. The calculation cannot predict which action maximizes total return.
4. **Plant sensitivity.** Controller requests could remain small, or a nonzero request could fail to unload a foot under different contact, delay and gear conditions. The exploratory all-plastic run in the [review](../REVIEW.md#results) also showed weak response, so metal gears alone are an insufficient explanation.

## Task 03C proposals only

First reanalyze existing arrays. For any later simulation experiment retain the accepted policy digest, physical units, HOME, fixed camera-independent logging, paired delay seeds and identical initial conditions unless explicitly varied. Report all starts, including failures. Keep out-of-range diagnostic commands separate. Do not change rewards or retrain the actor to interpret these tests.

| Proposed comparison | Hold fixed and vary | Evidence that would distinguish explanations |
|---|---|---|
| Existing recordings | Align first second after onset, seconds 2–6 of the command and stop. Compare raw twist, action change, requested target, joint response, contact transitions, body versus heading velocity. | A response before any foot lift localizes where tracking diverges. Existing arrays lack delayed target and full motor torque history. |
| Initiation versus continuation | Paired seeds, compare rest → 0.20 with 0.30 → 0.20 at matched time, then mirror signs. Keep final hold duration equal. | Sustained alternating contact only after pre-walking supports history dependence. Similar responses weaken it. |
| Yaw context | Compare ±0.6 and ±1.0 rad/s at zero forward speed and during established forward motion. Stratify by sign. | Higher yaw gain in motion resembles upstream reports. This alone cannot identify teacher causality. |
| Plant isolation | At fixed low requests pair the reference scene with one compatible change per comparison, first gear model, then backlash with matched geometry if available. Log delayed targets, PWM, current limiting, torque and foot forces. | Similar requests but different achieved motion implicate dynamics. Report geometry changes as confounds. |
| Reward accounting | Where the necessary signals exist, score comparable planted and stepping windows with unchanged historical formulas. Report missing sensors rather than substituting zeros. | Component differences can test plausibility of a trade-off. Counterfactual learning effects remain unidentified. |

For each pair report contact liftoff latency with no-lift trials marked censored,
contact fractions, signed mean and RMSE, yaw drift, displacement, fall/reset
counts and per-seed paired differences. Show both full-window and settled
results. No performance cutoff or follow-up run was introduced.

## Task 03D evidence update

The [paired ablations](causal_ablation.md#hypothesis-inventory-and-task-04-recommendations)
support entry-state dependence and delay-sensitive forward initiation. Synchronized
observations and the historical motor approximation changed onset latency.
Steady undertracking persisted with the walking teacher. Its role in learning,
the reward and sampling hypotheses, and the yaw-specific explanation remain
open. The motor comparison includes preparation and several linked servo properties.
