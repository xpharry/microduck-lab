"""Summarize saved 50 Hz states and 200 Hz floor contacts."""
import csv
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(".cache/matplotlib").resolve()))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

out = Path("outputs/velstand")
cfg = json.loads((out/"config.json").read_text())
start, stop = cfg["active"]
a, b = start*50, stop*50
rows = []
for name, cmd in cfg["twists"].items():
    data = dict(np.load(out/f"{name}.npz"))
    t, q, r = data["time"], data["qpos"], data["rpy"]
    v, u = data["velocity"], data["command"]
    c = data["contacts"]
    assert all(np.isfinite(x).all() for x in data.values())
    np.testing.assert_allclose(np.diff(t), 0.02)
    expected = np.zeros_like(u)
    expected[a:b] = cmd
    np.testing.assert_allclose(u, expected)
    np.testing.assert_array_equal(data["obs"][1:,34:48], data["action"][:-1])
    row = dict(scenario=name)
    for i, axis in enumerate(["vx","vy","wz"]):
        row[axis+"_cmd"] = cmd[i]
        row[axis+"_mean"] = v[a:b,i].mean()
        row[axis+"_rmse"] = np.sqrt(np.mean((v[a:b,i]-u[a:b,i])**2))
        row[axis+"_stop_mean"] = v[b:,i].mean()
    row.update(dx=q[b,0]-q[a,0], dy=q[b,1]-q[a,1], yaw_change=r[b,2]-r[a,2],
               z_min=q[:,2].min(), z_max=q[:,2].max(), roll_abs_max=abs(r[:,0]).max(),
               pitch_abs_max=abs(r[:,1]).max(), left_fraction=c[4*a:4*b,0].mean(),
               right_fraction=c[4*a:4*b,1].mean(), other_floor_steps=int(c[:,2].sum()),
               clock_resets=int((np.diff(t)<=0).sum()), nonfinite=0)
    rows.append(row)
    print(name, " ".join(f"{k}={val:.5f}" for k,val in list(row.items())[1:]))
    fig, axes = plt.subplots(5, 1, figsize=(10,9), sharex=True, layout="constrained")
    fig.suptitle(f"VelStand   /   {name.replace('_',' ').title()}     •     seed {cfg['seed']}", x=0.05, ha="left")
    for ax in axes:
        ax.axvspan(start, stop, color="#edf5f8")
        ax.grid(axis="y", alpha=.22)
        ax.spines[["right","top"]].set_visible(False)
        ax.set_xlim(0,t[-1])
    for i, label in enumerate(["Forward (m/s)", "Lateral (m/s)", "Yaw rate (rad/s)"]):
        ax = axes[i]
        ax.plot(t[:-1], v[:,i], color="#087e81", lw=1, label="Measured")
        ax.step(t[:-1],u[:,i],where="post",color="#c34719",ls="--",label="Command")
        ax.set_ylabel(label)
    axes[0].legend(ncol=2,loc="upper right")
    axes[3].plot(t,q[:,2]*1000,color="#30548c")
    axes[3].set_ylabel("Height (mm)")
    axes[4].plot(t,np.degrees(r[:,:2]),label=["Roll","Pitch"])
    axes[4].legend(ncol=2)
    axes[4].set_ylabel("Tilt (deg)")
    axes[4].set_xlabel("Simulation time (s)")
    fig.savefig(out/f"{name}_tracking.png",dpi=130)
    plt.close(fig)
with (out/"metrics.csv").open("w") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
