import os, sys, re, math, subprocess, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
sys.path.insert(0,HERE)
import glsl2cpp, skylib as A
from tonemap import *
import glsl2cpp
SRC=os.path.join(ROOT,'..','..','smy2mscs2','m6','out','sky.js')
TMP=os.path.join(ROOT,'audits','tmp'); os.makedirs(TMP,exist_ok=True)
fs0 = re.search(r'const SKY_FS = `([\s\S]*?)`;', open(SRC).read()).group(1)
variants = {
 'full': [],
 'noglow': [("sky += gcol * (gy + gt * 0.30) * gsh * gAct * max(uGlowW, 0.0) * gShow;", "")],
 'noaurora': [("sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52)", "sky += 0.0*(ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52)")],
 'nomw': [("sky += (vec3(0.94, 0.96, 1.0) * star * 0.72", "sky += 0.0*(vec3(0.94, 0.96, 1.0) * star * 0.72")],
 'noneb': [("sky += neb * wisp * nlow * nightF * (1.0 - uStorm) * occF * 0.80;", "")],
 'noring': [("sky += oCol * orbVis;", "")],
 'noveil': [("sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));", "")],
 'nomoons': [("sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;", ""),
             ("sky += moonCol * disc * 2.2 * uMoonF;", ""),
             ("sky += vec3(0.78, 0.70, 0.58) * (pow(m2d, 6000.0) * 0.34 + pow(m2d, 500.0) * 0.02) * m2Vis;", ""),
             ("sky += m2col * disc2 * 1.45 * m2Vis;", "")],
 'baseonly': [("sky += gcol * (gy + gt * 0.30) * gsh * gAct * max(uGlowW, 0.0) * gShow;", ""),
              ("sky += (ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52)", "sky += 0.0*(ac1 * a1 * 0.62 + ac2 * a2 * 0.55 + ac3 * a3 * 0.52)"),
              ("sky += (vec3(0.94, 0.96, 1.0) * star * 0.72", "sky += 0.0*(vec3(0.94, 0.96, 1.0) * star * 0.72"),
              ("sky += neb * wisp * nlow * nightF * (1.0 - uStorm) * occF * 0.80;", ""),
              ("sky += oCol * orbVis;", ""),
              ("sky = mix(sky, veilCol, min(cover * fade * veilW, 0.92));", ""),
              ("sky += vec3(0.55, 0.65, 0.92) * halo * uMoonF;", ""),
              ("sky += moonCol * disc * 2.2 * uMoonF;", ""),
              ("sky += vec3(0.78, 0.70, 0.58) * (pow(m2d, 6000.0) * 0.34 + pow(m2d, 500.0) * 0.02) * m2Vis;", ""),
              ("sky += m2col * disc2 * 1.45 * m2Vis;", "")],
 'nobase': [("sky = mix(sky,hor*0.48,1.0-smoothstep(-0.16,0.0,y));", "sky = vec3(0.0);")],
}
st=A.env_state(0.02); st['exposure']=0.555
views = {
 'start': ((-18.193,3.296,-33.6), (-26,2.31,-33.6)),
 'hub':   ((-3.675,3.346,-11.8), (-4,2.36,-4)),
 'site_n':((-3.7,3.296,-171.199), (-4,2.31,-179)),
 'site_s':((-3.675,3.296,163.2), (-4,2.31,171)),
 'site_e':((163.2,3.296,-3.675), (171,2.31,-4)),
 'site_w':((-171.199,3.296,-3.7), (-179,2.31,-4)),
}
W,H=320,180
res={}
for name, reps in variants.items():
    fs=fs0
    for a,b in reps:
        assert fs.count(a)>=1, (name,a[:40])
        fs=fs.replace(a,b)
    cpp=os.path.join(TMP,f'abl_{name}.cpp'); binp=os.path.join(TMP,f'abl_{name}')
    open(cpp,'w').write(glsl2cpp.PRELUDE+'\n'+glsl2cpp.transpile(fs)+'\n'+glsl2cpp.HARNESS)
    subprocess.run(['/opt/math/bin/g++','-O3','-fopenmp','-std=c++17','-o',binp,cpp],check=True)
    res[name]={}
    for vn,(c,t) in views.items():
        dist=math.dist(c,t); dx,dy,dz=(t[0]-c[0],t[1]-c[1],t[2]-c[2])
        yaw=math.atan2(dx,dz); pitch=math.asin(dy/dist)
        raw=A.run_bin(binp,f'{name}_{vn}',W,H,st,equi=False,glowW=0.85,yaw=yaw,pitch=pitch,fov=math.radians(55.05),aspect=1280/720,exposure=0.555)
        img=post_night(raw.astype(np.float64)); L=lum(img); h=L.shape[0]
        res[name][vn]=(L.mean(), L[:h//3].mean(), L[h//3:2*h//3].mean(), L[2*h//3:].mean())
import json
json.dump(res, open(os.path.join(ROOT,'audits','ablate_r9.json'),'w'), indent=1)
print('layer      '+' '.join(f'{v:>16s}' for v in views))
for name in variants:
    print(f'{name:10s} '+' '.join(f'{res[name][v][1]:6.1f}({res[name][v][0]:5.1f})' for v in views))
