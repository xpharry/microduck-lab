"""Evaluate the saved command trials without stepping the robot."""
import csv
import json
import os
from pathlib import Path
from collections import defaultdict

import numpy as np
from command_sweep import C, OUT, HZ, SUB, AXES, label, trials, schedule

os.environ.setdefault("MPLCONFIGDIR", str(Path(".cache/matplotlib").resolve()))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FPS = HZ*SUB


def runs(x):
    edges = np.diff(np.r_[False,x,False].astype(int))
    return zip(np.flatnonzero(edges==1), np.flatnonzero(edges==-1))


def onset(contact):
    """Time of first qualifying single support or NaN for a censored window."""
    g = C["gait"]
    bouts = sorted((i,side) for side in (0,1)
                   for i,j in runs(contact[:,side] & ~contact[:,1-side])
                   if (j-i)*1000 >= g["single_support_ms"]*FPS)
    n = g["alternating_bouts"]
    for i in range(len(bouts)-n+1):
        seq = bouts[i:i+n]
        if seq[-1][0]-seq[0][0] <= g["max_span_s"]*FPS and all(
                a[1]!=b[1] for a,b in zip(seq,seq[1:])):
            return seq[0][0]/FPS
    return np.nan


def fall(posture):
    f = C["fall"]
    bad = (posture[:,0]<f["height_m"]) | (posture[:,1]<np.cos(np.radians(f["tilt_deg"])))
    return int(any((j-i)*1000 >= f["duration_ms"]*FPS for i,j in runs(bad)))


def measure(spec):
    phase, axis, value, mode, seed = spec
    with np.load(OUT/(label(*spec)+".npz")) as archive:
        d = dict(archive)
    u, a, b = schedule(phase,axis,value,mode)
    np.testing.assert_array_equal(u,d["command"])
    np.testing.assert_array_equal([a,b], d["hold"])
    assert all(np.isfinite(x).all() for x in d.values())
    c = d["contacts"]
    pre = onset(c[(a-2*HZ)*SUB:a*SUB])
    trial = dict(phase=phase,axis=axis,value=value,mode=mode,seed=seed,
                 pre_gait=int(np.isfinite(pre)),trial_fall=fall(d["posture"]),
                 trial_other_s=c[:,2].sum()/FPS)
    for window, start in [("full",a),("steady",a+C["steady_skip_s"]*HZ)]:
        sl = slice(start,b)
        z = d["posture"][start*SUB:b*SUB]
        ct = c[start*SUB:b*SUB]
        latency = onset(ct)
        late = onset(c[(b-2*HZ)*SUB:b*SUB])
        transitions = (ct != c[start*SUB-1:b*SUB-1]).sum(0)
        act = d["action"]
        row = dict(trial, window=window, gait=int(np.isfinite(latency)),
                   latency_s=latency, late_gait=int(np.isfinite(late)),
                   fall=fall(z),other_s=ct[:,2].sum()/FPS,
                   left=ct[:,0].mean(),right=ct[:,1].mean(),
                   left_edges=transitions[0],right_edges=transitions[1],
                   other_edges=transitions[2],z_min=z[:,0].min(),z_mean=z[:,0].mean(),
                   z_max=z[:,0].max(),roll_peak=abs(d["rpy"][sl,0]).max(),
                   pitch_peak=abs(d["rpy"][sl,1]).max(),
                   action_rms=np.sqrt(np.mean(act[sl]**2)),
                   delta_rms=np.sqrt(np.mean((act[sl]-act[start-1:b-1])**2)))
        for i, key in enumerate(("vx","vy","wz")):
            fd, root = d["velocity"][sl,i], d["body"][sl,(0,1,5)[i]]
            row[key+"_cmd"] = float(u[start,i])
            for frame, arr in [("fd",fd),("root",root)]:
                err = arr-u[sl,i]
                row[key+"_"+frame] = arr.mean()
                row[key+"_"+frame+"_bias"] = err.mean()
                row[key+"_"+frame+"_rmse"] = np.sqrt(np.mean(err**2))
            row[key+"_gap_rms"] = np.sqrt(np.mean((fd-root)**2))
        yield row


def summarize(rows):
    groups = defaultdict(list)
    fields = ["phase","axis","value","mode","window"]
    for row in rows:
        groups[tuple(row[k] for k in fields)].append(row)
    for keys, group in groups.items():
        result = dict(zip(fields,keys))
        result["n"] = len(group)
        for k in group[0]:
            if k in fields+["seed"]:
                continue
            vals = np.array([x[k] for x in group],float)
            vals = vals[np.isfinite(vals)]
            result[k] = vals.mean() if len(vals) else np.nan
            result[k+"_sd"] = vals.std(ddof=1) if len(vals)>1 else np.nan
        result["latency_n"] = sum(x["gait"] for x in group)
        yield result


