import sys, os, math, numpy as np
sys.path.insert(0,'.ultramath/smy30sq63/m6/scripts')
import skylib as A
from tonemap import *
def render_views(binp, tag, glowW=0.85, extra=(1,1,1,0,1), show=0.0, flash=0.0, W=640, H=360):
    st=A.env_state(0.02); out={}
    for view in A.VIEWS:
        yaw,pitch=A.view_cam(view)
        raw=A.run_bin(binp,tag+'_'+view,W,H,st,glowW=glowW,show=show,flash=flash,exposure=0.555,extra=extra,yaw=yaw,pitch=pitch,fov=math.radians(55.05),aspect=1280/720)
        out[view]=raw
    return out
if __name__=='__main__':
    binp=A.build_cpu('.ultramath/smy30sq63/m6/out/sky.js', '.ultramath/smy30sq63/m6/audits/cpu/sky_v4', {'uRain':1.0,'uCloud':1.0,'uDomeH':1.0,'uShowProg':0.0,'uHaloW':1.0})
    res=render_views(binp,'v4')
    for view,raw in res.items():
        np.save(f'.ultramath/smy30sq63/m6/audits/tmp/v4_{view}.npy', raw)
        img=post_night(raw); L=lum(img); h=L.shape[0]
        c=img[:h//3].mean(axis=(0,1))
        print(f'{view:7s} top {L[:h//3].mean():5.1f} mid {L[h//3:2*h//3].mean():5.1f} bot {L[2*h//3:].mean():5.1f} topB/R {c[2]/max(c[0],1e-3):.2f}  rows 0-40 {L[:40].mean():4.1f} 40-80 {L[40:80].mean():4.1f} 80-120 {L[80:120].mean():4.1f} 120-160 {L[120:160].mean():4.1f}')
