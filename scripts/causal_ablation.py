"""Task 03D. Each worker prepares one checkpoint and runs its assigned branches."""
import argparse
import copy
import hashlib
import json
import subprocess
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import mujoco as mj
import numpy as np
import onnxruntime as ort
from scipy.spatial.transform import Rotation

import infer

C = json.loads(Path("experiments/causal_ablation.json").read_text())
OUT = Path("outputs/causal_ablation")
HZ = 50
A = HZ*C["branch_s"]
B = A+HZ*C["hold_s"]
N = B+HZ*C["recovery_s"]
FACTORS = ["zero","fixed","sync","motor",*C["teachers"]]


def teacher(name, fetch=False):
    path = Path(".cache")/(name+".onnx")
    if fetch and not path.exists():
        path.parent.mkdir(exist_ok=True)
        url = "https://huggingface.co/pollen-robotics/microduck-policies/resolve/"
        subprocess.run(["curl","-fsSL",url+C["teacher_revision"]+"/"+path.name,
                        "-o",str(path)],check=True)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=C["teachers"][name]:
        raise ValueError(path)
    return str(path)


def matrix():
    for seed in C["seeds"]:
        for entry in C["entry_lead_s"]:
            for speed in C["forward"]:
                yield seed,entry,speed,"base"
                if speed in C["paired"].get(entry,[]):
                    for factor in FACTORS:
                        yield seed,entry,speed,factor


def path(spec):
    seed,entry,speed,factor = spec
    return OUT/f"{entry}_{speed:.4f}_{factor}_{seed}.npz"


def setup(seed,motor):
    infer.cfg["seed"] = seed
    with TemporaryDirectory(dir=OUT) as temp, patch.object(infer,"out",Path(temp)):
        with patch.object(infer.up,"BAM_PER_JOINT_MOTORS",
                          () if motor else infer.up.BAM_PER_JOINT_MOTORS):
            m,d,p,bam = infer.setup()
    if motor:
        assert type(bam.model.actuator).__name__=="XL330Actuator"
        bam.model.actuator.max_current = C["phase_limit_A"]
    assert m.opt.timestep==.005 and infer.cfg["decimation"]==4
    return p


def restore(src):
    # Copy MjData including stale sensors, warm start and constraints. Model
    # damping and frictionloss are mutable. Only the stateless ONNX session is shared.
    m = copy.copy(src.model)
    d = mj.MjData(m)
    mj.mj_copyData(d,m,src.data)
    p = copy.deepcopy(src,{id(src.model):m,id(src.data):d,id(src.ort_session):src.ort_session})
    assert p.bam_ctrl.mujoco_data is d and p.bam_ctrl.mujoco_model is m
    assert p.bam_delay.rng.bit_generator.state==src.bam_delay.rng.bit_generator.state
    np.testing.assert_array_equal(p.get_observations(),src.get_observations())
    return p


def record(p):
    return dict(qpos=np.zeros((N+1,p.model.nq)),qvel=np.zeros((N+1,p.model.nv)),
                command=np.zeros(N,np.float32),obs=np.zeros((N,61),np.float32),
                action=np.zeros((N,14),np.float32),contacts=np.zeros((4*N,3),bool),
                posture=np.zeros((4*N,2)),target=np.zeros((4*N,15)))


def advance(p,r,start,end,sync=False):
    m,d = p.model,p.data
    floor = m.geom("floor").id
    left,right = [m.geom(s+"_foot_collision").id for s in ("left","right")]
    scratch = mj.MjData(m) if sync else None
    for k in range(start,end):
        if k==start or r["command"][k]!=r["command"][k-1]:
            p.set_vel_cmd(r["command"][k],0.,0.)
        r["qpos"][k],r["qvel"][k] = d.qpos,d.qvel
        if sync:
            mj.mj_copyData(scratch,m,d)
            mj.mj_forward(m,scratch)
            p.data = scratch
        try:
            r["obs"][k] = p.get_observations()
            act = p.infer()
        finally:
            p.data = d
        r["action"][k] = act
        p.apply_action(act)
        for i in range(4*k,4*k+4):
            p.bam_delay.apply(p.bam_ctrl)
            r["target"][i] = p.bam_ctrl.q_target
            p.bam_ctrl.update()
            mj.mj_step(m,d)
            if d.warning.number.any() or abs(d.time-(i+1)*.005)>1e-8:
                raise RuntimeError((k,i,d.time))
            touch = {int(g) for c in d.contact if c.efc_address>=0 and floor in c.geom
                     for g in c.geom if g!=floor}
            r["contacts"][i] = left in touch,right in touch,bool(touch-{left,right})
            r["posture"][i] = d.qpos[2],1-2*(d.qpos[4]**2+d.qpos[5]**2)
    r["qpos"][end],r["qvel"][end] = d.qpos,d.qvel


def branch(src,initial,spec):
    seed,entry,speed,factor = spec
    p = restore(src)
    r = {k:v.copy() for k,v in initial.items()}
    if factor in ("zero","fixed"):
        lag = 0 if factor=="zero" else C["fixed_steps"]
        p.bam_delay.min_lag = p.bam_delay.max_lag = lag
    if factor in C["teachers"]:
        session = ort.InferenceSession(teacher(factor))
        assert session.get_modelmeta().custom_metadata_map==p.ort_session.get_modelmeta().custom_metadata_map
        p.walking_session = p.ort_session = session
    r["command"][A:B] = speed
    advance(p,r,A,N,factor=="sync")
    q = r["qpos"]
    yaw = Rotation.from_quat(q[:,[4,5,6,3]]).as_euler("xyz")[:-1,2]
    x,y = np.diff(q[:,:2],axis=0).T*HZ
    r["vx"] = x*np.cos(yaw)+y*np.sin(yaw)
    assert all(np.isfinite(v).all() for v in r.values())
    np.testing.assert_array_equal(r["obs"][:,48],r["command"])
    np.testing.assert_array_equal(r["obs"][1:,34:48],r["action"][:-1])
    assert not r["obs"][:,49:].any()
    np.savez_compressed(path(spec),**r)


def group(job):
    (seed,entry,motor),specs = job
    with redirect_stdout(StringIO()):
        p = setup(seed,motor)
        initial = record(p)
        initial["command"][A-int(HZ*C["entry_lead_s"][entry]):A] = C["lead_mps"]
        advance(p,initial,0,A)
        for spec in specs:
            branch(p,initial,spec)
    return len(specs)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers",type=int,default=6)
    parser.add_argument("--fetch",action="store_true",help="fetch missing teachers only")
    args = parser.parse_args()
    for name in C["teachers"]:
        teacher(name,args.fetch)
    if args.fetch:
        raise SystemExit
    infer.verify(infer.weights)
    OUT.mkdir(parents=True,exist_ok=True)
    jobs = {}
    specs = list(matrix())
    assert len(specs)==len(set(specs))==150
    for spec in specs:
        if not path(spec).exists():
            jobs.setdefault((spec[0],spec[1],spec[3]=="motor"),[]).append(spec)
    with ProcessPoolExecutor(args.workers) as pool:
        print(sum(pool.map(group,jobs.items())),"new trials")