def write(name, rows):
    with (OUT/name).open("w", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def values(rows, key):
    return np.array([r[key] for r in rows])


def style(ax, unit):
    ax.grid(alpha=.22)
    ax.spines[["top","right"]].set_visible(False)
    ax.set_xlabel(f"Command ({unit})")


def trace(ax, rows, key, title, color):
    x = values(rows,"value")
    y = values(rows,key)
    sd = values(rows,key+"_sd")
    ax.errorbar(x,y,yerr=sd,fmt="o-",lw=1.5,ms=4,capsize=2,label=title,color=color)


def curves(summary):
    for axis, unit, key in [("forward","m/s","vx"), ("yaw","rad/s","wz")]:
        src = [r for r in summary if r["axis"]==axis and r["phase"]!="history"]
        full, steady = [sorted((r for r in src if r["window"]==w), key=lambda r:r["value"])
                        for w in ["full","steady"]]
        fig, axs = plt.subplots(2,2,figsize=(12,8),layout="constrained")
        fig.suptitle(f"VelStand  /  {axis.title()} from rest     •     five delay seeds, mean ± sample SD",
                     x=.04,ha="left",weight="bold")
        for ax in axs.flat:
            style(ax,unit)
            if axis=="yaw":
                ax.axvspan(1,1.5,color="#fce9d5",zorder=-1)
        a,b,c,d = axs.flat
        xmax = full[-1]["value"]
        a.plot([0,xmax],[0,xmax],"--",color=".55",label="Ideal tracking")
        a.set_ylabel(f"Measured ({unit})")
        for ax in (a,b):
            trace(ax,full,key+"_fd","Full · heading","#d36532")
            trace(ax,steady,key+"_fd","Steady · heading","#007c82")
            ax.scatter(values(steady,"value"),values(steady,key+"_root"),s=20,
                       marker="+",color="#432475",label="Steady · root",zorder=4)
        a.legend(fontsize=8)
        b.set_title("Transition detail",loc="left")
        b.set_ylabel(f"Measured ({unit})")
        c.plot(values(full,"value"),values(full,"gait"),"o-",label="Any qualifying sequence",color="#007c82")
        c.plot(values(full,"value"),values(full,"late_gait"),"x--",label="Final 2 s",color="#d36532")
        c.set_ylabel("Fraction of trials")
        c.set_ylim(-.05,1.15)
        c.legend(fontsize=8)
        trace(d,full,"latency_s","Observed onset","#432475")
        d.set_ylabel("Latency (s), initiators only")
        d.set_title("Missing points indicate no onset",loc="left",fontsize=10)
        lo,hi=C["zoom"][axis]
        d.set_xlim(a.get_xlim())
        b.set_xlim(lo,hi)
        if axis=="yaw":
            a.set_title("Shaded area exceeds training range",loc="left",fontsize=10)
        fig.savefig(OUT/(axis+"_response.png"),dpi=150)
        plt.close(fig)


def history_plot(summary):
    fig, axes = plt.subplots(2,2,figsize=(11,7),layout="constrained")
    for i,(axis,key,unit) in enumerate([("forward","vx_fd","m/s"),("yaw","wz_fd","rad/s")]):
        for mode,color in zip(["rest","moving","up","down"],["#195e8c","#ce5420","#058267","#764492"]):
            sel = [r for r in summary if r["phase"]=="history" and r["axis"]==axis
                   and r["mode"]==mode and r["window"]=="steady"]
            sel = [dict(r,value=j) for j,r in enumerate(sel)]
            trace(axes[i,0],sel,key,mode.title(),color)
            axes[i,1].plot(values(sel,"value"),values(sel,"late_gait"),"o-",label=mode.title(),color=color)
        for ax in axes[i]:
            style(ax,unit)
            ax.set_xticks(range(len(C["history"][axis])), [f"{v:g}" for v in C["history"][axis]])
        axes[i,0].set_ylabel(f"{axis.title()} ({unit})")
        axes[i,1].set_ylabel("Fraction stepping in final 2 s")
        axes[i,1].set_ylim(-.06,1.06)
    axes[0,0].legend(ncol=2,fontsize=8)
    fig.suptitle("Same command, different approach    /    steady response ± SD and late gait",weight="bold")
    fig.savefig(OUT/"history.png",dpi=150)
    plt.close(fig)


def gallery():
    for axis, examples in C["videos"].items():
        for phase,value,seed in examples:
            yield axis,value,seed,label(phase,axis,value,"rest",seed)


def timelines():
    examples = list(gallery())
    fig, axes = plt.subplots(len(examples),1,figsize=(12,8),layout="constrained",sharex=True)
    for ax,(axis,value,seed,name) in zip(axes,examples):
        with np.load(OUT/(name+".npz")) as d:
            c = d["contacts"]
            a,b = d["hold"]
        ax.axvspan(a/HZ,b/HZ,color="#eff4f8")
        for side,col in enumerate(["#006f78","#415294"]):
            ax.broken_barh([(i/FPS,(j-i)/FPS) for i,j in runs(c[:,side])],
                           (1-side-.29,.58),facecolors=col)
        ax.set_yticks([1,0],["L","R"])
        ax.set_title(f"{axis.title()}   {value:g} {'m/s' if axis=='forward' else 'rad/s'}   ·   seed {seed}",
                     loc="left",fontsize=10)
        ax.spines[:].set_visible(False)
        ax.set_xlim(0,len(c)/FPS)
    axes[-1].set_xlabel("Trial time (s)")
    fig.suptitle("Foot contact    /    solid bars show contact, shading marks the hold",weight="bold")
    fig.savefig(OUT/"contacts.png",dpi=150)
    plt.close(fig)


def videos():
    """Render only configured examples from recorded states, never integrate physics."""
    import imageio_ffmpeg as ff
    import mujoco as mj
    from PIL import Image, ImageDraw, ImageFont
    from command_sweep import infer

    model = mj.MjModel.from_xml_path(str(infer.rl / infer.up.MICRODUCK_XML))
    model.vis.global_.offwidth, model.vis.global_.offheight = 960, 544
    model.vis.quality.offsamples = 2
    state = mj.MjData(model)
    cam = mj.MjvCamera()
    mj.mjv_defaultCamera(cam)
    cam.azimuth, cam.elevation, cam.distance = 128, -15, .54
    font = ImageFont.truetype("DejaVuSansMono.ttf", 18)
    title = ImageFont.truetype("DejaVuSans-Bold.ttf", 21)
    ink, teal = "#102333", "#74efce"
    with mj.Renderer(model, height=544, width=960) as renderer:
        for axis,value,seed,name in gallery():
            with np.load(OUT/(name+".npz")) as f:
                data = dict(f)
            path = str(OUT/(name+".mp4"))
            writer = ff.write_frames(path,(960,544),fps=25,codec="libx264",quality=8,
                                     output_params=["-movflags","+faststart"])
            writer.send(None)
            col = AXES[axis]
            unit = "m/s" if col==0 else "rad/s"
            a,b = data["hold"]
            try:
                for k in range(0,len(data["command"]),2):
                    state.qpos[:] = data["qpos"][k]
                    state.qvel[:] = data["qvel"][k]
                    mj.mj_forward(model,state)
                    cam.lookat[:] = [*state.qpos[:2],.128]
                    renderer.update_scene(state,camera=cam)
                    im = Image.fromarray(renderer.render())
                    dr = ImageDraw.Draw(im)
                    dr.rectangle((0,0,960,47),fill=ink)
                    dr.rectangle((0,491,960,544),fill=ink)
                    stage = "SETTLE" if k<a else "HOLD" if k<b else "RECOVER"
                    dr.text((18,10),f"VELSTAND   /   {axis.upper()}    {value:g} {unit}",fill="white",font=title)
                    dr.text((548,12),f"SEED {seed}   {stage:7}   {k/HZ:05.2f} / 14 s",fill=teal,font=font)
                    speed = data["velocity"][max(0,k-24):k+1,col].mean()
                    dr.text((18,505),f"CMD {data['command'][k,col]:.4f}   AVG {speed:+.3f} {unit}",font=font,fill=teal)
                    dr.text((437,505),f"X {state.qpos[0]:+.2f} m   YAW {np.degrees(data['rpy'][k,2]):+4.0f}°",
                            font=font,fill="white")
                    for i,foot in enumerate("LR"):
                        x = 842+55*i
                        dr.ellipse((x,510,x+13,523),fill=teal if data["contacts"][SUB*k,i] else "#506578")
                        dr.text((x+19,505),foot,font=font,fill="white")
                    dr.rectangle((0,540,960*k/len(data["command"]),544),fill=teal)
                    writer.send(im.tobytes())
            finally:
                writer.close()
            assert ff.count_frames_and_secs(path)==(350,14.0)
            print(path,flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--videos",action="store_true")
    args = parser.parse_args()
    if args.videos:
        videos()
    else:
        rows = [row for phase in ("baseline","fine","history") for spec in trials(phase)
                for row in measure(spec)]
        summary = list(summarize(rows))
        write("trials.csv",rows)
        write("summary.csv",summary)
        curves(summary)
        history_plot(summary)
        timelines()
        print(len(rows)//2,"trials,",len(summary)//2,"conditions")
