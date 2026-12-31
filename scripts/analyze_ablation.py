"""Paired analysis of the locked Task 03D matrix. No simulation."""
import csv
from collections import defaultdict
import numpy as np
from causal_ablation import A,B,HZ,C,OUT,matrix,path
from analyze_sweep import onset,fall
import command_sweep as sweep


def measure(spec):
    seed,entry,speed,factor = spec
    with np.load(path(spec)) as archive:
        d = dict(archive)
    assert all(np.isfinite(v).all() for v in d.values())
    assert (d["command"][A:B]==speed).all()
    # Reconstruct all 200 Hz target deliveries, including the inherited queue.
    ticks = np.arange(len(d["target"]))
    lag = np.random.default_rng(seed).integers(3,7,size=len(ticks))
    if factor in ("zero","fixed"):
        lag[4*A:] = 0 if factor=="zero" else C["fixed_steps"]
    source = np.maximum(-1,(ticks-lag)//4)
    actions = np.vstack([d["action"],np.zeros((1,14),np.float32)])
    target = np.delete(d["target"],9,axis=1)
    np.testing.assert_allclose(target,target[0]+actions[source],rtol=0,atol=2e-7)
    if entry in ("rest","moving") and factor=="base":
        name = sweep.label("history","forward",speed,entry,seed)
        old = sweep.OUT/(name+".npz")
        if old.exists():
            with np.load(old) as ref:
                for key in ("qpos","qvel","obs","action","contacts","posture"):
                    np.testing.assert_array_equal(d[key],ref[key])
    if factor not in ("base","motor"):
        with np.load(path((*spec[:3],"base"))) as ref:
            for key in ("qpos","qvel","obs","action","contacts","posture","target"):
                stop = A*4 if key in ("contacts","posture","target") else A
                if key in ("qpos","qvel"):
                    stop += 1
                np.testing.assert_array_equal(d[key][:stop],ref[key][:stop])
            if factor!="sync":
                np.testing.assert_array_equal(d["obs"][A],ref["obs"][A])
            else:
                assert not np.array_equal(d["obs"][A,:6],ref["obs"][A,:6])
                np.testing.assert_array_equal(d["obs"][A,6:],ref["obs"][A,6:])
    c = d["contacts"]
    hold = c[A*4:B*4]
    duration = 2*HZ*4
    pre = np.isfinite(onset(c[A*4-duration:A*4]))
    latency = onset(hold)
    bins = [np.isfinite(onset(chunk)) for chunk in np.split(hold,5)]
    err = d["vx"][A+2*HZ:B]-speed
    edges = (hold!=c[A*4-1:B*4-1]).sum(0)
    return dict(entry=entry,speed=speed,factor=factor,seed=seed,
                entry_v=d["vx"][A-10:A].mean(),pre=int(pre),
                gait=int(np.isfinite(latency)),late=int(bins[-1]),all_bins=int(all(bins)),
                detection_s=latency,init_s=np.nan if pre else latency,
                steady=err.mean()+speed,bias=err.mean(),rmse=np.sqrt(np.mean(err**2)),
                left=hold[:,0].mean(),right=hold[:,1].mean(),
                left_edges=edges[0],right_edges=edges[1],
                z_min=d["posture"][:,0].min(),fall=fall(d["posture"]),
                other_s=c[:,2].sum()/200)


def write(name,rows):
    with (OUT/name).open("w",newline="") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    rows = [measure(spec) for spec in matrix()]
    assert len(rows)==150
    ref = {(r["entry"],r["speed"],r["seed"]):r for r in rows if r["factor"]=="base"}
    groups = defaultdict(list)
    for r in rows:
        e,v,f,s = [r[k] for k in ("entry","speed","factor","seed")]
        baseline = ref[("rest" if f=="base" else e,v,s)]
        for k in ("gait","late","all_bins","bias","rmse","init_s","left","right","left_edges","right_edges"):
            r["delta_"+k] = r[k]-baseline[k]
        groups[e,v,f].append(r)
    summary = []
    for (e,v,f),group in groups.items():
        assert len(group)==5
        result = dict(entry=e,speed=v,factor=f)
        for key in list(group[0])[4:]:
            x = np.array([r[key] for r in group],float)
            x = x[np.isfinite(x)]
            result[key] = x.mean() if len(x) else np.nan
            result[key+"_sd"] = x.std(ddof=1) if len(x)>1 else np.nan
            if key.endswith("_s") and key!="other_s":
                result[key+"_n"] = len(x)
        for label,pre,metric in [("start",0,"gait"),("maintain",1,"late")]:
            pool = [r for r in group if r["pre"]==pre]
            result[label+"_n"] = len(pool)
            result[label+"_hits"] = sum(r[metric] for r in pool)
        summary.append(result)
    write("trials.csv",rows)
    write("summary.csv",summary)
    print("entry target factor | pre any late bins | init_s steady bias delta_bias L R fall other")
    for r in summary:
        print(r["entry"],r["speed"],r["factor"],
              *(round(5*r[k]) for k in ["pre","gait","late","all_bins"]),
              *(round(r[k],3) for k in ["init_s","steady","bias","delta_bias","left","right","fall","other_s"]))


if __name__=="__main__":
    main()
