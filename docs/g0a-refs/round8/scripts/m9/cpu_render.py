#!/usr/bin/env python3
"""Render CPU reference previews of the sky shader (old and new) using the transpiled binaries
and compute luminance statistics. No bloom/post-processing: sky shader + ACES + sRGB only."""
import subprocess, math, sys, os, json
import numpy as np
from PIL import Image

def smoothstep(a,b,x):
    t=max(0.0,min(1.0,(x-a)/(b-a))); return t*t*(3-2*t)

def env_state(dayT, storm=0.0):
    ang=(dayT-0.25)*math.pi*2
    el, az = math.sin(ang), math.cos(ang)
    d=np.array([az*0.75, max(el,-0.4), az*0.66]); d/=np.linalg.norm(d)
    dayF=smoothstep(-0.02,0.32,el)
    nightF=smoothstep(0.05,-0.12,el)
    mh=np.array([-d[0],0,-d[2]]); mh/=np.linalg.norm(mh)
    tilt=0.36+nightF*0.30
    moon=np.array([mh[0]*math.cos(tilt), math.sin(tilt), mh[2]*math.cos(tilt)]); moon/=np.linalg.norm(moon)
    skyStorm=storm
    exposure=1.03 + nightF*.08 - dayF*.04
    return dict(sun=d.tolist(), moon=moon.tolist(),
                moonF=nightF*(1-skyStorm*0.9), day=dayF*(1-skyStorm*0.75), dayRaw=dayF,
                storm=storm, exposure=exposure, nightF=nightF, duskF=0.0)

def render(binpath, outppm, W,H, yaw,pitch,fovY,aspect, st, t=0.0, equi=False):
    a=[binpath, outppm, str(W),str(H), f"{yaw:.6f}",f"{pitch:.6f}",f"{fovY:.4f}",f"{aspect:.4f}",
       *[f"{v:.7f}" for v in st['sun']], *[f"{v:.7f}" for v in st['moon']],
       f"{st['moonF']:.6f}", f"{st['day']:.6f}", f"{st['dayRaw']:.6f}", f"{st['storm']:.6f}", f"{t:.4f}", f"{st['exposure']:.6f}"]
    if equi: a.append('e')
    r=subprocess.run(a, capture_output=True, text=True)
    if r.returncode!=0: raise RuntimeError(r.stderr)
    return outppm

def ppm_to_arr(p):
    im=Image.open(p); return np.asarray(im.convert('RGB'), dtype=np.float32)/255.0

def lum(a): return 0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]

if __name__=='__main__':
    W,H=int(os.environ.get('W','480')),int(os.environ.get('H','270'))
    os.makedirs('.scratch/ppm',exist_ok=True)
    jobs=[]  # name, dayT, storm, yaw, pitch, t, which(new/old)
    # yaw convention: forward=(sin yaw,0,cos yaw); shader azimuth atan2(z,x): yaw = atan2(x,z)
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
    out={}
    for name,(dayT,storm,yaw,pitch,t) in scenes.items():
        st=env_state(dayT, storm)
        for which,b in [('new','.scratch/sky_new'),('old','.scratch/sky_old')]:
            ppm=f'.scratch/ppm/{name}_{which}.ppm'
            render(b, ppm, W,H, yaw,pitch, math.radians(60), W/H, st, t)
            arr=ppm_to_arr(ppm)
            Image.fromarray((arr*255+0.5).astype(np.uint8)).save(f'.scratch/ppm/{name}_{which}.png')
            L=lum(arr)
            out[f'{name}:{which}']=dict(mean=float(L.mean()), p50=float(np.percentile(L,50)), p95=float(np.percentile(L,95)),
                p99=float(np.percentile(L,99)), max=float(L.max()),
                blown=float((L>0.9).mean()), bloom_fuel=float((L>0.42).mean()),
                rgb=[float(arr[...,i].mean()) for i in range(3)])
    for k in sorted(out):
        v=out[k]
        print(f"{k:24s} mean={v['mean']:.4f} p95={v['p95']:.3f} p99={v['p99']:.3f} max={v['max']:.3f} >0.42={v['bloom_fuel']*100:.2f}% >0.9={v['blown']*100:.3f}% rgb={v['rgb'][0]:.3f},{v['rgb'][1]:.3f},{v['rgb'][2]:.3f}")
    json.dump(out, open('.scratch/ppm/stats.json','w'), indent=1)
