"""Replay saved poses through offscreen MuJoCo, without running the controller."""
import json
import os
from pathlib import Path
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
import imageio_ffmpeg as ffmpeg
import mujoco as mj
import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = Path("outputs/velstand")
cfg = json.loads((out/"config.json").read_text())
scene = "third_party/microduck_rl/src/mjlab_microduck/robot/microduck/scene.xml"
m = mj.MjModel.from_xml_path(scene)
m.vis.global_.offwidth, m.vis.global_.offheight = 960, 544
m.vis.quality.offsamples = 2
d = mj.MjData(m)
cam = mj.MjvCamera()
mj.mjv_defaultCamera(cam)
cam.azimuth, cam.elevation, cam.distance = 128, -15, 0.54
title = ImageFont.truetype("DejaVuSans-Bold.ttf", 21)
mono = ImageFont.truetype("DejaVuSansMono.ttf", 17)


def frame(name, data, k):
    d.qpos[:] = data["qpos"][k]
    d.qvel[:] = data["qvel"][k]
    mj.mj_forward(m, d)
    cam.lookat[:] = [*d.qpos[:2], 0.128]
    renderer.update_scene(d, camera=cam)
    im = Image.fromarray(renderer.render())
    draw = ImageDraw.Draw(im)
    ink, teal = "#102333", "#74efce"
    draw.rectangle((0, 0, 960, 47), fill=ink)
    draw.text((20, 10), "VELSTAND   /   "+name.upper().replace("_"," "), font=title, fill="white")
    draw.text((816, 13), f'{data["time"][k]:4.2f} / {cfg["seconds"]} s', font=mono, fill=teal)
    draw.rectangle((0, 491, 960, 544), fill=ink)
    vx, _, wz = data["command"][k]
    draw.text((20, 506), f"CMD   {vx:+.2f} m/s   {wz:+.2f} rad/s", font=mono, fill=teal)
    draw.text((414, 506), f'X {d.qpos[0]:+.2f} m    YAW {np.degrees(data["rpy"][k,2]):+4.0f}°',
              font=mono, fill="white")
    for i, foot in enumerate("LR"):
        x = 844+i*55
        draw.ellipse((x,510,x+13,523), fill=teal if data["contacts"][4*k,i] else "#456074")
        draw.text((x+19,506), foot, font=mono, fill="white")
    draw.rectangle((0,540,960*k/len(data["command"]),544),fill=teal)
    return im


with mj.Renderer(m, height=544, width=960) as renderer:
    from OpenGL import GL
    print(GL.glGetString(GL.GL_RENDERER), flush=True)
    for name in cfg["twists"]:
        data = dict(np.load(out/f"{name}.npz"))
        frame(name, data, 180).save(out/f"{name}.png")
        if "--preview" in sys.argv:
            continue
        writer = ffmpeg.write_frames(str(out/f"{name}.mp4"), (960,544), fps=25,
                                     codec="libx264", quality=8, output_params=["-movflags","+faststart"])
        writer.send(None)
        try:
            for k in range(0,len(data["command"]),2):
                writer.send(frame(name, data, k).tobytes())
        finally:
            writer.close()
        print(name, ffmpeg.count_frames_and_secs(str(out/f"{name}.mp4")), flush=True)
