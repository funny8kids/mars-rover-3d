import struct, json, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def load_pos(path):
    b=open(path,'rb').read(); off=12; chunks=[]
    while off<len(b):
        clen,ctype=struct.unpack_from('<II', b, off); chunks.append(b[off+8:off+8+clen]); off+=8+clen
    j=json.loads(chunks[0]); binc=chunks[1]
    out=[]
    for pr in j['meshes'][0]['primitives']:
        a=j['accessors'][pr['attributes']['POSITION']]; bv=j['bufferViews'][a['bufferView']]
        st=bv.get('byteOffset',0)+a.get('byteOffset',0)
        out.append(np.frombuffer(binc,dtype='<f4',count=a['count']*3,offset=st).reshape(-1,3).copy())
    return np.concatenate(out)

P=load_pos('.ultramath/smy2cen3n/m15/out/lander.glb').astype(float)
dx=0.6396096348762512; dz=-0.20507478713989258
pos=np.array([-60.0, -0.11697273321065012+0.45, 0.0])
R=np.array([[0.0995, -0.8193, 0.5646],[0.9787, -0.0219, -0.2042],[0.1797, 0.5729, 0.7997]])
# build R exactly via axis rotations
def Rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
R=Rx(0.25)@Ry(0.6)@Rz(1.45)
W=(P-np.array([dx,0,dz]))@(R.T)*1.15 + pos

# terrain grid from heightAt dump
T=json.load(open('.ultramath/smy2cen3n/m15/audits/storm_terrain.json'))
x0,z0,step,nx,nz=T['x0'],T['z0'],T['step'],T['nx'],T['nz']
hs=np.array(T['heights']).reshape(nz,nx)
xs=x0+np.arange(nx)*step; zs=z0+np.arange(nz)*step
# terrain band over z at each x
tmin=hs.min(axis=0); tmax=hs.max(axis=0)
# clearance per vertex (bilinear interp of heightAt grid)
fx=(W[:,0]-x0)/step; fz=(W[:,2]-z0)/step
i=np.clip(np.floor(fx).astype(int),0,nx-2); j=np.clip(np.floor(fz).astype(int),0,nz-2)
tx=np.clip(fx-i,0,1); tz=np.clip(fz-j,0,1)
h=(hs[j,i]*(1-tx)*(1-tz)+hs[j,i+1]*tx*(1-tz)+hs[j+1,i]*(1-tx)*tz+hs[j+1,i+1]*tx*tz)
c=W[:,1]-h
print('min clearance', c.min(), 'max', c.max(), 'below', (c<0).sum(), 'of', len(c))

fig,ax=plt.subplots(2,1,figsize=(10,8),gridspec_kw={'height_ratios':[3,1]})
ax[0].fill_between(xs, tmin, tmax, color='#b35a1f', alpha=0.55, label='terrain (heightAt band over z)')
sc=ax[0].scatter(W[:,0], W[:,1], s=1.5, c=np.where(c<0,'#1f4e9c','#d9d2c5'), label='lander verts (blue=below terrain)')
ax[0].axhline(0, color='grey', lw=0.6, ls='--', label='raw GLB local z=0 plane (not runtime ground)')
ax[0].set_xlim(-69,-58); ax[0].set_ylim(-4,4.5)
ax[0].set_xlabel('world X (m)'); ax[0].set_ylabel('world Y (m, up)')
ax[0].set_title('DAWN-7 lander at runtime: props.js put(yx,yz,s=1.15,ry=0.6,dy=0.45)+rot.z=1.45,rot.x=0.25\n'
                'world bbox Y[-2.246, 2.971] vs terrain[-0.505, 0.105]; min clearance -2.192 m; 8603/26688 verts below ground')
ax[0].legend(loc='lower left', fontsize=8)
ax[1].hist(c, bins=120, color='#777')
ax[1].axvline(0, color='k', lw=1)
ax[1].set_xlabel('vertex clearance = y - heightAt(x,z) (m)'); ax[1].set_ylabel('verts')
ax[1].set_title('clearance histogram: 32.2% below ground, deepest -2.192 m (grounded/embedded, not floating)')
plt.tight_layout()
plt.savefig('.ultramath/smy2cen3n/m15/previews/lander_runtime_grounding.png', dpi=110)
print('saved')
