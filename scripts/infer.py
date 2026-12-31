"""Headless VelStand rehearsal. Run from the lab root."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import mujoco as mj
import numpy as np
from scipy.spatial.transform import Rotation

rl = Path("third_party/microduck_rl")
sys.path.insert(0, str(rl / "scripts"))
import infer_policy as up

cfg = json.loads(Path("experiments/velstand.json").read_text())
out = Path("outputs/velstand")
out.mkdir(parents=True, exist_ok=True)
weights = Path("models/velstand.onnx")


def fetch():
    weights.parent.mkdir(exist_ok=True)
    url = "https://huggingface.co/pollen-robotics/microduck-policies/resolve/"
    tmp = weights.with_suffix(".part")
    headers = subprocess.check_output(["curl", "-fsSL", "-D", "-", "-o", str(tmp),
                                       url + cfg["revision"] + "/velstand.onnx"])
    if "x-repo-commit: " + cfg["revision"] not in headers.decode().lower().splitlines():
        raise ValueError("Unexpected Hub commit")
    verify(tmp)
    tmp.replace(weights)


def verify(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != cfg["sha256"]:
        raise ValueError("Unexpected policy checksum")


def setup():
    motor = up.load_bam_model(up.BAM_KP_FW, cfg["voltage"], 0.0)
    m, d, bam, names = up.load_mujoco_with_bam(
        str(rl / up.MICRODUCK_XML), motor, cfg["dt"], cfg["sag"], up.BAM_VIN_MIN,
        per_joint_motors=up.BAM_PER_JOINT_MOTORS)
    p = up.PolicyInference(m, d, walking_onnx_path=str(weights), bam_ctrl=bam,
                           new_cmd_obs=True, use_projected_gravity=True)
    p.set_vel_cmd()
    session = p.walking_session
    meta = session.get_modelmeta().custom_metadata_map
    io = [(x.name, x.shape, x.type) for x in session.get_inputs()+session.get_outputs()]
    assert io == [("obs", [1, 61], "tensor(float)"), ("actions", [1, 14], "tensor(float)")]
    assert p.policy_joint_names == meta["joint_names"].split(",")
    assert float(meta["action_scale"]) == p.action_scale == 1
    np.testing.assert_allclose(p.default_pose, np.fromstring(meta["default_joint_pos"], sep=","),
                               atol=0.0005)
    joints = m.actuator_trnid[:, 0]
    assert names == [m.joint(i).name for i in joints]
    assert names == [m.actuator(i).name for i in range(m.nu)]
    assert m.nu == 15 and names[p.mouth_actuator] == "mouth"
    assert m.joint("trunk_base_freejoint").id == 0
    assert m.opt.timestep * cfg["decimation"] == 0.02
    info = dict(io=io, metadata=meta, actuators=names, policy_indices=p.policy_actuators,
                qpos=m.jnt_qposadr[joints].tolist(), qvel=m.jnt_dofadr[joints].tolist(),
                force_range=m.actuator_forcerange.tolist(), default=p.default_pose.tolist())
    (out/"interface.json").write_text(json.dumps(info, indent=2))
    d.qpos[:7] = [0, 0, 0.125, 1, 0, 0, 0]
    d.qpos[p.joint_qpos_indices] = p.default_pose
    p.set_mouth(up.MOUTH_CLOSED)
    d.joint("mouth").qpos[:] = p.mouth_cmd
    bam.reset(d.qpos)
    p.bam_delay = up.BamCommandDelay(up.BAM_DELAY_MIN_LAG, up.BAM_DELAY_MAX_LAG, cfg["seed"])
    p.bam_delay.reset(p.full_targets(p.default_pose))
    p.set_position_targets(p.default_pose)
    mj.mj_forward(m, d)
    return m, d, p, bam


def run(name, twist):
    m, d, p, bam = setup()
    floor = m.geom("floor").id
    feet = [m.geom(side+"_foot_collision").id for side in ("left", "right")]
    states, controls, contacts = [], [], []
    for k in range(cfg["seconds"]*50):
        if k == cfg["active"][0]*50:
            p.set_vel_cmd(*twist)
        if k == cfg["active"][1]*50:
            p.set_vel_cmd()
        states.append(np.r_[d.time, d.qpos, d.qvel])
        obs = p.get_observations()
        action = p.infer()
        p.apply_action(action)
        if not np.isfinite(np.r_[obs, action]).all():
            raise ValueError((name, k, "nonfinite inference"))
        controls.append(np.r_[obs, action, p.bam_delay.command])
        for _ in range(cfg["decimation"]):
            p.bam_delay.apply(bam)
            bam.update()
            before = d.time
            mj.mj_step(m, d)
            if not np.isclose(d.time-before, cfg["dt"]) or d.warning.number.any():
                raise RuntimeError((name, k, "clock or MuJoCo warning", d.warning.number))
            if not np.isfinite(np.r_[d.qpos, d.qvel, d.ctrl, d.qacc]).all():
                raise ValueError((name, k, "nonfinite physics"))
            touching = {int(g) for c in d.contact if floor in c.geom and c.efc_address >= 0
                        for g in c.geom if g != floor}
            contacts.append([feet[0] in touching, feet[1] in touching, bool(touching-set(feet))])
    states.append(np.r_[d.time, d.qpos, d.qvel])
    state, control = np.array(states), np.array(controls)
    q = state[:, 1:1+m.nq]
    v = state[:, 1+m.nq:]
    rpy = Rotation.from_quat(q[:, [4,5,6,3]]).as_euler("xyz")
    rpy[:, 2] = np.unwrap(rpy[:, 2])
    yaw = rpy[:-1, 2]
    xy = np.diff(q[:, :2], axis=0)*50
    velocity = np.column_stack((xy[:,0]*np.cos(yaw)+xy[:,1]*np.sin(yaw),
                                xy[:,1]*np.cos(yaw)-xy[:,0]*np.sin(yaw),
                                np.diff(rpy[:,2])*50))
    np.savez_compressed(out/f"{name}.npz", time=state[:,0], qpos=q, qvel=v, rpy=rpy,
                        obs=control[:,:61], action=control[:,61:75], target=control[:,75:],
                        command=control[:,48:51], velocity=velocity, contacts=contacts)
    print(name, velocity[50:350].mean(0), q[:,2].min(), rpy[-1], np.sum(contacts,axis=0))


if __name__ == "__main__":
    if not weights.exists():
        fetch()
    verify(weights)
    (out/"config.json").write_text(json.dumps(cfg, indent=2))
    for scenario, command in cfg["twists"].items():
        run(scenario, command)
