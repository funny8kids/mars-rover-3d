#!/usr/bin/env python3
"""Equirect (720x360) feature probes: meteor timing, aurora, nebulae, 8 glow azimuths."""
import numpy as np, math, subprocess, os, json
import importlib.util
spec = importlib.util.spec_from_file_location('cr', 'scripts/cpu_render.py'); cr = importlib.util.module_from_spec(spec); spec.loader.exec_module(cr)
W,H=720,360
os.makedirs('.scratch/ppm',exist_ok=True)
def equi(b, st, t, tag):
    ppm=f'.scratch/ppm/equi_{tag}.ppm'
    cr.render(b, ppm, W,H, 0,0, math.radians(60), W/H, st, t, equi=True)
    return np.fromfile(ppm+'.f32',dtype=np.float32).reshape(H,W,3)
def azel_grid():
    az=(2*(np.arange(W)+0.5)/W-1)*np.pi
    el=(0.5-(np.arange(H)+0.5)/H)*np.pi
    return np.meshgrid(az,el)
AZ,EL=azel_grid()
def moon_dir_for(st):
    return np.array(st['moon'])
def lum(a): return 0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
res={}
# --- meteor search over 2 periods (t in 0..14) ---
st_night=cr.env_state(0.02,0.0)
base=equi('.scratch/sky_old', st_night, 0.0, 'old_t0')
mm=np.array(st_night['moon']); cos_moon=np.cos(EL)*np.cos(AZ)*mm[0]+np.sin(EL)*mm[1]+np.cos(EL)*np.sin(AZ)*mm[2]
active_times=[]
for k in range(2):
    for t in [7*k+0.3, 7*k+0.8, 7*k+1.3, 7*k+1.8, 7*k+2.4, 7*k+3.5]:
        new=equi('.scratch/sky_new', st_night, t, 'new_t')
        d=lum(new)-lum(base)
        # mask out moon halo (within 6 deg) and planet region (within 12 deg) and horizon/mesa/low sky
        mdir=np.array([-0.60,0.36,-0.75]); mdir/=np.linalg.norm(mdir)
        cos_p=np.cos(EL)*np.cos(AZ)*mdir[0]+np.sin(EL)*mdir[1]+np.cos(EL)*np.sin(AZ)*mdir[2]
        sky_mask=(EL>math.radians(8))&(cos_p<np.cos(math.radians(13)))&(cos_moon<np.cos(math.radians(8)))
        dd=np.where(sky_mask,d,0)
        mx=float(dd.max()); idx=np.unravel_index(np.argmax(dd),dd.shape)
        if mx>0.25:
            active_times.append(dict(t=t, max_extra=mx, az_deg=float(math.degrees(AZ[idx])), el_deg=float(math.degrees(EL[idx]))))
res['meteor_active']=active_times
print('METEOR active frames:', active_times)
# --- glow azimuth profile (night, band el 0..7) ---
new0=equi('.scratch/sky_new', st_night, 3.3, 'new_t0')  # meteor inactive at 3.3
d=lum(new0)-lum(base)
band=(EL>=math.radians(0.5))&(EL<=math.radians(6.5))
prof=[]
for a0 in range(-180,180,10):
    sel=band&(AZ>=math.radians(a0))&(AZ<math.radians(a0+10))
    prof.append(float(d[sel].mean()))
print('GLOW az profile (10deg bins, delta lum):')
print('  '+' '.join(f'{a}:{v:.3f}' for a,v in zip(range(-180,180,10),prof)))
peaks=[(a,v) for a,v in zip(range(-180,180,10),prof) if v>0.05]
res['glow_az_profile']=dict(az=list(range(-180,180,10)), delta=prof)
# colour by az
cols={}
for name,a0 in [('cyan_gate',72),('magenta_twin',141),('amber_refinery',17),('violet_216',216),('blue_264',264),('rose_305',305),('amber_345',345),('violet_110',110)]:
    sel=band&(abs(AZ-math.radians(a0))<math.radians(8))
    c=(new0-base)[sel].mean(axis=0); cols[name]=[float(x) for x in c]
    print(f'  {name:16s} delta rgb = {c[0]:.3f} {c[1]:.3f} {c[2]:.3f}')
res['glow_colors']=cols
# --- aurora ---
for name,a0 in [('auroraA',-60),('auroraB',155)]:
    sel=(abs(AZ-math.radians(a0))<math.radians(15))&(EL>math.radians(12))&(EL<math.radians(40))
    c=(new0-base)[sel].mean(axis=0)
    print(f'AURORA {name} el12-40 delta rgb={c[0]:.3f} {c[1]:.3f} {c[2]:.3f}  (g/r={c[1]/max(c[0],1e-4):.1f})')
    res[name]=[float(x) for x in c]
# vertical profile of aurora A
selaz=abs(AZ-math.radians(-60))<math.radians(10)
for e0 in range(6,48,4):
    sel=selaz&(EL>=math.radians(e0))&(EL<math.radians(e0+4))
    print('   auroraA el %2d-%2d delta lum=%.3f'%(e0,e0+4,(lum(new0)-lum(base))[sel].mean()))
# --- nebulae ---
for name,dvec in [('neb_cyan',(0.82,0.30,0.42)),('neb_magenta',(-0.42,0.32,0.85)),('neb_violet',(-0.80,0.26,-0.55))]:
    v=np.array(dvec); v/=np.linalg.norm(v)
    c0=np.cos(EL)*np.cos(AZ)*v[0]+np.sin(EL)*v[1]+np.cos(EL)*np.sin(AZ)*v[2]
    sel=c0>np.cos(math.radians(8))
    c=(new0-base)[sel].mean(axis=0)
    print(f'NEBULA {name}: delta rgb={c[0]:.3f} {c[1]:.3f} {c[2]:.3f}')
    res[name]=[float(x) for x in c]
json.dump(res, open('.scratch/ppm/features.json','w'), indent=1)
