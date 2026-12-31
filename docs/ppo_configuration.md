# PPO, teacher supervision and policy provenance

See the [source key](training_environment.md#source-key-and-method). Evidence is ranked by what it can establish. A release manifest identifies an artifact. A launch recipe records intent. Neither substitutes for the original saved configuration and optimizer state.

## Which policy was evaluated?

| Evidence | Conclusion | Limits |
|---|---|---|
| [Immutable Hub manifest](https://huggingface.co/pollen-robotics/microduck-policies/blob/9a27b7ae49d1d1fadfaeb8e0a4a783514319d8dc/manifest.json) and [local interface audit](policy-interface.md) | velstand.onnx, walk slot, clean source 53fb7d1 on improve_velstand2, pollen-robotics/mjlab_microduck/j4i6yoq2, checkpoint 1250, exported 2026-10-05. Local SHA-256 ce894d30b3343036d499bfac1102bdaa58d59a21c1b58401ecb70fb6a2f63e0a. | The ONNX includes the actor normalizer, not the critic or optimizer. [F253-262](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/export.py#L253-L262). |
| [L11-32](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L11-L32), [L37-55](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L37-L55), [L162-190](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L162-L190) | Upstream describes official v9 as a reissue of v7 after v8 rollback. The v7 job warm-started from **fhathosb @ 3750**, ran through index 1499 and selected model_1250.pt. | Version numbering does not imply the v8 controller or subsequent metal-gear fine-tune. |
| [S236-249](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L236-L249), [S390-408](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L390-L408), [D116-144](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L116-L144) | Recipe WARM_START=True collapses inherited curricula. Independently the documented MICRODUCK_WARM_START=1 resets loaded iteration and common step counter while keeping weights, normalization and optimizer. | The source constants mention 441tzs6d. The documented v7 resume parent is fhathosb. The older walking network remains a frozen teacher. |
| [L166-173](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/docs/velstand_policy.md#L166-L173) and M `scripts/train.py:107–175,230–255` | Documented overrides are 4,096 environments, resume enabled, W&B parent fhathosb, model_3750.pt, 1,500 iterations. | The raw factory resolves to one environment, resume false, 6,000 iterations. No saved run YAML, W&B history, training checkpoint or job environment was used to independently confirm every override. |

## Historical recipe

[S802-843](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/microduck_velstand_env_cfg.py#L802-L843), [P61-103](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/distill.py#L61-L103), [W1688-1704](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/uv.lock#L1688-L1704), M `rl/config.py` and R `algorithms/ppo.py:35–115,170–211,268–314,370–390` underpin the settings below. Architecture means hidden widths, with separate normalized inputs.

| Setting | Reconstructed value |
|---|---|
| Actor | 61 inputs → 512 → 256 → 128 → 14 means, ELU hidden activations. GaussianDistribution with scalar std mode, init_std 1.0. Warm-started values can differ. |
| Critic | Expected 76 inputs → 512 → 256 → 128 → scalar value, ELU. Privileged group described in [environment](training_environment.md). |
| Rollout | 24 steps per world, 0.48 simulated seconds. At 4,096 worlds, 98,304 transitions per rollout and 24,576 per equal PPO minibatch on one worker. |
| Discount and GAE | γ=0.99, λ=0.95. Advantage normalization over rollout by default. |
| Optimization | Adam, five epochs × four minibatches, 20 PPO updates per rollout. Gradient norm bound 1 for actor and critic separately. |
| Loss | Ratio clip ε=0.2, clipped value loss enabled, value coefficient 1, entropy coefficient 0.01. No symmetry configuration. |
| Learning rate | Configured 0.001, adaptive target KL 0.01. Above 0.02 divide by 1.5 with floor 1e−5. For positive KL below 0.005 multiply by 1.5 with ceiling 0.01. Actual trajectory unknown. |
| Logging | Seed default 42, save interval 250, W&B project mjlab_microduck, experiment velstand. M `scripts/train.py:47–68` handles worker seed. |

Let d denote combined done. R `algorithms/ppo.py:174–210` adds γV_t to timeout rewards. Then δ = adjusted reward + γ(1−d)V_next − V_t, A_t = δ + γλ(1−d)A_next, and return = A_t + V_t. [D44-59](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/mdp.py#L44-L59) sanitizes after calling the base implementation. With likelihood ratio ρ and normalized advantage A, PPO minimizes the negative mean of min(ρA, clip(ρ,0.8,1.2)A), plus mean max of unclipped and clipped squared value errors, minus 0.01 times mean entropy. The value change is clipped relative to the old value. This clipping is independent of motor travel.

## Second update after PPO

[P105-145](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/distill.py#L105-L145) and [P160-248](https://github.com/pollen-robotics/microduck_rl/blob/53fb7d115b1be79c6d07e8fd4eab311285e16f2a/src/mjlab_microduck/tasks/distill.py#L160-L248) implement PpoWithExpertBc. Frozen teachers predict on stored actor observations. When the expert is loaded and eligible rows remain, the student is updated again after PPO by a dedicated actor-only Adam optimizer at 0.0003. Its objective is mean squared action error averaged across dimensions and selected samples, both teacher coefficients 1.0. This is not part of [environment reward](reward_function.md).

1. Renormalize observed gravity at indices 3–5. Above 35° tilt, route to stand teacher 69u48n8l @ 9750, with twist 48–50 zeroed for that teacher. At or below 25°, ordinarily use walk anchor 441tzs6d @ 3750 on unmodified observations. The intermediate band ordinarily gets PPO alone.
2. With maximum absolute twist ≤1e−6 and any of body z, roll or pitch above 1e−6 in magnitude, remove the walk anchor. Tilt-only frames with negligible z go to the stand teacher. Active z has no body teacher. The fallen branch still applies independently.
3. Drop the combined stand-teacher subset if below 64 samples. Retain available anchor rows. Skip if empty. For n selected samples shuffle five times, using batch size max(512, floor(n/4)) and retaining any final partial batch. Clip actor gradient norm to 1. This loop need not have exactly 20 optimizer steps.

The exported network runs without either teacher. The historical source supports a learning influence from the anchor, not a runtime handoff between policies. See [current defaults and open questions](training_inference_comparison.md).
