#!/usr/bin/env python3
import numpy as np, subprocess, math, os, json
from PIL import Image
import importlib.util
spec = importlib.util.spec_from_file_location('cr', 'scripts/cpu_render.py'); cr = importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)

W,H=int(os.environ.get('W','640')),int(os.environ.get('H','360'))
os.makedirs('.scratch/ppm',exist_ok=True)
def yaw_of(az_deg):
    a=math.radians(az_deg); return math.atan2(math.cos(a), math.sin(a))
planet_yaw=math.atan2(-0.60,-0.75); planet_pitch=math.asin(0.36/math.sqrt(0.60**2+0.36**2+0.75**2))
scenes={
  'night_planet': (0.02,0.0, planet_yaw, planet_pitch, 2.0),
  'night_gate':   (0.02,0.0, yaw_of(72), 0.04, 2.0),
  'night_twin':   (0.02,0.0, yaw_of(141), 0.04, 2.0),
  'night_aurora': (0.02,0.0, yaw_of(-60), 0.36, 2.0),
  'night_stars':  (0.02,0.0, yaw_of(20), 0.75, 2.0),
  'night_refinery':(0.02,0.0, yaw_of(17), 0.04, 2.0),
  'dusk_gate':    (0.75,0.0, yaw_of(72), 0.05, 2.0),
  'day_planet':   (0.40,0.0, planet_yaw, 0.30, 2.0),
  'storm_night':  (0.02,0.85, planet_yaw, 0.30, 2.0),
}
out={}; arrs={}
for name,(dayT,storm,yaw,pitch,t) in scenes.items():
    st=cr.env_state(dayT, storm)
    for which,b in [('new','.scratch/sky_new'),('old','.scratch/sky_old')]:
        ppm=f'.scratch/ppm/{name}_{which}.ppm'
        cr.render(b, ppm, W,H, yaw,pitch, math.radians(60), W/H, st, t)
        arr=np.asarray(Image.open(ppm).convert('RGB'),dtype=np.float32)/255.0
        lin=np.fromfile(ppm+'.f32',dtype=np.float32).reshape(H,W,3)
        arrs[(name,which)]=(arr,lin)
        L=0.2126*lin[...,0]+0.7152*lin[...,1]+0.0722*lin[...,2]
        out[f'{name}:{which}']=dict(lin_mean=float(L.mean()), lin_p95=float(np.percentile(L,95)), lin_p99=float(np.percentile(L,99)),
            lin_max=float(L.max()), bloom_fuel=float((L>0.42).mean()), hot=float((L>1.0).mean()),
            srgb_mean=float(arr.mean()), rgb=[float(lin[...,i].mean()) for i in range(3)])
for k in sorted(out):
    v=out[k]
    print(f"{k:24s} linMean={v['lin_mean']:.4f} linP99={v['lin_p99']:.3f} linMax={v['lin_max']:.2f} bloomFuel={v['bloom_fuel']*100:.2f}% >1={v['hot']*100:.2f}% rgbLin={v['rgb'][0]:.3f},{v['rgb'][1]:.3f},{v['rgb'][2]:.3f}")
json.dump(out, open('.scratch/ppm/stats.json','w'), indent=1)
np.savez_compressed('.scratch/ppm/arrs.npz', **{f'{k[0]}|{k[1]}': v[0] for k,v in arrs.items()})
