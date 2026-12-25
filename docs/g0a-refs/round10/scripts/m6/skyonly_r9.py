import os, sys, math, subprocess, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'smy2mscs2', 'm6', 'scripts'))
import audit_r9 as A
BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'smy2mscs2', 'm6', 'audits', 'cpu', 'sky_r9')
TMP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audits', 'tmp')
os.makedirs(TMP, exist_ok=True)
st = A.env_state(0.02)
st['exposure'] = 0.555
views = {
 'start': ((-18.193,3.296,-33.6), (-26,2.31,-33.6)),
 'hub':   ((-3.675,3.346,-11.8), (-4,2.36,-4)),
 'site_n':((-3.7,3.296,-171.199), (-4,2.31,-179)),
 'site_s':((-3.675,3.296,163.2), (-4,2.31,171)),
 'site_e':((163.2,3.296,-3.675), (171,2.31,-4)),
 'site_w':((-171.199,3.296,-3.7), (-179,2.31,-4)),
}
def cam_params(c,t):
    dx,dy,dz = (t[0]-c[0], t[1]-c[1], t[2]-c[2])
    L = math.sqrt(dx*dx+dy*dy+dz*dz)
    yaw = math.atan2(dx,dz)
    pitch = math.asin(dy/L)
    return yaw, pitch
W,H=640,360
out={}
for name,(c,t) in views.items():
    yaw,pitch = cam_params(c,t)
    raw = A.run(BIN, 'r9_'+name, W, H, st, t=0.0, equi=False, glowW=0.85, show=0.0, flash=0.0,
                yaw=yaw, pitch=-math.asin((c[1]-t[1])/math.dist(c,t)), fov=math.radians(55.05), aspect=1280/720)
    # raw is linear pre-tonemap values from shader; A.run returns raw f32 from the .f32 dump
    lumraw = 0.2126*raw[...,0]+0.7152*raw[...,1]+0.0722*raw[...,2]
    # png is loaded? only if keep_png given; easier: re-read ppm was deleted. compute tone map ourselves
    out[name]=(raw,lumraw)
    np.save(os.path.join(TMP, f'r9_{name}.npy'), raw)
print('done')
