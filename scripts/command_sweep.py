"""Record isolated command trials using the accepted CPU VelStand setup."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

import infer

C = json.loads(Path("experiments/command_sweep.json").read_text())
OUT = Path("outputs/command_sweep")
HZ, SUB = 50, 4
AXES = {"forward": 0, "yaw": 2}


def trials(phase):
    for axis, levels in C[phase].items():
        modes = ["rest"] if phase != "history" else ["rest", "moving", "up", "down"]
        for value in levels:
            for mode in modes:
                for seed in C["seeds"]:
                    yield phase, axis, value, mode, seed


def label(phase, axis, value, mode, seed):
    return f"{phase}_{axis}_{value:.4f}_{mode}_{seed}"


def schedule(phase, axis, value, mode):
    prep = C["prep_s"] if phase == "history" else 0
    start = C["stand_s"] * HZ
    a = start + prep * HZ
    b = a + C["hold_s"] * HZ
    u = np.zeros((b+C["recovery_s"]*HZ, 3), dtype=np.float32)
    col = AXES[axis]
    if prep:
        high = C["lead"][axis]
        if mode in ("moving", "down"):
            u[start:a, col] = high
        if mode in ("up", "down"):
            n = C["ramp_s"] * HZ
            u[a-n:a, col] = np.linspace(high if mode == "down" else 0, value, n, endpoint=False)
    u[a:b, col] = value
    return u, a, b


def run(spec):
    phase, axis, value, mode, seed = spec
    u, a, b = schedule(phase, axis, value, mode)
    name = label(*spec)
    infer.verify(infer.weights)
    # setup writes its interface report, so isolate it from Task 02 and other workers.
    with TemporaryDirectory(dir=OUT) as temp, redirect_stdout(StringIO()):
        infer.out = Path(temp)
        infer.cfg["seed"] = seed
        m, d, p, bam = infer.setup()
    assert m.opt.timestep == .005 and infer.cfg["decimation"] == SUB
    root = p.trunk_base_id
    floor = m.geom("floor").id
    left, right = (m.geom(x+"_foot_collision").id for x in ("left", "right"))
    q = np.empty((len(u)+1, m.nq))
    v = np.empty((len(u)+1, m.nv))
    action = np.empty((len(u), 14), np.float32)
    obs = np.empty((len(u), 61), np.float32)
    contact = np.zeros((len(u)*SUB, 3), bool)
    posture = np.empty((len(contact), 2))
    body = np.empty((len(u), 6))
    for k, cmd in enumerate(u):
        if k == 0 or not np.array_equal(cmd, u[k-1]):
            with redirect_stdout(StringIO()):
                p.set_vel_cmd(*cmd)
        q[k], v[k] = d.qpos, d.qvel
        obs[k] = p.get_observations()
        action[k] = p.infer()
        if not np.isfinite(action[k]).all():
            raise ValueError((name, k, "nonfinite action"))
        p.apply_action(action[k])
        for j in range(SUB):
            i = k*SUB+j
            p.bam_delay.apply(bam)
            bam.update()
            mj.mj_step(m, d)
            if abs(d.time-(i+1)*.005) > 1e-8 or d.warning.number.any():
                raise RuntimeError((name, i, "reset or simulation warning"))
            if not (np.isfinite(d.qpos).all() and np.isfinite(d.qvel).all()
                    and np.isfinite(d.ctrl).all() and np.isfinite(d.qacc).all()):
                raise ValueError((name, i, "nonfinite state"))
            touching = {int(g) for c in d.contact if floor in c.geom and c.efc_address >= 0
                        for g in c.geom if g != floor}
            contact[i] = left in touching, right in touching, bool(touching-{left,right})
            posture[i] = d.qpos[2], 1-2*(d.qpos[4]**2+d.qpos[5]**2)
        # Same derived fields as mjlab before its post-reward forward refresh.
        omega = d.cvel[root,:3]
        lin = d.cvel[root,3:] + np.cross(omega, d.xpos[root]-d.subtree_com[root])
        rot = d.xmat[root].reshape(3,3)
        body[k,:3], body[k,3:] = lin @ rot, omega @ rot
    q[-1], v[-1] = d.qpos, d.qvel
    np.testing.assert_array_equal(obs[:,48:51], u)
    assert not obs[:,51:].any()
    np.testing.assert_array_equal(obs[1:,34:48], action[:-1])
    rpy = Rotation.from_quat(q[:,[4,5,6,3]]).as_euler("xyz")
    rpy[:,2] = np.unwrap(rpy[:,2])
    yaw = rpy[:-1,2]
    x, y = np.diff(q[:,:2],axis=0).T*HZ
    velocity = np.column_stack((x*np.cos(yaw)+y*np.sin(yaw), y*np.cos(yaw)-x*np.sin(yaw),
                                np.diff(rpy[:,2])*HZ))
    np.savez_compressed(OUT/(name+".npz"), command=u, time=np.arange(len(q))/HZ,
                        qpos=q, qvel=v, action=action, obs=obs, contacts=contact,
                        posture=posture, rpy=rpy, velocity=velocity, body=body, hold=[a,b])
    return name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["baseline", "fine", "history"])
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        for name in pool.map(run, trials(args.phase)):
            print(name, flush=True)
